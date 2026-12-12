#!/usr/bin/env node
// responsive.mjs: the responsive QA rows per page and width, in one run (figma-to-wordpress owns this file;
// convert-to-wordpress and landing-page use the same file, byte for byte).
//
//   node responsive.mjs --base <url> --route / [--route /about/] [--widths 390,768,1440] [--out <dir>]
//                       [--section <slug>]
//
// Per page and width, one row per finding:
//   overflow   horizontal overflow (scrollWidth > clientWidth) and the selectors past the right edge
//   clipped    text cut by its box (overflow hidden or clip, content larger than the box; clamps and ellipses are meant)
//   contrast   text over an image (or a background image) under 4.5:1 (3:1 for large text), measured from the pixels
//              behind the text; "not measured" when it can't be
//   tap        a tap target under 24x24 px (WCAG 2.2 AA 2.5.8); a link inside a line of text is exempt
// --section <slug> keeps only rows inside [data-section="<slug>"].
// Screen: one line per FAIL and a summary; full JSON in <out>/responsive.json (default out: the current folder).
// Exit 0 no issues, 1 issues, 2 could not run (with a FIX line). Playwright comes from the project, then `npm root -g`.
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';

const FIX = 'FIX: npm i -g playwright && npx playwright install chromium (or npm i -D playwright in the project)';

// Git Bash turns a route like "/about/" into "C:/Program Files/Git/about/": take it back.
export function unmangle(route) {
  const m = /^[A-Za-z]:[\\/].*?[\\/]Git([\\/].*)$/.exec(route);
  return m ? m[1].replace(/\\/g, '/') : route;
}

export function parseArgs(argv) {
  const a = { route: [], widths: '390,768,1440', out: '.', section: '' };
  for (let i = 0; i < argv.length; i++) {
    const k = argv[i];
    const v = () => argv[++i] ?? '';
    if (k === '--base') a.base = v();
    else if (k === '--route') a.route.push(unmangle(v()));
    else if (k === '--widths') a.widths = v();
    else if (k === '--out') a.out = v();
    else if (k === '--section') a.section = v();
    else if (k === '--help' || k === '-h') a.help = true;
    else throw new Error(`unknown option ${k}`);
  }
  if (!a.route.length) a.route.push('/');
  return a;
}

// WCAG relative luminance and contrast ratio.
export function luminance([r, g, b]) {
  const c = (v) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
  return 0.2126 * c(r) + 0.7152 * c(g) + 0.0722 * c(b);
}
export function contrast(a, b) {
  const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
}

