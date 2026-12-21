---
name: repo-audit
description: "Use when asked to audit a repository's engineering maturity ('is this amateur or senior work', 'audit this repo', 'what should we fix first'), OR when asked to audit a specific dimension: repo layout, module layering, third-party dependencies, duplicated code, CI/CD reliability, slow builds, agent-readiness, reinvented wheels, test quality, lint/type guardrails, error handling/observability, or secrets hygiene. Maps the repo once and runs one bundled dimension audit or all twelve in parallel. Changes no code."
license: MIT
metadata:
  category: engineering
  gives: "Tells you whether a codebase reads like an amateur's or a senior engineer's, whether that is enough for where the project is, and what to fix first."
  zh: "看出一个仓库像业余写的还是资深工程师写的，够不够这个阶段用，以及先改什么收益最大。"
---

# Repo audit

Judges a repository's engineering maturity from twelve angles at once and says what to fix first. It reads; it changes no code. It writes its report to `repo-audit-<date>.md` in a temporary folder by default.

## The audits

Each dimension lives in `references/` so it loads on demand without cluttering startup context. Run a single matching file when the user asks about one dimension, or run all twelve in parallel for a full repo audit.

| Audit | Asks |
|---|---|
| [layout-audit](references/layout-audit.md) | Can a newcomer guess where things live? |
| [layering-audit](references/layering-audit.md) | Do modules depend on each other one way, or in a tangle? |
| [deps-audit](references/deps-audit.md) | Are third-party versions locked, updated and free of known holes? |
| [dup-audit](references/dup-audit.md) | Do several modules each carry their own copy of the same thing? |
| [ci-audit](references/ci-audit.md) | Does the pipeline stop bad changes and ship good ones safely? |
| [build-audit](references/build-audit.md) | Is the build fast, cached, and rebuilding only what changed? |
| [agent-ready-audit](references/agent-ready-audit.md) | Can a coding agent set up, run and change it from the docs alone? |
| [wheel-audit](references/wheel-audit.md) | Does it borrow mature solutions instead of hand-rolling them? |
| [test-audit](references/test-audit.md) | Are the tests fast, deterministic and on the paths that matter? |
| [guardrail-audit](references/guardrail-audit.md) | Are types, lint and formatting enforced by machines? |
| [failure-audit](references/failure-audit.md) | Are errors surfaced, and would you see a failure in production? |
| [secrets-audit](references/secrets-audit.md) | Are credentials out of the code and its history? |

Helper scripts (`scripts/repo_map.py`, `scripts/inventory.py`) live in this skill folder.

## Steps

1. **Fix the scope.** Name the repository, the commit (`git rev-parse --short HEAD`) and what is excluded (vendored, generated). Find the project's **stage**: prototype, internal tool, product with users, or platform that others build on. Infer it from the repo and its docs; if it is unclear, ask the human in one question, because the stage sets the bar.
2. **Map the repository once.** Run `python3 scripts/repo_map.py <repo>` from this skill's folder and keep its output. Every audit starts from this map instead of scanning the repository again, so they all describe the same repository.
3. **Run the matching audit(s).** If the user asked for a single dimension (for example CI reliability, slow builds, secrets hygiene, or test quality), read only that file under `references/` and return its report directly. For a full repo audit, spawn one subagent per file under `references/` in parallel, giving each the repository path, the map, the stage, and the reference file path, and ask for its result in the shape under [Audit result](#audit-result). If the host cannot spawn subagents, run them one after another. An audit that does not apply (no build step, no CI at all) returns `Level n/a` and one line saying why.
4. **Verify before you grade.** For every finding that sets a level of 1 or 2, or that you will rank in the top five, open the cited file or rerun the cited command yourself. Correct or drop what does not hold. A subagent reports a wrong finding in the same confident tone as a right one.
5. **Grade, rank and write the report** in the shape under [Report](#report). If an earlier report for this repository exists, compare and say what moved.

## Levels

One scale for every audit. Each audit skill says what each level looks like in its own dimension, and a level needs evidence, not impression.

| Level | Reads like | In general |
|---|---|---|
| 1 Amateur | someone learning | Works on the author's machine. Nothing the next person can rely on. |
| 2 Junior | a junior engineer | It works and has some order, but nothing stops it from getting worse. |
| 3 Mid | a solid mid-level engineer | Guardrails exist, but people must remember to use them. |
| 4 Senior | a senior engineer | Rules are enforced by machines, and a change stays local. |
| 5 Staff | a staff engineer, or a strong team | A newcomer or an agent can change it safely on day one, and feedback comes in minutes. |

**Overall level:** the median of the audits that apply, rounded down, leaving out every `n/a` audit, with the lowest audit named beside it. One weak dimension can sink a project, so never let the average hide it.

**Bar for the stage:** prototype 2, internal tool 3, product with users 4, platform others build on 5. Two exceptions: secrets-audit and failure-audit need 4 at every stage that touches real credentials or real users.

## Audit result

Each audit returns exactly this:

```
### <audit>: Level <n> <name>
Evidence:
- <file:line, or a command and what it printed, or a number>   (2 to 5 bullets)
To reach the next level:
- <change> (cost: hours | days | a project)   (1 to 3 bullets)
Not checked: <what and why, or "nothing">
```

An audit that does not apply returns only `### <audit>: Level n/a` and one line saying why.

## Report

```
## Repo audit: <repository> @ <commit>, <date>
Stage: <stage> (<how you know>).
Reads like: <level name> engineer (overall <n>; lowest: <audit> at <n>).
For this stage: enough | not enough, because <audits below the bar>.

| Audit | Level (or n/a) | Bar | Why, in one line |
|---|---|---|---|

Fix first (at most five, ranked by value for the cost):
1. <change>: <evidence>; cost <...>; moves <audit> from <n> to <n+1>.

Not checked: <audits skipped and why>.
```

Put the twelve audit results below it as an appendix. Write the report to a file the human can open, at the location set at the top, and give its path.

## Not this skill

- Reviewing one change or pull request: that is a code review.
- A security assessment: secrets-audit checks hygiene only.
