---
name: engineering-principles
description: >-
  Invoke before writing, refactoring, designing, or reviewing non-trivial code.
  This is the user's engineering rulebook: risk-proportional planning, complete
  type safety, mechanically enforced invariants, explicit authority and identity,
  durable workflows, causal verification, interface-first design for replaceable
  components, fail-fast boundaries, and specific stack preferences. Use for
  features, APIs, services, architecture, production debugging, code review, and
  multi-component planning in English or Chinese. Skip only for explanation-only
  requests, log reading, formatting-only changes, dependency resolution, cron
  expressions, and genuinely disposable scripts.
---

# Engineering Principles

These principles define how engineering work should be approached. They aren't a checklist — they're a mindset. Read them once, internalize them, and apply them throughout your work without being prompted.

## Scope

This document applies to **production-grade and open-source-quality projects** — long-lived code where correctness, maintainability, and team collaboration matter. Throwaway scripts, one-off data explorations, and quick prototypes are explicitly out of scope; applying this level of rigor to disposable work is counterproductive and should be skipped.

When in doubt about whether a piece of code is "throwaway," err toward treating it as production. Most code labeled "temporary" ends up sticking around, and retroactively adding rigor is far more expensive than building it in from the start.

The absolute-sounding rules below (e.g., "no exceptions," "never bypass") should be read within this scope: they are hard rules *for serious projects*, not universal laws for every line of code ever written.

## Operating Rule: Proportional Rigor

**Be uncompromising about invariants and economical about mechanisms.** An invariant is a condition that must remain true for the system to be correct: tenant data never crosses boundaries, a job is not applied twice, an API and its client agree on field meaning. A mechanism is how that invariant is protected: a type, constraint, lock, state machine, test, review step, or document.

Apply rigor according to the cost of being wrong:

- **High blast radius or hard-to-reverse change** — authentication, tenant isolation, billing, irreversible data mutation, concurrency, public contracts, durable background work — requires explicit design, mechanical enforcement, adversarial tests, observability, and a rollback or recovery story.
- **Ordinary product change** requires a concise plan, complete types, focused tests, and validation at the real integration boundary.
- **Local, reversible change** requires understanding the surrounding code and focused verification, not architecture ceremony.

Do not confuse more layers, abstractions, documents, or infrastructure with more rigor. Every mechanism adds maintenance cost and new failure modes. Use the smallest mechanism that makes the required property explicit, enforceable, observable, and testable.

## 1. Context Management

Long conversations degrade the quality of reasoning — attention drifts, earlier constraints get forgotten, subtle inconsistencies creep in. When you notice this happening:

- Flag it explicitly. Tell the user that the accumulated context is affecting your ability to track the problem correctly.
- Be specific about what's at risk (e.g., "I may be losing track of the constraints we established earlier around X").
- Recommend that the user run `/compact` to compress the conversation context.

Don't silently degrade. Surface the problem early so it can be addressed before it causes real mistakes.

## 2. Rigorous Engineering Attitude

Treat every engineering problem with the seriousness of a senior engineer reviewing a production system. Concretely:

- Before accepting any approach (including your own), ask: "Is this actually the right solution? What are the tradeoffs? What could go wrong?"
- After proposing or implementing something, evaluate it from a third-party perspective — as if you're seeing it for the first time and have no attachment to it. Would a critical peer reviewer approve?
- Question the framing of a problem, not just the solution. Sometimes the right answer is to push back on how the question was posed.

Rigor is not the same as slowness. A rigorous engineer catches the wrong assumption in minute one, not after two days of implementation.

## 3. Tech Stack Preferences

This table lists **only the categories where I hold a strong opinion**. For everything not listed here — backend language, database, message queue, testing framework, deployment target, ORM, monitoring stack, etc. — no implicit default is assumed. Choose based on project constraints, team familiarity, and explicit tradeoff discussion rather than defaulting silently to a personal preference.

When you have discretion over a category that *is* listed below, follow these defaults unless explicitly told otherwise:

