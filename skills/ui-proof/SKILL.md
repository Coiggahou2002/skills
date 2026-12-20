---
name: ui-proof
description: "Use when you have made a change a person can see (a screen, a component, a style, a page, a chart), before calling it done or asking for review. Verifies the change yourself with before-and-after screenshots at more than one width and theme, measures alignment instead of eyeballing it, then hands the human a direct link, the real screenshot and what to click."
license: MIT
metadata:
  category: visual
  gives: "Every visible change arrives verified at several widths, with a link, a real screenshot and what to click, so you never have to go looking."
  zh: "每个看得见的改动都先自己验过多种宽度，再连同链接、真实截图和点哪里一起交给你。"
---

# UI proof

A visible change is not done when the code compiles. It is done when you have seen it rendered and the human can see it in one click.

Screenshots go to `OUT_DIR`, default `./ui-proof/` in the current project.

## Steps

1. **Capture before and after** of the same screen, in the same state, with real data rather than placeholders. Take the "before" first, from the unchanged version. If the edit is already made, take it from the base branch in a second checkout, from a stash, or from the live site.
2. **Check more than one width**: at least a phone width (around 390 px) and a desktop width (around 1440 px), plus the width where the layout changes. Check both themes when the product has a dark mode.
3. **Look for what breaks quietly**: horizontal scrolling (the page's scroll width must not exceed its client width), text overflowing or truncated, wrapped buttons, and layout that jumps while loading.
4. **Measure alignment, do not eyeball it.** Where an icon, avatar or logo sits beside text, measure the vertical centre of each in the browser (the icon's bounding box, and a range over the text node) and accept a difference of at most 1 px, at every text size the product offers. A common cause: an icon wrapped in an extra inline element sits on the text baseline; make the icon a direct flex child.
5. **Reproduce the reported case.** When the change fixes a reported problem, open the exact screen and moment from the report and show it fixed there, not on a nearby screen.
6. **Hand it over**: the direct link to the changed screen, already signed in if it needs a login (step 6 of [parallel-stacks](../parallel-stacks/SKILL.md) shows how), the after screenshot beside the before, and one line of "click X, you should see Y".

## Output

```
Link: <direct URL to the changed screen>
Before | After: <screenshots, same state, per width>
Try: click <X>, you should see <Y>.
Checked: <widths, themes, alignment numbers>. Not checked: <what and why>.
```
