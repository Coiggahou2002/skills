---
name: distributed-system-audit
description: "Use when designing, reviewing or changing code that keeps state in step across a process boundary: control planes, state machines, background workers, reconcilers, queues, webhooks that drive multi-step work, or calls to an external cloud or RPC service. Skip it for stateless CRUD, UI, copy and throwaway scripts. Finds the external calls, transactions, state writes and background loops, asks what happens when the process dies or a dependency stalls at each step, audits the code against five gates (level-triggered reconcile, one transition gate, outbox and fencing, bulkheads, fault-injection tests), and returns a scorecard with file:line evidence and the structural fixes to make before merge."
license: MIT
metadata:
  category: engineering
  gives: "Checks your workers, queues and state machines for the failures that only show up when a process dies mid-step, and names the structural fix for each."
  zh: "检查后台任务、队列和状态机在进程中途挂掉时会不会出错，并给出结构上的修法。"
---

# Distributed system audit

Produces a scorecard of five gates, with `file:line` evidence and the structural fixes to make before merge. It is worth the cost when a process dying mid-step, a lost or reordered signal, or a slow dependency could leave work stuck, done twice, or lost. Read only.

For short right and wrong skeletons in TypeScript and Go, read [references/examples.md](./references/examples.md). For the reasoning behind each gate and the primary sources, read [references/mental-models.md](./references/mental-models.md).

## Steps

1. **Fix the scope.** Name the design, diff or subsystem under audit and the commit. List the flows in it that cross a boundary: a database plus an external service, or a database plus an async worker.
2. **Find the moving parts.** Search the code in scope and list each with `file:line`:
   - external calls: HTTP, gRPC and cloud SDK clients (for example grep for `fetch(`, `axios`, `requests.`, `httpx`, `grpc`, and the SDK packages named in the dependency manifests);
   - transactions and locks: `transaction(`, `BEGIN`, `InTx(`, `session.begin`, `FOR UPDATE`, mutexes;
   - state writes: `SET status`, `SET state`, `.status =`, `.state =`, and calls to any transition function;
   - background loops: schedulers, cron entries, queue consumers, reapers, timers and retry loops (for example `setInterval`, `@scheduled`, `time.Ticker`, `consume`, `while True`).
3. **Answer the four power-off questions** for each flow, citing the lines from step 2. Write each answer down, even when it is "safe", because the answers are the evidence for the gates.
   1. *Dies after the external call.* The process dies just after calling the provider (`create`, `destroy`, `cancel`) and before writing to the database. Does recovery avoid creating twice or deleting a newer instance? (Gate 3)
   2. *Dies after the commit.* The process dies just after committing state and before sending the notification or downstream call. Is the event lost? (Gate 3)
   3. *Signals arrive out of order.* Two async signals arrive reversed, for example a worker's registration arriving before the create response, or a cancel before the done. Does the state machine stay valid? (Gate 2)
   4. *A dependency is 100 times slower.* A downstream call stalls for 30 seconds. Does it hold database locks or connections, or starve unrelated hot paths such as a heartbeat that keeps a lease alive? (Gate 4)
