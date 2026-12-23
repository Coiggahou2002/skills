---
name: runtime-topology
description: "Use when someone asks how a live system of several services and hosts, containers or sandboxes runs right now: 'draw the current architecture', 'what is the state of the migration', which traffic takes the new path and which still takes the legacy one, a dual-track migration or canary rollout, what processes and disk directories sit inside a worker host, container or sandbox, or where two paths contend for the same lock or upgrade. Draws one figure of the real runtime state: each service as a single box, one focus host opened into its processes and directories, the rest of the fleet as a stacked deck, numbered edges that never cross, the live failure pinned in red, and a table mapping every name to code. Not for the steps of a single request or for a change to prompt text."
license: MIT
metadata:
  category: visual
  gives: "One figure of how your system really runs today: which traffic takes which path, what lives inside each host, where it is stuck, and the code behind every name."
  zh: "一张图看清系统现在怎么跑：流量走哪条路、机器里有什么、卡在哪，附代码对照表。"
---

# Runtime topology

Draws one figure of a system as it runs right now: every service as a single box, one host opened into its processes and disk directories, and each traffic path in its own lane, with a table under it that maps every name to code. Standard architecture diagrams miss this in one of two ways: three vague boxes that hide which traffic bypasses which service and what sits on disk, or a function-level spiderweb where nothing stands out.

Output folder: `OUT_DIR`, default `./diagrams/` in the current project. One file per topic, named `<topic>-topology.html`.

## When to draw

- Someone asks for the current state of an architecture, a deployment or a migration.
- Two paths run side by side (new and legacy, canary and stable, direct and proxied) and people need to see who takes which.
- The answer depends on what is inside a host, container or sandbox: resident processes, private directories, shared mounts.
- An incident comes from two paths contending for the same host, lock or upgrade.
- Skip it for one request passing through a few steps; a plain flow diagram is enough. For a change to the text a model reads, use [prompt-diff](../prompt-diff/SKILL.md).

## Steps

1. **Collect facts before drawing.** Search the code, and use read-only queries against the running system where you have access, for: service and deployment names, image version, the flag and who it covers, endpoint paths, process names and versions, absolute directories with owner or mount type, lock and timeout values, and the real host count. Never draw a path, a number or a version you did not see. If a fact cannot be checked, write "not verified" next to it.
2. Copy [template.html](template.html) to `OUT_DIR`. Replace only the SVG and the table between `<!-- FIG_START -->` and `<!-- FIG_END -->`; keep everything above `<!-- FIG_START -->` (`<head>` and `<style>`) untouched, and reuse its colour tokens and classes. Coordinates, class roles and shapes are in [references/reference.md](references/reference.md).
3. **One service, one box.** A stateless service or control plane is a single `.svc` box with one line of real runtime facts in its header and at most two route slots inside (the new entry point and the legacy one). Its internal call chain stays out of the figure.
4. **Open one host, stack the rest.** The left two thirds show the one host that matters now (the canary, the host running both paths, the failing one), named, with resident processes on top and physical folders below: private folders under the process that owns them, the shared persistent volume across the bottom. The right third shows the other N hosts as a deck of three cards with the real count; a process that is not running there is a dashed box.
5. **Let position carry the conclusion.** Keep the left lane open so the direct path runs straight from the host up to the main service, in blue, with its labels in boxes set into the vertical line. Put the control plane and every proxied hop on the right in cool grey. Give each edge a circled number (`①`, `②`, …) and its own X channel. No edge crosses another edge or runs through text.
6. **Pin the live problem.** Put a red tag on the edge that is blocked, with the shortest causal chain that has numbers in it ("① locks host 5m → blocks v1.9 upgrade → ⑤ times out at 3m"), and draw the affected folder inside the host with a red dashed outline. With no live problem, remove both; never invent one.
7. **Map names to code.** The figure carries short names and key paths only. The two-column table under it gives the source path, start command, table or column behind each one.
8. **Render and look.** Screenshot light and dark at about 728 px wide and once at about 390 px. Labels in a fixed-size SVG overflow easily: check that every label clears its box edge by at least 4 px, no line runs through text, every arrowhead is visible, and the page has no horizontal scroll. Fix and render again until all of it holds.
9. Deliver: open the file in a browser for the human, and say in one or two sentences what the figure shows about the system. For a pull request, export a 2x light PNG as in [references/reference.md](references/reference.md#deliver-to-a-pull-request).

## Output

- `OUT_DIR/<topic>-topology.html`: self-contained, light and dark themes, `?theme=light` pins light.
- Optional `OUT_DIR/<topic>-topology.png` at 2x for a pull request or a document.
- In the reply: the file, the one conclusion the figure supports, and any fact marked "not verified".

## Pitfalls

- Drawing the target design as if it were live. The figure shows today, including the hosts not yet migrated.
- Splitting a service into its functions. If a reader needs those, they belong in the table.
- One generic host standing in for the fleet, which hides that only one of sixteen runs the new path.
- Directories drawn without saying who owns them or whether they survive a restart; that is usually the question.
- Painting everything in blue. It marks the new or direct path and nothing else.
- Adjusting the wording after the last screenshot. One extra word can push a label through its border.
