---
name: look-before-you-build
description: "Apply when about to build a component, start a fix, or open a change, including when nothing seems reusable. Check whether it already exists, whether part of a larger project solves it, and what underlying problem it really is; then report what you found and what you borrowed."
license: MIT
metadata:
  category: engineering
  gives: "Stops your agent from rebuilding what already exists, or from missing the system that solved the same problem underneath."
  zh: "别让 agent 重造已有的东西，也别漏掉底层早就解决过同一问题的那个系统。"
---

# Look Before You Build

Most work has already been solved somewhere, often under a different name. Look at three depths before you build.

**1. Does it already exist?**

- Search for open-source projects that do this. Compare stars, license and recent activity. Prefer fork, then compose libraries, then build from scratch.
- Check whether anyone is already on it: open changes, recently merged work, past sessions and plans, your own work in flight. List commands often return a small first page; paginate.
- Judge overlap by the files and behavior touched, not by titles.

**2. Is it a part of something bigger?**

- Many good solutions ship inside a larger integrated product, so a search for a standalone tool misses them. Search for the products that must contain your piece, then find the piece in their code.
- Take the part, not the whole: the module, the algorithm, the data model, the interface. Check that its license allows it and how tangled it is with the rest before you copy it.

**3. What problem is it underneath?**

- When nothing looks reusable, strip the business details and ask which classic problem is left, and whether it already has an accepted solution. Work through [classic-problem](../classic-problem/SKILL.md).
- Example: starting sandboxes, keeping agents alive and resuming them after a crash is the control plane of a distributed system. Read how Kubernetes controllers reconcile desired and observed state before inventing your own loop.

Report what you found at each depth: what you reused, what you read for patterns, and what you rejected and why.

When you find yourself repeating a workflow by hand, propose turning it into a script or a skill.

Not this: "I couldn't find anything" after one search with one phrasing, or "nothing like this exists" before asking what problem it is underneath.
