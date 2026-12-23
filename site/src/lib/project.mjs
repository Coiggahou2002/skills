// Facts about the pack that the site repeats, read from the pack's own manifests so a rename
// changes one file. JSON imports are resolved by Vite at build time.
import plugin from '../../../plugin.json';
import marketplace from '../../../.claude-plugin/marketplace.json';

export const pluginName = plugin.name;
/** What the site calls the pack; the plugin and install commands keep pluginName. */
export const siteName = 'rstack';
export const pitch = plugin.description;
export const repoUrl = plugin.repository.replace(/\/$/, '');
/** owner/repo, as the install commands take it. */
export const repoSlug = new URL(repoUrl).pathname.replace(/^\/|\.git$/g, '');
export const marketplaceName = marketplace.name;
export const branch = 'main';

/** `dir` is a folder relative to skills/, as the content loader stores it. */
export const assetUrl = (dir, asset) => `${repoUrl}/blob/${branch}/skills/${dir}/${asset}`;
export const rawUrl = (dir, asset) => `https://raw.githubusercontent.com/${repoSlug}/${branch}/skills/${dir}/${asset}`;

/**
 * Install commands per harness, each checked against the harness's own docs (2026-12). `skills` are the
 * names to pass to --skill (a skill and the skills it runs), or undefined for the whole pack. Claude
 * Code installs the whole pack as a plugin, but named skills through the skills CLI (skills.sh) like the
 * others: a plugin cannot install one skill, and it renames /<skill> to /<plugin>:<skill>. The CLI's
 * agent id picks the folder that harness reads; without one it writes .agents/skills. DeepSeek Harness
 * has no id there, but it reads the project's .agents/skills, which is where `universal` writes.
 */
export function harnesses(skills) {
  const one = skills?.length ? ` --skill ${skills.join(' ')}` : '';
  const cli = (agent) => `npx skills add ${repoSlug}${agent ? ` -a ${agent}` : ''}${one}`;
  return [
    { id: 'claude-code', label: 'Claude Code', logo: 'claude-code.svg',
      ...(one
        ? { cmd: cli('claude-code'), pack: false }
        : { cmd: `/plugin marketplace add ${repoSlug}\n/plugin install ${pluginName}@${marketplaceName}`, pack: true }) },
    { id: 'codex', label: 'Codex', logo: 'codex.svg', cmd: cli('codex') },
    { id: 'antigravity', label: 'Antigravity', logo: 'antigravity.svg', cmd: cli('antigravity') },
    { id: 'deepseek-harness', label: 'DeepSeek Harness', logo: 'deepseek-harness.svg', mono: true, cmd: cli('universal'), note: 'dsh' },
    { id: 'opencode', label: 'OpenCode', logo: 'opencode.svg', mono: true, cmd: cli('opencode') },
    { id: 'other', label: null, logo: null, cmd: cli(null), note: 'other' },
  ];
}
