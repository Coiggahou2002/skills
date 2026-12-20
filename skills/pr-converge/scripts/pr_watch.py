#!/usr/bin/env python3
"""pr_watch: the one event source for watching a GitHub pull request until it merges.

    python3 pr_watch.py 123                      # watch; print one line per change; exit on merge/close
    python3 pr_watch.py 123 --once               # print the current state and exit
    python3 pr_watch.py 123 --wake-label blocked --wake-label needs-human

Run it under whatever keeps a background command alive in your host and read its lines as they
arrive. Every line starts with a verdict:

    WAKE  something you or the human must act on now
    INFO  a change worth knowing (a push, a check turning green)
    DONE  merged or closed; the script exits

The wake conditions live here, once, so no session hand-writes its own loop condition. Hand-written
conditions get narrowed one way or another ("only wait for the head to move", "only wait for a new
bot run") and then the event that mattered never fires. Widen this list; never narrow it.

Needs the GitHub CLI (`gh`), logged in. Standard library only.

Cost: each poll is about 2 GraphQL points and 1 REST request, so one watch at the default 60 s
interval spends about 120 points and 60 requests an hour. A user's budget is 5,000 of each an hour,
shared by every `gh` session, script and token of that user. When GitHub says the limit is reached,
the watcher prints one WAKE and sleeps until the reset instead of retrying: retrying while limited
can get the token blocked.
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import tempfile
import time

FAIL = {"FAILURE", "TIMED_OUT", "CANCELLED", "ERROR", "STARTUP_FAILURE", "ACTION_REQUIRED"}
RUNNING = {"IN_PROGRESS", "QUEUED", "PENDING", "WAITING", "REQUESTED", "EXPECTED"}
# A check run in one of these has not started: no runner picked it up, a concurrency group or an
# environment approval holds it, or (EXPECTED) a required check whose workflow never triggered.
# It counts as "running", so without its own clock the PR looks busy forever and never stalls.
NOT_STARTED = {"QUEUED", "WAITING", "REQUESTED", "PENDING", "EXPECTED"}
STATE_MAX_AGE = 2 * 3600  # a re-armed watch reuses the last snapshot this fresh, so it does not replay old alerts
FIELDS = ("state,isDraft,headRefOid,headRefName,baseRefName,mergeStateStatus,mergeable,reviewDecision,"
          "labels,statusCheckRollup,comments,reviews,url")
QUEUE_QUERY = """query($o:String!,$n:String!,$pr:Int!){repository(owner:$o,name:$n){pullRequest(number:$pr){
  mergeQueueEntry{state position}
  timelineItems(last:3,itemTypes:[ADDED_TO_MERGE_QUEUE_EVENT,REMOVED_FROM_MERGE_QUEUE_EVENT]){nodes{
    __typename ... on AddedToMergeQueueEvent{createdAt} ... on RemovedFromMergeQueueEvent{createdAt reason}}}}}}"""


def now():
    return dt.datetime.now().astimezone().strftime("%H:%M")


def gh(*args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        err = out.stderr.strip()[:200]
        raise (RateLimited if "rate limit" in err.lower() else RuntimeError)(err)
    return out.stdout


class RateLimited(RuntimeError):
    pass


def gh_rate_reset():
    """Epoch second when the exhausted budget refills. GET /rate_limit does not use primary quota."""
    try:
        res = json.loads(gh("api", "rate_limit"))["resources"]
        spent = [r["reset"] for k, r in res.items() if k in ("core", "graphql") and r["remaining"] == 0]
        return max(spent) if spent else time.time() + 60  # secondary limit: GitHub says wait at least a minute
    except (RuntimeError, KeyError, ValueError):
        return time.time() + 60


def fetch(pr, repo):
    d = json.loads(gh("pr", "view", str(pr), "--repo", repo, "--json", FIELDS))
    owner, name = repo.split("/", 1)
    # mergeStateStatus reports BEHIND only when being behind is the sole blocker; a missing approval
    # turns it into BLOCKED and hides how far behind the branch is. Count it directly.
    try:
        cmp = json.loads(gh("api", f"repos/{repo}/compare/{d['baseRefName']}...{d['headRefOid']}"))
        d["behind"] = cmp.get("behind_by")
    except RuntimeError:
        d["behind"] = None
    try:  # merge queues run CI on their own ref, so a removal never shows in the PR's checks
        q = json.loads(gh("api", "graphql", "-f", f"query={QUEUE_QUERY}", "-f", f"o={owner}", "-f", f"n={name}",
                          "-F", f"pr={pr}"))["data"]["repository"]["pullRequest"]
        ev = q["timelineItems"]["nodes"]
        entry = q["mergeQueueEntry"] or {}
        d["queue"], d["queue_pos"] = entry.get("state"), entry.get("position")
        d["queue_event"] = [ev[-1]["__typename"], ev[-1]["createdAt"], ev[-1].get("reason")] if ev else None
    except (RuntimeError, KeyError, TypeError):
        d["queue"], d["queue_pos"], d["queue_event"] = None, None, None
    return d


def snapshot(d):
    checks = {}
    for c in d.get("statusCheckRollup") or []:
        n = c.get("name") or c.get("context") or "?"
        s, k, t = (c.get("status") or c.get("state") or "").upper(), (c.get("conclusion") or "").upper(), c.get("startedAt") or ""
        t = "" if t.startswith("0001") else t  # GitHub's zero time: never started
        run = c.get("__typename") != "StatusContext"  # a commit status has no runner; only check runs queue
        if n not in checks or t >= checks[n][2]:  # a re-run repeats the name; keep the newest
            checks[n] = (s, k, t, run)
    talk = [(x.get("createdAt") or x.get("submittedAt") or "", (x.get("author") or {}).get("login", "?"))
            for x in (d.get("comments") or []) + (d.get("reviews") or [])]
    last_talk = max(talk) if talk else None
    return {
        "state": d["state"], "draft": d["isDraft"], "head": d["headRefOid"][:9],
        "merge": d.get("mergeStateStatus"), "mergeable": d.get("mergeable"), "review": d.get("reviewDecision") or "-",
        "behind": d.get("behind"), "labels": sorted(l["name"] for l in d.get("labels") or []),
        "failed": sorted(n for n, (s, k, _, _) in checks.items() if k in FAIL or s in FAIL),
        "running": sorted(n for n, (s, k, _, _) in checks.items() if s in RUNNING and not k),
        "not_started": sorted(n for n, (s, k, t, run) in checks.items() if run and s in NOT_STARTED and not k and not t),
        "talk": list(last_talk) if last_talk else None, "queue": d.get("queue"), "queue_pos": d.get("queue_pos"),
        "queue_event": d.get("queue_event"),
    }


def verdicts(prev, cur, wake_labels):
    if cur["state"] != "OPEN":
        return [("DONE", cur["state"].lower())]
    if prev is None:  # first look: whatever is already wrong is news to this session
        prev = {"failed": [], "labels": [], "review": None, "merge": None, "mergeable": None, "draft": cur["draft"],
                "talk": None, "queue_event": None, "queue": None, "head": None, "behind": None}
    prev = {"queue_pos": None, "not_started": [], **prev}  # a snapshot saved by an older version
    out = []
    if new := [n for n in cur["failed"] if n not in prev["failed"]]:
        out.append(("WAKE", "check failed: " + ", ".join(new)))
    if new := [l for l in cur["labels"] if l not in prev["labels"] and (not wake_labels or l in wake_labels)]:
        out.append(("WAKE" if wake_labels else "INFO", "label added: " + ", ".join(new)))
    if cur["review"] != prev["review"] and cur["review"] in ("CHANGES_REQUESTED", "APPROVED"):
        out.append(("WAKE", "review: " + cur["review"].lower().replace("_", " ")))
    conflict = cur["merge"] == "DIRTY" or cur["mergeable"] == "CONFLICTING"
    if conflict and not (prev["merge"] == "DIRTY" or prev["mergeable"] == "CONFLICTING"):
        out.append(("WAKE", "conflicts with base"))
    if cur["draft"] != prev["draft"]:
        out.append(("WAKE", "draft -> ready" if not cur["draft"] else "ready -> draft"))
    if cur["talk"] and cur["talk"] != prev["talk"]:
        out.append(("WAKE", f"new comment or review by {cur['talk'][1]}"))
    qe = cur["queue_event"]
    if qe and qe != prev["queue_event"]:
        if qe[0].startswith("Removed"):
            out.append(("WAKE", f"removed from merge queue: {qe[2] or 'no reason given'}"))
        else:
            out.append(("INFO", "added to merge queue"))
    # "Queued" on the PR page is a merge-queue entry, not a check: gh pr view/list cannot show it.
    if cur["queue"] != prev["queue"] and cur["queue"]:
        pos = f" (position {cur['queue_pos']})" if cur["queue_pos"] else ""
        if cur["queue"] == "UNMERGEABLE":
            out.append(("WAKE", f"merge queue: unmergeable{pos}; its merge group failed or conflicts"))
        else:
            out.append(("INFO", f"merge queue: {(prev['queue'] or 'not queued').lower()} -> {cur['queue'].lower()}{pos}"))
    if prev["head"] and cur["head"] != prev["head"]:
        out.append(("INFO", f"new head {cur['head']}"))
    if healed := [n for n in prev["failed"] if n not in cur["failed"]]:
        out.append(("INFO", "no longer failing: " + ", ".join(healed)))
    if prev["behind"] is not None and (cur["behind"] or 0) > prev["behind"]:
        out.append(("INFO", f"base moved: {cur['behind']} commits behind"))
    return out


def line(level, pr, reason, c):
    return (f"{level} {now()} PR#{pr} {reason} | draft={c['draft']} head={c['head']} merge={c['merge']} "
            f"behind={c['behind']} review={c['review']} failed={c['failed']} running={len(c['running'])} "
            f"queue={c['queue'] or '-'}{'#' + str(c['queue_pos']) if c.get('queue_pos') else ''} labels={c['labels']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("pr")
    ap.add_argument("--repo", help="owner/name; default: the repository of the current directory")
    ap.add_argument("--interval", type=int, default=60, help="seconds between polls")
    ap.add_argument("--stall-min", type=int, default=20, help="wake after this many quiet minutes with nothing running")
    ap.add_argument("--queued-min", type=int, default=15, help="wake when a check has waited this long without starting")
    ap.add_argument("--queue-stall-min", type=int, default=60, help="wake after this long in the merge queue with no change")
    ap.add_argument("--wake-label", action="append", default=[], help="labels that wake (repeatable); default: any label")
    ap.add_argument("--state-dir", default=os.path.join(tempfile.gettempdir(), "pr-converge"))
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    repo = a.repo or gh("repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner").strip()
    path = os.path.join(a.state_dir, f"{repo.replace('/', '_')}_{a.pr}.json")
    prev = None
    if not a.once and os.path.exists(path) and time.time() - os.path.getmtime(path) < STATE_MAX_AGE:
        with open(path, encoding="utf-8") as fh:
            prev = json.load(fh)
    changed_at, stall_at, errors = time.time(), 0.0, 0
    waiting_since, warned = {}, set()  # check name -> first poll it was seen not started; (check, head) already reported
    while True:
        try:
            cur, errors = snapshot(fetch(a.pr, repo)), 0
        except RateLimited as e:
            reset = gh_rate_reset()
            at = dt.datetime.fromtimestamp(reset).astimezone().strftime("%H:%M")
            print(f"WAKE {now()} PR#{a.pr} GitHub rate limit reached; pausing until {at} ({e})", flush=True)
            if a.once:
                return
            time.sleep(max(60, reset - time.time() + 5))
            continue
        except Exception as e:  # a network blip must not end the watch
            errors += 1
            if errors in (5, 30):
                print(f"WAKE {now()} PR#{a.pr} gh failed {errors} times in a row: {e}", flush=True)
            time.sleep(a.interval)
            continue
        vs = verdicts(prev, cur, set(a.wake_label))
        if a.once:
            for lvl, r in vs or [("INFO", "nothing new")]:
                print(line(lvl, a.pr, r, cur), flush=True)
            return
        for lvl, r in vs:
            print(line(lvl, a.pr, r, cur), flush=True)
        if any(l == "DONE" for l, _ in vs):
            return
        if cur != prev:
            changed_at = time.time()
        quiet = time.time() - changed_at
        waiting_on_merge = cur["review"] == "APPROVED" and not cur["failed"] and cur["merge"] in ("CLEAN", "HAS_HOOKS", "UNSTABLE")
        for n in list(waiting_since):
            if n not in cur["not_started"]:
                del waiting_since[n]
        for n in cur["not_started"]:
            waited = time.time() - waiting_since.setdefault(n, time.time())
            if waited >= a.queued_min * 60 and (n, cur["head"]) not in warned:
                warned.add((n, cur["head"]))
                print(line("WAKE", a.pr, f"check '{n}' has waited {int(waited // 60)} min without starting "
                           "(no runner, a concurrency group or approval holds it, or its workflow never triggered)", cur), flush=True)
        if cur["queue"] and quiet >= a.queue_stall_min * 60 and time.time() - stall_at >= a.queue_stall_min * 60:
            print(line("WAKE", a.pr, f"in the merge queue {int(quiet // 60)} min with no change", cur), flush=True)
            stall_at = time.time()
        # Silence is not an event in a hand-written loop; here it is. Drafts wait on a human by design.
        if (not cur["running"] and not cur["draft"] and not waiting_on_merge and not cur["queue"]
                and quiet >= a.stall_min * 60 and time.time() - stall_at >= a.stall_min * 60):
            print(line("WAKE", a.pr, f"stalled: {int(quiet // 60)} min with no change and nothing running", cur), flush=True)
            stall_at = time.time()
        os.makedirs(a.state_dir, exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(cur, fh)
        os.replace(path + ".tmp", path)
        prev = cur
        time.sleep(a.interval)


if __name__ == "__main__":
    main()
