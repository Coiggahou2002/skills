#!/usr/bin/env python3
"""Find the disk space that parallel coding agents leave behind. Read-only unless a flag says otherwise.

Subcommands:
  scan [--deep] [--json]      Fast pass (seconds): deleted-but-open files, orphan processes, Docker,
                              orphan compose stacks. --deep also sizes agent worktrees, agent session
                              data, agent temp folders, package and browser caches, Xcode output.
                              Every reading goes into a ledger; the next run prints what grew since.
  worktrees [REPO ...]        Every git worktree of the given repos (default: repos found under the
                              usual code folders), sorted into tiers: merged / gone / idle / kept,
                              with size, idle days and the rebuildable folders inside each one.
  xcode-orphans [--apply]     DerivedData folders whose workspace no longer exists.

Stdlib only. macOS and Linux. External tools are used when present and skipped when not:
du, lsof, git, gh, docker, xcrun.

State: $AGENT_DISK_CLEANUP_HOME, default $XDG_STATE_HOME/agent-disk-cleanup or ~/.local/state/agent-disk-cleanup.
  ledger.tsv    time \\t key \\t bytes, appended on every scan
  roots         extra folders that hold repos or worktrees, one per line
  hotspots      extra folders to size on --deep, one per line (a new culprit you found by hand)
"""
import argparse, glob, json, os, platform, re, shlex, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

HOME = os.path.expanduser("~")
MAC = platform.system() == "Darwin"
NOW = time.time()
STATE = os.environ.get("AGENT_DISK_CLEANUP_HOME") or os.path.join(
    os.environ.get("XDG_STATE_HOME", os.path.join(HOME, ".local", "state")), "agent-disk-cleanup")
LEDGER = os.path.join(STATE, "ledger.tsv")

# Folders people keep code in. Repos are found up to three levels below these.
CODE_ROOTS = ["dev", "code", "src", "projects", "work", "repos", "git", "github", "workspace",
              "workspaces", "Developer", "Projects", "Code"]
# Folders where agent tools create worktrees or per-task checkouts on their own.
# A path that does not exist is skipped, so the list can name tools you do not use.
AGENT_WORKTREE_ROOTS = [
    "~/.codex/worktrees",          # Codex app
    "~/.t3/worktrees",             # T3 Code
    "~/conductor/workspaces",      # Conductor
    "~/.cursor/worktrees",         # Cursor
    "~/.claude-squad/worktrees",   # claude-squad
    "~/.vibe-kanban/worktrees",    # Vibe Kanban
]
# Per-repo folders where an agent CLI puts its worktrees (found inside every repo).
IN_REPO_WORKTREE_DIRS = [".claude/worktrees", ".worktrees", ".claude-worktrees"]
# Session transcripts and history. The human's record of past work: report, never delete.
AGENT_SESSION_DIRS = [
    "~/.claude/projects", "~/.claude/file-history", "~/.codex/sessions", "~/.codex/archived_sessions",
    "~/.local/share/opencode", "~/.gemini", "~/.cursor", "~/.factory", "~/.qwen", "~/.aider",
]
# Agent scratch and temp folders. Rebuildable, but a running session may own one.
def agent_temp_dirs():
    tmp = os.environ.get("TMPDIR", "/tmp")
    pats = [f"/tmp/claude-{os.getuid()}", f"/private/tmp/claude-{os.getuid()}", os.path.join(tmp, "claude-*"),
            "/tmp/codex-*", os.path.join(tmp, "codex-*"), "/tmp/vibe-kanban*"]
    out = []
    for p in pats:
        out += glob.glob(p)
    return sorted({os.path.realpath(p) for p in out if os.path.isdir(p)})
