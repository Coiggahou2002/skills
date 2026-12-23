# Runtime topology reference

Coordinates, classes, shapes and checks for `template.html`, and delivery to a pull request. `SKILL.md` has the workflow.

## Layout (`template.html`)

The figure is 680 px wide with 20 px side margins, so content runs from x=20 to x=660. Change the `viewBox` height and the background `<rect>` height together. Everything below is what the template uses; move it when your labels need the room, but keep the regions.

| Region | Y | X | Holds |
|---|---|---|---|
| Section (a) title | baseline 25 | 20 | `.sec` |
| Entries | 38..92 | 20..332 and 348..660 | New-route triggers on the left, everything else on the right |
| Main service | 118..210 | 20..660 | One `.svc` card, header band to y=146; route slots at 34..332 and 344..646, y 154..202 |
| Direct lane | 210..438 | 20..290 | Label boxes at y 250..298, one pill at y 316..338 |
| Control plane | 250..326 | 322..660 | One `.svc` card, header band to y=277, two lines of facts |
| Contention tag | 338..400 | 370..582 | `.tg`, joined to the blocked edge by `.tl` |
| Boundary and section (b) title | rule 407, baseline 424 | 20..660 | `.dv`, `.sec` |
| Focus host | 438..758 | 20..442 | `.win` window with a header band |
| Fleet deck | 426..758 | 460..660 | Three offset cards |
| Footer | rule 776, baselines 796, 816, 840 | 20..660 | `.hd-line`, fleet counts, line legend, caption |

### Edge channels

Each vertical edge owns one X. Nothing else uses it, which is what keeps crossings at zero.

| X | Edge |
|---|---|
| 92, 231 | Direct path, host up to main service |
| 302 | On-demand signal, main service to control plane (turns right at y=288) |
| 334 | On-demand signal, control plane to focus host |
| 356 | Legacy tunnel, control plane to focus host |
| 524 | Legacy call, main service to control plane |
| 590 | Legacy tunnel, control plane to the fleet |

- End an arrow 1 px before the box it points at (the host window for x=334 and x=356, the back card of the deck for x=590). Draw to a point behind a later shape and the arrowhead disappears.
- A label that sits on a line gets an opaque box drawn after the line (`.bx.h`, `.note`). The section (b) title uses a `.mask` rect for the same reason. A label beside a line stays at least 6 px away from it.
- If an edge has no free channel, move a box, not the edge.

## Classes

Colours come only from the CSS tokens, which carry the light and dark themes and are the same set the `prompt-diff` skill uses, so figures from both skills sit side by side. Blue means the new or direct path, cool grey means legacy or neutral, red means blocked or failing now. Blue against red stays distinguishable with red-green colour blindness, and the blocked folder is dashed as well, so it does not rely on colour alone.

| Class | Role |
|---|---|
| `.svc` | A whole service: white card with a stronger slate outline than anything inside it. One per service. |
| `.hd-bg` + `.hd-line` | Header band and its divider, on a service card or a fleet card. Holds the `.tt` name and `.hd-sub` facts. |
| `.bx` | Neutral or legacy box, process or folder. |
| `.bx.h` | New or direct path (blue). |
| `.bar` | Accent stripe on the left edge of the new route slot and the new process. Nowhere else. |
| `.bx.w` | White card surface: folder in the shared volume, fleet card. |
| `.bx.d` | Present in the design, not running here (dashed, no fill). |
| `.win`, `.hd-bg.h`, `.dot.h` | Focus host window, its blue header band and dots. `.hd-bg` and `.dot` are the neutral pair for the deck. |
| `.eh` | Direct path edge, marker `#ah`. |
| `.eh.d` | On-demand signal, or disk access by the new process. |
| `.e` | Legacy or proxied edge, marker `#a`. `.e.d` is disk access by the legacy process. |
| `.tg`, `.tgt`, `.tgs` | Contention tag: box, title, cause line. |
| `.tl` | Short dotted leader from the tag to the blocked edge. |
| `.cd` | The folder affected by that failure (red, dashed). |
| `.tt`, `.ss`, `.mono` | Title, one line of facts, path. Add `.h` on blue; `.mono.c` with `.tgs` on red. |
| `.sec` + `.sec-idx`, `.fn`, `.cap` + `.cap-sub` | Section title with its letter, footer line, caption. |
| `table.gloss` | The two-column code table, 36% and 64%, inset to the same edges as the figure. |

## Physical folders

A directory is drawn as a folder with a tab at the top left, never as a plain box, so state on disk reads differently from a process.

