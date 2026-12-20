---
name: dup-audit
description: "Use when asked whether several parts of a codebase each carry their own copy of the same thing ('we wrote this client three times', 'should this be a shared package', 'why do we fix the same bug in two places'), before extracting a shared library, or as one dimension of a repo audit. Finds code and responsibilities duplicated across modules, confirms each is truly the same job, proposes where the shared version should live, and grades the duplication with the cheapest fixes."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Shows where your modules each wrote their own copy of the same thing, and which copies are worth pulling into one shared package."
  zh: "找出多个模块各自重写了同一个东西的地方，以及哪些值得抽成一个共享包。"
---

# Dup audit

Finds the same job done separately in several modules, where one shared package would let a fix land once. Read only.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

## Steps

1. **List the modules** that could share code: the apps, services and packages in the map. Duplication inside one module is noted but not graded here; this audit is about copies across modules. With only one module there is nothing to compare; return `Level n/a` as [repo-audit](../repo-audit/SKILL.md#audit-result) defines.
2. **Run a clone detector** over those modules together, so clones across them show up.
   - Most languages: `npx jscpd --min-tokens 50 --reporters console,json --output <temp folder> <path> <path> …`.
   - Java and other languages PMD supports: `pmd cpd --minimum-tokens 100 --dir <path> --dir <path> --language <language>`.
   Keep the clones whose copies sit in different modules.
3. **Look for duplicated responsibilities a detector misses.** The same job is often written differently. Search each module for the usual suspects: HTTP or API client wrappers, retry and timeout helpers, authentication and token handling, configuration loading, logging setup, date and money formatting, validation, and request or response types defined once on the server and again on the client.
4. **Confirm each one is the same job.** Ask whether a bug fix or a rule change in one copy must also be made in the others. If yes, it is a real duplicate. If the copies only look alike but follow different rules that will change separately, keep them apart and say so; merging those creates coupling, not reuse.
5. **Propose a home for each real duplicate.** One of:
   - a shared package in the same repository, used through the workspace or build tool;
   - types or a client generated from one schema (OpenAPI, protobuf, JSON Schema) instead of written twice by hand;
   - a maintained external library, in which case hand it to [wheel-audit](../wheel-audit/SKILL.md).
   Name the owning module or team (from CODEOWNERS or the git history), and state the cost: call sites to move, tests to merge, and how versions will be shared.
6. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | Code is copied between modules wholesale, whole files at a time. |
| 2 | Several modules each have their own version of core helpers or clients, and the git history shows the same fix landing in more than one place (`git log --name-only --format='--%s'` shows fix subjects touching several modules). |
| 3 | A shared package exists, but some modules still keep their own copies of things it covers, or client and server types are written twice by hand. |
| 4 | Each cross-cutting job has one implementation in a shared package or generated code, and the clone detector finds no clones across modules above a small threshold. |
| 5 | As 4, and the clone detector runs in CI with a threshold, so a new cross-module copy fails before it merges. |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by a table: `responsibility | copies (file:line each) | same job? | proposed home | cost`.

## Not this skill

- Which modules import which: that is [layering-audit](../layering-audit/SKILL.md).
- Hand-written code that an outside library could replace: that is [wheel-audit](../wheel-audit/SKILL.md).