# Caches that every parallel install fills: rebuildable, each with its own prune command.
CACHES = [
    ("~/.npm", "npm cache clean --force"),
    ("~/Library/pnpm/store", "pnpm store prune"), ("~/.local/share/pnpm/store", "pnpm store prune"),
    ("~/Library/Caches/Yarn", "yarn cache clean"), ("~/.cache/yarn", "yarn cache clean"),
    ("~/.bun/install/cache", "bun pm cache rm"),
    ("~/.cache/uv", "uv cache prune"), ("~/Library/Caches/pip", "pip cache purge"), ("~/.cache/pip", "pip cache purge"),
    ("~/.cargo/registry", "cargo cache --autoclean (cargo-cache) or delete registry/cache"),
    ("~/go/pkg/mod", "go clean -modcache"),
    ("~/Library/Caches/go-build", "go clean -cache"), ("~/.cache/go-build", "go clean -cache"),
    ("~/.gradle/caches", "delete caches/ with no Gradle daemon running"),
    ("~/.m2/repository", "delete old artifact folders"),
    ("~/Library/Caches/ms-playwright", "npx playwright uninstall (then install only the browsers in use)"),
    ("~/.cache/ms-playwright", "npx playwright uninstall (then install only the browsers in use)"),
    ("~/.cache/puppeteer", "delete old browser versions"),
    ("~/Library/Caches/Homebrew", "brew cleanup -s"),
    ("~/.cache/pre-commit", "pre-commit gc"),
    ("~/.cache/gh", "delete old run logs"),
]
XCODE = [("~/Library/Developer/Xcode/DerivedData", "disk_scan.py xcode-orphans --apply; old ones are rebuildable"),
         ("~/Library/Developer/CoreSimulator", "xcrun simctl delete unavailable; erase devices no one uses"),
         ("~/Library/Developer/Xcode/iOS DeviceSupport", "delete versions for devices you no longer test on")]
DOCKER_IMAGES = [
    "~/Library/Containers/com.docker.docker/Data/vms/0/data/Docker.raw",   # Docker Desktop (macOS)
    "~/.docker/desktop/vms/0/data/Docker.raw",                             # Docker Desktop (Linux)
    "~/Library/Group Containers/*.dev.orbstack/data/data.img*",            # OrbStack
    "~/.colima/_lima/*/diffdisk",                                          # Colima
    "~/.local/share/containers/podman/machine/*/*.raw",                    # Podman machine
]
# Folders inside a worktree that a fresh install or build recreates.
REBUILDABLE = {"node_modules", ".venv", "venv", "target", ".next", ".nuxt", ".turbo", ".parcel-cache",
               "dist", "build", ".build", "DerivedData", ".gradle", "Pods", ".pytest_cache", ".mypy_cache",
               ".ruff_cache", "__pycache__", ".cache"}


def x(p):
    return os.path.expanduser(p)


def sh(*a, cwd=None, timeout=600):
    try:
        return subprocess.run(a, capture_output=True, text=True, cwd=cwd, timeout=timeout)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(a, 127, "", str(e))


def have(tool):
    return shutil.which(tool) is not None


def du(path):
    """Allocated bytes of a path. du counts APFS clones and hard links in full, so it can overstate."""
    r = sh("du", "-sk", path)
    try:
        return int(r.stdout.split()[0]) * 1024
    except (IndexError, ValueError):
        return 0


def du_many(paths):
    with ThreadPoolExecutor(8) as ex:
        return dict(zip(paths, ex.map(du, paths)))


def gb(b):
    return f"{b / 1e9:.1f}G"


def conf(name):
    p = os.path.join(STATE, name)
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return [x(l.split("#")[0].strip()) for l in f if l.split("#")[0].strip()]


# ---------------------------------------------------------------- discovery

