# rory-skills

A collection of custom [Claude Code skills](https://docs.anthropic.com/en/docs/claude-code/skills) I've created for my own use. Feel free to use or adapt them.

[![skills.sh](https://skills.sh/b/Coiggahou2002/skills)](https://skills.sh/Coiggahou2002/skills)

## Skills

| Skill | Description |
|---|---|
| [engineering-principles](./skills/engineering-principles/SKILL.md) | Engineering rules for proportional rigor, type safety, mechanical invariants, explicit authority, durable workflows, causal verification, and default tooling choices. |
| [daily-report-email](./skills/daily-report-email/SKILL.md) | Draft send-ready daily/weekly status report emails (To/Cc/Bcc/Subject/Body) from a dump of what you did, structured as Done / Key Decisions / Blockers / Next. |
| [release-pipeline-patterns](./skills/release-pipeline-patterns/SKILL.md) | Design and debug GitHub Actions release pipelines for open-source npm packages: label-driven version bumps, concurrency safety, npm publish + provenance, binary builds, CHANGELOG automation, alpha previews, merge queue. |
| [open-source-pr](./skills/open-source-pr/SKILL.md) | Structured workflow for contributing PRs to open-source projects: deduplication search, contribution guideline review, root cause investigation with reproduction, minimal implementation with dual-sided tests, PR title/body conventions, and submission etiquette. |
| [pe-valuation-analyzer](./skills/pe-valuation-analyzer/SKILL.md) | P/E valuation analysis framework: reverse-engineer market expectations from a stock's P/E ratio, cross-check against actual growth data, and judge whether the current valuation leans optimistic, fair, or pessimistic. |

## Workflow skills (`r:*`)

Three skills from my day-to-day Claude Code setup that work outside it. They are written in Chinese. Folder names use `r-` instead of `r:` so the repo clones on Windows; each skill keeps its `r:` name.

| Skill | What it does |
|---|---|
| [r:slide](./skills/r-slide/SKILL.md) | Turns a technical concept into a step-by-step slide deck: one self-contained HTML file (no CDN, light/dark themes, auto-fit font size, keyboard navigation), assembled by `build.py` from the slides you write. |
| [r:sketch](./skills/r-sketch/SKILL.md) | Draws an architecture or "who wraps / calls whom" diagram as a hand-drawn, tldraw-style SVG page, from a template you copy and edit. |
| [r:reflect](./skills/r-reflect/SKILL.md) | Mines your recent Claude Code (and Codex) transcripts for the moments you corrected the agent, then decides which layer each fix belongs in: hook, `CLAUDE.md`, skill or memory. |

Pages are written to a folder you choose (default `~/slides/` and `~/sketches/`) and opened in a browser; nothing is uploaded.

Install one by its `r:` name, for example:

```bash
npx skills add Coiggahou2002/skills --skill r:slide
```

## Install

Install the engineering principles globally:

```bash
npx skills add Coiggahou2002/skills --skill engineering-principles -g
```

Or install any skill from this repository via [`npx skills`](https://github.com/vercel-labs/skills):

```bash
npx skills add Coiggahou2002/skills --skill <skill-name>
```

Add `-g` to install globally, or `-a claude-code` to target a specific agent.
