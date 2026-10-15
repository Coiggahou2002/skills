#!/usr/bin/env python3
"""Mine friction signals out of recent Claude Code AND Codex sessions.

Two things are extracted:

1. USER TURNS — what he actually typed (system-reminders, task-notifications,
   slash-command echoes and machine-injected context blocks are dropped), tallied
   against a set of recurring "you got it wrong" signals.

2. ADJACENCY PAIRS — the agent's answer immediately followed by a SHORT user turn.
   A short follow-up right after an answer is the signature of a missing piece:
   the answer did not contain what he needed, so he had to spend a round asking.
   Reading these pairs is the only way to learn WHAT gets left out.

Sources:
  Claude Code  ~/.claude/projects/**/*.jsonl      (type=user / type=assistant)
  Codex        ~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl
               (type=response_item, payload.type=message, payload.role=user/assistant)

Codex rollouts are big (10k+ lines, 2.5G total), so they are capped:
`--codex N` reads only the N most recently modified rollouts. 0 disables them.

Usage:
    python3 mine_friction.py --days 3 --codex 30 [--out DIR] [--followup-max 140]

Outputs in DIR (default: a temp dir it prints):
    user_turns.txt   every user turn, grouped by session, with timestamps
    clean.txt        de-noised, truncated — the corpus to actually read
    pairs.txt        answer → short follow-up pairs — the "what did I omit" corpus
    counts.txt       friction tallies per source + answer-length stats
"""
import argparse
import datetime
import glob
import json
import os
import re
import sys
import tempfile

CLAUDE_ROOT = os.path.expanduser("~/.claude/projects")
CODEX_ROOT = os.path.expanduser("~/.codex/sessions")

# Each signal: (label, regex). Tuned on Claude transcripts — see the skill's
# "不要跨源比较" section before reading anything into the Codex numbers.
SIGNALS = [
    ("嫌啰嗦", r"简单点|简洁点|别啰嗦|太长|简介点|句话以内|句话概括|不要一次性说这么多|别废话|说人话|短一点"),
    ("催进度", r"^现在呢|^now[？?]|^怎么样了|^有结果吗|^行了吗|^[？?]$|盯一下|盯着|跑完.*(叫|告诉)我"),
    ("要验收入口", r"本地栈|跑起来.*验收|给我验收|账号密码|怎么登录"),
    ("纠正语言", r"^中文$|翻译腔"),
    ("纠偏越权", r"没让你|先别管修|只想知道|改动尽量小|不要顺手|不要 commit|别自作主张"),
    ("重复交代 base", r"从主干切|干净 worktree|不要基于 main|落后于生产"),
    ("重申已弃用", r"不用管了|已经不用|以后都不用|不再用"),
    ("要证据/归因", r"谁改的|谁引入|哪个 PR 引入|是谁做的|为什么会引入|到底是哪"),
]

# How a short follow-up is asking for repair. Order matters: first match wins.
FOLLOWUP_KINDS = [
    ("要更短", r"简单点|简洁点|别啰嗦|太长|句话|别废话|说人话|短一点|不要一次性"),
    ("要具体/我没懂", r"什么意思|没理解|没看懂|具体(是什么|指|怎么)|哪两个|哪几个|是不是意味着|你的意思是"),
    ("要进度/结果", r"^现在呢|^怎么样了|^行了吗|^有结果吗|^now|^[？?]+$|好了吗|跑完了吗|到哪了"),
    ("要证据/归因", r"谁改的|谁引入|哪个 PR|是谁做的|为什么会|凭什么|证据|截图"),
    ("要可验收", r"本地栈|账号|密码|登录|跑起来|看一下效果|给我看"),
    ("纠正范围", r"没让你|先别|只想知道|不用管|不要改|别自作主张|不是这个"),
    ("要语言", r"^中文|翻译腔"),
    ("催执行/放行", r"^继续$|^跑$|^要$|^好$|^ok$|^可以$|^做吧|^开工|直接做|自己开"),
]

CLAUDE_SKIP = ("<task-notification>", "<ci-monitor-event>", "<local-command-stdout>",
               "<system-reminder>", "Caveat:")
# Agent-authored text that arrives with role=user and gets counted as HIS words otherwise:
# compaction summaries, the prompt I wrote into spawn_task echoed back, dispatched task
# briefs, skill-body injections. On 2026-09-05 these inflated one day by ~8 turns before
# being filtered — every one of them "matched" a friction signal I had written myself.
CLAUDE_ECHO = re.compile(
    r"^(This session is being continued|Continue from where you left off|"
    r"Base directory for this skill:|ARGUMENTS:|任务：|你要修的是|请修复|"
    r"#{1,3}\s|```|\{)"
)
# A turn this long is a brief I authored, not something he typed in chat.
ECHO_MIN_CHARS = 900