// The project's module first, then the global one (`npm root -g`), then this script's own folder.
export async function loadModule(name) {
  const tries = [() => createRequire(path.join(process.cwd(), 'noop.js')).resolve(name)];
  tries.push(() => {
    const root = execSync('npm root -g', { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
    return createRequire(path.join(root, 'noop.js')).resolve(name);
  });
  for (const t of tries) {
    try { const m = await import(pathToFileURL(t()).href); return m.default ?? m; } catch { /* next */ }
  }
  try { const m = await import(name); return m.default ?? m; } catch { return null; }
}

// Runs inside the page: the candidate rows (contrast is measured afterwards from a screenshot).
function scan({ section }) {
  const vw = document.documentElement.clientWidth;
  const root = section ? document.querySelector(`[data-section="${CSS.escape(section)}"]`) : document.body;
  const out = { missing: !root, overflow: null, offenders: [], clipped: [], tap: [], text: [] };
  if (!root) return out;
  const label = (el) => {
    const id = el.id ? `#${el.id}` : '';
    const cls = typeof el.className === 'string' && el.className.trim() ? `.${el.className.trim().split(/\s+/)[0]}` : '';
    const sec = el.closest('[data-section]');
    return `${sec ? `[${sec.dataset.section}] ` : ''}${el.tagName.toLowerCase()}${id}${cls}`;
  };
  const shown = (el, cs, r) => r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'
    && Number(cs.opacity) > 0;
  const doc = document.documentElement;
  if (doc.scrollWidth > doc.clientWidth + 1) out.overflow = `${doc.scrollWidth} > ${doc.clientWidth}`;
  const all = [root, ...root.querySelectorAll('*')];
  const hid = (v) => v === 'hidden' || v === 'clip';
  let n = 0;
  let scanned = 0;
  for (const el of all) {
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (!shown(el, cs, r)) continue;
    if (out.overflow !== null && r.right > vw + 1 && cs.position !== 'fixed' && out.offenders.length < 10
      && !(el.parentElement && el.parentElement.getBoundingClientRect().right > vw + 1)) {
      out.offenders.push(`${label(el)} right=${Math.round(r.right)}`);
    }
    const ownText = [...el.childNodes].some((x) => x.nodeType === 3 && x.textContent.trim());
    if ((hid(cs.overflowX) || hid(cs.overflowY)) && out.clipped.length < 20
      && !((cs.webkitLineClamp && cs.webkitLineClamp !== 'none') || cs.textOverflow === 'ellipsis')
      && el.textContent.trim()) {
      const cutY = hid(cs.overflowY) && el.scrollHeight > el.clientHeight + 1;
      const cutX = ownText && hid(cs.overflowX) && el.scrollWidth > el.clientWidth + 1;
      if (cutY || cutX) {
        out.clipped.push({ sel: label(el), got: [cutX && `${el.scrollWidth}>${el.clientWidth}w`,
          cutY && `${el.scrollHeight}>${el.clientHeight}h`].filter(Boolean).join(' ') });
      }
    }
    if (el.matches('a[href], button, input:not([type=hidden]), select, textarea, summary, [role=button], [role=link]')
      && (r.width < 24 || r.height < 24) && out.tap.length < 20) {
      const p = el.parentElement;
      const inline = el.tagName === 'A' && cs.display === 'inline' && p
        && [...p.childNodes].some((x) => x !== el && x.nodeType === 3 && x.textContent.trim());
      if (!inline) out.tap.push({ sel: label(el), got: `${Math.round(r.width)}x${Math.round(r.height)}` });
    }
    // Text over an image: the stack under the text's centre holds an img, video, canvas or a background image
    // before any solid background.
    const solid = (c) => { const m = /rgba?\(([^)]+)\)/.exec(c); return !!m && Number(m[1].split(/[\s,/]+/).filter(Boolean)[3] ?? 1) >= 0.99; };
    if (ownText && n < 25 && !solid(cs.backgroundColor) && scanned++ < 400) {
      el.scrollIntoView({ block: 'center', inline: 'nearest' });
      const b = el.getBoundingClientRect();
      const x = b.left + b.width / 2;
      const y = b.top + b.height / 2;
      if (x < 0 || x >= vw || y < 0 || y >= window.innerHeight) continue;
      let over = false;
      for (const below of document.elementsFromPoint(x, y)) {
        if (below === el || el.contains(below)) continue;
        const bcs = getComputedStyle(below);
        if (/^(IMG|VIDEO|CANVAS|PICTURE)$/.test(below.tagName) || (bcs.backgroundImage && bcs.backgroundImage !== 'none')) {
          over = true; break;
        }
        if (solid(bcs.backgroundColor)) break;
      }
      if (!over) continue;
      n++;
      const m = /rgba?\(([^)]+)\)/.exec(cs.color);
      const rgb = m ? m[1].split(/[\s,/]+/).filter(Boolean).slice(0, 3).map(Number) : null;
      const size = parseFloat(cs.fontSize);
      const large = size >= 24 || (size >= 18.66 && Number(cs.fontWeight) >= 700);
      el.setAttribute('data-qa-text', String(n));
      out.text.push({ sel: label(el), id: String(n), rgb, large });
    }
  }
  window.scrollTo(0, 0);
  return out;
}

// Runs inside the page: the 10th-percentile contrast of the text colour against the pixels behind it.
async function measureBehind({ png, rgb }) {
  const img = new Image();
  img.src = `data:image/png;base64,${png}`;
  await img.decode();
  const c = document.createElement('canvas');
  c.width = img.naturalWidth;
  c.height = img.naturalHeight;
  const ctx = c.getContext('2d');
  ctx.drawImage(img, 0, 0);
  const d = ctx.getImageData(0, 0, c.width, c.height).data;
  const lum = (v) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
  const L = (r, g, b) => 0.2126 * lum(r) + 0.7152 * lum(g) + 0.0722 * lum(b);
  const t = L(...rgb);
  const ratios = [];
  for (let i = 0; i < d.length; i += 16) {
    const b = L(d[i], d[i + 1], d[i + 2]);
    ratios.push((Math.max(t, b) + 0.05) / (Math.min(t, b) + 0.05));
  }
  ratios.sort((p, q) => p - q);
  return ratios.length ? ratios[Math.floor(ratios.length * 0.1)] : null;
}

