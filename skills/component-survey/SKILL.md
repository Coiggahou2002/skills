---
name: component-survey
description: "Use when about to design a user interface component that many products already have: comments, mentions, citations, search, notifications, empty states, onboarding, pickers, settings, file upload, sharing. Studies how three to five leading products solve it, from real screenshots, and reports what they agree on and where they differ before any design is proposed."
license: MIT
metadata:
  category: visual
  gives: "Your agent designs a common component after seeing how the best products already solve it, not from a blank page."
  zh: "做常见组件之前，先看头部产品是怎么做的，而不是凭空设计。"
---

# Component survey

A comment box, a mention picker or an empty state has been designed thousands of times, and the leading products have converged on answers their users already know. Read those answers before you draw. This is [look-before-you-build](../look-before-you-build/SKILL.md) applied to interfaces.

Screenshots go to `OUT_DIR`, default `./survey/<component>/` in the current project.

## Steps

1. **Name the component in generic terms**, not your product's: "inline citation", "@-mention picker", "empty inbox", not your feature name.
2. **Pick three to five products** that are known for this component and serve a similar audience. Prefer products the readers of your interface already use.
3. **Collect real evidence** for each: a screenshot of the actual product, the vendor's own documentation or design system page, or a recorded walkthrough. Mark each one as a real screenshot or a mockup; a mockup from a blog post is weaker evidence.
4. **Compare on the decisions that matter**, one row each: where the component lives, what triggers it, what it shows first, how it handles none, one and very many items, how errors and loading look, and the keyboard and mobile behaviour.
5. **Report** what most products agree on (adopt it unless you have a reason), where they differ (a real design decision, so say which way and why), and what you could not find, marked Found, Shallow or Not found with the searches you ran.

## Output

A comparison table, products as columns and decisions as rows, each cell citing its screenshot or source, followed by the agreed pattern, the open decisions, and the gaps.

## Not this skill

- Choosing between your own variants once the survey is done: that is [design-options](../design-options/SKILL.md).