# A slash-command turn. The three tags arrive in EITHER order, which is the whole bug:
# `<command-name>` first was in CLAUDE_SKIP and dropped the turn wholesale, while
# `<command-message>` first survived with its tags inline and was counted raw. So the
# same kind of turn was sometimes discarded and sometimes counted as his words.
#
# What matters is the args, and they are two completely different things:
#   * `/r:feature 这里两个元素的区分度不高…`  <- HIS words, real signal
#   * `/loop 盯 PR #123（feat/some-branch，head <sha>…`  <- MY task brief,
#     re-fired by a scheduled task. One day eighteen of these inflated
#     「要验收入口」from 7 real hits to 15.
# Length does NOT separate them and neither does CLAUDE_ECHO — both are a `/r:feature`
# invocation with prose args. The `queueSkipAttachments` check in `load_claude` is what
# drops the loop re-fires; this function only unwraps what survives it. So never
# blanket-drop args here — that would throw away every slash command he typed with
# something to say (8 of them on 2026-09-09).
CMD_TAG = re.compile(r"<command-(name|message|args)>(.*?)</command-\1>", re.S)
# No-arg invocations worth keeping: typing `/r:caveman` IS the complaint that the last
# answer was too long. A bare mode switch (`/mcp`, `/model`, `/clear`) carries no words.
CMD_KEEP_BARE = re.compile(r"^/(?:r:|leader\b)")
# Codex writes a LOT of machine context as user-role messages — recommended_plugins,
# environment_context, codex_delegation, subagent_notification, codex_internal_context
# (that one carries attributes, so an exact-tag list misses it). Anything opening with a
# lowercase XML-ish tag is machine-injected; he never types that.
CODEX_INJECTED = re.compile(r"^<[a-z][a-z0-9_]*(\s|>)")
CODEX_INTERRUPT = "<turn_aborted>"


def _blocks_to_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content
                         if isinstance(b, dict) and b.get("text"))
    return ""


def _unwrap_slash_command(text):
    """`/name args` for a slash-command turn, or None when it carries no words.

    Tag order varies between turns, so parse by tag, never by position.
    """
    parts = {k: v.strip() for k, v in CMD_TAG.findall(text)}
    if not parts:
        return text
    name = parts.get("name") or ("/" + parts["message"] if parts.get("message") else "")
    args = parts.get("args", "")
    if args:
        return f"{name} {args}".strip() if name else args
    return name if name and CMD_KEEP_BARE.match(name) else None


def _dedup(turns):
    """Resume/compaction replays the same message; keep the first only."""
    seen, out = [], []
    for kind, text, ts in turns:
        key = (kind, text)
        if key in seen[-40:]:
            continue
        seen.append(key)
        out.append((kind, text, ts))
    return out


def _within(turns, cutoff):
    """Drop turns older than the cutoff.

    The file's mtime only says the session was *touched* inside the window; a
    long-running session's jsonl still holds turns from days earlier. Filtering
    the file but not its turns is what made `--days 1` unusable (2026-09-06
    reflect round: old turns were recounted as today's friction). A pair's
    ASSISTANT turn is seconds-to-minutes before its USER followup, so filtering
    every kind by the same cutoff keeps pairs intact.
    """
    iso = cutoff.isoformat().replace("+00:00", "Z")
    return [(k, t, ts) for k, t, ts in turns if not ts or ts >= iso]


def load_claude(days, excludes):
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    out = []
    for f in glob.glob(CLAUDE_ROOT + "/**/*.jsonl", recursive=True):
        if "/subagents/" in f or any(x in f for x in excludes):
            continue
        mt = datetime.datetime.fromtimestamp(os.path.getmtime(f), datetime.timezone.utc)
        if mt < cutoff:
            continue
        turns = []
        with open(f, errors="replace") as fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                kind = rec.get("type")
                if kind == "assistant":
                    t = _blocks_to_text((rec.get("message") or {}).get("content")).strip()
                    if t:
                        turns.append(("ASSISTANT", t, rec.get("timestamp", "")))
                    continue
                if kind != "user" or rec.get("isMeta"):
                    continue
                # A programmatically enqueued prompt, not something he typed. This is
                # what a `/loop` re-fire looks like: the SAME slash command, re-sent
                # every tick with a brief *I* wrote. On 2026-09-09 nineteen of those
                # were counted as his words and inflated 「要验收入口」 from 7 to 15.
                # Measured over 7 days: 331 user records carry this flag and NOT ONE is
                # a turn he typed — they are task notifications, monitor events and
                # loop re-fires. If the client ever sets it on a message he queues
                # while I work, this undercounts by one turn, which is the safe
                # direction for a friction report: better to miss one than invent 19.
                if rec.get("queueSkipAttachments"):
                    continue
                t = _blocks_to_text((rec.get("message") or {}).get("content")).strip()
                if not t:
                    continue
                if t.startswith("[Request interrupted"):
                    turns.append(("INTERRUPT", "", rec.get("timestamp", "")))
                    continue
                t = re.sub(r"<system-reminder>.*?</system-reminder>", "", t, flags=re.S).strip()
                if not t or t.startswith(CLAUDE_SKIP):
                    continue
                if "<command-" in t:
                    t = _unwrap_slash_command(t)
                    if t is None:
                        continue
                if CLAUDE_ECHO.match(t) or len(t) > ECHO_MIN_CHARS:
                    continue
                turns.append(("USER", t, rec.get("timestamp", "")))
        turns = _within(turns, cutoff)
        if any(k == "USER" for k, _, _ in turns):
            out.append((mt, "claude", f.replace(CLAUDE_ROOT + "/", ""), _dedup(turns)))
    return out


