# Authoring guide

Every file under `skills/` follows this guide. It is the contract for human and agent authors alike.
`node scripts/check.mjs` enforces the mechanical parts; the rest is review.

## What this pack is

A set of skills for working with coding agents, distilled from one
engineer's daily practice. The pack is generic: a reader on any team, any stack, any harness
(Claude Code, Codex, Cursor, other Agent Skills hosts) can use every file as written.

## Layout

```
skills/<name>/SKILL.md                 one skill per folder; <name> == frontmatter name
skills/<name>/<asset>                  templates, scripts, references the skill links to (relative paths only)
```

The folder tree stays flat. Agent hosts discover `skills/<name>/SKILL.md` one level deep, and some
say outright that nested discovery is not supported, so a category is a frontmatter field, never a
folder.

**One job, one skill.** When part of a skill is another skill's job, link to that skill with a
relative path (`[classic-problem](../classic-problem/SKILL.md)`) and say what to take from it; never
restate its steps. Two copies drift apart, and the agent loads both. `check.mjs` fails when a skill
names another published skill without linking it, or links one that is not published.

## Frontmatter (Agent Skills spec)

```yaml
---
name: brand-logos            # == folder name; lowercase, digits, hyphens; ≤ 64 chars
description: "Use when … . <what it makes the agent do or produce>."   # ≤ 1024 chars, third person
license: MIT
compatibility: "Needs git and the gh CLI."   # optional; only when the skill needs a tool most hosts lack
metadata:
  category: visual           # see Categories below
  parent: repo-audit         # only for a skill another skill runs as a part; see Families below
  gives: "What it does for the reader, in one English sentence."
  zh: "同一句话的中文（不超过 40 字）"
---
```

- `description` is what an agent sees before it loads anything, so its first sentence says **when**
  to use it: "Use when …" for a procedure, "Apply when …" for a rule the agent follows while working.
- `gives` and `zh` are written for a person, not the agent: the first line under the skill's name on
  the site, in English and Chinese. Say what the reader gets, not when it fires; the description
  already carries the trigger.
- The description names the concrete situations it covers (the files, tasks or phrases that should
  trigger it) rather than leaning on adjectives. Skills tend to under-trigger; a longer list of real
  situations fixes that without hype. Say what it is not for when a near neighbour would also match.
- Only the keys above. No `disable-model-invocation`, no harness-specific keys.

## Families

A skill that runs other skills as its parts (for example an audit made of several dimension audits)
is a parent. Each part sets `metadata.parent: <parent name>`, keeps the parent's category, and works
on its own too. The parent links every part, and parts link the parent for anything it defines once
(a shared scale, a shared output shape). Families are one level deep. The catalog shows the parts
hanging under the parent, and installing the parent from its page installs the parts with it.

## Categories

The catalog lists skills under their category, in the order of `scripts/categories.mjs`, and
`skills.sh.json` groups them the same way (`node scripts/sync-manifests.mjs` regenerates it). Today:
`engineering` (building and changing code) and `visual` (interfaces, figures, anything a person looks
at). A new category is one entry in that file.

## Skill files

A skill is either a rule the agent keeps while working, or a procedure that produces one thing.

### A rule

Short, imperative, no story.

```markdown
# <Title>

<One sentence: the rule.>

- 3–6 bullets. Each is an action or a test the agent can apply, not a value statement.
- Name the failure it prevents when that isn't obvious. A bullet may carry half a sentence of why;
  the agent follows a reason better than a capitalised MUST.

<Optional: one "Not this:" line naming the tempting wrong move.>
```

Target 80–220 words; a table of examples may add to that. A rule that needs more is two rules or a procedure.

### A procedure

```markdown
# <Title>

<Two sentences: what it produces and when it is worth the cost.>

## Steps
1. …

## Output
<the exact shape of what is handed back>

## Pitfalls        (optional)
```

- Name artifacts by role, not by tool: "a static page the human can open", "the project's issue tracker",
  "the CI system". When a concrete tool helps, give it as an example ("for example `gh`"), never as a requirement.
- Where the skill writes files, the location is a parameter with a default under the current project or a
  temp folder, stated once at the top.
- Templates and scripts ship inside the skill folder and are referenced by relative path. Reference
  documents the agent reads on demand go under `references/`; scripts under `scripts/`.
- No eval files in the skill folder. Test prompts, when kept, live outside the published pack.

## Harness-neutral wording

Write for any agent host. Say "spawn a subagent", "ask the human in plain text", "a todo list",
"run a shell command". Do not name a vendor's tool API (`Task`, the host's own question, todo-list or subagent tool names).

## Voice

- English. Short declarative sentences. Lead with the rule.
- Second person to the agent ("you"), "the human" for the person it works for.
- No em dashes. No hype words. No emoji.

## Never include (checked by `scripts/check.mjs`, plus review)

- Absolute or home paths (`/Users/…`, `~/…` pointing at a personal machine), localhost ports of a personal setup.
- Names of people, employers, products, internal services, customers, repos other than public references.
- Email addresses, account or project IDs, UUIDs, commit SHAs, PR or ticket numbers from private work.
- Verbatim quotes from private conversations. Write the generic rule instead.
- Vendor-specific procedures that only make sense for one cloud or one product (an example is fine).

## Sources

Each skill is a generic rewrite of a practice its author actually uses. The provenance stays outside the repo.

Older drafts kept outside the published set used a different layout (one shared principles skill with
`kind`, `family` and `stage` fields). Converting one means moving it to `skills/<name>/SKILL.md` and
replacing those three fields with `category` and `license: MIT`.
