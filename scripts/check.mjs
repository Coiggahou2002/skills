#!/usr/bin/env node
// Validates every skills/<name>/SKILL.md against AUTHORING.md, and scans the pack for private data.
// Usage: node scripts/check.mjs [--denylist <file>]
// Exit 1 on any error. Warnings print but do not fail.
//
// The private denylist (names, employers, internal codenames) is read from --denylist, $PACK_DENYLIST,
// or ~/.config/rory-skills/denylist.txt, and is never committed: listing those terms here would publish them.
import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs';
import { join, relative } from 'node:path';
import { homedir } from 'node:os';
import { readCatalog, ROOT, SKILLS } from './catalog.mjs';
import { CATEGORY_IDS } from './categories.mjs';

const CATEGORIES = new Set(CATEGORY_IDS);
const NAME_RE = /^[a-z0-9]+(-[a-z0-9]+)*$/;
const TEXT_EXT = /\.(md|html|css|js|mjs|py|sh|json|ya?ml|txt|svg|tsv)$/i;

// Generic leak patterns. Each is [label, regex, severity].
const PATTERNS = [
  ['home path', /\/Users\/[A-Za-z0-9._-]+|\/home\/[a-z][a-z0-9_-]+\//g, 'error'],
  ['email', /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, 'error'],
  ['uuid', /\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/gi, 'error'],
  ['long hex (sha / id)', /\b[0-9a-f]{12,64}\b/g, 'error'],
  ['personal localhost port', /\b(127\.0\.0\.1|localhost):(8765|8791|8931|8391)\b/g, 'error'],
  ['tool API name', /\b(AskUserQuestion|TodoWrite|subagent_type)\b/g, 'warn'],
  ['em dash', /\u2014/g, 'warn'],
];

const args = process.argv.slice(2);
const dlArg = args.indexOf('--denylist');
const denyPath = dlArg >= 0 ? args[dlArg + 1]
  : process.env.PACK_DENYLIST || join(homedir(), '.config/rory-skills/denylist.txt');

function loadDeny(path) {
  if (!existsSync(path)) return null;
  return readFileSync(path, 'utf8').split('\n').map(l => l.trim()).filter(l => l && !l.startsWith('#'))
    .map(l => l.startsWith('cs:')
      ? { term: l.slice(3), re: new RegExp(`\\b${l.slice(3).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\b`, 'g') }
      : { term: l, re: new RegExp(l.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi') });
}

function walk(dir) {
  return readdirSync(dir).flatMap(f => {
    const p = join(dir, f);
    if (f === 'node_modules' || f.startsWith('.')) return [];
    return statSync(p).isDirectory() ? walk(p) : [p];
  });
}

const errors = []; const warns = [];
const err = (f, msg) => errors.push(`${relative(ROOT, f)}: ${msg}`);
const warn = (f, msg) => warns.push(`${relative(ROOT, f)}: ${msg}`);

if (!existsSync(SKILLS)) { console.error('no skills/ folder'); process.exit(1); }
const skills = readCatalog();
const names = new Set(skills.map((s) => s.dir));

for (const { dir, file, fm } of skills) {
  if (!fm) { err(file, existsSync(file) ? 'missing frontmatter' : 'missing SKILL.md'); continue; }
  if (fm.name !== dir) err(file, `name "${fm.name}" != folder "${dir}"`);
  if (!NAME_RE.test(dir) || dir.length > 64) err(file, 'name must be lowercase-hyphen, <= 64 chars');
  if (!fm.description) err(file, 'missing description');
  else {
    if (fm.description.length > 1024) err(file, `description ${fm.description.length} chars > 1024`);
    if (!/^(Use|Apply) when/.test(fm.description)) err(file, 'description must start with the trigger: "Use when" or "Apply when"');
  }
  if (fm.license !== 'MIT') err(file, 'license must be MIT');
  if (!CATEGORIES.has(fm.metadata.category)) err(file, `metadata.category "${fm.metadata.category}" not in ${[...CATEGORIES]} (scripts/categories.mjs)`);
  // A skill another one runs as a part: the parent exists, shares its category, has no parent itself,
  // and links this part, so the family can be followed from the top.
  const parent = fm.metadata.parent;
  if (parent) {
    const p = skills.find((s) => s.dir === parent);
    if (!p?.fm) err(file, `metadata.parent "${parent}" is not a published skill`);
    else {
      if (p.fm.metadata.category !== fm.metadata.category) err(file, `category differs from its parent ${parent}`);
      if (p.fm.metadata.parent) err(file, `parent ${parent} has a parent itself; families are one level deep`);
      if (!readFileSync(p.file, 'utf8').includes(`](../${dir}/SKILL.md)`)) err(p.file, `does not link its part ../${dir}/SKILL.md`);
    }
  }
  if (!fm.metadata.gives) err(file, 'missing metadata.gives');
  if (!fm.metadata.zh) err(file, 'missing metadata.zh');
  // A skill may send the reader to another one. While entries are hand-picked the target may still be
  // an unpublished draft, so every such link must point at a published skill.
  const text = readFileSync(file, 'utf8');
  // One job, one skill: naming another published skill means linking to it, not restating it.
  for (const other of names) {
    if (other === dir) continue;
    const named = new RegExp(`(^|[^a-z0-9-])${other}([^a-z0-9-]|$)`).test(text.replace(/^---\n[\s\S]*?\n---\n/, ''));
    if (named && !text.includes(`](../${other}/`)) err(file, `names ${other} without linking ../${other}/SKILL.md`);
  }
  for (const m of text.matchAll(/\]\(\.\.\/([a-z0-9-]+)\/(SKILL\.md)?(#[^)]*)?\)/g)) {
    if (!names.has(m[1])) err(file, `links ../${m[1]}/, which is not published`);
  }
}

const deny = loadDeny(denyPath);
let HOMEPAGE_HOST = null;
try { HOMEPAGE_HOST = new URL(JSON.parse(readFileSync(join(ROOT, 'plugin.json'), 'utf8')).homepage).host; } catch {}
if (!deny) warns.push(`(private denylist not found at ${denyPath}; name scan skipped)`);
const scanRoots = [SKILLS, join(ROOT, 'README.md'), join(ROOT, 'AUTHORING.md')].filter(existsSync);
for (const f of scanRoots.flatMap(r => statSync(r).isDirectory() ? walk(r) : [r])) {
  if (!TEXT_EXT.test(f)) continue;
  const text = readFileSync(f, 'utf8');
  for (const [label, re, sev] of PATTERNS) {
    const hits = [...new Set(text.match(re) || [])];
    if (label === 'long hex (sha / id)' && /\.(css|svg|html)$/i.test(f)) continue;
    if (hits.length) (sev === 'error' ? err : warn)(f, `${label}: ${hits.slice(0, 5).join(', ')}`);
  }
  // The project's own public homepage host may contain a denylisted word (the owner's name); it is public by design.
  const scrubbed = HOMEPAGE_HOST ? text.split(HOMEPAGE_HOST).join('') : text;
  for (const d of deny || []) if (d.re.test(scrubbed)) { err(f, `private term: "${d.term}"`); d.re.lastIndex = 0; }
}

for (const w of warns) console.log('warn  ' + w);
for (const e of errors) console.log('ERROR ' + e);
console.log(`${skills.length} skills checked, ${errors.length} errors, ${warns.length} warnings`);
process.exit(errors.length ? 1 : 0);
