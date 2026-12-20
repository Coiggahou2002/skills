# Mental models for distributed control planes

Core mental models distilled from DDIA Ch.7–9, AWS Builders' Library, K8s Controllers,
and FoundationDB Deterministic Simulation Testing. Read when explaining *why* a gate
failed or when designing a new control-plane workflow from scratch.

## 0. The Core Shift: Consensus Is Already Solved; The Crack Is at the Boundary
- Single-machine code rests on three hardware-maintained illusions: calls either succeed
  or throw, execution is sequential, and in-memory state stays authoritative.
- When you already have a transactional database such as PostgreSQL, you do not need to invent Raft or Paxos. The real
  danger lives in the **crack between your database and the outside world** (cloud VMs,
  containers, child processes, network links) where failures are partial and asynchronous.

## 1. Partial Failure, Process Pauses & Fencing Tokens (DDIA Ch.8)
- **Partial failure**: After a timeout, you cannot distinguish "request lost", "still
  running", and "completed but response lost".
- **Process pause (GC / STW / host stall)**: Any worker can freeze for 30+ seconds between
  any two lines of code. When it wakes up, its lease may have expired and a new worker
  may already own the resource.
- **Defense**: Issue a strictly monotonic `generation` (Fencing Token) from the database
  on every lease/provision/replace. Enforce `incoming_gen == current_gen` at the storage
  and provider boundary via CAS; never rely solely on the worker checking its own clock.

## 2. Level-Triggered Reconcile & Constant Work (AWS Builders' Library + K8s)
- **Edge-triggered** handlers bet correctness on one event arriving once, in order, with
  no mid-flight restart. Any dropped event or deploy leaves permanent zombie state.
- **Level-triggered** loops persist desired state + observed facts and periodically push
  reality one idempotent step toward desire.
- **Constant Work** (*Reliability, constant work, and a good cup of coffee*): Keep the
  control loop's work shape roughly constant in both peace and outage. Systems that stay
  quiet in peace and fire 100× compensation storms during outages self-DDoS at the worst
  possible moment.

## 3. Three-State External Calls, Idempotency & Outbox (DDIA Ch.7/9 + AWS)
- External calls are never binary (`ok`/`err`); classify them into `done`, `not_started`,
  and `unknown`. Only `not_started` may retry (with idempotency keys + bounded backoff +
  jitter). `unknown` must reconcile/read-back or hold; never blind-retry.
- **Transactional Outbox**: Whenever a DB state change must notify another service, write
  the state transition and the outbox event in the **same DB transaction**, then let an
  idempotent relay deliver it.

## 4. Retry Storms, Anti-Fallback & Bulkheads (AWS Builders' Library)
- **Retry storms** (*Timeouts, retries, and backoff with jitter*): Tight or synchronized
  retries amplify a brief hiccup into sustained overload. Always bound retry budgets and
  add jitter.
- **Avoiding fallback** (*Avoiding fallback in distributed systems*): Unexercised fallback
  branches rot silently, fail under production load, and create hidden state-machine
  complexity. Prefer making the single primary path resilient.
- **Bulkhead isolation**: Never hold DB transactions/locks across network I/O. Physically
  separate hot-path worker pools (lease heartbeats, liveness checks) from slow-path pools (upgrades,
  destroys, discovery): a 50% per-kind cap in a shared pool still starves hot paths to 0
  whenever two slow kinds saturate simultaneously.

## 5. Deterministic Simulation Testing (FoundationDB / TigerBeetle)
- Abstract wall-clock time, transport, and external providers behind narrow interfaces.
- Run table-driven fault tests (real DB + fake clock + injected timeouts, out-of-order
  receipts, mid-step restarts, commit failures) across repeated `reconcile()` ticks, and
  assert **global system invariants** (at most one live generation, terminal state implies
  outbox record, no ready admission before the external resource is attached).

## Primary Reading List
- **DDIA** Ch.7 (Transactions), Ch.8 (*The Trouble with Distributed Systems*), Ch.9 (Consistency)
- **AWS Builders' Library**:
  - *Reliability, constant work, and a good cup of coffee*
  - *Timeouts, retries, and backoff with jitter*
  - *Making retries safe with idempotent APIs*
  - *Avoiding fallback in distributed systems*
- **Will Wilson (FoundationDB)**: *Testing Distributed Systems w/ Deterministic Simulation*