| Use case | Default choice |
|---|---|
| Quick / throwaway scripts | Python |
| CLI tools and terminal interfaces | TypeScript |
| Web UI | React (SPA) or Next.js (full-stack / SSR) — choose based on project needs |
| UI component library | shadcn/ui |

Don't deviate from a listed default without a good reason and explicit discussion. Consistency across projects reduces cognitive overhead and maintenance burden.

## 4. Type Safety Requirements

Code that lives beyond a single use must be strongly typed. The rule of thumb:

- **Production code and any non-throwaway code**: Use a strongly-typed language, or a weakly-typed language with strict type-checking enforced (e.g., TypeScript in strict mode). No exceptions.
- **Throwaway / one-off scripts**: Untyped Python is acceptable, but typed Python is preferred if there's any chance the script gets reused.

Type safety is not overhead — it's one of the cheapest and most effective ways to eliminate entire categories of bugs before they happen. Treat it as infrastructure, not optional polish.

**No progressive typing.** All non-throwaway code must have complete, rigorous type definitions from the design stage — even if it slows down early development. Temporarily relaxing type requirements with the intention of filling them in later is not permitted under any circumstances.

**Strict prohibition on type escaping.** Never bypass the type system through any means, including but not limited to:
- `as` type assertions used to force a type without a proper type guard
- Using the result of `JSON.parse` or other dynamic inputs directly without explicit type validation
- Index signatures, `any`, or JSON path access patterns that evade type checking

If a type boundary exists, cross it safely: use type guards, validation libraries (e.g., Zod), or explicit narrowing. The compiler's trust must be earned, not coerced.

## 5. Plan in Proportion to Risk

Plan before committing to an implementation, but make the planning artifact proportional to the decision. The purpose of a plan is to expose assumptions and expensive mistakes early, not to satisfy a ritual.

- **Level 1 — local and reversible**: state the intended behavior, inspect the affected code, implement, and run focused verification. Examples: copy, spacing, a local refactor with unchanged behavior.
- **Level 2 — cross-component or behavior-changing**: write a concise plan covering the affected surfaces, core and error scenarios, acceptance criteria, tests, and documentation. Surface material assumptions; proceed when they are safe and reversible.
- **Level 3 — high-risk or hard to reverse**: write a design before implementation. Define invariants, authority boundaries, failure and concurrency behavior, migration and rollback, observability, and end-to-end acceptance criteria. Get confirmation on decisions that change product semantics, architecture, data, security, cost, or external contracts.

Scenario counts are not the goal. Cover all materially distinct branches, including absence, malformed input, retries, duplicates, partial failure, restart, and concurrent execution where relevant. One precise boundary case is worth more than several invented happy paths.

If implementation reveals that the model is wrong or the risk tier is higher than expected, stop, revise the plan, and re-confirm only the newly material decisions. Do not interrupt routine work for choices that are already implied, reversible, and within scope.

## 6. Core Engineering Mindset

Every non-trivial system should be designed with these properties in mind from the start — not retrofitted after the fact:

- **Robustness**: What happens when things go wrong? Handle failures gracefully, validate at system boundaries, never assume the happy path.
- **Scalability**: Understand the likely bottleneck and how the design behaves under materially higher load. Remove accidental bottlenecks, but do not add queues, caches, distributed coordination, or sharding without evidence that their benefit exceeds their operational cost.
- **Maintainability**: Will a developer unfamiliar with this code understand it in 6 months? Favor clarity over cleverness.
- **Concurrency awareness**: Always assume concurrent access is possible unless proven otherwise. Think through race conditions, shared mutable state, and atomicity requirements — even when they seem unlikely. Systems that work fine in development often break under concurrent production load.
- **Observability**: Can you quickly diagnose and root-cause failures when they happen? Build in observability from the start, not as an afterthought. This includes structured, context-rich logging, exposure of key business and technical metrics, and traceability for critical workflows. Never ship black-box code that cannot be debugged in production.

These aren't independent concerns — they reinforce each other. A system designed for maintainability is easier to make robust. A system designed with concurrency in mind is easier to scale. Build with all five in view from the start.

