---
name: brand-logos
description: "Use when an interface, page, slide or figure names another company's product: an integrations or connectors section, a \"works with\" row, a model or provider picker, install tabs per tool, a comparison table. Put each brand's official logo next to its name instead of plain text or a letter avatar, sourced, sized and aligned so the row reads at a glance."
license: MIT
metadata:
  category: visual
  gives: "Your integrations, pickers and \"works with\" rows show each brand's real logo, so readers recognise them at a glance instead of reading a list of names."
  zh: "集成、连接器、模型选择这类板块里，每个第三方品牌都配上官方 logo，读者一眼认出，而不是读一串名字。"
---

# Brand logos

People recognise a logo before they read a word. A row of plain names ("Claude, Codex, DeepSeek")
reads as a list; the same row with each brand's mark reads as "it works with the tools I already
use". So whenever a screen names another company's product, show that product's logo beside its name.

## Where this applies

- Integrations, connectors, "works with" and "powered by" sections.
- Pickers and tabs that choose between vendors: model or provider selectors, install instructions per
  tool, export targets, sign-in buttons.
- Comparison tables and any figure whose rows or columns are products.

It does not apply to a name that appears once inside running prose; a logo in the middle of a
sentence is noise.

## Steps

1. **List every brand the screen names**, including ones only in tooltips, tabs or table headers.
   For each, decide which mark you need: the product's own mark, or its company's. Use the product
   mark when one exists (Claude Code, not the Anthropic wordmark). When the product has none, use the
   company mark and say so in your report (for example, Codex shown with the OpenAI mark).
2. **Get the official file**, in this order, and stop at the first that works:
   1. The vendor's brand or press page, then its own site's icon (`/favicon.svg`, `/icon.svg`, the
      `<link rel="icon">` in its HTML), then the vendor's own GitHub repository.
   2. A curated SVG set that tracks official marks: svgl (`https://api.svgl.app?search=<name>`,
      often with light and dark variants) or Simple Icons (monochrome, with the brand colour).
   3. A logo API such as logo.dev (`https://img.logo.dev/<domain>?token=<publishable key>`). Use only
      the publishable `pk_` key in a page; the secret key never goes in client code. Read the plan's
      terms before shipping.
   Prefer SVG. Record where each file came from.
3. **Self-host the files** next to the page's other assets instead of hot-linking, so the page does
   not break or leak visitors to a third party when that host changes.
4. **Size them as one set.** Pick one box (16 px in tabs and inline labels, 20 to 24 px in cards and
   pickers) and fit every logo inside it with its aspect ratio kept. Marks with heavy padding or very
   wide wordmarks need the box, not their natural size, or the row looks uneven.
5. **Align icon and text.** Make the icon a direct flex child of the label, then measure the alignment as [ui-proof](../ui-proof/SKILL.md) describes; a difference over 1 px is a bug.
6. **Handle dark mode.** A black mark vanishes on a dark background. Use the vendor's dark variant
   when it has one; otherwise give the icon a light tile behind it. Never invert or recolour a
   coloured mark.
7. **Accessibility.** When the name is printed next to the logo, the image is decoration: `alt=""`.
   When the logo stands alone (an icon-only button), the alt text is the product name.

## Output

Per brand: the file used, its source URL, and any fallback (company mark instead of product mark, no
dark variant, no official mark found).

## Pitfalls

- Standing in a letter avatar, a coloured initial or a generic icon for a real brand. If no
  official mark can be found, show the name alone and say which brand is missing.
- Redrawing, recolouring, cropping into a new shape or adding effects to a mark. Follow the vendor's brand
  guidelines when it publishes them.
- Use logos to identify the product only (nominative use). Do not arrange them to imply a partnership
  or endorsement that does not exist.