4. **Walk the five gates** in [The five gates](#the-five-gates). For each, look for its red flags among the parts from step 2 and give it one status:
   - `PASS`: the gate holds, with evidence.
   - `PATCH-RISK`: it holds only through a tactical workaround.
   - `FAIL`: a red flag is present.
   - `N/A`: out of scope for this change.
5. **Check for patch debt.** Say whether the change patches a symptom instead of the structural cause: tuning fairness in a shared pool instead of splitting pools, putting state into free-text columns instead of updating the state machine, adding a fallback detour that never runs instead of fixing the primary path, or growing an exclusion list.
6. **Rank the fixes** from P0 to P1: the smallest structural fixes needed before merge.

## The five gates

### Gate 1. Level-triggered reconcile, not edge-triggered callbacks

- **Rule.** Persist the desired state and the observed facts, and drive all recovery through an idempotent `reconcile(id)` loop that runs on a periodic sweep and on event wakeups, because a callback can arrive twice, late, out of order, or not at all. Keep the work roughly the same shape at steady state and during an outage (constant work), so an outage does not set off a storm of compensation.
- **Red flags.**
  - Event handlers (`onDisconnect`, `onTimeout`, webhook handlers) that chain several mutations and external calls.
  - States with no timeout or self-healing branch, for example stuck in `starting` or `provisioning` forever if a callback is lost or the process restarts.
  - A reconcile path that drops a failed item from the queue instead of keeping it.
  - Recovery that multiplies traffic or work 10 to 100 times during an outage instead of converging at a bounded rate.
- **Pass.** Dropping any event or restarting the process mid-flow still converges to a valid state after repeated `reconcile()` passes, with bounded retries and an alert once the budget is spent.

### Gate 2. Explicit state machine and one transition gate

- **Rule.** Define all states as a closed type or enum, not bare strings, and route every state change through one transition function or table that checks both the legal edges and the invariants of the target state, so a typo or a new state cannot slip past the invariant check.
- **Red flags.**
  - Scattered `UPDATE ... SET state = '...'` or direct field assignments that skip the transition table.
  - Bare string literals for states or outcomes, for example `"failed"` in one place and `"TASK_STATE_FAILED"` in another.
  - Workarounds that hide state in free-text columns or pass through unrelated states to dodge a transition rule.
  - Entering an active or ready state before its invariants hold, for example admitting work before the external resource is attached and the worker for the current generation has registered.
  - Fallback branches that never run in normal traffic and fail when an incident finally triggers them. Harden the one primary path instead.
- **Pass.** One transition table with invariant checks; forbidden edges and missing invariants fail fast at that one gate.

### Gate 3. Transactional outbox, three-state external calls, fencing

- **Rule.**
  1. Commit a state change and its outbound event record in the same database transaction (the outbox pattern), and deliver the event idempotently, so a crash between the two cannot lose the event.
  2. Classify every external call into three outcomes: `done`; `not_started`, which provably did not run and is safe to retry with bounded exponential backoff and jitter; and `unknown`, a timeout or ambiguous disconnect, which you read back, reconcile or hold, never retry blindly, because the first attempt may have succeeded.
  3. Guard every mutation, cleanup, cancel and callback with a monotonic generation number (a fencing token), checked by compare-and-set at the storage or provider boundary. An in-memory lease is not enough, because a pause can turn any worker into a zombie that still believes it holds the lease.
- **Red flags.**
  - `commitState()` followed by `sendNotification()` outside the transaction, with "log and ignore if notify fails".
  - Retry loops that treat every error, timeouts included, as retryable on side effects that are not idempotent (`create`, `cancel`, `charge`, `send`).
  - Unbounded retries, or retries without jitter, that turn a short blip downstream into a retry storm.
  - A lease or ownership check held only in process memory, with no fencing token in storage.
  - Destroying or replacing a resource without checking ownership or generation, or before confirming the old generation is gone.
- **Pass.** No window where state is committed and the notification dropped; no blind retry on `unknown`; retries use bounded backoff with jitter; compare-and-set at storage or provider rejects stale generations after any pause.

### Gate 4. Bulkheads and an independent cleanup budget

- **Rule.**
  1. Do no network or external I/O inside a database transaction or while holding a row lock, because a slow call then holds a connection and a lock for its whole duration. Split the work into a short read transaction, the external call outside any transaction, and a short compare-and-set write.
  2. Give hot paths (a heartbeat that keeps a lease alive, liveness checks, admitting new requests) their own worker pool and connection budget, separate from slow paths (upgrades, destroys, discovery sweeps, image lookups).
  3. Run the final failure or cleanup write (in `catch`, `finally` or `defer`) on a context detached from the parent request, with its own short timeout (for example `context.WithoutCancel(ctx)` plus a timeout), so the terminal state is still written after the request deadline has fired.
- **Red flags.**
  - HTTP, gRPC or provider calls inside `db.transaction(...)` or `InTx(...)`, or while holding a mutex or row lock.
  - One shared worker pool where one or two slow job kinds can take all the concurrency. A per-kind cap of half the pool does not help: two slow kinds at half each still leave nothing for the heartbeat.
  - Reusing an expired request context or abort signal to persist failure or cleanup state.
- **Pass.** A slow or failing dependency cannot exhaust database connections or starve hot-path workers, and failure and cleanup writes succeed after the parent context is cancelled or times out.

### Gate 5. Fault-injection invariant tests, not happy-path mocks

- **Rule.** Test control-plane code by injecting concrete faults across real boundaries (a real database, a fake clock, a faulty provider or transport), running `reconcile()` repeatedly, and asserting global invariants rather than return values, because the bugs live in the orderings a happy-path mock never produces.
- **Red flags.**
  - Tests that mock every dependency to succeed in the ideal order.
  - A bug fix with no regression test that fails when the fix is reverted.
  - No test for a timeout (`unknown`), out-of-order arrival (for example the registration before the create response), a restart mid-step, a failed database or outbox commit, or losing a concurrent claim.
- **Pass.** Table-driven fault tests show the invariants hold (for example at most one live generation, every terminal state has an outbox event, no ready state without an attached resource), and each regression test fails without its fix.

## Output

```
## Distributed system audit: <design, diff or subsystem> @ <short commit>

### Power-off questions (once per flow)
1. Dies after the external call: <answer> (file:line)
2. Dies after the commit: <answer> (file:line)
3. Signals out of order: <answer> (file:line)
4. Dependency 100 times slower: <answer> (file:line)

### Gates
| Gate | Status | Evidence (file:line) | Finding and fix |
|---|---|---|---|
| 1. Level-triggered reconcile | PASS / PATCH-RISK / FAIL / N/A | ... | ... |
| 2. One transition gate | ... | ... | ... |
| 3. Outbox, three-state calls, fencing | ... | ... | ... |
| 4. Bulkheads and cleanup budget | ... | ... | ... |
| 5. Fault-injection tests | ... | ... | ... |

### Patch debt
<none, or the structural cause the change patches around>

### Fixes before merge
1. P0: <fix>, because <the failure it prevents>
2. ...
```

## Not this skill

- Whether the test suite as a whole is fast, deterministic and aimed at the code that matters: that is `test-audit` inside [repo-audit](../repo-audit/SKILL.md) (`../repo-audit/references/test-audit.md`). Gate 5 here covers only fault injection of control-plane flows.
- Whether errors are surfaced and a failure in production would be noticed: that is `failure-audit` inside [repo-audit](../repo-audit/SKILL.md) (`../repo-audit/references/failure-audit.md`).