def find_repos(extra=()):
    """Main repos (a .git folder, not a worktree's .git file) up to three levels below the code roots."""
    roots = [os.path.join(HOME, r) for r in CODE_ROOTS] + conf("roots") + list(extra)
    seen, repos = set(), []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dp, dns, _ in os.walk(root):
            depth = dp[len(root):].count(os.sep)
            if os.path.isdir(os.path.join(dp, ".git")):
                rp = os.path.realpath(dp)
                if rp not in seen:
                    seen.add(rp)
                    repos.append(rp)
                dns[:] = []  # a repo's own folders are its worktrees' business, not more repos
                continue
            dns[:] = [d for d in dns if not d.startswith(".") and d not in REBUILDABLE] if depth < 3 else []
    # Worktree roots of agent tools: each worktree's .git file points back at its main repo.
    for root in AGENT_WORKTREE_ROOTS:
        for gitfile in glob.glob(os.path.join(x(root), "*", ".git")) + glob.glob(os.path.join(x(root), "*", "*", ".git")):
            if os.path.isfile(gitfile):
                common = sh("git", "-C", os.path.dirname(gitfile), "rev-parse", "--path-format=absolute",
                            "--git-common-dir").stdout.strip()
                if common.endswith("/.git"):
                    rp = os.path.realpath(os.path.dirname(common))
                    if rp not in seen and os.path.isdir(rp):
                        seen.add(rp)
                        repos.append(rp)
    return repos


def worktrees_of(repo):
    wts, cur = [], {}
    for line in sh("git", "-C", repo, "worktree", "list", "--porcelain").stdout.splitlines() + [""]:
        if not line.strip():
            if cur:
                wts.append(cur)
            cur = {}
            continue
        k, _, v = line.partition(" ")
        cur[k] = v
    return wts


# ---------------------------------------------------------------- fast checks

def deleted_open():
    """Files deleted from disk but still held open by a process. du cannot see them; df can."""
    rows = {}
    if have("lsof"):
        for l in sh("lsof", "-nP", "+L1", timeout=120).stdout.splitlines()[1:]:
            f = l.split(None, 9)
            if len(f) >= 10 and f[6].isdigit() and int(f[6]) > 100e6:
                rows.setdefault(f[9], (int(f[1]), int(f[6]), f[0]))
    elif os.path.isdir("/proc"):
        for fd in glob.glob("/proc/[0-9]*/fd/*"):
            try:
                t = os.readlink(fd)
                if t.endswith(" (deleted)"):
                    s = os.stat(fd).st_size
                    if s > 100e6:
                        pid = int(fd.split("/")[2])
                        rows.setdefault(t[:-10], (pid, s, open(f"/proc/{pid}/comm").read().strip()))
            except OSError:
                continue
    return [dict(path=p, pid=pid, bytes=b, command=c) for p, (pid, b, c) in rows.items()]


def orphan_processes():
    """Processes whose working directory was deleted: dev servers left running in a removed worktree."""
    out = []
    if os.path.isdir("/proc") and not MAC:
        for cwd in glob.glob("/proc/[0-9]*/cwd"):
            try:
                t = os.readlink(cwd)
            except OSError:
                continue
            if t.endswith(" (deleted)"):
                pid = int(cwd.split("/")[2])
                out.append(dict(pid=pid, cwd=t[:-10], command=open(f"/proc/{pid}/comm").read().strip()))
    elif have("lsof"):
        pid = cmd = None
        for l in sh("lsof", "-nP", "-d", "cwd", "-Fpcn", timeout=120).stdout.splitlines():
            if l.startswith("p"):
                pid = int(l[1:])
            elif l.startswith("c"):
                cmd = l[1:]
            elif l.startswith("n") and pid and l[1:].startswith(HOME) and not os.path.exists(l[1:]):
                out.append(dict(pid=pid, cwd=l[1:], command=cmd))
    return out


def docker_state():
    d = dict(running=False, df=[], images=[], orphan_stacks=[])
    for pat in DOCKER_IMAGES:
        for p in glob.glob(x(pat)):
            d["images"].append(dict(path=p, bytes=du(p)))
    if not have("docker") or sh("docker", "info", timeout=20).returncode != 0:
        return d
    d["running"] = True
    for l in sh("docker", "system", "df", "--format", "{{json .}}").stdout.splitlines():
        try:
            d["df"].append(json.loads(l))
        except ValueError:
            pass
    # Compose stacks started from a worktree that no longer exists: nobody will ever stop them.
    stacks = {}
    fmt = '{{.Label "com.docker.compose.project"}}\t{{.Label "com.docker.compose.project.working_dir"}}\t{{.State}}\t{{.Names}}'
    for l in sh("docker", "ps", "-a", "--format", fmt).stdout.splitlines():
        proj, wd, state, name = (l.split("\t") + ["", "", "", ""])[:4]
        if proj and wd and not os.path.isdir(wd):
            s = stacks.setdefault(proj, dict(project=proj, working_dir=wd, containers=[], running=0))
            s["containers"].append(name)
            s["running"] += state == "running"
    for s in stacks.values():
        vols = sh("docker", "volume", "ls", "-q", "--filter", f"label=com.docker.compose.project={s['project']}").stdout.split()
        s["volumes"] = vols
    d["orphan_stacks"] = list(stacks.values())
    return d


