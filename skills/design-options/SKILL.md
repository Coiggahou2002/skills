---
name: design-options
description: "Use when a user interface task has more than one reasonable design (a new component, layout or flow), and always when the same element has been rejected twice. Builds one page that shows three to five genuinely different options inside the real product context, each rendered across every scenario it will meet, so the human chooses between real alternatives instead of reviewing one guess at a time."
license: MIT
metadata:
  category: visual
  gives: "You pick from three to five real options shown in your actual product, instead of rejecting one guess after another."
  zh: "一次给你 3 到 5 个放在真实界面里的方案挑，而不是一版一版地猜。"
---

# Design options

One design at a time turns the human into a rejection machine: each round costs a full build and teaches you only "not that". A page of options in the real context lets them choose in one look. It is worth the cost when the human must pick a direction; skip it when there is one right answer. When the same element is rejected a second time, stop iterating on it and build this page instead.

Output file: `OUT_DIR/<element>.html`, with `OUT_DIR` defaulting to `./design-options/` in the current project.

## Steps

1. **Start from what exists.** If the component is a common one, run [component-survey](../component-survey/SKILL.md) first, and let its agreed pattern be one of the options.
2. **Make three to five options that differ in kind**, not in shade: different layout, different hierarchy, different interaction. Two options that differ only in colour or spacing count as one. Name each by what it does ("inline chips", "side panel"), not by a letter.
3. **Render them in the real context.** Use the product's own styles, fonts and neighbouring elements, on the screen where the component will live. An option on a blank canvas hides the problems that matter.
4. **Show the scenarios the element actually meets, not only the happy path.** Pick from: empty, one item, many, the longest real text, an error, loading, narrow and wide screens, light and dark themes, and each kind of user or content it serves. Leave out the ones it never meets. Lay it out as a grid, options against scenarios, so one look compares them.
5. **State the trade-off of each** in one line under it, and mark the one you recommend and why.
6. **Hand over the page** so the human can open it directly, and record their choice before building it for real.

## Output

One page: options as columns, scenarios as rows, a one-line trade-off under each option, and the recommendation.

## Not this skill

- Checking a built change: that is [ui-proof](../ui-proof/SKILL.md).
