// The Markdown version of each skill page: the SKILL.md exactly as the pack ships it, for agents
// and for anyone who wants the source without the site around it.
import type { APIRoute } from 'astro';
import { getCollection } from 'astro:content';

export async function getStaticPaths() {
  const skills = await getCollection('skills');
  return skills.map((entry) => ({ params: { name: entry.id }, props: { source: entry.data.source } }));
}

export const GET: APIRoute = ({ props }) =>
  new Response(props.source, { headers: { 'Content-Type': 'text/markdown; charset=utf-8' } });
