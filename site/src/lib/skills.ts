// Page-side view of the skills collection: one place that sorts, groups and links skills.
import { getCollection, type CollectionEntry } from 'astro:content';
import { CATEGORIES } from '../../../scripts/categories.mjs';
import { splitDescription } from '../../../scripts/describe.mjs';

export type SkillEntry = CollectionEntry<'skills'>;
export type Category = (typeof CATEGORIES)[number];
export interface Skill {
  /** The folder name, which is also what the reader types: /name. */
  name: string;
  description: string;
  category: Category;
  /** The skill that runs this one as a part, if any. */
  parent?: string;
  /** The skills this one runs as parts, in the order the parent links them. */
  kids: string[];
  /** What it does for the reader, in English and Chinese (metadata.gives / metadata.zh). */
  gives: string;
  zh: string;
  /** The trigger sentence of the description, without "Apply when" / "Use when". */
  when: string;
  entry: SkillEntry;
}

const order = new Map(CATEGORIES.map((c, i) => [c.id, i]));

export async function getSkills(): Promise<Skill[]> {
  const entries = await getCollection('skills');
  // Parts are listed in the order the parent's own text links them, so the page and the skill agree.
  const kidsOf = (name: string) => {
    const text = entries.find((e) => e.id === name)?.data.source ?? '';
    const at = (id: string) => { const i = text.indexOf(`](../${id}/`); return i < 0 ? Infinity : i; };
    return entries.filter((e) => e.data.metadata.parent === name).map((e) => e.id).sort((a, b) => at(a) - at(b) || a.localeCompare(b, 'en'));
  };
  return entries
    .map((entry) => ({
      name: entry.id,
      description: entry.data.description,
      category: CATEGORIES.find((c) => c.id === entry.data.metadata.category)!,
      parent: entry.data.metadata.parent,
      kids: kidsOf(entry.id),
      gives: entry.data.metadata.gives,
      zh: entry.data.metadata.zh,
      when: splitDescription(entry.data.description).when,
      entry,
    }))
    .sort((a, b) => order.get(a.category.id)! - order.get(b.category.id)! || a.name.localeCompare(b.name, 'en'));
}

export interface Item { skill: Skill; kids: Skill[] }

/**
 * Skills under their category, in CATEGORIES order. A skill that another one runs is listed under its
 * parent, not on its own; a category with no published skill is left out.
 */
export function byCategory(skills: Skill[]): { category: Category; items: Item[] }[] {
  const named = new Map(skills.map((s) => [s.name, s]));
  return CATEGORIES.map((category) => ({
    category,
    items: skills
      .filter((s) => s.category.id === category.id && !(s.parent && named.has(s.parent)))
      .map((skill) => ({ skill, kids: skill.kids.map((k) => named.get(k)!).filter(Boolean) })),
  })).filter((g) => g.items.length);
}

/** Site-relative path with Astro's base prepended; works for any SITE_BASE. */
export function withBase(path: string): string {
  return import.meta.env.BASE_URL.replace(/\/$/, '') + path;
}

export const skillPath = (name: string) => withBase(`/skills/${name}/`);
