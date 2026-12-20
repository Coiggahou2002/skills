// Relative links in a SKILL.md point at files beside it in the repo. On the site those files do not
// exist, so before rendering: a link to another skill folder becomes a relative site link (it then
// works under any base and in every locale), and any other relative file becomes its GitHub URL.
const FENCE = /^\s*(`{3,}|~{3,})/;
const INLINE = /(!?)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(\s+"[^"]*")?\s*\)/g;
const REFDEF = /^(\s*\[[^\]]+\]:\s*)<?(\S+?)>?(\s.*)?$/;

const isRelative = (url) => !/^([a-z][a-z0-9+.-]*:|\/|#)/i.test(url);

/**
 * @param {string} body Markdown body of skills/<name>/SKILL.md
 * @param {string} name the skill folder
 * @param {{ blob: (name: string, path: string) => string, raw: (name: string, path: string) => string }} urls
 * @param {string[]} [shown] files of this skill that its page shows in a tab; a link to one opens that tab
 */
export function rewriteRelativeLinks(body, name, urls, shown = []) {
  const target = (url, image) => {
    if (!isRelative(url)) return url;
    const [path, hash = ''] = url.split('#');
    const other = path.match(/^\.\.\/([a-z0-9-]+)\/(SKILL\.md)?$/);
    if (other) return `../${other[1]}/${hash ? `#${hash}` : ''}`;
    const clean = path.replace(/^\.\//, '');
    if (!image && shown.includes(clean)) return `#file=${clean}`;
    return (image ? urls.raw : urls.blob)(name, clean) + (hash ? `#${hash}` : '');
  };
  let fence = null;
  return body
    .split('\n')
    .map((line) => {
      const open = line.match(FENCE);
      if (open) {
        if (!fence) fence = open[1][0];
        else if (open[1][0] === fence) fence = null;
        return line;
      }
      if (fence) return line;
      const def = line.match(REFDEF);
      if (def) return `${def[1]}${target(def[2], false)}${def[3] ?? ''}`;
      return line.replace(INLINE, (_m, bang, text, url, title = '') => `${bang}[${text}](${target(url, !!bang)}${title})`);
    })
    .join('\n');
}
