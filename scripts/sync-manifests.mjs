#!/usr/bin/env node
// plugin.json is the one source manifest. This script writes its byte copy to .claude-plugin/plugin.json
// (Claude Code reads the version from there; Codex rejects symlinks, so it must be a real file) and keeps
// the name and description in both marketplace files in step. It also writes skills.sh.json from the
// skills' own frontmatter.
// Usage: node scripts/sync-manifests.mjs          write
//        node scripts/sync-manifests.mjs --check  exit 1 if anything is out of date
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { readCatalog } from './catalog.mjs';
import { CATEGORIES, category } from './categories.mjs';

const ROOT = new URL('..', import.meta.url).pathname;
const check = process.argv.includes('--check');
const src = readFileSync(join(ROOT, 'plugin.json'), 'utf8');
const plugin = JSON.parse(src);

const market = JSON.stringify({
  name: plugin.name,
  owner: plugin.author,
  metadata: { description: plugin.description },
  plugins: [{ name: plugin.name, source: './', description: plugin.description }],
}, null, 2) + '\n';

// skills.sh.json groups the catalog on skills.sh by metadata.category, in CATEGORIES order, so adding a
// skill never means editing a list here.
const skills = readCatalog().filter((s) => s.fm);
for (const s of skills) if (!category(s.fm.metadata.category)) throw new Error(`${s.dir}: unknown metadata.category "${s.fm.metadata.category}"`);
const skillsSh = JSON.stringify({
  $schema: 'https://skills.sh/schemas/skills.sh.schema.json',
  notGrouped: 'bottom',
  groupings: CATEGORIES.map((c) => ({ title: c.en, description: c.blurbEn,
    skills: skills.filter((s) => s.fm.metadata.category === c.id).map((s) => s.dir) }))
    .filter((g) => g.skills.length),
}, null, 2) + '\n';

const targets = {
  '.claude-plugin/plugin.json': src,
  '.claude-plugin/marketplace.json': market,
  '.cursor-plugin/marketplace.json': market,
  'skills.sh.json': skillsSh,
};

let drift = 0;
for (const [rel, want] of Object.entries(targets)) {
  const p = join(ROOT, rel);
  const have = existsSync(p) ? readFileSync(p, 'utf8') : null;
  if (have === want) continue;
  if (check) { console.log(`out of date: ${rel}`); drift++; }
  else { writeFileSync(p, want); console.log(`wrote ${rel}`); }
}
if (check && drift) { console.log('run: node scripts/sync-manifests.mjs'); process.exit(1); }
