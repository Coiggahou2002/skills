---
name: guardrail-audit
description: "Use when asked whether a codebase's quality rules are enforced or only hoped for ('do we type-check', 'why does lint never fail', 'how many ignores are there'), before tightening checks, or as one dimension of a repo audit. Finds the type checker, linter and formatter, checks whether they run in CI and before a push, counts suppressions, and grades how much of the code style and correctness is enforced by machines."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Tells you whether types, lint and formatting are enforced by machines on every change, or left to whoever remembers."
  zh: "看出类型、lint、格式化是机器在每次改动时强制，还是靠人记得。"
---

# Guardrail audit

Checks whether type checking, linting and formatting are enforced by machines on every change. Read only, apart from running the checks.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

## Steps

1. **Find the tools.** For each language in the map, name the type checker, linter and formatter the project configures, and where the configuration lives. A language with none of the three is a finding.
2. **Check how strict they are.**
   - Types: strict mode on or off (`"strict": true` in `tsconfig.json`, `mypy --strict` or its config equivalent, and the like), and how many folders are excluded.
   - Lint: which rule sets are on, and whether warnings fail the run (for example `eslint --max-warnings 0`).
3. **Check where they run.** Read the CI workflows: does each check run on every change, and does a failure block merging? Then look for a local gate (a pre-commit or pre-push hook, or one documented check command). A check that runs nowhere automatically counts as no check.
4. **Run them.** Run each check on the current commit in its non-writing mode (for example `ruff format --check`, `prettier --check`, `eslint` without `--fix`), so the audit leaves the tree as it found it. If the only documented command writes files (for example `npm run format`), say so as a finding and run the tool directly in check mode. A check that fails on the main branch today is not enforced, whatever the configuration says.
5. **Count the suppressions.** Use `git grep -c` for the escape hatches of each tool, for example `# type: ignore`, `# noqa`, `eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `: any` and `as any`. Report the totals and the five files with the most. Note whether unused suppressions are reported (for example `eslint --report-unused-disable-directives`) and whether suppressions must carry a reason.
6. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | No type checker, linter or formatter configured. |
| 2 | Tools are configured but run only when someone remembers, and they fail on the main branch today. |
| 3 | The checks run in CI and pass, but in loose mode, warnings do not fail, or large folders are excluded. |
| 4 | Strict types, warnings fail the run, checks block merging, a local gate catches the same failures before a push, and suppressions are few and each has a reason. |
| 5 | As 4, and project-specific rules are written as custom lint rules or checks instead of review comments, and unused suppressions fail the build. |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by a table of each tool with its strictness, where it runs (CI, local, nowhere) and whether it passes today, and the suppression counts by kind.

## Not this skill

- Whether the CI pipeline as a whole is well designed: that is [ci-audit](../ci-audit/SKILL.md).
- Whether module boundaries are enforced: that is [layering-audit](../layering-audit/SKILL.md).
- Whether the tests themselves are good: that is [test-audit](../test-audit/SKILL.md).
