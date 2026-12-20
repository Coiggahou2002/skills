// Reads the pack straight from ../skills: every skills/<name>/SKILL.md. Nothing is copied into the
// site; the content loader calls readSkills() at build time, so the next build reflects whatever files
// exist then. Plain Node so the repo scripts could share it.
import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { parse as parseYaml } from 'yaml';

const FRONTMATTER = /^---\r?\n([\s\S]*?)\r?\n---\r?\n?/;

/** First level-1 ATX heading outside fenced code. Returns its text and line index, or null. */
function firstH1(lines) {
  let fence = null;
  for (let i = 0; i < lines.length; i++) {
    const open = lines[i].match(/^\s*(`{3,}|~{3,})/);
    if (open) {
      if (!fence) fence = open[1][0];
      else if (open[1][0] === fence) fence = null;
      continue;
    }
    if (fence) continue;
    const h = lines[i].match(/^#\s+(.+?)\s*#*\s*$/);
    if (h) return { text: h[1], index: i };
  }
  return null;
}

function listAssets(dir) {
  const out = [];
  const walk = (d) => {
    for (const f of readdirSync(d).sort()) {
      if (f.startsWith('.')) continue;
      const p = join(d, f);
      if (statSync(p).isDirectory()) walk(p);
      else if (p !== join(dir, 'SKILL.md')) out.push(relative(dir, p).split(sep).join('/'));
    }
  };
  walk(dir);
  return out;
}

function readEntry(file, name, dir, assets) {
  const raw = readFileSync(file, 'utf8');
  const m = raw.match(FRONTMATTER);
  if (!m) throw new Error(`${file}: missing YAML frontmatter`);
  const frontmatter = parseYaml(m[1]) ?? {};
  const lines = raw.slice(m[0].length).split(/\r?\n/);
  const h1 = firstH1(lines);
  if (h1) lines.splice(h1.index, 1);
  return {
    name,
    dir,
    file,
    raw,
    frontmatter,
    title: h1 ? h1.text : name,
    body: lines.join('\n').replace(/^\s*\n/, ''),
    assets,
  };
}

/**
 * @param {string} skillsDir absolute path of the pack's skills/ folder
 * @returns {{ name: string, dir: string, file: string, raw: string, frontmatter: Record<string, any>,
 *   title: string, body: string, assets: string[] }[]}
 *   One entry per skill folder. `dir` is the folder relative to skills/, `body` is the Markdown after
 *   the frontmatter with the title heading removed, since the page template renders the title itself.
 */
export function readSkills(skillsDir) {
  if (!existsSync(skillsDir)) return [];
  const out = [];
  for (const name of readdirSync(skillsDir).sort()) {
    const dir = join(skillsDir, name);
    const file = join(dir, 'SKILL.md');
    // A folder another author has created but not yet filled is skipped, not an error.
    if (!statSync(dir).isDirectory() || !existsSync(file)) continue;
    out.push(readEntry(file, name, name, listAssets(dir)));
  }
  return out;
}
