// robots.txt: everything may be read; the sitemap lists every page.
import type { APIRoute } from 'astro';
import { withBase } from '../lib/skills';

export const GET: APIRoute = ({ site }) => {
  const sitemap = site ? new URL(withBase('/sitemap-index.xml'), site).href : withBase('/sitemap-index.xml');
  return new Response(`User-agent: *\nAllow: /\n\nSitemap: ${sitemap}\n`, { headers: { 'Content-Type': 'text/plain; charset=utf-8' } });
};
