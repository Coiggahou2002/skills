# CI audit

Checks that the pipeline stops a bad change before it merges, ships a good one safely, and can undo a release. Read only.

Start from the map that [repo-audit](../SKILL.md) makes; when this audit runs alone, make it by running `python3 scripts/repo_map.py <repo>` from the repo-audit skill folder.

## Steps

1. **Read the pipeline files** listed in the map. For each trigger (pull request, push to the main branch, tag, schedule, manual), write down what runs.
2. **Find what really gates a merge.** Read the branch protection and rulesets for the main branch. For example with gh: `gh api repos/{owner}/{repo}/branches/{branch}/protection` and `gh api repos/{owner}/{repo}/rules/branches/{branch}`. A check that runs but is not required gates nothing. Also note whether direct pushes to the main branch are allowed, and whether an approving review is required.
3. **Find what gates a deploy.** Deploys should come only from the main branch or a tag, after the required checks, with an approval step for production where the risk calls for one. Note any path by which a feature branch or a laptop can deploy to production.
4. **Check the rollback path.** Is it written down, and has it been used? Builds that produce an immutable artifact named by its commit let you redeploy the previous version. Database migrations that stay backward compatible for one release let you roll back the code without rolling back the data.
5. **Check secrets and permissions.** Secrets should be scoped per environment, workflows from forks should not receive them, the token each workflow gets should have the least permission it needs, and third-party actions should be pinned to a commit.
6. **Measure reliability.** Take the last fifty runs on the main branch, for example `gh run list --branch <main> --limit 50 --json conclusion,createdAt,updatedAt,workflowName,attempt`. Record the failure rate and how often runs were re-run (an `attempt` above 1). Note the median time from push to green as context only; [build-audit](./build-audit.md) grades speed. Retries built into test commands hide flaky tests; count them as a finding.
7. **Grade** on the scale in [repo-audit](../SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | No CI. Changes are checked, if at all, on the author's machine, and deploys are done by hand. |
| 2 | CI runs some checks, but none are required; anyone can push to the main branch or deploy from anywhere. |
| 3 | Required checks gate merges, and deploys come from the main branch, but there is no rehearsed rollback, secrets are shared across environments, or red and re-run builds are routine. |
| 4 | Required checks and reviews gate every merge, deploys come only from the main branch or a tag with immutable artifacts, rollback is written down, secrets are scoped and actions pinned, and the main branch is green on almost every run. |
| 5 | As 4, and releases go out gradually (canary or feature flags) with an automatic stop on errors, rollback is one command that has been used. |

## Output

The audit result shape from [repo-audit](../SKILL.md#audit-result), followed by a table of triggers: `trigger | what runs | required? | can deploy?`, and the reliability numbers from step 6 with the date range they cover.

## Not this skill

- Pipeline speed (time to green, build time) and how caching would help: that is [build-audit](./build-audit.md).
- Whether the tests themselves are good: that is [test-audit](./test-audit.md).
- Whether lint and type checks are strict enough: that is [guardrail-audit](./guardrail-audit.md).