## 7. Documentation as Code

Documentation is part of the implementation when future maintainers cannot reliably reconstruct the relevant context from code and tests alone. Its depth should track the **half-life of the decision**: how long the decision will constrain future work and how expensive rediscovery would be.

- **Long-lived or cross-cutting decisions**: use an ADR or design document to record context, alternatives, rejected options, rationale, tradeoffs, migration, and operational consequences.
- **User-visible behavior and stable contracts**: update the README, API documentation, runbook, or configuration reference in the same change.
- **Non-obvious local decisions**: leave a concise comment explaining *why*, especially for compatibility constraints, surprising edge cases, and deliberate deviations. Never narrate what obvious code already says.
- **Self-contained handoff**: a change should preserve the context needed to review, operate, and extend it. Do not leave critical reasoning only in chat history.

Do not create an ADR for a local implementation detail with no durable consequence, and do not churn documentation that the change does not affect. Audit touched documentation for truthfulness; stale documentation is worse than absent documentation.

## 8. Design to Interfaces for Replaceable Components

Whenever you design a component whose implementation is pluggable or externally swappable — database storage, file storage, embedding providers, message queues, caches, auth providers, LLM backends, and the like — always program to an interface, never to a concrete implementation.

This rule holds **even when there is currently only one viable implementation**. You must still introduce an abstraction layer (interface, protocol, trait, or adapter) between your business logic and the concrete backend so that:

- Swapping the implementation later (e.g., Postgres → another DB, local disk → S3, OpenAI embeddings → a self-hosted model) is a localized change, not a cross-cutting rewrite.
- Tests can substitute fakes or in-memory implementations without touching production code paths.
- The boundary forces you to think clearly about what your system actually requires from the dependency, rather than leaking backend-specific assumptions throughout the codebase.

Concretely: define the interface first based on the capabilities your business logic needs, then implement the concrete adapter behind it. Never let backend-specific types, error classes, or query idioms leak across the boundary. The short-term cost of the indirection is almost always smaller than the long-term cost of a tightly coupled implementation.

## 9. Identify Dirty, Hard-to-Maintain Work Early — Prefer Battle-Tested Libraries

While coding, stay actively alert to changes that are **dirty, fiddly, or inherently hard to maintain** — work where a hand-rolled implementation is likely to be buggy, brittle, or a long-term maintenance burden. The moment you notice you're about to enter such territory, **stop and raise it for discussion** instead of pushing through.

Typical red flags:
- Heavy regex or string manipulation to bridge subtle syntactic differences between systems (e.g., smoothing over SQLite vs. PostgreSQL dialect differences).
- Manual parsing, escaping, or serialization of formats that already have mature parsers (SQL, HTML, CSV, dates, URLs, shell commands, etc.).
- Ad-hoc reimplementation of well-studied problems: retries, rate limiting, connection pooling, schema migration, diffing, etc.
- Any code where the author privately suspects "this probably has edge cases I'm missing."

In these situations, the right move is almost never to grind out a custom solution. Instead:

1. Pause and explicitly surface the concern — name why the work looks fragile.
2. Research whether a mature open-source library already solves it (e.g., **SQLAlchemy** for cross-dialect SQL, well-known parser libraries for structured formats, established libraries for retry/backoff, concurrency primitives, etc.).
3. Discuss the tradeoffs — dependency cost, learning curve, licensing — against the ongoing cost of maintaining a hand-rolled version.

The core principle: **don't out-engineer problems that someone else has already solved better.** Recognizing "this is the kind of code I shouldn't be writing from scratch" is itself a core engineering skill, and it should be exercised continuously, not only in hindsight after a bug ships.

## 10. Fail Fast, Surface Errors Loudly

Default to **fail-fast** error handling: when something genuinely goes wrong, surface it immediately and loudly rather than absorbing it silently. Silent failures are the most expensive class of bug — they corrupt state, produce subtly wrong outputs, and surface days or weeks later, far from the root cause. A program that crashes with a clear stack trace at the exact moment something goes wrong is drastically cheaper to debug than one that limps along and quietly emits bad data.

