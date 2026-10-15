const TK='slide-theme', R=document.documentElement;
function applyTheme(v){if(v)R.dataset.theme=v;else delete R.dataset.theme;}
function curTheme(){return R.dataset.theme||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');}
function toggleTheme(){const nx=curTheme()==='dark'?'light':'dark';applyTheme(nx);
  try{localStorage.setItem(TK,nx)}catch(e){}}
try{const sv=localStorage.getItem(TK);if(sv==='light'||sv==='dark')applyTheme(sv)}catch(e){}
document.getElementById('th').onclick=toggleTheme;
const S=[...document.querySelectorAll('.slide')];let i=0;
const bar=document.getElementById('bar'),pg=document.getElementById('pg');

/* ---- eyebrow 自动补进度(判据 1)--------------------------------------------
   CMU 的 eyebrow 写成 `03 · CAPABILITY 1 / 6` —— 后半截是「同一个版式的第几页」。
   手写它必然会漏改(插一页就全错),所以这里按「连续出现同一段 kicker 文案」自动补。
   想关掉某一页就给它 data-noseq。 */
(function seqKickers(){
  const key=s=>{const k=s.querySelector('.kicker,.eyebrow');
    return k&&!s.hasAttribute('data-noseq')?k.textContent.trim():null;};
  let a=0;
  while(a<S.length){
    const k=key(S[a]); if(k===null){a++;continue;}
    let b=a; while(b+1<S.length&&key(S[b+1])===k)b++;
    const n=b-a+1;
    if(n>1)for(let j=a;j<=b;j++){
      const el=S[j].querySelector('.kicker,.eyebrow');
      el.insertAdjacentHTML('beforeend',' <span class="seq">· '+(j-a+1)+' / '+n+'</span>');}
    a=b+1;
  }
})();

function natH(s){
  // 内容的「自然高度」,单位是元素自身(未被 zoom 缩放)的 CSS px。
  // 四个坑,都踩过:
  //  1) 不能用 scrollHeight —— 它永远 >= clientHeight,内容偏短时恒等于它,读不出剩余空间。
  //  2) 不能量首尾子元素的间距 —— .spacer 是 flex:1 会自己撑满,把测量骗回满屏。
  //  3) 不能只用 offsetHeight —— **SVG 元素没有这个属性**(那是 HTMLElement 的),
  //     undefined + number = NaN,于是每一张带图的页都被钉在缩放下限(实测 14/43 页)。
  //     SVG 要走 getBoundingClientRect(),但它返回的是被 zoom 缩放后的值,得除回去。
  //  4) (2026-09-19 新增)必须跳过 position:absolute 的子元素 —— .cite / 页码不占流,
  //     把它们的高度加进来会让每一页都虚高 ~30px,airy 页就永远留不出底部空白。
  const cs=getComputedStyle(s);
  const k=parseFloat(s.style.getPropertyValue('--k'))||1;
  let h=parseFloat(cs.paddingTop)+parseFloat(cs.paddingBottom);
  for(const c of s.children){
    const m=getComputedStyle(c);
    if(m.position==='absolute'||m.position==='fixed')continue;
    if(c.classList.contains('spacer')){
      h += parseFloat(m.minHeight)||0; continue; }
    const own = c.offsetHeight || c.getBoundingClientRect().height/k;
    h += own + parseFloat(m.marginTop) + parseFloat(m.marginBottom);
  }
  return Number.isFinite(h) ? h : s.scrollHeight;
}
function tooWide(s){
  // 放大会让可用宽度变窄,pre / table / svg 会开始横向溢出(pre 有 overflow-x:auto,
  // 表现是代码被切掉右半边)。所以放大必须同时受宽度约束,不能只看高度。
  // 不要把 <svg> 算进来:SVG 有 viewBox,会等比缩放,永远不会被裁切。
  // 2026-09-29:原来是 `+2` 容差,结果 1-2px 的溢出被放过,而 pre 的 overflow-x:auto 只要超 1px
  // 就会画出一条横向滚动条 —— 他截图指出「不要做成 wrap/滚动的方式」时三份 deck 里有 12 处。零容差。
  for(const el of s.querySelectorAll('pre,table,.stack,.cols,.pipe,.grid,.pair'))
    if(el.scrollWidth>el.clientWidth) return true;
  return false;
}

/* ---- 字号天花板 -------------------------------------------------------------
   他的验收口径是「正文实测落在 24-30px」,不是某个缩放系数(SKILL.md 那条:
   「低于 24 他说小,高于 32 他说老人机」)。所以放大不再一路顶到 HI,而是顶到
   「正文刚好到天花板」为止,剩下的高度就是底部留白。

   两档天花板 = 他选的「留白按页切换」:
     普通页(默认)   MAX_BODY 30px —— 先填满,但不许把字撑到老人机那一档。
     .airy(图/卡片页) TARGET_BODY 26px —— 更早停手,底部明确留白,CMU 的呼吸感。
   内容太密、连天花板都够不着时,以「装得下」为准,字自然会小一点。 */
const MAX_BODY = 30, TARGET_BODY = 26;
const LO=0.7, HI=1.45;
function baseBody(s){
  // 在 k=1 下量一个正文元素的字号。querySelector 按文档顺序返回,所以要分档探,
  // 不能把所有选择器塞进一次调用 —— 否则封面会拿 .lead 当正文。
  // .plabel 是代码块上面那行小标签,不是正文 —— 拿它当基准会把天花板算高一档。
  for(const sel of ['.body','li','.gcard p','.lead','p:not(.plabel)']){
    const el=s.querySelector(sel); if(!el) continue;
    const f=parseFloat(getComputedStyle(el).fontSize);
    if(Number.isFinite(f)&&f>0) return f;
  }
  return 0;
}

function fit(s){
  // 双向自适应:内容超出就缩小,内容不足就放大。只缩不放会让竖屏/窄面板上的
  // 页面只占半屏 —— 那是 2026-09-08 的实际投诉。
  //
  // 2026-09-19 改:放大到「装得下」和「字号天花板」两个约束里更紧的那一个为止。
  //   普通页(默认)   : 天花板 30px —— 先尽量填满,但不许把字撑成老人机。
  //   .airy / 图卡页 : 天花板 26px —— 更早停手,底部留白,CMU 的呼吸感。
  // 2026-09-08 那次「只占半页」的真正病因是字太小,不是有空白 —— 所以这两档
  // 都先保证字号,剩下的高度才拿去填。
  s.style.removeProperty('--k'); delete s.dataset.k; delete s.dataset.mode;
  if(s.clientHeight<=100) return;
  const fits=k=>{ s.style.setProperty('--k', k.toFixed(4));
                  return !tooWide(s) && natH(s) <= s.clientHeight-2; };
  let k=LO;
  if(fits(HI)) k=HI;
  else if(fits(LO)){ let lo=LO, hi=HI;
    // 二分而不是迭代乘法:放大会让可用宽度变窄 → 换行变多 → 高度反弹,
    // 乘法迭代一撞宽度上限就得回退,落点更差(实测把几页从 0.9 打回 0.5)。
    for(let n=0;n<8;n++){ const mid=(lo+hi)/2; if(fits(mid)) lo=mid; else hi=mid; }
    k=lo; }
  const airy=s.classList.contains('airy');
  if(k>1){
    s.style.setProperty('--k','1');
    const base=baseBody(s);
    if(base>0){
      const ceil=(airy?TARGET_BODY:MAX_BODY)/base;
      if(ceil<k){ k=Math.max(LO,ceil); s.dataset.mode=airy?'airy':'capped'; }
    }
  }
  // 放大方向上 natH() 偏乐观:zoom 会把每个子元素 offsetHeight 的整数舍入放大 k 倍,
  // 文本还会因可用宽度变化重新回流,于是二分选中的 k 有时真的溢出几到二十像素。
  // 这里用 scrollHeight 兜底 —— 它测不出「还剩多少空间」(见 natH 的坑 1),
  // 但能可靠地测出「是否溢出」,正好是此处需要的判据。
  if(k>1){
    s.style.setProperty('--k', k.toFixed(4));
    let guard=0;
    while(s.scrollHeight>s.clientHeight+1 && k>LO && guard++<16){
      k=Math.max(LO, k-0.04); s.style.setProperty('--k', k.toFixed(4)); }
  }
  if(Math.abs(k-1)>0.005){ s.style.setProperty('--k', k.toFixed(4)); s.dataset.k=k.toFixed(4); }
  else { s.style.removeProperty('--k'); delete s.dataset.k; }
}
function go(k){i=Math.max(0,Math.min(S.length-1,k));
  S.forEach((s,j)=>s.classList.toggle('on',j===i));
  fit(S[i]);
  bar.style.width=((i+1)/S.length*100)+'%';
  pg.textContent=(i+1)+' / '+S.length;
  S[i].scrollTop=0;
  location.hash=i?('#'+(i+1)):'';}
addEventListener('keydown',e=>{
  if(['ArrowRight','PageDown',' ','n','j'].includes(e.key)){e.preventDefault();go(i+1)}
  else if(['ArrowLeft','PageUp','p','k'].includes(e.key)){e.preventDefault();go(i-1)}
  else if(e.key==='Home')go(0); else if(e.key==='End')go(S.length-1);
  else if(e.key==='t'||e.key==='T')toggleTheme();});
document.getElementById('n').onclick=()=>go(i+1);
document.getElementById('p').onclick=()=>go(i-1);
let x0=null;
addEventListener('touchstart',e=>x0=e.touches[0].clientX,{passive:true});
addEventListener('touchend',e=>{if(x0===null)return;const d=e.changedTouches[0].clientX-x0;
  if(Math.abs(d)>55)go(i+(d<0?1:-1));x0=null},{passive:true});
const tot=document.getElementById('tot'); if(tot)tot.textContent=S.length;
const ttl=document.getElementById('ttl'); if(ttl)ttl.textContent=document.title;
// ---- 代码着色 -------------------------------------------------------------
// 四类:注释 / 字符串 / 数字 / 关键字。故意不引 Prism 或 highlight.js ——
// ① 硬约束是单文件零 CDN,它们只能整份内联进每个 deck;
// ② deck 里的代码是伪代码(`for i in MASK 位置`),正规语法解析器会给噪声。
// 在首次 fit() 之前跑,免得 span 改了行宽又要重算。
(function highlight(){
  // 2026-09-29 扩到 C / Rust / Go / JS / shell / JSON:原版只认 Python 的 # 注释、关键字和正文同色,
  // 他看 C 代码页说「这些地方代码没高亮」。配色取 GitHub light/dark 的那一套。
  const KW=/^(for|in|if|elif|else|while|do|return|def|class|import|from|not|and|or|None|True|False|break|continue|lambda|with|as|try|except|pass|yield|await|async|assert|del|global|is|raise|static|struct|union|enum|const|int|unsigned|signed|long|short|char|void|bool|float|double|switch|case|default|goto|sizeof|typedef|extern|inline|volatile|fn|let|mut|pub|match|impl|use|mod|trait|where|loop|move|ref|self|Self|crate|super|func|var|package|type|go|defer|chan|map|range|function|new|this|true|false|null|nil|export|then|fi|esac|done)$/;
  const RE=/(\/\/[^\n]*|\/\*[\s\S]*?\*\/|(?:^|(?<=\s))#(?!include\b|define\b|if\b|endif\b)[^\n]*)|("(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*')|(\b0x[0-9a-fA-F]+\b|\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z_0-9]*)(?=\s*\()|([A-Za-z_][A-Za-z_0-9]*)/gm;
  const esc=t=>t.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  document.querySelectorAll('pre').forEach(pre=>{
    if(pre.dataset.nohl!==undefined)return;
    const src=pre.textContent; let out='',last=0,m;
    RE.lastIndex=0;
    while((m=RE.exec(src))){
      let cls=null;
      if(m[1])cls='c-cm'; else if(m[2])cls='c-st'; else if(m[3])cls='c-nu';
      else if(m[4])cls=KW.test(m[4])?'c-kw':'c-fn';
      else if(m[5])cls=KW.test(m[5])?'c-kw':(/^[A-Z][A-Z0-9_]{2,}$/.test(m[5])?'c-ct':null);
      if(!cls)continue;
      out+=esc(src.slice(last,m.index))+'<span class="'+cls+'">'+esc(m[0])+'</span>';
      last=m.index+m[0].length;
    }
    pre.innerHTML=out+esc(src.slice(last));
  });
})();
go(location.hash?parseInt(location.hash.slice(1))-1||0:0);
addEventListener('resize',()=>fit(S[i]));
// 主题切换会改字号相关的渲染,重算一次
const _tt=toggleTheme; toggleTheme=function(){_tt();requestAnimationFrame(()=>fit(S[i]))};
document.getElementById('th').onclick=toggleTheme;
