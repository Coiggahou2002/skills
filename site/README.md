# Site

The catalog site for the pack, plain Astro with no theme. It reads `../skills` at build time and copies
nothing, so a build always reflects the skills that exist.

```sh
cd site
npm ci
npm run build                                   # -> dist/
SITE_BASE=/some/sub/path/ npm run build         # serve from a sub-path
```

- `/`: what the pack is, how to install all of it, and one tile per skill.
- `/skills/<name>/`: left half for the reader (what it does, when it kicks in, install), right half for
  the agent (the skill file and every file that ships with it). Raw file at `/skills/<name>.md`;
  `llms.txt` lists them all.
- Every skill name renders through `src/components/SkillName.astro`, which draws the leading `/`.
- Both languages are in every page; `html[data-lang]` picks one, so there is one URL per skill. The
  skill text itself stays English. Interface strings live in `src/lib/i18n.mjs`.
- Fonts are self-hosted from npm (Albert Sans, JetBrains Mono), so nothing loads from a font CDN.
- A file whose frontmatter breaks AUTHORING.md (unknown `metadata.family`, missing `metadata.gives`
  or `metadata.zh`, `name` not equal to the folder) fails the build.

Versions are pinned for Node 22.23.2: `astro` 7.4.2 and later require Node 22.23.4 or newer. Raise
the pin together with Node.