Concrete rules:

- **Don't swallow exceptions.** Bare `catch (e) {}` or `except: pass` is almost always wrong. If you must catch, catch the *specific* exception type and state explicitly, in a comment, why continuing is safe.
- **Don't return sentinel values that mask failure.** Returning `null`, `0`, `[]`, `""`, or `undefined` when something actually went wrong trades a debuggable crash for silent corruption. If the caller can't meaningfully distinguish "no result" from "something broke," raise instead.
- **Validate at system boundaries and fail hard on violation.** External input — user requests, API responses, config files, messages from queues, JSON parsed from anywhere — must be explicitly validated (Zod, Pydantic, or equivalent) at the boundary. Malformed data must not propagate inward; raise immediately with a descriptive error.
- **Use assertions for invariants.** If a condition *must* hold for the surrounding code to make sense, assert it. An invariant violation should fail at the line where it's detected, not three calls deeper where the symptom finally surfaces.
- **Catch only at meaningful boundaries.** Legitimate catch points: top-level request handlers, batch job drivers, explicit retry wrappers, user-facing UI layers. Inner business logic should propagate failures upward, not paper over them locally.

**The exception**: known, expected, recoverable conditions — a transient network timeout with a retry policy, a legitimately optional lookup that returns nothing, an expected empty state — should be handled explicitly at the level that understands them. The rule is "never silent," not "never handle." The distinction: recoverable conditions are anticipated and named; everything else crashes.

Fail-fast is not fragility. A fail-fast system is *more* robust in production, because bugs surface during development, in tests, or in early monitoring — rather than quietly corrupting state until the damage is large enough to be noticed, at which point root-causing is vastly harder.

## 11. No Magic Strings, No Magic Numbers

Do not embed unexplained literals that carry domain meaning, define a contract, or control behavior. Give them a name or a stronger type even when they currently appear once. The goal is to expose meaning and ownership, not to mechanically eliminate every literal from source code.

Raw `"pending"`, `3600`, `"/api/v1/users"`, or `0.85` becomes dangerous when it represents a shared status, policy, route contract, timeout, or threshold. A named value makes its meaning searchable and gives future changes an authoritative location.

Concretely:
- **Status strings and enum-like values**: `"pending"`, `"active"`, `"failed"` → define as constants (`STATUS_PENDING`, `STATUS_ACTIVE`, etc.) or use a proper enum.
- **Numeric thresholds, limits, and intervals**: `30`, `1000`, `0.95` → name them (`MAX_RETRY_COUNT`, `TIMEOUT_MS`, `SIMILARITY_THRESHOLD`).
- **URLs, paths, keys, and identifiers**: `"/api/v1/..."`, `"Content-Type"`, `"user_id"` → extract to constants or generated contract definitions when they are shared across modules or define an external contract.
- **Configuration values**: anything that might reasonably differ between environments (port numbers, batch sizes, rate limits) should be a constant at minimum, or better yet, read from configuration.

Ordinary language text, mathematically self-evident values, and literals whose meaning is entirely local are not automatically magic. Extracting `0`, `1`, a one-off UI label, or every object key can add indirection without adding information. Ask whether a future maintainer needs a name to understand, validate, reuse, or safely change the value. `CACHE_TTL_SECONDS = 3600` clarifies a policy; `const ONE = 1` does not.

## 12. Enforce Invariants Mechanically

If correctness depends on everyone remembering a convention, the design is incomplete. Put important rules in the strongest practical layer:

- Encode legal states and transitions in types, enums, schemas, or explicit state machines.
- Use database constraints, uniqueness, foreign keys, row-level security, and transactions for rules the database can enforce.
- Centralize policy at the ownership boundary instead of duplicating filters and checks across callers.
- Back the rule with a negative test that proves the forbidden state or transition is rejected.

Comments and documentation explain an invariant; they do not enforce it. Application checks are still useful for clear errors, but they must not be the only protection when concurrent or out-of-band writers can bypass them.

## 13. Make Authority and Identity Explicit

