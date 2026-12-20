// Splits a description into its trigger ("when") and its instruction ("what"). AUTHORING.md makes
// every description start with the trigger sentence ("Use when …." or "Apply when …."). The split
// is at the first sentence end outside brackets and quotes; a description with one sentence is all
// trigger. The site shows the trigger as "Kicks in when".
export function splitDescription(description) {
  let depth = 0;
  let quote = null;
  let end = -1;
  for (let i = 0; i < description.length; i++) {
    const c = description[i];
    if (quote) {
      if (c === quote) quote = null;
      continue;
    }
    if (c === '"' || c === '\u201c') quote = c === '"' ? '"' : '\u201d';
    else if (c === '(' || c === '[') depth++;
    else if ((c === ')' || c === ']') && depth > 0) depth--;
    else if (c === '.' && depth === 0 && /^\s+[A-Z]/.test(description.slice(i + 1))) {
      end = i;
      break;
    }
  }
  const first = end < 0 ? description : description.slice(0, end);
  const what = end < 0 ? '' : description.slice(end + 1).trim();
  const when = first
    .replace(/^(Apply|Use)\s+(when|whenever)\s+/i, (_m, _v, w) => (w.toLowerCase() === 'whenever' ? 'Whenever ' : ''))
    .replace(/\.$/, '')
    .trim();
  return { when: when.charAt(0).toUpperCase() + when.slice(1), what };
}
