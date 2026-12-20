---
name: ui-subtraction
description: "Apply when designing or reviewing any screen, card, dialog, page or message shown inside the product. Remove every line, label, badge and decoration that adds nothing or repeats what the layout already says, never say the same thing twice, and never use emoji as icons unless the human asked for them."
license: MIT
metadata:
  category: visual
  gives: "Strips the extra labels, repeated lines and emoji icons that make an interface look machine-made."
  zh: "去掉多余的标签、重复的话和 emoji 图标，让界面不再一眼像 AI 做的。"
---

# UI subtraction

Generated interfaces look generated because they over-explain: a heading, then a subtitle restating it, then a badge saying the same, then an emoji. Every extra element dilutes the ones that matter. Let the layout do the explaining.

- Read every line, label, badge, tooltip and button on the screen and ask what it tells the reader that nothing else does. If the answer is nothing, delete it.
- Never say the same thing twice. A status shown by a badge needs no sentence repeating it; a button labelled "Delete" needs no caption saying it deletes. One status is one sentence.
- Avoid secondary labels and descriptions under titles. If a title needs a subtitle to be understood, fix the title.
- Use grouping, alignment, spacing and order to show what belongs together, instead of words like "Section:" or "Details below".
- Do not use emoji as icons unless the human asked for them. Use the product's icon set, or real logos for third-party brands ([brand-logos](../brand-logos/SKILL.md)).
- Errors shown to users are plain sentences about what happened and what to do. No stack traces, status codes or "technical details" toggles.
- No spinner for an outcome that is instant or empty, and no element that mounts in two steps and makes the layout jump.
- Match the styles of existing controls before inventing a new one.

Not this: deleting information the reader needs to act. Subtraction removes repetition and decoration, never the one line that answers the reader's question.
