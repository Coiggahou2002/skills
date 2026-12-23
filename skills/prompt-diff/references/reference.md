# Prompt diff reference

Layout rules for `template.html`, the "asked where" variant, and delivery to a pull request. `SKILL.md` has the workflow.

## Where the text lands

A typical model call is assembled in this order. Confirm yours from the code that builds the request.

| Block | Usually contains |
|---|---|
| System rules | Role, global behaviour, reply style, safety and collaboration sections. Often a tree of named sections. |
| Agent or role instructions | Per-agent or per-user instructions, skills, persona. |
| Channel or surface notes | Rules for one surface (chat, email, group thread). |
| Memory | Notes the agent saved earlier. |
| Runtime context | Time, timezone, workspace, and runtime contracts such as a final-answer rule. |
| Tool definitions | Tool names, descriptions and input schemas. |
| Conversation history | One slot, sized from its budget in the assembly code. If the code itself defines instructions that a tool returns, name them here from that source. |

Label each block with its approximate size in characters or tokens. Work it out from the template text, the context-budget constants or the project's token counter, and say it is an estimate. Everything on the figure comes from source files; never open conversation logs or message payloads to fill it in.

## Layout (`template.html`)

The figure is 680 px wide. Change the `viewBox` height and the background `<rect>` height together. Colours come only from the CSS tokens, which carry the light and dark themes: cool grey for kept, blue for added, red for removed. Blue against red stays distinguishable with red-green colour blindness.

### Left column: the assembled prompt

- One folded-corner document (`.bx.w` path plus `.fold`).
- Block labels `.bl` with circled numbers in real order and a size: "① System rules · ~9k chars".
- One `.bx` row per section, 206 px wide, about 30 characters of grey `.ss` text. Unchanged neighbours may share one row ("Role · knowledge · search …").
- A changed or asked-about section is a taller blue `.bx.h` row with a `.bar` accent stripe on its left edge: `.tt.h` title with the section's human name, `.ss.h` subtitle `section key · ` plus `file:line` in a `.mono` tspan.

### Right column: the zoom boxes

- One white `.bx.w` zoom box per changed section, stacked top to bottom in the same order as the left column, with a `.hd-bg` header band holding its `.tt` title.
- Two `.zl` lines per zoom box, both from the same left row: its top-right corner to the zoom box's top-left, its bottom-right corner to the zoom box's bottom-left. Fill the quadrilateral between them with a `.zcone` path, a faint wash that ties the row to its box. Pairs never cross; if they would, reorder or move the zoom boxes, never the left column.
- Title `.tt` naming the section, then one row per sentence in source order. A row is 354 px wide, 24 px for one line or 40 px for two. Paraphrase each sentence in the reader's language, at most two lines of about 45 Latin characters (or about 25 CJK characters).

| Tag | Row | Meaning |
|---|---|---|
| kept | grey `.bx`, `.pill` + `.tag` + `.rt` | Unchanged; include only the sentences a reader needs to place the change. |
| added | blue `.bx.h`, `.pill.h` + `.tag.h` + `.rt.h` | New sentence. |
| example | blue `.bx.h`, outlined `.pill.e` + `.tag.e` | New worked example ("Write: ... / Not: ..."). |
| removed | red `.tg`, `.pill.r` + `.tag.r`, `.tgs` with `.x` | Deleted text, struck through. |

Every tag sits in a 54 px pill at the left of its row, so the sentences line up.

When only part of a sentence was removed, keep the row as kept and put the removed part in a small red chip at the right end of the row (`.tg` rect with `.chip-t` text and an `.x` tspan for the struck words). Strike-through uses `text-decoration` on a `<tspan class="x">`, so it follows the text exactly.

### Footer

- `.fn` line 1: the measured effect with its setup ("8 fixed questions × 2 runs: mean 221 → 152 characters"), or "Effect not measured".
- `.fn` line 2: any secondary numbers. The legend sits right-aligned on the same line: three 10 px swatches (`.bx.h`, `.tg`, `.leg-k`) labelled added, removed (struck) and kept.
- `.cap`: "Figure N  ...".

## Asked where, nothing changed

Draw the same figure. The left column shows every block with its size; the asked-about section is blue. The right column has one zoom box for that section with its key sentences, all tagged kept. The footer says "No change; location only".

## Check the render

Screenshot both `?theme=light` and `?theme=dark` with a headless browser and inspect the PNG before handing back, even when you do not open a browser window. Confirm the figure renders (not a blank page from an unclosed comment) and every sentence clears the right edge of its row (`x=250` on the left, `x=650` on the right) by at least 6 px; wrap any tight line into a two-line `height="42"` row and adjust the zoom card height and its bottom `.zl` / `.zcone` coordinate together.

## Deliver to a pull request

1. Export a 2x PNG in the light theme with any headless Chrome or Chromium (`CHROME` is its binary):

   ```sh
   "$CHROME" --headless=new --disable-gpu --hide-scrollbars \
     --force-device-scale-factor=2 --window-size=680,<viewBox height> \
     --screenshot="$OUT_DIR/<topic>-prompt-diff.png" \
     "file://$PWD/$OUT_DIR/<topic>-prompt-diff.html?theme=light"
   ```

   Without `?theme=light`, headless Chrome follows the system theme and may export a dark image.
2. Upload the PNG through the code host and get an https image URL. Two ways:
   - Any setup: drag the PNG into the PR description or a comment box in the web editor; the host inserts an image link. Move that line to where it belongs and save the description.
   - If your CLI supports attaching files when editing a PR body, use that option; it uploads the file and rewrites a local reference to the uploaded URL. Check the CLI's help before relying on it.
3. The image goes first in the description's prompt-change section (or at the top of the description if the project has no such section), followed by a fenced diff with the verbatim before and after text of every changed sentence.
4. The final description never contains a local path, and the PNG is never committed to the repository just so the description can show it.
5. Open the PR and confirm the image renders. When the prompt changes again on the PR, redraw, re-export and replace the image.
