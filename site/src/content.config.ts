import { fileURLToPath } from 'node:url';
import { relative } from 'node:path';
import { defineCollection } from 'astro:content';
import type { Loader } from 'astro/loaders';
import { z } from 'astro/zod';
import { readFileSync } from 'node:fs';
import { join, extname } from 'node:path';
import { readSkills } from './lib/skills-source.mjs';
import { CATEGORY_IDS } from '../../scripts/categories.mjs';
import { rewriteRelativeLinks } from './lib/links.mjs';
import { assetUrl, rawUrl } from './lib/project.mjs';

/**
 * One entry per skill (../skills/<name>/SKILL.md), read in place. The schema mirrors AUTHORING.md,
 * so a malformed file fails the site build with the file and field named.
 */
const TEXT_EXT = new Set(['md', 'txt', 'html', 'css', 'js', 'mjs', 'ts', 'py', 'sh', 'json', 'yaml', 'yml', 'toml']);

function skillsLoader(): Loader {
  return {
    name: 'pack-skills',
    async load({ store, parseData, renderMarkdown, generateDigest, config, logger, watcher }) {
      const root = fileURLToPath(config.root);
      const dir = fileURLToPath(new URL('../skills/', config.root));
      const repo = fileURLToPath(new URL('../', config.root));

      async function sync() {
        const skills = readSkills(dir);
        store.clear();
        for (const s of skills) {
          if (s.frontmatter.name !== s.name) {
            throw new Error(`${s.file}: frontmatter name "${s.frontmatter.name}" must equal its folder name "${s.name}"`);
          }
          // Text files that ship with the skill, shown beside SKILL.md; Markdown ones are rendered.
          const files = [];
          for (const asset of s.assets) {
            const ext = extname(asset).slice(1).toLowerCase();
            const text = TEXT_EXT.has(ext) ? readFileSync(join(dir, s.dir, asset), 'utf8') : null;
            const html = text != null && ext === 'md' ? (await renderMarkdown(text.replace(/^---\r?\n[\s\S]*?\r?\n---\r?\n?/, ''))).html : null;
            files.push({ path: asset, text, html });
          }
          const data = await parseData({
            id: s.name,
            data: { ...s.frontmatter, title: s.title, dir: s.dir, path: relative(repo, s.file), assets: s.assets, files, source: s.raw },
            filePath: s.file,
          });
          const body = rewriteRelativeLinks(s.body, s.dir, { blob: assetUrl, raw: rawUrl }, s.assets);
          store.set({
            id: s.name,
            data,
            body,
            rendered: await renderMarkdown(body),
            digest: generateDigest(s.raw),
            filePath: relative(root, s.file),
          });
        }
        logger.info(`${skills.length} skills from ${relative(root, dir)}`);
      }

      await sync();
      // Dev server only: rebuild the collection when any SKILL.md or asset under skills/ changes.
      if (watcher) {
        watcher.add(dir);
        watcher.on('all', (_event, path) => {
          if (path.startsWith(dir)) sync().catch((e) => logger.error(String(e)));
        });
      }
    },
  };
}

const skillSchema = z.object({
  name: z.string().regex(/^[a-z0-9]+(-[a-z0-9]+)*$/).max(64),
  description: z.string().min(1).max(1024),
  license: z.string().optional(),
  metadata: z.object({
    category: z.enum(CATEGORY_IDS as [string, ...string[]]),
    /** Set on a skill that a parent skill runs as one of its parts; one level only. */
    parent: z.string().optional(),
    gives: z.string().min(1),
    zh: z.string().min(1),
  }),
  /** The skill's folder, relative to skills/. */
  dir: z.string(),
  /** The file relative to the repository root, for source links. */
  path: z.string(),
  /** Text of the body's first `# heading`, removed from the rendered body. */
  title: z.string(),
  /** Files in the skill folder other than SKILL.md, relative to it. */
  assets: z.array(z.string()),
  /** Those assets with their text (null for a binary file) and, for Markdown, rendered HTML. */
  files: z.array(z.object({ path: z.string(), text: z.string().nullable(), html: z.string().nullable() })),
  /** The file as written, served unchanged at /skills/<name>.md. */
  source: z.string(),
});

export const collections = {
  skills: defineCollection({ loader: skillsLoader(), schema: skillSchema }),
};
