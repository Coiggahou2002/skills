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
