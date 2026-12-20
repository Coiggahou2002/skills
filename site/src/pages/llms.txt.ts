// An llms.txt index: one line per skill pointing at its Markdown version, grouped by category.
import type { APIRoute } from 'astro';
import { pluginName, pitch, repoUrl } from '../lib/project.mjs';
import { getSkills, byCategory, withBase } from '../lib/skills';

export const GET: APIRoute = async ({ site }) => {
  const abs = (path: string) => (site ? new URL(withBase(path), site).href : withBase(path));
  const lines = [`# ${pluginName}`, '', `> ${pitch}`, '', `Source: ${repoUrl}`, ''];
  for (const { category, items } of byCategory(await getSkills())) {
    lines.push(`## ${category.en}`, '');
    for (const { skill: sk, kids } of items) {
      lines.push(`- [${sk.name}](${abs(`/skills/${sk.name}.md`)}): ${sk.description}`);
      for (const k of kids) lines.push(`  - [${k.name}](${abs(`/skills/${k.name}.md`)}): ${k.description}`);
    }
    lines.push('');
  }
  return new Response(lines.join('\n'), { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
