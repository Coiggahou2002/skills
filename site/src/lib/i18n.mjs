// Every interface string in both languages. Pages render both and CSS shows the reader's language
// (html[data-lang]), so one URL serves both and switching needs no reload. Skill text stays English.
export const S = {
  tagline: { en: 'Skills for coding agents, written as plain text your agent reads.', zh: '给 coding agent 用的技能，都是 agent 能直接读的纯文本。' },
  installAll: { en: 'Install all of them', zh: '一次装全部' },
  count: { en: (n) => `${n} skill${n === 1 ? '' : 's'}`, zh: (n) => `${n} 个技能` },
  back: { en: 'All skills', zh: '全部技能' },
  forYou: { en: 'For you', zh: '给你看的' },
  forAgent: { en: 'For your agent', zh: '给 agent 读的' },
  install: { en: 'Install', zh: '安装' },
  when: { en: 'Kicks in when', zh: '什么时候生效' },
  how: { en: (n) => `Works on its own when the situation matches, or type /${n}.`, zh: (n) => `情况匹配时自动用，也可以输入 /${n} 调用。` },
  otherAgents: { en: 'Other agents', zh: '其他 agent' },
  dshNote: { en: "Installs into this project's .agents/skills, which DeepSeek Harness reads.", zh: '装进当前项目的 .agents/skills，DeepSeek Harness 会从这里读。' },
  otherNote: { en: 'Asks which of your agents to install into.', zh: '会问你装进哪几个 agent。' },
  packNote: { en: 'Installs the whole pack.', zh: '会装上整个包。' },
  skillNote: { en: '', zh: '原文是英文，agent 读的就是这一份。' },
  runs: { en: (n) => `Runs these ${n} sub-skills`, zh: (n) => `会调度下面 ${n} 个子 skill` },
  runsShort: { en: (n) => `runs ${n}`, zh: (n) => `调度 ${n} 个` },
  partOf: { en: 'Part of', zh: '属于' },
  familyNote: { en: (n) => `Installs it with the ${n} skills it runs.`, zh: (n) => `连同它调度的 ${n} 个 skill 一起装。` },
  copy: { en: 'Copy', zh: '复制' },
  binary: { en: 'Binary file, not shown.', zh: '二进制文件，不显示。' },
};
