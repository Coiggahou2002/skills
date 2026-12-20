---
name: wheel-audit
description: "Use when asked whether a codebase rebuilt something it could have taken from open source ('what did we hand-roll', 'are we reinventing the wheel', 'what could a library replace here'), before a cleanup, a rewrite or a dependency review, or when taking over an unfamiliar project. Inventories the components the project built itself, names the classic problem each one solves, checks maintained open-source projects that solve it, and returns a ranked table of replace, borrow the design, or keep, each with evidence and migration cost. Changes no code."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Shows which parts of your codebase are home-made versions of something open source already does well, and which are worth swapping."
  zh: "找出项目里哪些部分是在手搓开源早就做好的东西，以及哪些值得换掉。"
---

# Wheel audit

Finds the places where a project wrote its own version of a solved problem, and says for each one whether to replace it, borrow the design, or keep it. The output is a report; the audit itself changes no code.

Most hand-rolled code is fine. The findings worth a person's time are the ones where home-made code keeps breaking in ways a maintained library already handles, or where a library the project already installs does the same job.

## Steps

1. **Fix the scope.** When this runs inside a repo audit, use its scope. Otherwise do step 1 of [repo-audit](../repo-audit/SKILL.md), and also leave tests out. Record the scope at the top of the report.

2. **Read what is already installed.** Start from the map that [repo-audit](../repo-audit/SKILL.md) makes (when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder) and open every dependency manifest it lists. A hand-rolled component beside an installed library that does the same thing is the strongest kind of finding, and costs the least to fix.

3. **Inventory.** Run the helper from this skill's folder:

   ```
   python3 scripts/inventory.py <repo> --depth 2 --since "2 years ago"
   ```

   It lists the manifests and ranks folders by bug-fix commits, then lines. Read the top of that list, plus any folder named `utils`, `lib`, `common`, `core`, `helpers`, `internal` or `pkg`. For each component you find, write one line: what it does, in product words, with its `file:line`.

4. **Name the classic problem.** For each line, work through [classic-problem](../classic-problem/SKILL.md) to name the problem left once the product words are gone. Home-made versions cluster around retries and rate limits, job queues and locks, caching and sync, state machines, parsing dates, CSV, Markdown or URLs, config and schema validation, auth and permissions, search and diffing, logging and feature flags, and UI primitives such as date pickers, virtualized lists and rich-text editors.

   If nothing classic fits, the component is probably the product itself. Mark it keep and move on.

5. **Find candidates.** Search the way [look-before-you-build](../look-before-you-build/SKILL.md) does, at its first two depths: standalone projects, and larger projects that contain the piece. Shortlist at most three per component. For each, record today's stars, license, last release, active maintainers and install size, then read its documentation for the exact feature the component uses; name recognition is not fit.

6. **Judge each component.**
   - **Replace**: a candidate covers what the code does, its license fits, and it is maintained. Strongest when the home-made code has a history of fixes the library already handles.
   - **Borrow the design**: no library fits the constraints (size, runtime, licensing, performance), but a well-known project solved the same problem. Keep the code and adopt that project's data model, invariants or failure handling. Name what to borrow.
   - **Keep**: the code is small (a few dozen lines), is the product's real differentiator, or meets a constraint no candidate meets. Say which.

   Evidence for each verdict: lines, fix commits from the inventory, test coverage, and one concrete case the library handles and the code does not (for example a daylight-saving change, jitter on retries, or a Unicode edge). When the home-made code is better than the candidates, say so.

7. **Estimate the cost.** For each replace and borrow verdict, count call sites, note data-format or storage changes, and list the tests that would have to move. Give a rough size: hours, days, or a project.

8. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | Classic problems (retries, queues, parsing, auth) are hand-rolled throughout, and they keep collecting fixes. |
| 2 | Common libraries are used, but core mechanisms are home-made without a reason anyone wrote down. |
| 3 | Mostly borrowed; a few home-made components duplicate a library the project already installs. |
| 4 | Every home-made component that solves a classic problem has a recorded reason, and none duplicates an installed library. |
| 5 | As 4, and where no library fit, the code follows a named, well-known design and says which. |

9. **Write the report** in the shape below, ranked by value for the cost.

## Output

When this runs inside a repo audit, begin with the audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), then the table below.

```
## Wheel audit: <repository> @ <short commit>
Scope: <what was read>. Excluded: <vendored, generated, tests>.

| # | Component (file:line) | Classic problem | Candidate (stars, license, last release) | Verdict | Evidence | Cost |
|---|---|---|---|---|---|---|
| 1 | ... | ... | ... | Replace | ... | days |

Act on first: <the top one to three, one line each, and why now>.
Kept on purpose: <components judged keep, one line each>.
Not checked: <folders or components skipped, and why>.
```

Every candidate's numbers were read on the day of the audit; write the date. "No library found" names the searches that were run.

## Not this skill

- Choosing a library for a feature that does not exist yet: that is [look-before-you-build](../look-before-you-build/SKILL.md).
- Reviewing a library the project already uses for bugs or upgrades: that is [deps-audit](../deps-audit/SKILL.md).
- Recommending a framework swap to replace twenty lines of helper code.
