---
name: classic-problem
description: "Apply when designing a mechanism that stores, moves, orders, retries, shares or decides something (sync, queues, locks, caches, permissions, schedulers), or when nothing seems reusable. Ask which classic computing problem it is a variant of and whether that problem already has an accepted solution; borrow that solution's shape and vocabulary before inventing one."
license: MIT
metadata:
  category: engineering
  gives: "Your agent spots the textbook problem hiding inside your feature and starts from the answer the field already agreed on."
  zh: "让 agent 认出功能里藏着的经典问题，从业界公认的解法起步，而不是从零发明。"
---

# Classic Problem

Most hard problems in a product are a classic computing problem wearing business names. Find out which one before you design.

Ask, in this order:

1. Strip the product words. What is being stored, moved, ordered, shared, retried or decided, and by how many parties at once?
2. Which classic problem is that a variant of? Name it in the field's own terms: consensus, cache invalidation, idempotency, scheduling, access control. The catalog below is where to look.
3. Has it been solved, with an accepted answer? Look for the paper, the RFC, the textbook chapter, or the system everyone else copies.
4. Read how that system does it: its data model, its invariants and its failure handling, not its feature list. Borrow the shape and the names. Change only what your constraints really differ on, and say which constraint.

The catalog in [references/patterns.md](references/patterns.md) lists about 120 classic patterns in 14 domains, from distributed control to agent systems, each with the systems worth reading. Scan its domain headings, read the one or two that fit, and stop there. One example of the move:

| It looks like | It is really | Read how these do it |
|---|---|---|
| Starting sandboxes, keeping agents alive, resuming them after a crash | A control plane: desired state versus observed state | Kubernetes controllers: reconcile loops, leases, idempotent actions |

If no classic problem fits after an honest try, say so, and say what makes yours different. That difference is where your design effort belongs.

Not this: a hand-rolled retry loop, lock or sync protocol, designed from scratch because the feature has a new name.
