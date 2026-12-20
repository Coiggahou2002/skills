---
name: build-audit
description: "Use when asked why a build or CI pipeline is slow ('CI takes forever', 'why does every change rebuild everything', 'is our cache working'), before buying faster runners, or as one dimension of a repo audit. Measures where build time goes, checks caching, container layer order and affected-only builds, and grades the build against one rule, rebuild what rarely changes only when it changes, and lists the cheapest fixes."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Shows where your build time goes and which work is redone on every run although its inputs rarely change."
  zh: "看出编译时间花在哪，以及哪些很少变的东西却每次都在重编。"
---

# Build audit

Checks that a build spends its time only on what changed. The rule: work whose inputs rarely change runs only when those inputs change; work whose inputs change often is what every build redoes. Read only.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

## Steps

1. **Find the build.** From the map, list the build entry points: Dockerfiles, Bazel, Nx or Turborepo configuration, Makefiles, and the build steps in CI.
2. **Measure where time goes.** Take about ten recent successful runs. For example with gh, `gh run view <run-id> --json jobs` lists each job's steps with `startedAt` and `completedAt`. Record the median time of the five slowest steps. Compare a run for a small change with a run for a large one: if they take the same time, nothing is incremental.
3. **Sort each slow step by how often its inputs change.** Rarely: the toolchain, operating-system packages, third-party dependencies, generated code, large assets. Often: the application source and its tests. Every rarely-changing step that runs on every build is a finding.
4. **Check the caches.**
   - Dependency caches should be keyed by a hash of the lockfile. A key that includes the commit or a timestamp never hits.
   - Look for build caches: the compiler's incremental output, or a remote cache for Bazel, Nx or Turborepo.
   - Read recent logs for cache hits and misses, and estimate the hit rate.
5. **Check container builds.** Layers should go from least to most frequently changed: base image, system packages, the dependency manifest and its install, then the source. Copying the whole source before installing dependencies reinstalls them on every change. Also look for multi-stage builds, cache mounts (`RUN --mount=type=cache,target=<dir>`), and layer caches reused across CI runs, for example `docker buildx build --cache-from … --cache-to …`.
6. **Check affected-only work.** In a repository with several packages, does a change in one package build and test all of them? Tools that limit the work: `nx affected -t build`, `turbo run build --affected`, Bazel's action cache. Path filters on CI triggers are the lighter version.
7. **Time the local loop.** Note how long an incremental build and a single test take on a developer's machine. That loop runs far more often than CI.
8. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | There is no scripted build, or only the author can run it; every build starts from nothing. |
| 2 | The build is scripted, but nothing is cached: every CI run reinstalls dependencies and rebuilds everything, and container images copy the source before installing dependencies. |
| 3 | Dependencies are cached by lockfile and container layers are ordered, but every change still builds and tests the whole repository, and rarely-changing steps (code generation, toolchain setup) run every time. |
| 4 | Rarely-changing work is cached by a hash of its inputs or prebuilt, only affected packages build and test, most runs hit the cache, and a small change finishes much faster than a large one. |
| 5 | As 4, and one remote cache is shared by CI and developers, build time is tracked so a regression is noticed, and the local loop for one change is fast enough that nobody waits for CI to learn the result. |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by a table of the slowest steps: `step | median time | how often its inputs change | cached? | fix`.

## Not this skill

- Which checks gate a merge or a deploy: that is [ci-audit](../ci-audit/SKILL.md).
- Whether third-party versions are locked and current: that is [deps-audit](../deps-audit/SKILL.md).
- Slow tests caused by the tests themselves: that is [test-audit](../test-audit/SKILL.md).
