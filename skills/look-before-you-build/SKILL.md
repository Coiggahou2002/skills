---
name: look-before-you-build
description: "Apply when about to build a new component, module or workflow, including when nothing seems reusable, and before starting a fix. For new work, check whether it already exists, whether part of a larger project solves it, and what underlying problem it really is; for a fix, check only whether anyone is already on it. Then report what you found and what you borrowed."
license: MIT
metadata:
  category: engineering
  gives: "Stops your agent from rebuilding what already exists, or from missing the system that solved the same problem underneath."
  zh: "别让 agent 重造已有的东西，也别漏掉底层早就解决过同一问题的那个系统。"
---

# Look Before You Build

Most work has already been solved somewhere, often under a different name.

Before any change, including a one-line fix, check whether anyone is already on it: open changes, recent merges, past sessions and plans, your own work in flight. Paginate list commands; the first page is small. Judge overlap by the files and behavior touched, not by titles. For a fix, stop there.

For a new component, module or workflow, also look at three depths.

**1. Does it already exist?**

- Search for open-source projects that do this. Compare stars, license and recent activity. Prefer fork, then compose libraries, then build from scratch.

**2. Is it a part of something bigger?**

- Good solutions often ship inside a larger product, where a search for a standalone tool misses them. Search for the products that must contain your piece, then find it in their code.
- Take the part, not the whole: the module, algorithm, data model or interface. Check its license and how tangled it is before you copy it.

**3. What problem is it underneath?**

- When nothing looks reusable, strip the business details and ask which classic problem is left. Work through [classic-problem](../classic-problem/SKILL.md).

Report what you found at each depth: what you reused, what you read for patterns, and what you rejected and why.

Not this: "I couldn't find anything" after one search with one phrasing, or "nothing like this exists" before asking what problem it is underneath.