def docker_bytes(size):
    m = re.match(r"([\d.]+)\s*([kMGT]?B)", size or "")
    if not m:
        return 0
    return int(float(m.group(1)) * {"B": 1, "kB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12}[m.group(2)])


def code_sign_clones():
    """macOS copies an app for code-signing checks on launch; a killed browser leaves its copies behind."""
    if not MAC:
        return []
    tmp = sh("getconf", "DARWIN_USER_TEMP_DIR").stdout.strip()
    out = []
    for c in glob.glob(os.path.join(os.path.dirname(tmp.rstrip("/")), "X", "*.code_sign_clone")):
        n = len(os.listdir(c))
        if n > 3:
            out.append(dict(path=c, copies=n))
    return out


# ---------------------------------------------------------------- ledger

def ledger_last():
    last = {}
    if os.path.exists(LEDGER):
        with open(LEDGER) as f:
            for l in f:
                t, k, v = (l.rstrip("\n").split("\t") + ["", "", ""])[:3]
                if v.lstrip("-").isdigit():
                    last[k] = (int(v), t)
    return last


def ledger_write(readings):
    os.makedirs(STATE, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d %H:%M")
    with open(LEDGER, "a") as f:
        for k, v in readings.items():
            f.write(f"{stamp}\t{k}\t{v}\n")


# ---------------------------------------------------------------- scan

def scan(deep, as_json):
    st = os.statvfs(HOME)
    total, free = st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize
    used = total - st.f_bfree * st.f_frsize
    readings, report = {"used": used}, dict(total=total, used=used, free=free)

    report["deleted_open"] = deleted_open()
    readings["deleted_open"] = sum(r["bytes"] for r in report["deleted_open"])
    report["orphan_processes"] = orphan_processes()
    report["docker"] = dk = docker_state()
    for img in dk["images"]:
        readings[f"docker_vm:{img['path']}"] = img["bytes"]
    for row in dk["df"]:
        readings[f"docker:{row.get('Type')}"] = docker_bytes(row.get("Size"))
    report["code_sign_clones"] = code_sign_clones()

    if deep:
        groups = {"agent worktrees": [], "agent sessions": [], "agent temp": [], "caches": [], "xcode": [], "hotspots": []}
        roots = set()
        for r in AGENT_WORKTREE_ROOTS:
            if os.path.isdir(x(r)):
                roots.add(x(r))
        for repo in find_repos():
            for d in IN_REPO_WORKTREE_DIRS:
                if os.path.isdir(os.path.join(repo, d)):
                    roots.add(os.path.join(repo, d))
        groups["agent worktrees"] = [(r, "disk_scan.py worktrees") for r in sorted(roots)]
        groups["agent sessions"] = [(x(p), "the human's history: report only") for p in AGENT_SESSION_DIRS if os.path.isdir(x(p))]
        groups["agent temp"] = [(p, "delete only when no session that owns it is running") for p in agent_temp_dirs()]
        groups["caches"] = [(x(p), cmd) for p, cmd in CACHES if os.path.isdir(x(p))]
        groups["xcode"] = [(x(p), cmd) for p, cmd in XCODE if os.path.isdir(x(p))] if MAC else []
        groups["hotspots"] = [(p, "added by hand") for p in conf("hotspots") if os.path.exists(p)]
        sizes = du_many([p for g in groups.values() for p, _ in g])
        report["deep"] = {g: sorted([dict(path=p, bytes=sizes[p], action=a) for p, a in rows], key=lambda r: -r["bytes"])
                          for g, rows in groups.items()}
        for p, b in sizes.items():
            readings[f"dir:{p}"] = b

    last = ledger_last()
    report["growth"] = sorted(
        [dict(key=k, delta=v - last[k][0], since=last[k][1], now=v) for k, v in readings.items() if k in last],
        key=lambda r: -r["delta"])
    ledger_write(readings)

    if as_json:
        print(json.dumps(report, indent=1))
        return
    pct = used * 100 // total
    print(f"## Disk: {pct}% used, {gb(free)} free of {gb(total)} ({time.strftime('%H:%M %Z')})")

    print(f"\n## Deleted but still open: {gb(readings['deleted_open'])}")
    for r in sorted(report["deleted_open"], key=lambda r: -r["bytes"])[:10]:
        gone = "" if os.path.isdir(os.path.dirname(r["path"])) else "  <- folder gone, orphan"
        print(f"  {gb(r['bytes']):>7}  pid {r['pid']} ({r['command']})  {r['path']}{gone}")
    if report["deleted_open"]:
        print("  Space comes back when the process exits.")

    print(f"\n## Processes running in a deleted folder: {len(report['orphan_processes'])}")
    for r in report["orphan_processes"][:15]:
        print(f"  pid {r['pid']} ({r['command']})  {r['cwd']}")

    print("\n## Docker")
    for img in dk["images"]:
        print(f"  VM disk {gb(img['bytes']):>7}  {img['path']}")
    if not dk["running"]:
        print("  docker is not running")
    for row in dk["df"]:
        print(f"  {row.get('Type', ''):14} {row.get('Size', ''):>9}  reclaimable {row.get('Reclaimable', '')}")
    for s in dk["orphan_stacks"]:
        print(f"  orphan stack {s['project']}: {len(s['containers'])} containers ({s['running']} running), "
              f"{len(s['volumes'])} volumes; folder gone: {s['working_dir']}")

    for c in report["code_sign_clones"]:
        print(f"\n## Code-sign clone leak: {os.path.basename(c['path'])} holds {c['copies']} copies")

    if deep:
        for g, rows in report["deep"].items():
            if rows:
                print(f"\n## {g}: {gb(sum(r['bytes'] for r in rows))}")
                for r in rows[:12]:
                    print(f"  {gb(r['bytes']):>7}  {r['path']}  ({r['action']})")
    else:
        print("\n## Slow spots not measured (worktrees, sessions, caches): add --deep")

    print("\n## Grown since last scan")
    if not report["growth"]:
        print("  First scan: this one is the baseline.")
        return
    moved = [r for r in report["growth"] if abs(r["delta"]) >= 0.1e9]
    if not moved:
        print(f"  Nothing changed by 0.1G or more since {report['growth'][0]['since']}.")
    for r in moved[:15]:
        print(f"  {r['delta'] / 1e9:+7.1f}G  {r['key']}  (since {r['since']}, now {gb(r['now'])})")
    grew = next((r["delta"] for r in report["growth"] if r["key"] == "used"), 0)
    if grew > 5e9:
        explained = sum(r["delta"] for r in report["growth"] if r["key"] != "used" and r["delta"] > 0)
        p = explained * 100 // grew
        print(f"  Used grew {gb(grew)}; the rows above explain about {p}%."
              + (" Under 70%: run scan --deep." if p < 70 and not deep else ""))


# ---------------------------------------------------------------- worktrees

def open_paths():
    if not have("lsof"):
        return []
    return [l[1:] for l in sh("lsof", "-nP", "-Fn", "-w", timeout=180).stdout.splitlines() if l.startswith("n/")]


def compose_dirs():
    if not have("docker"):
        return set()
    out = sh("docker", "ps", "-a", "--format", '{{.Label "com.docker.compose.project.working_dir"}}', timeout=30).stdout
    return {l.strip().rstrip("/") for l in out.splitlines() if l.strip()}


def pr_states(repo):
    """Branch -> latest PR state via gh, or {} when gh or a GitHub remote is missing."""
    if not have("gh"):
        return {}
    r = sh("gh", "pr", "list", "--state", "all", "--limit", "3000", "--json", "headRefName,state,number,updatedAt", cwd=repo)
    if r.returncode != 0:
        return {}
    prs = {}
    for p in json.loads(r.stdout or "[]"):
        b = p["headRefName"]
        if b not in prs or p["updatedAt"] > prs[b]["updatedAt"]:
            prs[b] = p
    return prs


def default_branch(repo):
    r = sh("git", "-C", repo, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    return r.stdout.strip().split("/", 1)[-1] if r.returncode == 0 else "main"


def last_activity(path):
    t = 0
    r = sh("git", "-C", path, "log", "-1", "--format=%ct")
    if r.stdout.strip().isdigit():
        t = int(r.stdout.strip())
    gd = sh("git", "-C", path, "rev-parse", "--absolute-git-dir").stdout.strip()
    for f in ("index", "HEAD"):
        try:
            t = max(t, os.stat(os.path.join(gd, f)).st_mtime)
        except OSError:
            pass
    return t


def rebuildable_in(path):
    """Top-level-ish rebuildable folders (two levels deep), sized: what a slim-down would free."""
    found = []
    for dp, dns, _ in os.walk(path):
        depth = dp[len(path):].count(os.sep)
        for d in list(dns):
            if d in REBUILDABLE:
                found.append(os.path.join(dp, d))
                dns.remove(d)
            elif d == ".git":
                dns.remove(d)
        if depth >= 2:
            dns[:] = []
    return found


def worktrees(repos, keep, idle_days, as_json):
    repos = [os.path.realpath(x(r)) for r in repos] or find_repos()
    opened, stacks = open_paths(), compose_dirs()
    rows = []
    for repo in repos:
        if not os.path.isdir(repo):
            continue
        prs, base = pr_states(repo), default_branch(repo)
        for w in worktrees_of(repo):
            path = w["worktree"]
            if os.path.realpath(path) == repo:
                continue
            br = w.get("branch", "").replace("refs/heads/", "")
            rows.append(dict(repo=repo, path=path, branch=br or "(detached)", base=base,
                             prunable="prunable" in w or not os.path.isdir(path), pr=prs.get(br), has_gh=bool(prs)))

    def enrich(r):
        path, br, why = r["path"], r["branch"], []
        if r["prunable"]:
            r.update(why=[], bytes=0, idle_days=0, rebuildable=0, tier="missing")
            return r
        if br in keep or br == r["base"]:
            why.append("kept branch")
        if sh("git", "-C", path, "status", "--porcelain", "--untracked-files=no").stdout.strip():
            why.append("uncommitted changes")
        un = sh("git", "-C", path, "log", "--oneline", "HEAD", "--not", "--remotes")
        if un.stdout.strip():
            why.append(f"{len(un.stdout.splitlines())} commits not on any remote")
        pre = path.rstrip("/") + "/"
        if any(o == path or o.startswith(pre) for o in opened):
            why.append("open files")
        if any(s == path or s.startswith(pre) for s in stacks):
            why.append("compose containers")
        r["why"] = why
        r["idle_days"] = (NOW - last_activity(path)) / 86400
        r["bytes"] = du(path)
        r["rebuildable"] = sum(du(p) for p in rebuildable_in(path))
        pr = r["pr"]
        if pr and pr["state"] == "MERGED":
            state = "merged"
        elif pr and pr["state"] == "CLOSED":
            state = "closed"
        elif sh("git", "-C", path, "merge-base", "--is-ancestor", "HEAD", f"origin/{r['base']}").returncode == 0 and br != r["base"]:
            state = "merged"  # fast-forward or merge commit; squash merges need gh to be seen
        elif not r["has_gh"] and "gone]" in sh("git", "-C", path, "branch", "-vv", "--list", br).stdout:
            state = "gone"    # upstream branch deleted, usually after a squash merge
        else:
            state = "open"
        if why:
            r["tier"] = "kept"
        elif state in ("merged", "closed", "gone"):
            r["tier"] = state
        elif r["idle_days"] >= idle_days:
            r["tier"] = "idle"
        else:
            r["tier"] = "active"
        return r

    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(enrich, rows))
    if as_json:
        print(json.dumps(rows, indent=1, default=str))
        return
    labels = [("merged", "work already on the default branch, clean: safe to remove"),
              ("closed", "PR closed without merging: ask"),
              ("gone", "upstream branch deleted (likely squash-merged): ask"),
              ("idle", f"no activity for {idle_days:g}+ days: ask, or slim it"),
              ("missing", "folder already gone: git worktree prune"),
              ("kept", "has work or a process in it: do not touch")]
    for tier, what in labels:
        sel = sorted([r for r in rows if r["tier"] == tier], key=lambda r: -r["bytes"])
        if not sel:
            continue
        print(f"\n=== {tier} ({len(sel)}, {gb(sum(r['bytes'] for r in sel))}, rebuildable "
              f"{gb(sum(r['rebuildable'] for r in sel))}): {what}")
        for r in sel[:40]:
            why = f"  <- {', '.join(r['why'])}" if r["why"] else ""
            print(f"  {gb(r['bytes']):>7} {r['idle_days']:5.1f}d  {r['branch'][:40]:40}  {r['path']}{why}")
        if len(sel) > 40:
            print(f"  ... {len(sel) - 40} more (use --json)")
    merged = [r for r in rows if r["tier"] == "merged"]
    if merged:
        print("\n# remove the merged ones (no --force: git refuses when it would lose something)")
        for r in merged:
            print(f"git -C {shlex.quote(r['repo'])} worktree remove {shlex.quote(r['path'])}")
    missing = {r["repo"] for r in rows if r["tier"] == "missing"}
    for repo in missing:
        print(f"git -C {shlex.quote(repo)} worktree prune")
    act = [r for r in rows if r["tier"] == "active"]
    print(f"\n(active: {len(act)}, {gb(sum(r['bytes'] for r in act))}, not listed; {len(repos)} repos scanned)")


# ---------------------------------------------------------------- xcode

def xcode_orphans(apply):
    root = x("~/Library/Developer/Xcode/DerivedData")
    rows = []
    for d in glob.glob(os.path.join(root, "*-*")):
        plist = os.path.join(d, "info.plist")
        if not os.path.exists(plist):
            continue  # still being created (info.plist is written last) or not a project folder
        ws = sh("/usr/libexec/PlistBuddy", "-c", "Print :WorkspacePath", plist).stdout.strip()
        if ws and not os.path.exists(ws) and NOW - os.path.getmtime(d) > 1800:
            rows.append((d, ws, du(d)))
    print(f"orphan DerivedData: {len(rows)} folders, {gb(sum(r[2] for r in rows))}")
    for d, ws, b in sorted(rows, key=lambda r: -r[2]):
        print(f"  {gb(b):>7}  {d}  <- {ws} is gone")
    if apply:
        freed = 0
        for d, _, b in rows:
            shutil.rmtree(d, ignore_errors=True)
            freed += 0 if os.path.exists(d) else b
        print(f"deleted {gb(freed)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--deep", action="store_true")
    s.add_argument("--json", action="store_true")
    w = sub.add_parser("worktrees")
    w.add_argument("repos", nargs="*")
    w.add_argument("--keep", action="append", default=[], help="a branch that is never listed for removal")
    w.add_argument("--idle-days", type=float, default=14)
    w.add_argument("--json", action="store_true")
    o = sub.add_parser("xcode-orphans")
    o.add_argument("--apply", action="store_true", help="delete them (rebuildable build output only)")
    a = ap.parse_args()
    if a.cmd == "scan":
        scan(a.deep, a.json)
    elif a.cmd == "worktrees":
        worktrees(a.repos, set(a.keep), a.idle_days, a.json)
    else:
        xcode_orphans(a.apply)


if __name__ == "__main__":
    main()