async function main() {
  let a;
  try { a = parseArgs(process.argv.slice(2)); } catch (e) { console.log(`ERROR: ${e.message}`); process.exit(2); }
  if (a.help || !a.base) {
    console.log('Usage: node responsive.mjs --base <url> --route / [--route /about/] [--widths 390,768,1440] '
      + '[--out <dir>] [--section <slug>]');
    process.exit(a.help ? 0 : 2);
  }
  const widths = String(a.widths).split(',').map((x) => parseInt(x, 10)).filter((x) => x > 0);
  const pw = await loadModule('playwright');
  if (!pw) { console.log('ERROR: Playwright not found (the project, then npm root -g).'); console.log(FIX); process.exit(2); }
  let browser;
  try { browser = await pw.chromium.launch(); } catch {
    try { browser = await pw.chromium.launch({ channel: 'chrome' }); } catch {
      console.log('ERROR: no browser for Playwright.');
      console.log('FIX: npx playwright install chromium');
      process.exit(2);
    }
  }
  const rows = [];
  const fails = [];
  const add = (route, width, check, selector, got, want, pass, note = '') => {
    rows.push({ route, width, check, selector, got, want, pass, note });
    if (!pass) fails.push(`FAIL ${route} @${width} ${check}: ${selector}${got ? ` ${got}` : ''}${want ? ` (want ${want})` : ''}`);
  };
  let loadErrors = 0;
  for (const route of a.route) {
    const url = new URL(route, a.base).href;
    for (const w of widths) {
      const ctx = await browser.newContext({ viewport: { width: w, height: w < 768 ? 812 : 900 } });
      const page = await ctx.newPage();
      try {
        const res = await page.goto(url, { waitUntil: 'networkidle', timeout: 45000 });
        if (!res || res.status() >= 400) throw new Error(`HTTP ${res ? res.status() : 'no response'}`);
        await page.addStyleTag({ content: '*,*::before,*::after{animation:none!important;transition:none!important}' });
        await page.evaluate(async () => {
          for (const img of document.images) if (img.loading === 'lazy') img.loading = 'eager';
          await Promise.all([...document.images].map((i) => (i.complete ? null : i.decode().catch(() => null))));
          if (document.fonts) await document.fonts.ready;
        });
        const s = await page.evaluate(scan, { section: a.section });
        if (s.missing) add(route, w, 'section', `[data-section="${a.section}"]`, 'not on the page', 'present', false);
        if (s.overflow !== null && (!a.section || s.offenders.length)) {
          add(route, w, 'overflow', s.offenders.join(', ') || 'page', s.overflow, 'no horizontal scroll', false);
        }
        for (const c of s.clipped) add(route, w, 'clipped', c.sel, c.got, 'text fits its box', false);
        for (const t of s.tap) add(route, w, 'tap', t.sel, t.got, '24x24', false);
        for (const t of s.text) {
          const want = t.large ? 3 : 4.5;
          let ratio = null;
          try {
            if (!t.rgb) throw new Error('no colour');
            const loc = page.locator(`[data-qa-text="${t.id}"]`).first();
            const keep = await loc.evaluate((e) => {
              const was = e.style.getPropertyValue('color');
              e.style.setProperty('color', 'transparent', 'important');
              return was;
            });
            const shot = await loc.screenshot({ type: 'png', animations: 'disabled' });
            await loc.evaluate((e, was) => { e.style.removeProperty('color'); if (was) e.style.color = was; }, keep);
            ratio = await page.evaluate(measureBehind, { png: shot.toString('base64'), rgb: t.rgb });
          } catch { ratio = null; }
          if (ratio === null) add(route, w, 'contrast', t.sel, 'not measured', `${want}:1`, true, 'not measured');
          else add(route, w, 'contrast', t.sel, `${ratio.toFixed(2)}:1`, `${want}:1`, ratio >= want);
        }
      } catch (e) {
        loadErrors++;
        add(route, w, 'load', url, e.message.split('\n')[0], 'the page loads', false);
      }
      await ctx.close();
    }
  }
  await browser.close();
  fs.mkdirSync(a.out, { recursive: true });
  const file = path.join(a.out, 'responsive.json');
  const failed = rows.filter((r) => !r.pass).length;
  fs.writeFileSync(file, JSON.stringify({ tool: 'responsive', version: 1, base: a.base, section: a.section || null,
    widths, at: new Date().toISOString(), rows, summary: { pass: rows.length - failed, fail: failed,
      notMeasured: rows.filter((r) => r.note === 'not measured').length } }, null, 1));
  for (const l of fails.slice(0, 40)) console.log(l);
  if (fails.length > 40) console.log(`... ${fails.length - 40} more in ${file}`);
  console.log(`${failed ? 'ISSUES' : 'OK'} responsive: ${a.route.length} route(s) x ${widths.join('/')}, ${failed} issue(s)`
    + `${a.section ? ` in section ${a.section}` : ''}. Full: ${file}`);
  if (loadErrors === a.route.length * widths.length) {
    console.log(`FIX: no page loaded: start the site and check --base ${a.base} and the --route paths`);
    process.exit(2);
  }
  process.exit(failed ? 1 : 0);
}

// Run only as a script, never on import by the tests.
if (process.argv[1]?.replace(/\\/g, '/').endsWith('/responsive.mjs')) main();
