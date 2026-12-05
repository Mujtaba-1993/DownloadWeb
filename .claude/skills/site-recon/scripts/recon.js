#!/usr/bin/env node
// site-recon: map how a website works (stack, APIs, assets, storage) into a report.
// Usage: node recon.js <url> [outDir] [--scroll] [--wait=ms] [--crawl=N]
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');

const args = process.argv.slice(2);
const url = args.find(a => /^https?:\/\//.test(a));
if (!url) { console.error('usage: node recon.js <url> [outDir] [--scroll] [--wait=ms] [--crawl=N]'); process.exit(1); }
const outDir = args.find(a => !a.startsWith('-') && a !== url) || `recon-${new URL(url).hostname}`;
const SCROLL = args.includes('--scroll');
const WAIT = +(args.find(a => a.startsWith('--wait=')) || '--wait=3000').split('=')[1];
const CRAWL = +(args.find(a => a.startsWith('--crawl=')) || '--crawl=0').split('=')[1];
fs.mkdirSync(path.join(outDir, 'js'), { recursive: true });

const origin = new URL(url).origin;
const reqs = [], jsFiles = new Map(), wsFrames = [];
const SIGS = {
  'Next.js': /__NEXT_DATA__|\/_next\//, 'Nuxt': /__NUXT__|\/_nuxt\//, 'React': /react-dom|data-reactroot|__REACT/,
  'Vue': /vue(\.runtime)?(\.min)?\.js|data-v-[0-9a-f]{8}/, 'Angular': /ng-version|angular/, 'Svelte': /svelte-[a-z0-9]+/,
  'Gatsby': /___gatsby/, 'Remix': /__remixContext/, 'Astro': /astro-island/, 'WordPress': /wp-content|wp-json/,
  'Shopify': /cdn\.shopify|Shopify\./, 'Wix': /wixstatic|_wixCssImports/, 'Webflow': /webflow/, 'Squarespace': /squarespace/,
  'jQuery': /jquery/i, 'Tailwind': /tailwind|--tw-/, 'Bootstrap': /bootstrap/, 'GraphQL': /graphql/i,
  'Google Analytics/GTM': /googletagmanager|gtag\(|google-analytics/, 'Meta Pixel': /connect\.facebook\.net|fbq\(/,
  'Hotjar': /hotjar/, 'Segment': /segment\.(com|io)|analytics\.js/, 'Sentry': /sentry/i, 'Stripe': /js\.stripe\.com/,
  'Firebase': /firebaseio|firebaseapp|firestore/, 'Supabase': /supabase\.co/, 'Cloudflare': /cloudflare|cf-ray/,
  'reCAPTCHA': /recaptcha/, 'hCaptcha': /hcaptcha/, 'Intercom': /intercom/, 'Algolia': /algolia/,
};

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ userAgent: 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36', viewport: { width: 1366, height: 900 } });
  const page = await ctx.newPage();

  page.on('websocket', ws => { ws.on('framesent', f => wsFrames.length < 50 && wsFrames.push({ url: ws.url(), dir: 'out', data: String(f.payload).slice(0, 500) }));
                               ws.on('framereceived', f => wsFrames.length < 50 && wsFrames.push({ url: ws.url(), dir: 'in', data: String(f.payload).slice(0, 500) })); });
  page.on('response', async res => {
    const req = res.request(), type = req.resourceType(), u = req.url();
    const entry = { method: req.method(), url: u, type, status: res.status(), ct: res.headers()['content-type'] || '' };
    if (['xhr', 'fetch'].includes(type) || /json|graphql/.test(entry.ct)) {
      entry.reqHeaders = filterHeaders(await req.allHeaders().catch(() => ({})));
      entry.postData = req.postData()?.slice(0, 2000);
      try { entry.sample = (await res.text()).slice(0, 1500); } catch {}
    }
    if (type === 'script' && !jsFiles.has(u)) { try { jsFiles.set(u, await res.text()); } catch {} }
    reqs.push(entry);
  });

  const mainRes = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 60000 });
  await page.waitForLoadState('networkidle', { timeout: 15000 }).catch(() => {});
  if (SCROLL) for (let i = 0; i < 10; i++) { await page.mouse.wheel(0, 1500); await page.waitForTimeout(400); }
  await page.waitForTimeout(WAIT);

  const html = await page.content();
  const dom = await page.evaluate(() => ({
    title: document.title,
    meta: [...document.querySelectorAll('meta[name],meta[property]')].map(m => [m.name || m.getAttribute('property'), m.content]).slice(0, 40),
    forms: [...document.forms].map(f => ({ action: f.action, method: f.method, fields: [...f.elements].map(e => `${e.name || e.id}:${e.type}`).filter(x => x !== ':') })),
    links: [...new Set([...document.links].map(a => a.href))],
    globals: Object.keys(window).filter(k => /^(__|[A-Z_]{4,}$)|config|state|store|app/i.test(k)).slice(0, 60),
    inlineState: [...document.querySelectorAll('script#__NEXT_DATA__,script[type="application/json"],script[type="application/ld+json"]')].map(s => ({ id: s.id, type: s.type, data: s.textContent.slice(0, 3000) })),
    localStorage: Object.fromEntries(Object.entries(localStorage).map(([k, v]) => [k, v.slice(0, 200)])),
    sessionStorage: Object.fromEntries(Object.entries(sessionStorage).map(([k, v]) => [k, v.slice(0, 200)])),
  }));
  const cookies = (await ctx.cookies()).map(c => ({ name: c.name, domain: c.domain, httpOnly: c.httpOnly, secure: c.secure, sameSite: c.sameSite }));
  await page.screenshot({ path: path.join(outDir, 'screenshot.png'), fullPage: false });

  // optional same-origin crawl to find more routes/APIs
  const visited = [url];
  for (const l of dom.links.filter(l => l.startsWith(origin) && !l.includes('#')).slice(0, CRAWL)) {
    try { await page.goto(l, { waitUntil: 'networkidle', timeout: 20000 }); visited.push(l); } catch {}
  }

  // static files
  const fetchTxt = async p => { try { const r = await ctx.request.get(origin + p, { timeout: 10000 }); return r.ok() ? (await r.text()).slice(0, 5000) : null; } catch { return null; } };
  const robots = await fetchTxt('/robots.txt'), sitemap = await fetchTxt('/sitemap.xml');
  const probes = {};
  for (const p of ['/.well-known/openapi.json', '/openapi.json', '/swagger.json', '/api', '/graphql', '/wp-json', '/manifest.json', '/.well-known/security.txt'])
    { const t = await fetchTxt(p); if (t) probes[p] = t.slice(0, 400); }

  // mine JS bundles
  const endpoints = new Set(), secrets = [], sourcemaps = [];
  const EP = /["'`]((?:https?:\/\/[^"'`\s]+)?\/(?:api|v\d|graphql|rest|ajax|rpc|_next\/data|wp-json)[^"'`\s<>]*)["'`]/g;
  const KEYS = [[/AIza[0-9A-Za-z_\-]{35}/g, 'Google API key'], [/pk_(live|test)_[0-9a-zA-Z]{20,}/g, 'Stripe publishable'],
    [/sk_(live|test)_[0-9a-zA-Z]{20,}/g, 'Stripe SECRET'], [/eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}/g, 'JWT'],
    [/AKIA[0-9A-Z]{16}/g, 'AWS key id'], [/[a-z0-9-]+\.supabase\.co/g, 'Supabase project'], [/[a-z0-9-]+\.firebaseio\.com/g, 'Firebase DB']];
  let i = 0;
  for (const [u, src] of [...jsFiles, ['inline.html', html]]) {
    if (u !== 'inline.html') fs.writeFileSync(path.join(outDir, 'js', `${String(i++).padStart(3, '0')}_${path.basename(new URL(u).pathname).slice(0, 60) || 'index.js'}`), src);
    for (const m of src.matchAll(EP)) endpoints.add(m[1]);
    for (const [re, label] of KEYS) for (const m of src.matchAll(re)) secrets.push({ label, value: m[0].slice(0, 60), file: u });
    const sm = src.match(/\/\/# sourceMappingURL=(\S+)/); if (sm && !sm[1].startsWith('data:')) sourcemaps.push(new URL(sm[1], u).href);
  }

  const allText = html + [...jsFiles.keys()].join(' ') + reqs.map(r => r.url).join(' ') + JSON.stringify(mainRes?.headers() || {});
  const tech = Object.entries(SIGS).filter(([, re]) => re.test(allText)).map(([k]) => k);
  const api = reqs.filter(r => ['xhr', 'fetch'].includes(r.type) || /json|graphql/.test(r.ct));
  const hosts = {}; reqs.forEach(r => { const h = new URL(r.url).host; hosts[h] = (hosts[h] || 0) + 1; });

  const report = { url, visited, status: mainRes?.status(), responseHeaders: mainRes?.headers(), tech, dom, cookies,
    api, endpointsInJs: [...endpoints].sort(), secrets: dedupe(secrets), sourcemaps: [...new Set(sourcemaps)],
    hosts, wsFrames, robots, sitemap: sitemap?.slice(0, 1500), probes, allRequests: reqs.map(r => `${r.method} ${r.status} ${r.type} ${r.url}`) };
  fs.writeFileSync(path.join(outDir, 'report.json'), JSON.stringify(report, null, 2));
  fs.writeFileSync(path.join(outDir, 'REPORT.md'), md(report));
  fs.writeFileSync(path.join(outDir, 'api_client.py'), pyClient(api));
  await browser.close();
  console.log(`done -> ${outDir}/REPORT.md  (tech: ${tech.join(', ') || '?'}; ${api.length} API calls; ${endpoints.size} JS endpoints; ${jsFiles.size} scripts)`);
})().catch(e => { console.error(e); process.exit(1); });

