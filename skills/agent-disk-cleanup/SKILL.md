---
name: agent-disk-cleanup
description: "Use when a developer machine that runs coding agents is low on disk, grew fast, or needs a cleanup ('disk is full', 'where did 100 GB go', 'clean up my disk', 'free some space'). Checks the places parallel agents fill first: worktrees and their dependencies, dev servers still writing into deleted folders, per-worktree Docker stacks, agent session and temp folders, package and browser caches, Xcode output. Keeps a ledger so each run shows what grew since the last one instead of scanning the whole disk, then frees rebuildable space and hands the human the rest as commands."
license: MIT
compatibility: "macOS or Linux with Python 3. Uses du, lsof, git, and gh and docker when present."
metadata:
  category: engineering
  gives: "Finds the hundreds of gigabytes that parallel coding agents leave on your disk, frees what can be rebuilt, and asks before touching anything else."
  zh: "找出并行 coding agent 在你电脑上留下的几百 G 占用，能重建的直接清掉，其余的先问你。"
---

# Agent disk cleanup

Finds where the disk went on a machine where several coding agents work in parallel, and frees it. Each agent works in its own checkout with its own dependencies, build output, dev server and containers, and almost nothing cleans those up when the task ends, so a machine can lose tens of gigabytes a day.

Two ideas keep it fast. Growth is local: the same few places fill up day after day, so check them first instead of scanning from the root. And every reading goes into a ledger, so the second run answers "what grew since last time" directly.

The script is `scripts/disk_scan.py`. Its state (ledger, extra roots, extra hot spots) lives in `$AGENT_DISK_CLEANUP_HOME`, default `~/.local/state/agent-disk-cleanup`.

## Steps

1. **Fast scan.** Run `python3 scripts/disk_scan.py scan`. It takes seconds and is read-only. On the first run there is no ledger yet, so run `scan --deep` once to set the baseline.
2. **Read "Grown since last scan".** It says what share of the growth the rows explain. At 70% or more you have the culprit; go to step 4. Under 70%, run `scan --deep`, which sizes the slow places (worktrees, sessions, caches) in a minute or two.
3. **Search wider only when the deep scan cannot explain it**, for example `find ~ -xdev -mmin -720 -size +500M`. When you find a new place, add it to `$AGENT_DISK_CLEANUP_HOME/hotspots` (one path per line) so the next scan measures it, and tell the human what it was.
4. **Free space by tier**, using the table below. Run the `auto` rows yourself. For `ask` rows, print one paste-ready command per line and wait for the human. `report` rows are the human's own data: list the size and stop.
5. **Measure again** with `scan` and report the before and after.

When `df` shows far more used than the folders add up to, the gap is almost always deleted files that a process still holds open. `du` cannot see them; the scan's first section can.

## Where the space goes

| Culprit | How the scan shows it | How to free it | Tier |
|---|---|---|---|
| A dev server still writing a log in a deleted worktree | "Deleted but still open", "Processes running in a deleted folder" | Stop the process; the space returns at once | auto when the folder is gone, else ask |
| Worktrees whose work has landed | `disk_scan.py worktrees`: tier `merged` | The `git worktree remove` lines it prints (no `--force`) | auto |
| Worktrees closed, squash-merged or idle | tiers `closed`, `gone`, `idle` | Remove, or slim: delete only the rebuildable folders inside (`node_modules`, `.venv`, `target`, build output) | ask |
| Docker stacks started from a worktree that is gone | "orphan stack" lines | `docker compose -p <project> down`; add `-v` only if the human agrees, volumes hold data | ask |
| Docker images, build cache, container logs | Docker section; VM disk far above images plus volumes | `docker image prune -a --filter until=168h`, `docker builder prune`; truncate oversized container logs | auto |
| Agent temp and scratch folders | deep: `agent temp` | Delete those whose session is no longer running | ask |
| Package and browser caches, filled by every parallel install | deep: `caches` | The prune command printed next to each one | auto |
| Xcode build output and simulators | deep: `xcode` | `disk_scan.py xcode-orphans --apply` for DerivedData whose workspace is gone; `xcrun simctl delete unavailable` | auto |
| Copies left by an app killed mid-launch (macOS `*.code_sign_clone`) | "Code-sign clone leak" | Quit the app, delete its old copies | ask |
| Agent session transcripts and history | deep: `agent sessions` | Nothing. Report the size | report |
| Virtual machines, installers, downloads | deep scan with hotspots | Nothing. Report the size | report |

Two places shrink only when told to: a Docker VM disk image keeps its size after data inside it is deleted until the runtime trims it, and `du` counts APFS clones and hard links in full, so it can overstate worktrees and simulators. Trust the before and after of `df`.

## Prevent the next pile-up

- Remove a worktree when its pull request merges, in the same step that cleans up the branch.
- Stop each worktree's stack when the work stops; [parallel-stacks](../parallel-stacks/SKILL.md) covers giving every worktree its own stack and stopping idle ones.
- Run `scan` on a schedule (cron or launchd) so the ledger has a reading from before each spike. Say which scheduler owns it and how to check it is alive.

## Output

```
Disk: 93% used, 61G free (14:05)          <- measured now
Culprit: worktrees whose work has landed, +38G since yesterday
Freed: 41G (images 6G, caches 9G, 22 merged worktrees 26G) -> 89%, 105G free
Needs you:
  git -C <repo> worktree remove <path>     # closed PR, 4.1G
  docker compose -p <project> down -v      # stack of a deleted worktree, 2 volumes
```

## Pitfalls

- Never delete Docker volumes, run `docker system prune --volumes`, or empty the trash without the human's yes: volumes hold local databases, the trash is their last undo.
- Never remove a worktree with uncommitted changes, commits on no remote, open files or running containers. The `worktrees` command puts those under `kept`.
- Never touch the main checkout, the default branch, or a branch the human keeps (`--keep <branch>`).
- A cache prune can fail because another agent holds the cache lock. Skip it; do not force it.
- `du` on a whole home folder takes minutes and finds nothing the deep scan missed. Add the new place to the hot spots instead.
