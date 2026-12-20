---
name: failure-audit
description: "Use when asked whether a codebase handles failure well ('are errors swallowed anywhere', 'would we notice if this broke in production', 'why do users see a blank screen'), after an incident nobody noticed, or as one dimension of a repo audit. Searches for swallowed errors, checks that errors are classified and surfaced to the user or an operator, and that external calls have timeouts, logs are structured and error tracking and alerts are wired; grades how visible and contained failures are."
license: MIT
metadata:
  category: engineering
  parent: repo-audit
  gives: "Tells you whether failures in your code are surfaced, contained and noticed, or swallowed until a user complains."
  zh: "看出代码里的失败会被暴露、隔离、及时发现，还是被吞掉直到用户来投诉。"
---

# Failure audit

Checks whether errors are surfaced instead of swallowed, and whether a failure in production would be noticed. Read only.

Start from the map that [repo-audit](../repo-audit/SKILL.md) makes; when this audit runs alone, make it by running `python3 ../repo-audit/scripts/repo_map.py <repo>` from this skill's folder.

## Steps

1. **Find swallowed errors.** Search the source, not the tests, for the patterns of each language and read every hit in context:
   - empty catch blocks and `except: pass`, bare `except:` and catch-all handlers that only log at debug level;
   - errors turned into `null`, `None`, an empty list or a default value with no record of why;
   - promises whose rejection nobody handles, and background tasks started without anyone awaiting or watching them;
   - `_ = err` or an ignored error return.
   Count them and keep the ten that sit on the most important paths.
2. **Check classification.** Is there a small set of error kinds (bad input, not found, conflict, upstream down, bug) that decides the response? Or does everything become one generic error? Check that retries happen only for failures that are safe to retry.
3. **Check what the user and the operator see.** For three failure paths, trace what reaches the user (a plain message or a stack trace) and what reaches the operator (a log line with context, an error report, an alert).
4. **Check external calls.** For every network, database and vendor client, find its timeout. Note calls with no timeout, retries without backoff, and retries on actions that are not idempotent.
5. **Check the wiring.** Look for structured logs (fields, not formatted strings), a request or trace id carried through, an error tracker initialised in every process (including workers and scheduled jobs), health checks, and at least one alert tied to errors or latency. Read configuration, not only code: a tracker with no key in production records nothing.
6. **Grade** on the scale in [repo-audit](../repo-audit/SKILL.md#levels):

| Level | In this dimension |
|---|---|
| 1 | Errors are routinely swallowed or printed, and nothing records failures in production. |
| 2 | Errors mostly propagate, but catch-alls hide some, external calls lack timeouts, and logs are free text with no tracker. |
| 3 | An error tracker and logs exist and most calls have timeouts, but errors are not classified, background work fails silently, and no alert fires. |
| 4 | No swallowed errors on important paths, errors are classified, users see plain messages, every process reports to the tracker, external calls have timeouts and safe retries, and alerts exist. |
| 5 | As 4, and each failure is contained to the item that failed, a trace id joins logs and reports across services, and alerts are tied to service levels rather than raw error counts. |

## Output

The audit result shape from [repo-audit](../repo-audit/SKILL.md#audit-result), followed by the swallowed errors found (`file:line` and what is lost) and the external calls without a timeout.

## Not this skill

- Whether secrets leak in logs or code: that is [secrets-audit](../secrets-audit/SKILL.md).
- Whether tests cover the failure paths: that is [test-audit](../test-audit/SKILL.md).
- Whether a retry or circuit breaker was hand-rolled instead of borrowed: that is [wheel-audit](../wheel-audit/SKILL.md).