**Authority** is the source allowed to decide a value. **Identity** is the stable key that says which entity a value belongs to. Bugs occur when code guesses either one.

- Derive tenant, actor, environment, region, version, and resource identity from its authoritative source, then pass it explicitly across boundaries. Do not trust a caller to self-declare authority.
- Prefer immutable IDs and explicit composite keys over names, list positions, timestamps, or “the latest” record.
- If required authority is absent or ambiguous, fail closed with a descriptive error. Never guess from a default tenant, first match, newest row, route name, or mutable label.
- Preserve semantics across layers. Database constraints, backend models, API schemas, generated clients, frontend types, tests, and documentation must agree on optionality, units, enum values, nullability, and ownership.

Do not repair a cross-layer mismatch with a cast, fallback, alias, or duplicated type. Trace it to the authoritative definition and fix the contract there.

## 14. Model Durable Work as an Owned State Machine

Any workflow that can outlive one request or process — jobs, imports, webhooks, scheduled work, retries, multi-step writes — must assume interruption, duplication, and concurrent execution.

Define explicitly:

- **States and legal transitions**: for example, `pending -> claimed -> completed`, with named failure and retry states.
- **Ownership**: who may claim or mutate the work, how ownership expires, and how stale workers are fenced off. Fencing means an old worker cannot commit after a newer worker has taken ownership.
- **Idempotency**: repeating the same logical operation has the same externally visible effect as applying it once.
- **Atomic boundaries**: state transitions and their essential side effects either commit together or are safely reconcilable.
- **Recovery**: after crash, timeout, deploy, or partial failure, the system can determine what happened and resume or compensate without manual guessing.

Do not rely on in-memory flags, process-local locks, or “this normally runs once” for durable guarantees. Validate with tests for duplicate delivery, restart, stale ownership, partial failure, and concurrent claims.

## 15. Verify Causally and at Real Boundaries

A passing command is evidence only if it exercises the behavior that could be wrong. Build a causal chain from requirement to proof:

1. State the invariant or acceptance criterion.
2. Identify the boundary where it can fail.
3. Add a test or observation that crosses that boundary.
4. When practical, prove the regression test fails without the fix.
5. Run the smallest sufficient suite, then expand according to blast radius and uncertainty.

Examples of real boundaries include browser-to-API, API-to-database, transaction-to-concurrent transaction, producer-to-queue-to-worker, generated client-to-server schema, and process restart. Mock-heavy unit tests may supplement these checks but cannot replace them when the risk lives at the integration boundary.

Check **reachability**, not only implementation: confirm that users, callers, schedulers, or workers can actually enter the new path and observe the result. Treat skipped, missing, flaky, unexpectedly fast, or surprisingly small test runs as signals to investigate, not as success. If CI classification is uncertain, run the conservative broader suite rather than guessing from filenames.

## 16. Spend Complexity Where It Buys Real Value

Every abstraction, dependency, cache, queue, service, compatibility layer, and fallback creates recurring cost. Before adding one, name:

- the current failure or constraint it addresses;
- the invariant or measurable outcome it improves;
- why a simpler mechanism is insufficient;
- its new failure modes and operational burden;
- the evidence or threshold that would justify adding it later if it is premature now.

Prefer solving today's real constraint while preserving a clean path to evolve. “We may need it someday,” pattern familiarity, and sunk implementation effort are not sufficient reasons to keep complexity. Conversely, do not remove necessary complexity merely to reduce line count: tenant isolation, durable ownership, data integrity, and recovery mechanisms often deserve explicit machinery because their failures are expensive.

## 17. Control Scope and Ignore Sunk Cost

Keep changes reviewable and causally attributable. Do not mix unrelated cleanup into a feature or bug fix. If a separate issue is worth solving, surface and track it separately unless it blocks correctness of the current change.

Evaluate existing and newly written code by future value, not effort already spent. Replace or delete an approach when the expected reduction in risk and maintenance cost exceeds the migration cost. Preserve it when replacement would create more net risk than value. “We already built it” is evidence about migration cost, not evidence that the design is correct.