def load_codex(days, limit):
    """Newest `limit` rollouts within `days`. Rollouts are huge — always cap."""
    if limit <= 0:
        return []
    cutoff = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    files = []
    for f in glob.glob(CODEX_ROOT + "/*/*/*/rollout-*.jsonl"):
        mt = datetime.datetime.fromtimestamp(os.path.getmtime(f), datetime.timezone.utc)
        if mt >= cutoff:
            files.append((mt, f))
    files.sort(reverse=True)
    out = []
    for mt, f in files[:limit]:
        turns = []
        with open(f, errors="replace") as fh:
            for line in fh:
                if '"message"' not in line:
                    continue  # cheap prefilter; rollouts are 10k+ lines
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                if rec.get("type") != "response_item":
                    continue
                p = rec.get("payload") or {}
                if p.get("type") != "message":
                    continue
                role, ts = p.get("role"), rec.get("timestamp", "")
                t = _blocks_to_text(p.get("content")).strip()
                if not t:
                    continue
                if role == "assistant":
                    turns.append(("ASSISTANT", t, ts))
                    continue
                if role != "user":
                    continue
                if t.startswith(CODEX_INTERRUPT):
                    turns.append(("INTERRUPT", "", ts))
                    continue
                if CODEX_INJECTED.match(t):
                    continue
                turns.append(("USER", t, ts))
        turns = _within(turns, cutoff)
        if any(k == "USER" for k, _, _ in turns):
            out.append((mt, "codex", os.path.basename(f), _dedup(turns)))
    return out


def classify_followup(text):
    for label, pat in FOLLOWUP_KINDS:
        if re.search(pat, text, re.I | re.M):
            return label
    return "其他"


def build_pairs(sessions, max_len):
    """(src, session, answer_chars, answer_text, followup, kind) for each
    ASSISTANT-block → SHORT USER turn adjacency."""
    pairs = []
    for _, src, label, turns in sessions:
        buf = []           # assistant text accumulated since his last turn
        for kind, text, _ in turns:
            if kind == "ASSISTANT":
                buf.append(text)
                continue
            if kind == "INTERRUPT":
                buf = []
                continue
            if kind == "USER":
                if buf and len(text) <= max_len:
                    ans = "\n".join(buf)
                    pairs.append((src, label, len(ans), ans, text, classify_followup(text)))
                buf = []
    return pairs