function filterHeaders(h) { const keep = {}; for (const k in h) if (/^(authorization|x-|content-type|accept$|cookie|origin|referer)/i.test(k)) keep[k] = k === 'cookie' ? '[cookie present]' : h[k]; return keep; }
function dedupe(a) { const s = new Set(); return a.filter(x => !s.has(x.value) && s.add(x.value)); }
function md(r) {
  const sec = (t, b) => `\n## ${t}\n${b || '_none_'}\n`;
  const sh = ['server', 'x-powered-by', 'via', 'cf-ray', 'x-vercel-id', 'x-amz-cf-id', 'content-security-policy', 'strict-transport-security', 'set-cookie']
    .filter(k => r.responseHeaders?.[k]).map(k => `- **${k}**: \`${String(r.responseHeaders[k]).slice(0, 200)}\``).join('\n');
  return `# Recon: ${r.url}\nStatus ${r.status} · Title: ${r.dom.title}\n` +
    sec('Tech stack (fingerprint)', r.tech.map(t => `- ${t}`).join('\n')) +
    sec('Server headers', sh) +
    sec('Live API calls (XHR/fetch)', r.api.map(a => `- \`${a.method} ${a.status} ${a.url}\`${a.postData ? `\n  body: \`${a.postData.slice(0, 300)}\`` : ''}\n  headers: \`${JSON.stringify(a.reqHeaders)}\``).join('\n')) +
    sec('Endpoints found in JS', r.endpointsInJs.map(e => `- \`${e}\``).join('\n')) +
    sec('Exposed keys / tokens (verify! publishable keys are normal)', r.secrets.map(s => `- ${s.label}: \`${s.value}\` (${s.file})`).join('\n')) +
    sec('Source maps (original source may be recoverable)', r.sourcemaps.map(s => `- ${s}`).join('\n')) +
    sec('Embedded state / JSON-LD', r.dom.inlineState.map(s => `- ${s.id || s.type}: \`${s.data.slice(0, 300)}\``).join('\n')) +
    sec('Interesting window globals', r.dom.globals.join(', ')) +
    sec('Forms', r.dom.forms.map(f => `- ${f.method.toUpperCase()} ${f.action} → ${f.fields.join(', ')}`).join('\n')) +
    sec('Cookies', r.cookies.map(c => `- ${c.name} (${c.domain}${c.httpOnly ? ', httpOnly' : ''})`).join('\n')) +
    sec('Storage', `localStorage: ${Object.keys(r.dom.localStorage).join(', ')}\nsessionStorage: ${Object.keys(r.dom.sessionStorage).join(', ')}`) +
    sec('Third-party hosts', Object.entries(r.hosts).sort((a, b) => b[1] - a[1]).map(([h, n]) => `- ${h} (${n})`).join('\n')) +
    sec('WebSocket frames', r.wsFrames.slice(0, 10).map(f => `- ${f.dir} ${f.url}: \`${f.data.slice(0, 150)}\``).join('\n')) +
    sec('Probed paths', Object.keys(r.probes).map(p => `- ${p}`).join('\n')) +
    sec('robots.txt', r.robots ? '```\n' + r.robots.slice(0, 1200) + '\n```' : '') +
    `\nFiles: report.json (full), js/ (downloaded bundles), api_client.py (replay stub), screenshot.png\n`;
}
function pyClient(api) {
  const seen = new Set(), fns = [];
  for (const a of api) { const k = a.method + new URL(a.url).pathname; if (seen.has(k)) continue; seen.add(k);
    const name = (a.method + '_' + new URL(a.url).pathname).replace(/[^a-zA-Z0-9]+/g, '_').replace(/_+$/, '').toLowerCase().slice(0, 50);
    const h = Object.fromEntries(Object.entries(a.reqHeaders || {}).filter(([k]) => k !== 'cookie'));
    fns.push(`def ${name}(**kw):\n    return S.request(${JSON.stringify(a.method)}, ${JSON.stringify(a.url)}, headers=${JSON.stringify(h)}${a.postData ? `, data=${JSON.stringify(a.postData)}` : ''}, **kw)\n`); }
  return `# Auto-generated replay stubs from observed traffic. Edit params as needed.\nimport requests\nS = requests.Session()\nS.headers["User-Agent"] = "Mozilla/5.0"\n\n${fns.join('\n')}\nif __name__ == "__main__":\n    pass\n`;
}
