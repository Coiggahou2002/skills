---
name: agent-ready-audit
description: "Use when asked whether coding agents can work well in a repository ('is this agent-friendly', 'why does the agent keep getting lost here', 'what should AGENTS.md say'), before handing a project to agents, or as one dimension of a repo audit. Reads the entry docs, follows the setup instructions from a clean clone, times a single test, and checks whether rules are scoped, discoverable and machine-checked; grades how far a fresh agent gets on its own."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Tells you whether a fresh coding agent could set up your repo, make a small change and prove it works, using nothing but what the repo itself says."
  zh: "看出一个全新的 agent 只靠仓库本身，能不能装好、改一处、并自己验证。"
---

# Agent-ready audit

Checks whether a coding agent that knows nothing but the repository can make a small change and verify it. Read only, apart from a throwaway clone used to test the setup docs.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

## Steps

1. **Find the entry docs.** List the README, the agent instruction files (`AGENTS.md`, `CLAUDE.md` or the host's equivalent), contributing guides and architecture notes the map found. Note which ones an agent would load on its own and which it would only find by searching.
2. **Follow the setup docs from a clean state.** Clone the repository from its committed state into a temporary folder; never copy it, so untracked env files stay behind. Run the setup and start commands as written, but stop before any step that reaches a shared or remote resource (a real database, a cloud account) and record that step as a finding. Record every step that fails, needs a value the docs do not name, or needs knowledge that only a person has. If setup needs paid services or credentials you do not have, stop there and say which step and why. When done, stop every process and container you started.
3. **Run one test alone.** Find how the docs say to run a single test file or a single test case, run it, and time it. A test that can only run as part of the full suite, or that takes minutes to start, is a finding.
4. **Check the rules an agent must follow.**
   - Are they scoped: rules for one folder live where an agent working in that folder will load them, not in one long global file?
   - Are they current: pick three rules and check each against the code. A rule the code already breaks teaches the agent to ignore rules.
   - Are they enforced: is each important rule also a lint rule, a test, a hook or a CI check, or only prose?
5. **Check readability for an agent.** Count source files over 1,000 lines and over 3,000 lines, for example `git ls-files -z | xargs -0 wc -l | grep -v ' total$' | sort -n | tail -20`. Note generated or vendored files that are not marked as such, because an agent will read and edit them.
6. **Check repeated workflows.** Common tasks (start the app, reset the database, run checks before a push, add a migration) should be one script or one documented command each, not a sequence an agent has to reconstruct.
7. **Apply the core test.** Pick one small, real change (a log message, a validation rule). Write down whether the docs alone tell an agent where to make it, how to run the relevant tests, and how to know it worked. You do not need to make the change; trace the path and name where it breaks.
8. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | No README that explains setup, or setup fails from a clean copy with no hint why. |
| 2 | Setup works with guesswork; there is no agent instruction file, and running one test is not documented. |
| 3 | Setup works as written and an agent instruction file exists, but its rules are long, global and partly out of date, and most are prose only. |
| 4 | One command sets up and one runs a single test in seconds; rules are scoped by path, current, and the important ones are enforced by checks. |
| 5 | As 4, and the core test passes end to end: a fresh agent can find, change and verify a small change from the repository alone, with repeated workflows scripted and generated files marked. |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by the setup log: each step as written in the docs, what happened, and what was missing.

## Not this skill

- Whether the folder structure itself makes sense: that is [layout-audit](../layout-audit/SKILL.md).
- Whether the tests are fast and reliable as a suite: that is [test-audit](../test-audit/SKILL.md).
- Whether lint and type checks run in CI: that is [guardrail-audit](../guardrail-audit/SKILL.md).
