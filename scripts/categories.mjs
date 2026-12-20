// The categories a skill can declare in metadata.category: the folders of the catalog. The site lists
// skills under these headings in this order, and skills.sh.json groups them the same way. The repo
// itself stays flat (skills/<name>/SKILL.md) because harnesses discover skills one level deep.
export const CATEGORIES = [
  { id: 'engineering', en: 'Engineering', zh: '工程',
    blurbEn: 'Building and changing code.', blurbZh: '写代码、改代码。' },
  { id: 'visual', en: 'Visual communication', zh: '视觉传达',
    blurbEn: 'Interfaces, figures and anything a person looks at.', blurbZh: '界面、配图，一切给人看的东西。' },
];
export const CATEGORY_IDS = CATEGORIES.map((c) => c.id);
export const category = (id) => CATEGORIES.find((c) => c.id === id);