def tally(corpus_lines, total, w, heading):
    friction = 0
    w.write(f"\n{'='*70}\n{heading}\n{'='*70}\n")
    for label, pat in SIGNALS:
        hits = [ln for ln in corpus_lines if re.search(pat, ln, re.M)]
        friction += len(hits)
        pct = f"{len(hits)/total*100:.1f}%" if total else "-"
        w.write(f"## {label}: {len(hits)} ({pct} of turns)\n")
        for h in hits[:8]:
            w.write(f"   - {h.strip()[:110]}\n")
        w.write("\n")
    return friction


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=3)
    ap.add_argument("--codex", type=int, default=10,
                    help="how many of the newest Codex rollouts to include (0 = skip)")
    ap.add_argument("--followup-max", type=int, default=140,
                    help="a user turn this short right after an answer counts as a follow-up")
    ap.add_argument("--out")
    ap.add_argument("--exclude", nargs="*", default=[],
                    help="path substrings of agent-driven loop sessions to skip")
    a = ap.parse_args()

    out = a.out or tempfile.mkdtemp(prefix="friction-")
    os.makedirs(out, exist_ok=True)

    sessions = load_claude(a.days, a.exclude) + load_codex(a.days, a.codex)
    sessions.sort(reverse=True, key=lambda r: r[0])

    per_source = {"claude": [], "codex": []}
    totals = {"claude": 0, "codex": 0}
    with open(os.path.join(out, "user_turns.txt"), "w") as w, \
         open(os.path.join(out, "clean.txt"), "w") as c:
        for mt, src, label, turns in sessions:
            real = [t for t in turns if t[0] == "USER"]
            totals[src] += len(real)
            tag = f"[{src.upper()}] {label}"
            w.write(f"\n{'='*90}\nSESSION: {tag}\n  mtime={mt.isoformat()} turns={len(real)}\n{'='*90}\n")
            c.write(f"\n{'#'*90}\n{tag}  [turns={len(real)}]\n")
            for kind, t, ts in turns:
                if kind == "ASSISTANT":
                    continue
                if kind == "INTERRUPT":
                    w.write(f"\n--- [INTERRUPT] {ts}\n")
                    c.write("\n>>> [用户中断]\n")
                    continue
                w.write(f"\n--- [USER] {ts}\n{t[:1800]}\n")
                per_source[src].extend(t[:1800].split("\n"))
                s = re.sub(r"\n{3,}", "\n\n", t)
                c.write(f"\n>>> {s[:900]}{' …[截断]' if len(s) > 900 else ''}\n")

    pairs = build_pairs(sessions, a.followup_max)
    with open(os.path.join(out, "pairs.txt"), "w") as w:
        w.write(f"# {len(pairs)} 个「回答 → 短追问」相邻对。追问阈值 <= {a.followup_max} 字符。\n")
        w.write("# 读法：看 ANSWER 里缺了什么，导致他必须花一轮来问 FOLLOWUP。\n")
        for src, label, n, ans, fu, kind in pairs:
            w.write(f"\n{'='*88}\n[{src}] {label}  answer={n}字  追问类型={kind}\n{'-'*88}\n")
            head = ans[:500].replace("\n\n", "\n")
            tail = ans[-500:].replace("\n\n", "\n") if n > 1000 else ""
            w.write(f"ANSWER(头):\n{head}\n")
            if tail:
                w.write(f"...\nANSWER(尾):\n{tail}\n")
            w.write(f"\n>>> FOLLOWUP: {fu}\n")

    n_claude = sum(1 for s in sessions if s[1] == "claude")
    n_codex = sum(1 for s in sessions if s[1] == "codex")
    total = totals["claude"] + totals["codex"]
    with open(os.path.join(out, "counts.txt"), "w") as w:
        w.write(f"days={a.days}  codex_cap={a.codex}  followup_max={a.followup_max}\n")
        w.write(f"claude: {n_claude} sessions / {totals['claude']} turns\n")
        w.write(f"codex : {n_codex} sessions / {totals['codex']} turns\n")
        w.write(f"total : {n_claude + n_codex} sessions / {total} turns\n")

        w.write(f"\n{'='*70}\n追问类型分布（{len(pairs)} 个相邻对）\n{'='*70}\n")
        by_kind = {}
        for src, _, n, _, fu, kind in pairs:
            by_kind.setdefault(kind, []).append((src, n, fu))
        for kind, rows in sorted(by_kind.items(), key=lambda kv: -len(kv[1])):
            lens = sorted(r[1] for r in rows)
            med = lens[len(lens) // 2]
            cl = sum(1 for r in rows if r[0] == "claude")
            w.write(f"\n## {kind}: {len(rows)}  (claude {cl} / codex {len(rows)-cl})"
                    f"  前一条回答长度中位数 {med} 字\n")
            for _, n, fu in rows[:10]:
                w.write(f"   - [{n}字] {fu[:90]}\n")

        allp = sorted(p[2] for p in pairs)
        if allp:
            w.write(f"\n所有被追问的回答长度：中位数 {allp[len(allp)//2]} / "
                    f"p90 {allp[int(len(allp)*.9)]} / max {allp[-1]} 字\n")

        f_all = 0
        for src in ("claude", "codex"):
            if per_source[src]:
                f_all += tally(per_source[src], totals[src], w,
                               f"{src.upper()}  ({totals[src]} turns)")
        ints_by = {"claude": 0, "codex": 0}
        for _, src, _, ts in sessions:
            ints_by[src] += sum(1 for k, _, _ in ts if k == "INTERRUPT")
        ints = ints_by["claude"] + ints_by["codex"]
        w.write(f"\n中断: claude {ints_by['claude']} / codex {ints_by['codex']} = {ints}\n")
        w.write(f"\n合计摩擦信号 {f_all + ints} / {total} 轮 "
                f"({(f_all + ints) / total * 100:.0f}%)  —— 信号有重叠，是上界\n")

    print(out)
    head = open(os.path.join(out, "counts.txt")).read().split("=" * 70)[0]
    print(head)
    return 0


if __name__ == "__main__":
    sys.exit(main())
