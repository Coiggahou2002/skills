# rory-skills

Skills for working with coding agents.

Docs and catalog: **https://skill.rorycai.cn** (English and 中文).

Every skill is a plain `SKILL.md` ([Agent Skills](https://agentskills.io) format), written for any agent
host. Agents load a skill by its description, so the right one is picked up without being named.

Each skill is its own folder and can be installed on its own. The catalog groups them by category
(for example Engineering, Visual communication); the category is a field in the skill's frontmatter,
not a folder, because agent hosts look for skills one level deep.

Skills keep startup context lean by loading sub-guides on demand: `repo-audit` bundles its twelve
dimension audits under `references/` (run one dimension alone or all twelve in parallel) without
adding twelve extra top-level skill entries.

## Install

**Claude Code** (whole pack as a plugin, or one skill through the [skills CLI](https://skills.sh)):

```
/plugin marketplace add Coiggahou2002/skills
/plugin install rory-skills@rory-skills
```

```
npx skills add Coiggahou2002/skills -a claude-code --skill <name>
```

**Codex, Antigravity, OpenCode** and other agents, through the [skills CLI](https://skills.sh):

```
npx skills add Coiggahou2002/skills -a codex          # or -a antigravity, -a opencode
```

**DeepSeek Harness** reads the project's `.agents/skills`:

```
npx skills add Coiggahou2002/skills -a universal
```

Add `--skill <name>` for one skill, `-g` to install for your
user instead of the project (not for DeepSeek Harness, which reads only the project folder this way).

## Layout

```
plugin.json                    source manifest (name, version, description)
.claude-plugin/, .cursor-plugin/  generated from plugin.json by scripts/sync-manifests.mjs
skills/<name>/SKILL.md         one skill per folder, plus any scripts or references it ships with
site/                          Astro catalog site, built from ../skills at build time
extras/                        older skills kept in this repo but not part of the plugin
scripts/categories.mjs         the categories the catalog groups skills by
scripts/check.mjs              format and privacy checks for every skill
```

## Contributing

Read [AUTHORING.md](./AUTHORING.md). Before a pull request:

```
node scripts/check.mjs
node scripts/sync-manifests.mjs --check
```

## License

[MIT](./LICENSE)
