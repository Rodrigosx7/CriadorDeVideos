// Mede quanto custa cada etapa de um quadro (seek, screenshot, captura do canvas)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';
const ROOT = process.cwd();
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.wav': 'audio/wav' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' }); fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
page.on('pageerror', (e) => console.log('[erro]', e.message));
await page.goto(`http://127.0.0.1:${server.address().port}/videos/duelo/index.html?render=1&blur=1&fps=30&format=9x16&w=1080&h=1920`);
await page.waitForFunction(() => window.filmReady === true, null, { timeout: 120000 });
const ts = [3.8, 16.1, 30.7, 44.4, 54.3, 60.1];
for (const t of ts) await page.evaluate((t) => window.seek(t), t);   // aquece
let a = Date.now(); for (const t of ts) await page.evaluate((t) => { window.seek(t); return 1; }, t);
console.log('seek (4 amostras de blur):', ((Date.now() - a) / ts.length).toFixed(0), 'ms');
a = Date.now(); for (const t of ts) await page.evaluate((t) => { window.seek(t); document.getElementById('film').getContext('2d').getImageData(0, 0, 1, 1); return 1; }, t);
console.log('seek + sync:', ((Date.now() - a) / ts.length).toFixed(0), 'ms');
a = Date.now(); for (const t of ts) { await page.evaluate((t) => window.seek(t), t); await page.screenshot({ type: 'png' }); }
console.log('seek + screenshot png:', ((Date.now() - a) / ts.length).toFixed(0), 'ms');
a = Date.now(); let tam = 0;
for (const t of ts) { const s = await page.evaluate((t) => { window.seek(t); return document.getElementById('film').toDataURL('image/jpeg', 0.95); }, t); tam += s.length; }
console.log('seek + toDataURL jpeg:', ((Date.now() - a) / ts.length).toFixed(0), 'ms', (tam / ts.length / 1024).toFixed(0), 'KB');
a = Date.now(); tam = 0;
for (const t of ts) { const s = await page.evaluate((t) => { window.seek(t); return document.getElementById('film').toDataURL('image/png'); }, t); tam += s.length; }
console.log('seek + toDataURL png:', ((Date.now() - a) / ts.length).toFixed(0), 'ms', (tam / ts.length / 1024).toFixed(0), 'KB');
await browser.close(); server.close();
