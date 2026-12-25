// "Bugungi topilma" — every morning: pick the biggest real price gap, render a 1080x1350 card, post it to the channel.
// Run: node scraper/daily_deal/post.mjs            -> renders + posts (needs TG_BOT_TOKEN)
//      node scraper/daily_deal/post.mjs --dry      -> renders only, prints the caption
// Output images: out/post.png (channel/Instagram feed) and out/story.png (Instagram story).
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..');
const DATA = path.join(ROOT, 'docs/data/v2');
const OUT = path.join(ROOT, 'out');
const DRY = process.argv.includes('--dry');
const CHANNEL = process.env.TG_CHANNEL || '@narxi_site';
const SITE = 'https://narxi.site/';
const STORE = { texnomart: 'Texnomart', olcha: 'Olcha', alif: 'Alif Shop', beeline: 'Beeline Market', macbro: 'Macbro', idea: 'Idea',
  maxcom: 'Maxcom', woot: 'Woot', avtech: 'Avtech', mionline: 'Mi Online', tezz: 'Tezz', karcher: 'Kärcher', openshop: 'OpenShop',
  castore: 'CA Store', diskont: 'Diskont', ispace: 'iSpace', radius: 'Radius', pcmarket: 'PC Market', brandstore: 'Brandstore' };
const fmt = n => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

// ---------- 1. data ----------
const meta = JSON.parse(fs.readFileSync(path.join(DATA, 'meta.json'), 'utf8'));
const ageH = (Date.now() - new Date(meta.updated).getTime()) / 3600e3;
if (ageH > 24) { console.error(`Prices are ${ageH.toFixed(0)} h old (updated ${meta.updated}) — the price robot may be broken. Not posting.`); process.exit(1); }

// storage in a title: "512GB", "512 ГБ", "12/256GB", "1TB", "1 ТБ" -> GB number
const storage = t => {
  const s = t.replace(/\s+/g, ' ');
  const tb = s.match(/(\d)\s?(TB|ТБ|Tb)\b/i); if (tb) return +tb[1] * 1024;
  const gb = s.match(/(?:\d+\s?\/\s?)?(\d{2,4})\s?(GB|ГБ|Gb)\b/i); return gb ? +gb[1] : null;
};
const ORDER = ['phones', 'laptops', 'tablets', 'watches', 'audio', 'tv'];
const cands = [];
for (const [ci, cat] of ORDER.entries()) {
  const f = path.join(DATA, 'c', cat + '.json'); if (!fs.existsSync(f)) continue;
  for (const p of JSON.parse(fs.readFileSync(f, 'utf8'))) {
    if (/\b[12]\s?(TB|ТБ)\b/i.test(p.name) && (cat === 'phones' || cat === 'tablets')) continue;   // rare configs, not mass models
    const ok = p.offers.filter(o => o.stock === 'ok' && o.price > 0);
    if (ok.length < 2) continue;
    const lo = ok.reduce((a, o) => o.price < a.price ? o : a), hi = ok.reduce((a, o) => o.price > a.price ? o : a);
    if (lo.store === hi.store || hi.price > lo.price * 1.6) continue;   // >1.6x is usually a different model or a bad match
    if (cat === 'phones' || cat === 'tablets') { const a = storage(lo.title), b = storage(hi.title); if (!a || a !== b) continue; }
    cands.push({ p, lo, hi, gap: hi.price - lo.price, n: ok.length, ci });
  }
}
// best category first (phones), then the biggest gap
cands.sort((a, b) => a.ci - b.ci || b.gap - a.gap);
const x = cands[0];
if (!x) { console.error('No deal found today.'); process.exit(1); }

// short model name for the card, e.g. "Apple IPhone 18 Pro Max, 512 GB" -> "iPhone 18 Pro Max" / "iPhone 18 Pro Max 512GB"
let full = x.p.name.replace(/^[А-Яа-яЁё\s-]+(?=[A-Z0-9])/, '').replace(/^Apple\s+/i, '').replace(/iphone/i, 'iPhone').replace(/,\s*/g, ' ').replace(/(\d+)\s(GB|TB)/gi, '$1$2').trim();
const model = full.replace(/\s*\d+\/?\d*\s?(GB|TB)\b.*$/i, '').trim() || full;
const d = new Date(new Date(meta.updated).getTime());
const tz = new Date(d.getTime() + 5 * 3600e3);
const date = `${String(tz.getUTCDate()).padStart(2, '0')}.${String(tz.getUTCMonth() + 1).padStart(2, '0')}.${tz.getUTCFullYear()}`;

