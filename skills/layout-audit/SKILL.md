---
name: layout-audit
description: "Use when asked whether a codebase is organised sensibly ('where does this go', 'this repo is hard to find your way around', 'should we restructure the folders'), before a restructuring, or as one dimension of a repo audit. Reads the folder tree, the organising principle, entry points, file sizes and naming, and grades how quickly a newcomer can guess where things live, with the cheapest moves to improve it."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Shows whether a newcomer can guess where things live in your repository, and which few moves would make it obvious."
  zh: "看出新人能不能猜到东西放在哪，以及挪哪几处就能一目了然。"
---

# Layout audit

Checks whether the folder tree tells a newcomer where things live: one organising principle, obvious entry points, files of a size a person can read. Read only.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

## Steps

1. **Draw the tree** two or three levels deep from the map's folder list. Mark source, tests, docs, scripts, configuration, generated output and vendored code.
2. **Name the organising principle.** By feature (`billing/`, `search/`, each holding its handlers, logic and storage) or by technical kind (`controllers/`, `models/`, `services/`). Either can be right for the size of the project. The finding is mixing them without a rule, or organising by kind once the project has grown many features.
3. **Find the entry points.** Locate where the program starts, where requests or commands are routed, and where background jobs are defined. If the README and the tree do not name them and you had to search the code to find them, that is a finding.
4. **Measure file sizes.** List the largest tracked files with `git ls-files -z -- ':!*.lock' ':!*lock.json' ':!*lock.yaml' ':!*.min.*' | xargs -0 wc -l | grep -v ' total$' | sort -n | tail -20`, adding a `':!<path>'` for each generated folder in the map, so lockfiles and generated output do not crowd out source. Flag source files of more than about a thousand lines and folders with dozens of files side by side and no grouping.
5. **Check naming.** Look for one case style per language, consistent singular or plural folder names, and one name per concept. Several catch-all folders (`utils`, `helpers`, `common`, `misc`) usually mean no one decided where shared code goes.
6. **Check what is kept apart.** Generated code, build output and vendored code should sit in their own folders and be ignored or clearly marked. Build output committed beside source is a finding. Tests should follow one placement rule: beside the code, or in a mirrored `tests/` tree.
7. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | Files sit at the root or in one folder; there is no recognisable structure, or build output is mixed with source. |
| 2 | Folders exist, but there are several organising principles at once, catch-all folders hold most of the code, and some source files run to thousands of lines. |
| 3 | One organising principle for most of the tree and findable entry points, with a few oversized files or inconsistent names. |
| 4 | One principle applied everywhere, entry points named in the README, no oversized source files, and generated and vendored code separated and marked. |
| 5 | As 4, and the layout is written down (a short map in the README or the agent instructions) and checked, so a newcomer or an agent puts a new file in the right place on the first try. |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by the tree you drew, the ten largest source files with their line counts, and each proposed move as `from → to, because …`.

## Not this skill

- Which modules import which: that is [layering-audit](../layering-audit/SKILL.md).
- The import fan-in and fan-out of a catch-all folder such as `utils` or `common` belong to [layering-audit](../layering-audit/SKILL.md); its name and place belong here.
- Whether an agent can set up and run the project from its docs: that is [agent-ready-audit](../agent-ready-audit/SKILL.md).
