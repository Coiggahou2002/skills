---
name: layering-audit
description: "Use when asked whether a codebase's modules depend on each other cleanly ('is this spaghetti', 'are there circular imports', 'does the core depend on the framework'), before splitting a module out, or as one dimension of a repo audit. Builds the module dependency graph, finds cycles and dependencies that point the wrong way, checks whether the intended layers are enforced, and grades the layering with the cheapest fixes."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Shows whether your modules depend on each other in one clean direction or in a tangle, and which few edges to cut."
  zh: "看出模块之间是自上而下单向依赖，还是缠成一团毛线，以及先剪掉哪几条线。"
---

# Layering audit

Checks that dependencies between modules flow one way: entry points on top, the core in the middle, infrastructure and vendors at the edge. Read only.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

## Steps

1. **Pick the unit.** Use the folders or packages at the level where the team would draw boxes on a whiteboard, usually one or two levels under the source root. Ignore tests and generated code.
2. **Build the graph** with a tool for the language; fall back to reading import lines only when none fits.
   - JavaScript and TypeScript: `npx madge --circular <src>` for cycles; dependency-cruiser for the full graph and for rules.
   - Python: `pydeps <package> --show-cycles --noshow -o <temp>/deps.svg`; `lint-imports` when the project already declares import-linter contracts.
   - Go: the compiler already forbids import cycles between packages, so check direction only, with `go list -f '{{.ImportPath}}: {{join .Imports " "}}' ./...`.
   - Java and Kotlin: `jdeps -summary` on the build output; ArchUnit when the project has rules.
   - Rust: `cargo tree` between crates.
3. **Name the intended layers.** Read the architecture docs, ADRs and agent instructions. If none exist, infer the order from the code (entry points, then core, then adapters) and write it down; the missing declaration is itself a finding.
4. **Count what breaks the order:**
   - cycles: how many, how large, which modules;
   - upward edges: a lower layer importing a higher one, such as the core importing a web framework or a handler;
   - hubs: a `utils` or `common` module that imports from everywhere and is imported by everything;
   - vendor leaks: a third-party SDK imported outside the module that adapts it.
5. **Check enforcement.** Look for a rule file the build runs: a dependency-cruiser config, import-linter contracts, ArchUnit tests, ESLint boundary rules, Nx module boundaries. A rule nobody runs in CI counts as no rule.
6. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | No recognisable modules, or everything imports everything. |
| 2 | Folders exist, but major modules import each other in cycles, and the core reaches into the database and framework everywhere. |
| 3 | Mostly one direction, with a few known cycles or upward edges, and nothing checks it. |
| 4 | Declared layers, no cycles between modules, vendor SDKs confined to their adapters, and the rules run in CI. |
| 5 | As 4, and each module exposes a small public surface, so moving a boundary is cheap; violations fail on the developer's machine before CI. |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by the cycles and the ten worst upward edges, each as `from → to (file:line)`.

## Not this skill

- Whether folder names and placement make sense: that is [layout-audit](../layout-audit/SKILL.md).
- The name and place of a catch-all module such as `utils` or `common` belong to [layout-audit](../layout-audit/SKILL.md); its import fan-in and fan-out belong here.
- The same code written twice in different modules: that is [dup-audit](../dup-audit/SKILL.md).