```svg
<path class="bx h" d="M34 550h52l6 6h132v38H34Z"/>
<text x="43" y="571" class="mono h">/run/run-worker/</text>
<text x="43" y="587" class="ss h">node.json token (root tmpfs)</text>
```

| Use | Path from the top-left corner | Size |
|---|---|---|
| Private folder in the focus host | `h52 l6 6 h132 v38 H<x> Z` | 190 × 44 |
| Folder in the shared volume | `h38 l5 5 h81 v48 H<x> Z` | 124 × 53 |
| Folder in the fleet deck | `h42 l5 5 h119 v38 H<x> Z` | 166 × 43 |

The first line is the absolute path. The second says what a reader cannot guess: the key file, owner or group, tmpfs or persistent, the version. Put private folders in the column under the process that owns them and join them with a short dashed line. The shared volume is one `.bx` across the full width of the host, with up to three `.bx.w` folders inside.

## Fleet deck

Three cards of the same size, back to front, each 6 px left and 6 px lower than the one behind it:

```svg
<rect x="472" y="426" width="188" height="320" rx="6" class="bx w" opacity=".55"/>
<rect x="466" y="432" width="188" height="320" rx="6" class="bx w" opacity=".8"/>
<rect x="460" y="438" width="190" height="320" rx="6" class="bx w"/>
```

Only the front card has content: a header with the range and the real count ("Runners 2..16 · 15 hosts"), the running processes, a `.bx.d` box for the process that is off here, and the same folders as the focus host where they differ. If the fleet has more than two kinds of host, name the counts per kind in the footer.

## Label widths

Approximate room per line, in Latin characters. CJK characters take about twice the width.

| Text | Box | Characters |
|---|---|---|
| `.ss` in an entry, after the icon | 312 px | 46 |
| `.ss` in a route slot | 300 px | 52 |
| `.ss` in the control plane | 338 px | 56 |
| `.ss` in a private folder | 190 px | 31 |
| `.mono` in a private folder | 190 px | 27 |
| `.tgs` in the contention tag | 212 px | 34 |

When a label does not fit, cut words first, then move a detail to the table, then widen the box. Never go below 10 px.

## Check the render

Take three screenshots and look at each one: `?theme=light` and `?theme=dark` at 728 px, and one at 390 px. The figure scales down on a phone and the table wraps; neither may scroll sideways. Some headless browsers clamp the window to about 500 px, so load the page in a 390 px wide iframe for the narrow one.

Run this in the page to list labels that come close to the right edge of the box they sit in. It is a pre-check, not a replacement for looking.

```js
const boxes = [...document.querySelectorAll('#fig rect:not(.mask), #fig path.bx, #fig path.cd')].map((e) => e.getBBox());
for (const t of document.querySelectorAll('#fig text')) {
  const b = t.getBBox(), cy = b.y + b.height / 2;
  const box = boxes
    .filter((r) => r.width > 30 && r.x <= b.x && b.x <= r.x + r.width && r.y <= cy && cy <= r.y + r.height)
    .sort((p, q) => p.width * p.height - q.width * q.height)[0];
  const room = (box ? box.x + box.width : 660) - (b.x + b.width);
  if (room < 6) console.log(room.toFixed(1), t.textContent);
}
```

Fonts differ between machines, so leave more than the 4 px minimum where you can.

## Deliver to a pull request

1. Export a 2x PNG in the light theme with any headless Chrome or Chromium (`CHROME` is its binary). The page height is the figure plus the table; read it from `document.documentElement.scrollHeight` at 704 px wide.

   ```sh
   "$CHROME" --headless=new --disable-gpu --hide-scrollbars \
     --force-device-scale-factor=2 --window-size=704,<page height> \
     --screenshot="$OUT_DIR/<topic>-topology.png" \
     "file://$(cd "$OUT_DIR" && pwd)/<topic>-topology.html?theme=light"
   ```

   Without `?theme=light`, headless Chrome follows the system theme and may export a dark image. To export the figure alone, use a height of the `viewBox` height plus 12, and paste the table as Markdown under the image so its paths stay searchable.
2. Upload the PNG through the code host (drag it into the description editor, or use the CLI's attach option if it has one) and use the https URL it returns.
3. Put the image at the top of the description's architecture or flow section. The description never contains a local path, and the PNG is never committed just so the description can show it.
4. Open the pull request and confirm the image renders. When routing, processes or directories change again on that pull request, redraw, export and replace it.
