// @ts-check
import { readFileSync } from 'node:fs';
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

const plugin = JSON.parse(readFileSync(new URL('../plugin.json', import.meta.url), 'utf8'));

// SITE_BASE serves the build from a sub-path (a local preview, a project page); default is the root.
const base = process.env.SITE_BASE || '/';

export default defineConfig({
  site: plugin.homepage,
  base,
  // sitemap-index.xml for search engines; robots.txt points at it.
  integrations: [sitemap()],
  // Code in SKILL.md and in bundled scripts is highlighted with one light and one dark theme. Both
  // colours are emitted as variables (defaultColor: false); the stylesheet picks one by color-scheme.
  markdown: { shikiConfig: { themes: { light: 'github-light', dark: 'github-dark' }, defaultColor: false } },
});
