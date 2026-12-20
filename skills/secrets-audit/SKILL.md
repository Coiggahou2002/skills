---
name: secrets-audit
description: "Use when asked whether a codebase keeps its credentials safe ('are there keys in the repo', 'was a password ever committed', 'are our CI tokens too powerful'), before making a repository public, or as one dimension of a repo audit. Scans tracked files and the whole git history for secrets, checks committed env files and example files, CI token permissions and how secrets reach the running app; grades the hygiene without ever printing a secret's value."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Tells you whether credentials ever entered your code or its history, and whether your pipeline holds more power than it needs."
  zh: "看出密钥有没有进过代码或历史，以及流水线握着的权限是不是超过所需。"
---

# Secrets audit

Checks that credentials stay out of the code and its history, and that pipelines hold only the access they need. Read only.

Never print a secret's value: not in the report, not in a log, not in a message to the human. Report the file, line, commit and kind of secret only. Use gitleaks with `--redact` by default, because it hides values in its own output.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

## Steps

1. **Scan the working tree.** Run a secret scanner over the files, for example `gitleaks dir --redact <repo>`. It also reads ignored files, so separate findings in tracked files from findings only in local, ignored files.
2. **Scan the history.** Run the scanner over every commit, for example `gitleaks git --redact <repo>`. A secret deleted in a later commit is still exposed; it needs rotation, not only removal.
   To check whether found keys are still live, you may run trufflehog, but only after the human agrees to live verification, since it sends each found credential to its vendor. Run it with `--json` and strip the `Raw` and `RawV2` fields before anything is shown (for example `trufflehog git file://<repo> --json | jq -c 'del(.Raw, .RawV2)'`), since its plain output prints the values.
3. **Check env files.** List tracked `.env` files and their variants with `git ls-files`. A committed `.env` is a finding even if today's values look fake. Check that an example file exists with names and no real values, and that `.gitignore` covers the real ones.
4. **Check CI.** Read the workflow files. Note jobs that run with a write-all or default token where read access would do (in GitHub Actions, the `permissions:` key), long-lived cloud keys where short-lived federated credentials are available, and secrets exposed to jobs triggered by outside contributors.
5. **Check how secrets reach the app.** Find where the running app gets its credentials: a secret manager or the platform's secret store, environment variables set at deploy time, or files baked into images. Check that secrets are not logged at startup or included in error reports.
6. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | Live credentials are in tracked files. |
| 2 | No secrets in the current tree, but they are in history and were never rotated, or a real `.env` is committed. |
| 3 | Tree and history are clean or rotated and an example env file exists, but nothing scans new changes, and CI tokens have broad default permissions. |
| 4 | A scanner runs on every change, CI tokens are scoped to what each job needs, and secrets come from a manager at runtime. |
| 5 | As 4, and cloud access uses short-lived credentials, and rotating any secret is a documented routine rather than an emergency. |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by the findings as `file:line` (or commit), secret kind, still present or history only, and whether it needs rotation. No values.

## Not this skill

- Whether third-party dependencies carry known vulnerabilities: that is [deps-audit](../deps-audit/SKILL.md).
- Whether errors leak internal details to users: that is [failure-audit](../failure-audit/SKILL.md).
- A full security assessment: this audit checks hygiene only.
