// Reads the pack's catalog for the repo scripts: every skills/<name>/SKILL.md. Plain Node with no
// dependencies, so the checks run before anything is installed. The site has its own reader
// (site/src/lib/skills-source.mjs) because it also needs titles, bodies and bundled files.
import { readFileSync, readdirSync, existsSync, statSync } from 'node:fs';
import { join } from 'node:path';

export const ROOT = new URL('..', import.meta.url).pathname;
export const SKILLS = join(ROOT, 'skills');

/** Minimal frontmatter reader: top-level `key: value` lines and one level under `metadata:`. */
export function frontmatter(text) {
  const m = text.match(/^---\n([\s\S]*?)\n---\n/);
  if (!m) return null;
  const fm = { metadata: {} };
  let inMeta = false;
  for (const line of m[1].split('\n')) {
    if (/^metadata:\s*$/.test(line)) { inMeta = true; continue; }
    const kv = line.match(/^(\s*)([A-Za-z0-9_-]+):\s*(.*)$/);
    if (!kv) continue;
    const val = kv[3].replace(/^["']|["']$/g, '');
    if (kv[1] && inMeta) fm.metadata[kv[2]] = val;
    else { inMeta = false; fm[kv[2]] = val; }
  }
  return fm;
}

/**
 * @returns {{ dir: string, file: string, fm: ReturnType<typeof frontmatter> | null }[]}
 *   One entry per folder under skills/; fm is null when SKILL.md is missing.
 */
export function readCatalog() {
  const skills = [];
  for (const dir of readdirSync(SKILLS).sort()) {
    const p = join(SKILLS, dir);
    if (!statSync(p).isDirectory()) continue;
    const file = join(p, 'SKILL.md');
    skills.push({ dir, file, fm: existsSync(file) ? frontmatter(readFileSync(file, 'utf8')) : null });
  }
  return skills;
}
