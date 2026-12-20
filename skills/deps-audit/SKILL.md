---
name: deps-audit
description: "Use when asked whether a project manages its third-party dependencies well ('are our dependencies up to date', 'do we have vulnerable packages', 'why do builds differ between machines'), before an upgrade push, or as one dimension of a repo audit. Checks lockfiles, version ranges, automated updates, outdated and vulnerable packages, duplicate versions and unused dependencies, and grades dependency management with the cheapest fixes."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Shows whether your third-party versions are locked, kept current and free of known holes, and what to fix first."
  zh: "看出第三方依赖有没有锁版本、有没有跟上更新、有没有已知漏洞，以及先修哪个。"
---

# Deps audit

Checks that every build installs the same third-party versions, that those versions are kept current, and that known vulnerabilities get noticed. Read only.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

If a tool the steps name (for example `npm outdated`, `pip list --outdated`, `osv-scanner`) is missing and installing it is not allowed, list that check under Not checked instead of estimating.

## Steps

1. **Pair manifests with lockfiles.** From the map, list every manifest and the lockfile beside it. An application without a committed lockfile installs different versions on every machine. A library may publish ranges, but its own tests should still run against a lockfile. Two lockfiles for one manifest (for example `package-lock.json` and `yarn.lock`) mean two package managers are in use.
2. **Read the version specs.** Note open ranges that the lockfile does not pin, `*` or `latest`, dependencies taken from a git branch instead of a tag or commit, and container base images tagged `latest`.
3. **Check automated updates.** Look for a Renovate or Dependabot configuration in the map. If one exists, look at its open update pull requests: how many there are and how old the oldest is. A bot whose pull requests nobody merges counts as no bot.
4. **Measure how far behind.** Use the ecosystem's own command, for example `npm outdated`, `go list -m -u all`, or `pip list --outdated` inside the project's environment. Count major versions behind for the ten most important dependencies.
5. **Scan for known vulnerabilities.** Run `osv-scanner scan source -r <repo>`, which reads lockfiles of many ecosystems. Or use the ecosystem's tool, such as `npm audit` or `pip-audit -r requirements.txt`. Record the count by severity and how long the oldest fixable one has been open.
6. **Find duplicates and leftovers.** Look for one library installed at several versions, for example `npm ls <package>` or `cargo tree --duplicates`. Look for dependencies declared but never imported, and imported but never declared. For JavaScript and TypeScript, `npx knip --dependencies` finds both.
7. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | No manifest, or dependencies are installed by hand or copied into the repository with no record of the version. |
| 2 | Manifests exist, but no lockfile is committed or ranges float, so two installs can differ; nobody updates until something breaks. |
| 3 | Lockfiles committed and builds reproducible, but updates are manual and occasional, and some dependencies are several major versions behind or have known fixable vulnerabilities. |
| 4 | An update bot runs and its pull requests are merged regularly, a vulnerability scan runs in CI, base images are pinned, and there are no unused or duplicate dependencies of note. |
| 5 | As 4, and minor and patch updates merge automatically once tests pass, the vulnerability scan blocks a merge above an agreed severity, and adding a new dependency has a written bar (license, maintenance, size). |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by a table of the worst dependencies: `name | used version | latest | major versions behind | known vulnerabilities | where declared`.

## Not this skill

- Whether hand-written code should be replaced by a library: that is [wheel-audit](../wheel-audit/SKILL.md).
- Credentials or tokens committed to the repository: that is [secrets-audit](../secrets-audit/SKILL.md).
- Whether installs are cached and fast in CI: that is [build-audit](../build-audit/SKILL.md).
- Whether CI actions are pinned to a commit: that is [ci-audit](../ci-audit/SKILL.md).
