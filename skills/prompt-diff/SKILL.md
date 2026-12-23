---
name: prompt-diff
description: "Use whenever a change adds, removes or rewrites any text a model reads (system rules, agent or role instructions, channel notes, prompt fragments, tool descriptions, runtime contracts, prompt-registry entries, instructions returned in tool results), and when someone asks where a prompt section lives. Also on 'change the prompt', 'where did the prompt change', 'which sentences changed', 'where is this in the prompt'. Draws one figure: the whole assembled prompt in real order with the changed blocks highlighted, and sentence-level zooms marking kept, added and removed."
license: MIT
metadata:
  category: visual
  gives: "Every prompt change comes with one figure: where it lands in the whole prompt the model reads, and which sentences were kept, added or removed."
  zh: "改了提示词就画一张图：改在整份提示词的哪里、每句改了什么。"
---

# Prompt diff

Draws one "where and what" figure for a prompt change: on the left, the whole prompt the model reads, in real assembly order, with the changed sections highlighted; on the right, each changed section zoomed in, sentence by sentence, marked kept, added or removed. A raw diff shows which file changed but not where that text lands among everything else the model reads, or which neighbouring rules it now sits beside; reviewers of prompt changes need both.

Output folder: `OUT_DIR`, default `./diagrams/` in the current project. One file per change, named `<topic>-prompt-diff.html`.

## When to draw

- The diff adds, removes or rewrites any sentence a model reads. Judge by where the text ends up, not by file name: system rules, agent instructions, channel or surface notes, prompt fragments, tool descriptions, runtime contracts (for example a final-answer rule), registry entries, and instructions a tool returns in its result.
- Someone asks where a prompt section lives, even with no change. Draw every block with its approximate size, mark the asked-about section in the accent colour, and zoom it with every row marked kept.
- Skip it for comment-only edits and for wording inside test assertions.
- Draw it unprompted whenever a diff touches prompt text, and redraw it when the prompt changes again on the same pull request.

## Steps

1. **Find the real order.** Read the code that assembles the prompt (the block list, the section tree), not your memory of it. Follow it through the static prompt templates and the tool schema definitions to the slot where conversation history goes. Take each block's approximate size from the template text, the context-budget constants or the project's token counter, and label it as an estimate. Work from source files only: draw the history slot from its budget in the assembly code, and never open conversation logs or message payloads.
2. **Find every copy.** Search for every other place that states the same behaviour (system rules, a channel note, the runtime contract, a tool description). Each copy you change goes on the figure; a copy you leave saying the old thing is a contradiction to fix before drawing.
3. Copy [template.html](template.html) to `OUT_DIR`. Replace only the SVG between `<!-- FIG_START -->` and `<!-- FIG_END -->`; keep everything above `<!-- FIG_START -->` (`<head>` and `<style>`) untouched.
4. **Left column (a)**: the assembled prompt as one folded-corner document. Blocks numbered in real order, each with its size. One row per section; unchanged neighbours may share one grey row. A changed section is blue, titled with its name and subtitled `section key · file:line`.
5. **Right column (b)**: one zoom box per changed section, stacked in the same order as the left, joined by two dashed zoom lines that both start on that one left row. Inside, one row per sentence in source order, paraphrased in the reader's language, tagged kept, added, example or removed (struck through). Layout rules and sizes are in [references/reference.md](references/reference.md).
6. **Footer**: the measured effect (for example "8 fixed questions × 2 runs: mean reply 221 → 152 characters"), or "Effect not measured". Never leave it blank. Then the legend and a caption.
7. **Render it and look**, even when the human asked not to open a browser (take a headless screenshot to a temp PNG and inspect the image; see [references/reference.md](references/reference.md#check-the-render)). Confirm the page is not blank, every sentence stays at least 6 px inside its row border (split into a two-line 42 px row or shorten the paraphrase if it touches the right edge), no boxes overlap, and each pair of zoom lines starts and ends on the same box without crossing.
8. Deliver: open the file in a browser for the human. For a pull request, export a 2x light PNG and put it at the top of the description's prompt-change section, followed by the verbatim before/after diff. Export and upload steps are in [references/reference.md](references/reference.md#deliver-to-a-pull-request).

## Output

- `OUT_DIR/<topic>-prompt-diff.html`: self-contained, light and dark themes, `?theme=light` pins light.
- Optional `OUT_DIR/<topic>-prompt-diff.png` at 2x for the pull request.
- In the pull request: the image first, then the verbatim diff of every changed prompt sentence.

## Pitfalls

- Treating the figure as the diff. The paraphrase is a map for people; the exact before and after text still goes in the PR.
- Drawing the block order from file names or memory instead of the assembly code.
- Showing one copy of a rule that is stated in three places.
- Zoom lines that start on two different rows, or pairs that cross.
- A blank or invented effect line. Write "Effect not measured" when nothing was measured.
