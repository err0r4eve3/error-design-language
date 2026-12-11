#!/usr/bin/env node
// EDL 渲染后检查（R01-R10）。需要 Playwright（playwright 或 playwright-core）。
// 用法: node ui_render_check.mjs [--json] [--viewports 320x640,390x844,...] <URL 或本地文件路径>
// 输出: 每条一行 `<E|W> <规则号> <选择器@视口宽>  <问题>。<改法>`，末行汇总。
// 退出码: 有 E 为 1；只有 W 为 0；无法检查为 2。
import { createRequire } from 'node:module';
import { execSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const args = process.argv.slice(2);
const asJson = args.includes('--json');
let vpArg = '320x640,390x844,768x1024,1024x768,1440x900';
const rest = [];
for (let i = 0; i < args.length; i++) {
  if (args[i] === '--json') continue;
  if (args[i] === '--viewports') { vpArg = args[++i] || vpArg; continue; }
  rest.push(args[i]);
}
const notAuditable = (why) => { console.log(`NOT AUDITABLE: ${why}`); process.exit(2); };
if (!rest.length) notAuditable('未给出 URL。用法: node ui_render_check.mjs [--json] [--viewports 320x640,...] <URL>');
let target = rest[0];
if (!/^[a-z][a-z0-9+.-]*:\/\//i.test(target)) {
  if (!existsSync(target)) notAuditable(`找不到文件 ${target}`);
  target = pathToFileURL(resolve(target)).href;
}
const viewports = vpArg.split(',').map((s) => {
  const m = s.trim().match(/^(\d+)x(\d+)$/);
  if (!m) notAuditable(`视口格式错误: ${s}（应为 390x844）`);
  return { width: +m[1], height: +m[2] };
});

async function loadPlaywright() {
  for (const name of ['playwright', 'playwright-core']) {
    try { return await import(name); } catch {}
  }
  // ESM 不读 NODE_PATH，补查全局 node_modules 和 PLAYWRIGHT_MODULE。
  const roots = [];
  if (process.env.PLAYWRIGHT_MODULE) roots.push(process.env.PLAYWRIGHT_MODULE);
  try { const g = execSync('npm root -g', { stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); roots.push(`${g}/playwright`, `${g}/playwright-core`); } catch {}
  const req = createRequire(import.meta.url);
  for (const r of roots) {
    try { return req(r); } catch {}
  }
  return null;
}

const pw = await loadPlaywright();
if (!pw) notAuditable('缺 playwright');
const chromium = (pw.chromium || pw.default?.chromium);
if (!chromium) notAuditable('缺 playwright（找不到 chromium 入口）');

// ---------------------------------------------------------------- 页内检查
function pageCheck({ vw, vh }) {
  const out = [];
  const add = (sev, rule, el, problem, fix) => out.push({ severity: sev, rule, selector: typeof el === 'string' ? el : sel(el), viewport: vw, problem, fix });
  const cs = (e) => getComputedStyle(e);

  function sel(el) {
    if (!el || el.nodeType !== 1) return 'html';
    if (el === document.documentElement) return 'html';
    const parts = [];
    let e = el;
    while (e && e.nodeType === 1 && e !== document.documentElement && parts.length < 3) {
      let s = e.tagName.toLowerCase();
      if (e.id) { parts.unshift(`${s}#${CSS.escape(e.id)}`); break; }
      const cls = [...e.classList].slice(0, 2).map((c) => '.' + CSS.escape(c)).join('');
      s += cls;
      if (!cls && e.parentElement) {
        const sib = [...e.parentElement.children].filter((x) => x.tagName === e.tagName);
        if (sib.length > 1) s += `:nth-of-type(${sib.indexOf(e) + 1})`;
      }
      parts.unshift(s);
      e = e.parentElement;
    }
    return parts.join(' > ') || 'html';
  }
  const depth = (e) => { let d = 0; while (e.parentElement) { d++; e = e.parentElement; } return d; };

  function visible(e) {
    if (e.closest('svg') && e.tagName.toLowerCase() !== 'svg') return false;
    const s = cs(e);
    if (s.display === 'none' || s.visibility === 'hidden' || s.visibility === 'collapse') return false;
    if (parseFloat(s.opacity) === 0) return false;
    const r = e.getBoundingClientRect();
    if (r.width <= 2 && r.height <= 2) return false; // sr-only
    if (r.right <= 0 || r.bottom <= 0) return false; // 屏外的跳转链接
    for (let p = e; p && p !== document.documentElement; p = p.parentElement) {
      const ps = cs(p);
      if (ps.display === 'none' || ps.visibility === 'hidden' || parseFloat(ps.opacity) === 0) return false;
    }
    return true;
  }
  const hasOwnText = (e) => [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
  const skipTags = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'OPTION', 'TEMPLATE', 'HEAD', 'TITLE', 'META', 'LINK']);
  const all = [...document.querySelectorAll('body, body *')].filter((e) => !skipTags.has(e.tagName));

  // 受控滚动祖先
  const scrollerAnc = (e) => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const o = cs(p).overflowX; if (o === 'auto' || o === 'scroll') return p; } return null; };
  const clippedAnc = (e) => { for (let p = e.parentElement; p && p !== document.body && p !== document.documentElement; p = p.parentElement) { const o = cs(p).overflowX; if (['auto', 'scroll', 'hidden', 'clip'].includes(o)) return p; } return null; };

  // R01
  const de = document.documentElement;
  if (de.scrollWidth > de.clientWidth + 1) {
    const off = all.filter((e) => {
      const r = e.getBoundingClientRect();
      return r.width > 0 && r.right > window.innerWidth + 1 && !scrollerAnc(e) && !clippedAnc(e) && cs(e).position !== 'fixed';
    }).sort((a, b) => depth(b) - depth(a)).slice(0, 5);
    const names = off.map((e) => `${sel(e)}(右边界 ${Math.round(e.getBoundingClientRect().right)}px)`).join('；');
    add('E', 'R01', 'html', `页面横向溢出（scrollWidth ${de.scrollWidth} > clientWidth ${de.clientWidth}）${names ? '；最深的溢出元素：' + names : '；未定位到具体元素'}`, '给溢出元素加 min-width: 0、max-width: 100% 或换行；确需横滚的表格和代码放进 overflow-x: auto 的容器');
  }

  // R02
  for (const e of all) {
    if (!visible(e) || e === document.body) continue;
    const s = cs(e);
    if (s.overflowX !== 'hidden' && s.overflow !== 'hidden') continue;
    if (e.scrollWidth <= e.clientWidth + 1) continue;
    if (s.textOverflow === 'ellipsis' || e.hasAttribute('title')) continue;
    if (!hasOwnText(e) && e.children.length) continue;
    if (!e.textContent.trim()) continue;
    add('W', 'R02', e, `文字被裁（scrollWidth ${e.scrollWidth} > clientWidth ${e.clientWidth}），没有省略号也没有 title`, '加 text-overflow: ellipsis 并在 title 放全文，或允许换行');
  }

  // R03
  const interactiveSel = 'a, button, input, select, textarea, [role=button], [tabindex]';
  const cands = [];
  for (const e of all) {
    if (!visible(e)) continue;
    const inter = e.matches(interactiveSel);
    if (!inter && !hasOwnText(e)) continue;
    let rects = [];
    if (hasOwnText(e) && !inter) {
      const rg = document.createRange();
      for (const n of e.childNodes) if (n.nodeType === 3 && n.textContent.trim()) { rg.selectNodeContents(n); rects.push(...[...rg.getClientRects()]); }
    } else rects = [e.getBoundingClientRect()];
    rects = rects.filter((r) => r.width > 0 && r.height > 0);
    if (!rects.length) continue;
    const st = cs(e);
    const area = e.getBoundingClientRect().width * e.getBoundingClientRect().height;
    const badge = st.position === 'absolute' && area < 32 * 32;
    let root = null;
    for (let p = e; p && p !== document.documentElement; p = p.parentElement) {
      const ps = cs(p);
      if (ps.position === 'fixed' || ps.position === 'sticky' || p.matches('dialog, [role=dialog], [aria-modal=true]')) { root = p; break; }
    }
    cands.push({ e, rects, badge, root });
  }
  let r03 = 0;
  const lim = cands.slice(0, 1500);
  outer: for (let i = 0; i < lim.length; i++) {
    for (let j = i + 1; j < lim.length; j++) {
      const a = lim[i], b = lim[j];
      if (a.badge || b.badge || a.root !== b.root) continue;
      if (a.e.contains(b.e) || b.e.contains(a.e)) continue;
      let hit = false;
      for (const ra of a.rects) {
        for (const rb of b.rects) {
          const w = Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left);
          const h = Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top);
          if (w > 2 && h > 2 && w * h >= 0.25 * Math.min(ra.width * ra.height, rb.width * rb.height)) { hit = true; break; }
        }
        if (hit) break;
      }
      if (hit) {
        add('W', 'R03', a.e, `与 ${sel(b.e)} 的包围盒相交，文字或控件互相遮挡`, '检查定位、负 margin 和固定宽度；窄屏下改成纵向排列或换行');
        if (++r03 >= 10) break outer;
      }
    }
  }

  // R04
  if (vw <= 768) {
    for (const e of document.querySelectorAll('input, textarea, select')) {
      if (e.tagName === 'INPUT' && ['checkbox', 'radio', 'range', 'button', 'hidden', 'submit', 'reset', 'image', 'file', 'color'].includes(e.type)) continue;
      if (!visible(e)) continue;
      const fs = parseFloat(cs(e).fontSize);
      if (fs < 16) add('E', 'R04', e, `输入框字号 ${fs}px 小于 16px，iOS 聚焦时会放大页面`, '输入框 font-size 设为 16px 以上');
    }
  }

  // R05
  if (vw === 390) {
    for (const e of document.querySelectorAll(`${interactiveSel}`)) {
      if (e.matches('[tabindex]') && !e.matches('a, button, input, select, textarea, [role=button]') && parseInt(e.getAttribute('tabindex'), 10) < 0) continue;
      if (e.tagName === 'INPUT' && e.type === 'hidden') continue;
      if (!visible(e)) continue;
      const s = cs(e);
      if (e.tagName === 'A' && s.display === 'inline' && e.parentElement && [...e.parentElement.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
      let r = e.getBoundingClientRect();
      if (e.tagName === 'INPUT' && ['checkbox', 'radio'].includes(e.type)) {
        const lb = e.closest('label') || (e.labels && e.labels[0]);
        if (lb) r = lb.getBoundingClientRect();
      }
      const m = Math.min(r.width, r.height);
      if (m < 24) add('E', 'R05', e, `触控目标 ${Math.round(r.width)}×${Math.round(r.height)}px，宽或高小于 24px`, '用 padding 或 min-height 把点击区加到 44px');
      else if (m < 44) add('W', 'R05', e, `触控目标 ${Math.round(r.width)}×${Math.round(r.height)}px，宽或高小于 44px`, '用 padding 或 min-height 把点击区加到 44px');
    }
  }

  // R06
  const cv = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const cc = new Map();
  function rgba(str) {
    if (cc.has(str)) return cc.get(str);
    let v;
    const m = str.match(/^rgba?\(\s*([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:\s*[,/]\s*([\d.]+%?))?\s*\)$/);
    if (m) {
      let a = 1;
      if (m[4] !== undefined) a = m[4].endsWith('%') ? parseFloat(m[4]) / 100 : parseFloat(m[4]);
      v = [+m[1], +m[2], +m[3], a];
    } else {
      cv.clearRect(0, 0, 1, 1); cv.fillStyle = '#000'; cv.fillStyle = str; cv.fillRect(0, 0, 1, 1);
      const d = cv.getImageData(0, 0, 1, 1).data; v = [d[0], d[1], d[2], d[3] / 255];
    }
    cc.set(str, v); return v;
  }
  const lum = ([r, g, b]) => { const f = (c) => { c /= 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const seen06 = new Set();
  let n06 = 0;
  for (const e of all) {
    if (n06 >= 25) break;
    if (!hasOwnText(e) || !visible(e)) continue;
    if (e.matches(':disabled') || e.closest('[aria-disabled=true], :disabled')) continue;
    const s = cs(e);
    const fg = rgba(s.color);
    let manual = s.backgroundClip === 'text' || s.webkitBackgroundClip === 'text';
    if (fg[3] === 0) continue;
    let bg = null;
    for (let p = e; p; p = p.parentElement) {
      const ps = cs(p);
      if (parseFloat(ps.opacity) < 1) manual = true;
      if (ps.backgroundImage !== 'none' || (ps.backdropFilter && ps.backdropFilter !== 'none') || (ps.webkitBackdropFilter && ps.webkitBackdropFilter !== 'none')) manual = true;
      const b = rgba(ps.backgroundColor);
      if (b[3] > 0 && b[3] < 1) manual = true;
      if (b[3] === 1) { bg = b; break; }
    }
    if (!bg) bg = [255, 255, 255, 1];
    const f = fg[3] < 1 ? [0, 1, 2].map((i) => fg[i] * fg[3] + bg[i] * (1 - fg[3])) : fg;
    const fs = parseFloat(s.fontSize), fw = parseInt(s.fontWeight, 10) || 400;
    const thr = fs >= 24 || (fs >= 18.66 && fw >= 700) ? 3 : 4.5;
    const rt = ratio(f, bg);
    if (rt >= thr) continue;
    const key = `${s.color}|${bg.join(',')}|${manual}|${sel(e)}`;
    if (seen06.has(key)) continue;
    seen06.add(key); n06++;
    if (manual) add('W', 'R06', e, `待人工：文字 ${s.color} 对 ${bg.slice(0, 3).join(',')} 的对比度 ${rt.toFixed(2)} 低于 ${thr}，祖先链有背景图、渐变、毛玻璃或半透明背景，无法自动判定`, '截图在真实合成背景上取色复核');
    else add('E', 'R06', e, `文字对比度 ${rt.toFixed(2)}:1 低于 ${thr}:1（${s.color} 对 rgb(${bg.slice(0, 3).join(', ')})）`, '加深文字色或背景色，直到正文 ≥ 4.5:1、大字 ≥ 3:1');
  }

  // R07
  const fam = new Map();
  const iconRe = /icon|material|fontawesome|font awesome|glyph|symbols|bootstrap-icons|remixicon|lucide|feather|ionicons|phosphor/i;
  const sysRe = /^(system-ui|-apple-system|blinkmacsystemfont|segoe ui|ui-sans-serif|sans-serif)$/;
  for (const e of all) {
    if (!hasOwnText(e) || !visible(e)) continue;
    const list = cs(e).fontFamily.split(',').map((x) => x.trim().replace(/^["']|["']$/g, '').toLowerCase());
    if (!list.length) continue;
    if (list.includes('monospace') || list.includes('ui-monospace')) continue;
    let first = list[0];
    if (iconRe.test(first)) continue;
    if (sysRe.test(first)) first = 'system-ui';
    if (!fam.has(first)) fam.set(first, e);
  }
  if (fam.size > 2) add('W', 'R07', 'html', `页面文字用了 ${fam.size} 个首选字族：${[...fam.keys()].join('、')}`, '收敛到最多 2 个字族（正文加标题或等宽）');

  // R08
  const groups = new Map();
  for (const r of document.querySelectorAll('input[type=radio][name]')) {
    const k = (r.form ? [...document.forms].indexOf(r.form) : 'doc') + '|' + r.name;
    if (!groups.has(k)) groups.set(k, []);
    groups.get(k).push(r);
  }
  for (const [k, list] of groups) {
    const on = list.filter((r) => r.checked);
    if (on.length > 1) add('E', 'R08', on[1], `同名 radio 组 "${k.split('|')[1]}" 有 ${on.length} 个 :checked`, '同组只留一个选中项；不同维度的选择用不同的 name');
  }
  for (const g of document.querySelectorAll('[role=radiogroup], [role=tablist]')) {
    const on = g.querySelectorAll('[aria-checked="true"], [aria-selected="true"]');
    if (on.length > 1) add('E', 'R08', g, `${g.getAttribute('role')} 内有 ${on.length} 个 aria-checked/aria-selected="true"`, '同一组只能有一个选中；其余设为 false');
  }

  // R09 / R10：副标题与淡色小字说明（用户 11-17、11-23、11-27 三次否决）。内容摘要、数据说明：在容器上加 data-ui-content。
  const exemptCopy = (e) => e.closest('[data-ui-content], [data-eu-content], footer, table, nav, label, code, pre, kbd, [role=menu], [role=dialog], [role=alert], [role=status], [aria-live], [class*=error], [class*=danger], [class*=empty], [class*=toast], script, style');
  const textOf = (e) => (e.innerText || '').trim().replace(/\s+/g, ' ');
  const fsOf = (e) => parseFloat(cs(e).fontSize);
  const lumOf = (e) => { const m = cs(e).color.match(/[\d.]+/g).map(Number); return (m[0] + m[1] + m[2]) / 3; };
  const bodyLum = lumOf(document.body);
  const faded = (e) => Math.abs(lumOf(e) - bodyLum) > 25;
  const copyFix = '删掉这段文字：位置、分组和层级已经说清楚的不加说明；确需保留的内容（文章摘要、数据说明）在容器上加 data-ui-content';
  const flagged = new Set();
  for (const h of document.querySelectorAll('h1, h2, h3, h4, [role=heading]')) {
    if (exemptCopy(h) || !visible(h) || !textOf(h)) continue;
    const n = h.nextElementSibling;
    if (!n || !visible(n) || exemptCopy(n) || /^(H\d|BUTTON|A|INPUT|SELECT|TEXTAREA|IMG|SVG|UL|OL|TABLE|FORM|CODE|PRE)$/.test(n.tagName)) continue;
    const t = textOf(n);
    if (t.length < 4 || t.length > 120 || !/[一-龥]{3}|[A-Za-z]{4,} [A-Za-z]{3,}/.test(t)) continue;
    if (fsOf(n) < fsOf(h) && faded(n)) { flagged.add(n); add('W', 'R09', n, `标题「${textOf(h).slice(0, 20)}」下方紧跟更小更淡的说明「${t.slice(0, 30)}」`, copyFix); }
  }
  for (const e of all) {
    if (flagged.has(e) || !visible(e) || exemptCopy(e) || e.children.length > 2 || !hasOwnText(e)) continue;
    const t = textOf(e);
    if (t.length < 9 || !/[一-龥]{6}/.test(t) || fsOf(e) > 14.5 || !faded(e)) continue;
    if ([...e.children].some((c) => textOf(c) === t)) continue;
    add('W', 'R10', e, `淡色小字说明「${t.slice(0, 30)}」（${fsOf(e)}px）`, copyFix);
  }
  return out;
}

// ---------------------------------------------------------------- 驱动
let browser;
try {
  browser = await chromium.launch({ headless: true });
} catch (e) {
  try { browser = await chromium.launch({ headless: true, channel: 'chrome' }); } catch {}
}
if (!browser) notAuditable('缺 playwright 的 chromium 浏览器（运行 npx playwright install chromium）');

const findings = [];
try {
  for (const vp of viewports) {
    const ctx = await browser.newContext({ viewport: vp, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    try {
      await page.goto(target, { waitUntil: 'load', timeout: 30000 });
    } catch (e) {
      await browser.close();
      notAuditable(`打不开 ${target}: ${String(e.message).split('\n')[0]}`);
    }
    await page.waitForLoadState('networkidle', { timeout: 4000 }).catch(() => {});
    await page.waitForTimeout(300);
    const res = await page.evaluate(pageCheck, { vw: vp.width, vh: vp.height });
    findings.push(...res);
    await ctx.close();
  }
} finally {
  await browser.close().catch(() => {});
}

// R07 的字族与视口无关，只留第一个视口的结果。
const seenR07 = new Set();
const final = findings.filter((f) => { if (!['R07', 'R09', 'R10'].includes(f.rule)) return true; const k = f.rule + f.problem; if (seenR07.has(k)) return false; seenR07.add(k); return true; });
const E = final.filter((f) => f.severity === 'E').length;
const W = final.length - E;
if (asJson) {
  console.log(JSON.stringify({ url: target, viewports, findings: final, summary: { E, W } }, null, 2));
} else {
  for (const f of final) console.log(`${f.severity} ${f.rule} ${f.selector}@${f.viewport}  ${f.problem}。${f.fix}`);
  console.log(`汇总: E=${E} W=${W} 视口=${viewports.map((v) => v.width).join('/')}`);
}
process.exit(E ? 1 : 0);
