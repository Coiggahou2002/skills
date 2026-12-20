---
name: test-audit
description: "Use when asked whether a codebase's tests can be trusted ('are our tests any good', 'why is CI flaky', 'what is not tested'), before a risky refactor, or as one dimension of a repo audit. Measures how long the suite and a single test take, looks for nondeterminism such as sleeps, real network and shared state, checks that the paths that matter are covered at the right layer, and grades the tests with the cheapest fixes."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Tells you whether your tests are fast, reliable and aimed at the code that matters, or just a number that lets bugs through."
  zh: "看出测试是不是又快又稳、守着关键路径，还是只是一个放过 bug 的数字。"
---

# Test audit

Checks whether the test suite is fast, deterministic and pointed at the code that matters. Read only, apart from running the tests.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

## Steps

1. **Find the layers.** Sort the test files into unit, integration (real database, real queue, several modules) and end to end (a browser or the deployed app). Count each, and note where each layer runs: locally, on every change in CI, or only on a schedule.
2. **Time the suite and one test.** Run the documented test command once and record the wall time. If the suite needs external services or takes more than about 10 minutes, do not run it; take the wall time from recent CI runs instead and say so. Then run a single test on its own, for example `pytest <file>::<test>`, `go test -run <Name> ./<pkg>`, or the project runner's file filter, and record its time. Ask the runner for the slowest tests, for example `pytest --durations=20`.
3. **Look for nondeterminism.** Search the test code for:
   - sleeps and fixed waits instead of waiting on a condition;
   - real network calls, real clocks, or random values without a fixed seed;
   - tests that depend on order or on state another test left behind;
   - skipped or quarantined tests, and how long they have been skipped.
   Then read the CI history (for example with `gh run list`) for reruns and for failures that passed on retry. Name each flaky test you can identify.
4. **Check what is covered.** List the paths that matter: money, permissions, data writes, external sends, and the main user flow. For each, find the test that would fail if it broke, and note its layer. If the project publishes coverage, read it per folder, not as one total.
5. **Check the tests test behaviour.** Sample ten tests. Note how many assert on observable results versus on mocks being called, and how many would still pass if the function under test returned a constant.
6. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | No tests, or tests that do not run. |
| 2 | Tests exist but are slow to start, depend on sleeps or the network, and the critical paths are mostly untested. |
| 3 | Critical paths have tests and CI runs them, but some are flaky and retried, and running one test alone is slow or undocumented. |
| 4 | Critical paths are covered at the right layer, tests are deterministic, one test runs alone in seconds, and flaky tests are fixed rather than retried. |
| 5 | As 4, and the full suite gives feedback in minutes through parallel runs or test selection, with failures that point straight at the cause. |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by two lists: the critical paths with the test that guards each (or "none"), and the flaky or nondeterministic tests found, each with `file:line` and the cause.

## Not this skill

- How fast the build and CI pipeline are overall: that is [build-audit](../build-audit/SKILL.md).
- Whether CI blocks merging on failing tests: that is [ci-audit](../ci-audit/SKILL.md).
- Whether lint and type checks are enforced: that is [guardrail-audit](../guardrail-audit/SKILL.md).
