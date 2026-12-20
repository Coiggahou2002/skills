// llms-full.txt: every SKILL.md in one file, in the order llms.txt lists them, so an agent can read
// the whole pack with one request.
import type { APIRoute } from 'astro';
import { pluginName, pitch, repoUrl } from '../lib/project.mjs';
import { getSkills, byCategory } from '../lib/skills';

export const GET: APIRoute = async () => {
  const parts = [`# ${pluginName}\n\n> ${pitch}\n\nSource: ${repoUrl}`];
  for (const { items } of byCategory(await getSkills()))
    for (const { skill, kids } of items)
      for (const s of [skill, ...kids]) parts.push(`<!-- skills/${s.name}/SKILL.md -->\n${s.entry.data.source.trim()}`);
  return new Response(parts.join('\n\n---\n\n') + '\n', { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