// ---------- 2. images ----------
const font = fs.readFileSync(require.resolve('@fontsource/inter/files/inter-latin-800-normal.woff2')).toString('base64');
const font9 = fs.readFileSync(require.resolve('@fontsource/inter/files/inter-latin-900-normal.woff2')).toString('base64');
const font6 = fs.readFileSync(require.resolve('@fontsource/inter/files/inter-latin-600-normal.woff2')).toString('base64');
function html(W, H, story) {
  const top = story ? 280 : 90, bot = story ? 350 : 90;
  return `<!doctype html><html><head><style>
@font-face{font-family:I;font-weight:600;src:url(data:font/woff2;base64,${font6})}
@font-face{font-family:I;font-weight:800;src:url(data:font/woff2;base64,${font})}
@font-face{font-family:I;font-weight:900;src:url(data:font/woff2;base64,${font9})}
*{margin:0;box-sizing:border-box}body{width:${W}px;height:${H}px;font-family:I,sans-serif;font-weight:800;color:#fff;
background:linear-gradient(165deg,#0f6b4f 0%,#0c5a43 45%,#06301f 100%);overflow:hidden}
.w{position:absolute;left:80px;right:80px;top:${top}px;bottom:${bot}px;display:flex;flex-direction:column;justify-content:space-between}
.logo{display:flex;align-items:center;gap:22px}.lq{width:84px;height:84px;border-radius:22px;background:#c8f169;color:#06301f;font-weight:900;font-size:56px;display:flex;align-items:center;justify-content:center}
.ln{font-size:52px;letter-spacing:-1px}.k{font-size:44px;opacity:.85}
.big{font-weight:900;color:#c8f169;letter-spacing:-8px;line-height:1;margin:18px 0 10px;white-space:nowrap;font-size:188px}
.s{font-size:64px}.cards{display:flex;flex-direction:column;gap:26px}
.c{border-radius:30px;padding:30px 40px;display:flex;justify-content:space-between;align-items:center}
.c1{background:rgba(255,255,255,.07);border:2px solid rgba(255,255,255,.15)}.c2{background:rgba(200,241,105,.10);border:4px solid #c8f169}
.cl{font-size:30px;letter-spacing:3px;opacity:.8}
.p1{font-size:58px;color:#9aa8a1;text-decoration:line-through;text-decoration-thickness:5px}.p2{font-weight:900;font-size:62px;color:#c8f169}
.btn{background:#c8f169;color:#06301f;border-radius:999px;font-size:42px;text-align:center;padding:34px 20px;white-space:pre}
.f{font-weight:600;font-size:26px;opacity:.7;text-align:center;margin-top:28px}
</style></head><body><div class="w">
<div class="logo"><div class="lq">N</div><div class="ln">Narxi</div></div>
<div><div class="k">${esc(model)} uchun ortiqcha</div><div class="big">${fmt(x.gap)}</div><div class="s">so'm to'lamang.</div></div>
<div class="cards"><div class="c c1"><span class="cl">DO'KON A</span><span class="p1">${fmt(x.hi.price)} so'm</span></div>
<div class="c c2"><span class="cl">DO'KON B</span><span class="p2">${fmt(x.lo.price)} so'm</span></div></div>
<div><div class="btn">Eng arzonini toping   @narxi_site</div><div class="f">${esc(full)} · narxlar ${date} holatiga · narxi.site</div></div>
</div></body></html>`;
}
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch();
for (const [name, W, H, story] of [['post', 1080, 1350, false], ['story', 1080, 1920, true]]) {
  const pg = await browser.newPage({ viewport: { width: W, height: H } });
  await pg.setContent(html(W, H, story)); await pg.evaluate(() => document.fonts.ready);
  // if the number or a price is too wide for the card, shrink it until it fits
  await pg.evaluate(() => { for (const e of document.querySelectorAll('.big,.p1,.p2,.k,.f')) { let s = parseFloat(getComputedStyle(e).fontSize);
    const box = e.closest('.c') || e.parentElement; while ((e.scrollWidth > box.clientWidth - (e.closest('.c') ? 260 : 0)) && s > 14) e.style.fontSize = (s -= 2) + 'px'; } });
  await pg.screenshot({ path: path.join(OUT, name + '.png') });
}
await browser.close();

// ---------- 3. caption (never name the most expensive store — project rule) ----------
const link = `${SITE}?p=${encodeURIComponent(x.p.key)}&utm_source=tg_channel`;
const caption = `<b>Bugungi topilma: ${esc(full)}</b>

Eng arzon: <b>${fmt(x.lo.price)} so'm</b> — ${esc(STORE[x.lo.store] || x.lo.store)}
Eng qimmat: ${fmt(x.hi.price)} so'm (boshqa do'konda)
Farq: <b>${fmt(x.gap)} so'm</b> — bir xil model uchun.

${x.n} ta do'kon narxini solishtiring: <a href="${link}">narxi.site</a>
#narxlar #arzon`;
fs.writeFileSync(path.join(OUT, 'caption.txt'), caption);
console.log(`Pick: ${x.p.name} | ${x.lo.store} ${x.lo.price} (${x.lo.title}) | ${x.hi.store} ${x.hi.price} (${x.hi.title}) | gap ${x.gap} | data ${meta.updated}\n\n${caption}`);
if (DRY) process.exit(0);

// ---------- 4. post ----------
const token = process.env.TG_BOT_TOKEN;
if (!token) { console.error('TG_BOT_TOKEN is not set.'); process.exit(1); }
const form = new FormData();
form.append('chat_id', CHANNEL); form.append('caption', caption); form.append('parse_mode', 'HTML');
form.append('photo', new Blob([fs.readFileSync(path.join(OUT, 'post.png'))], { type: 'image/png' }), 'narxi.png');
const r = await (await fetch(`https://api.telegram.org/bot${token}/sendPhoto`, { method: 'POST', body: form })).json();
if (!r.ok) { console.error('Telegram error:', r.description, '— is the bot an admin of', CHANNEL, 'with "Post messages"?'); process.exit(1); }
console.log('Posted to', CHANNEL, 'message', r.result.message_id);
