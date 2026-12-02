// Tira foto de uma página de teste:  node olhar.mjs duelo/ficha.html saida.png [largura altura] [--gpu]
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { chromium } from 'playwright';

const [pagina, saida, w = '1080', h = '1920'] = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const ROOT = process.cwd();
const MIME = { '.mjs': 'text/javascript', '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.ttf': 'font/ttf' };
const server = http.createServer((req, res) => {
  const p = path.join(ROOT, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p)] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const browser = await chromium.launch({ channel: 'chrome', args: ['--enable-gpu', '--ignore-gpu-blocklist', '--font-render-hinting=none'] });
const page = await browser.newPage({ viewport: { width: +w, height: +h } });
page.on('console', (m) => { console.log('[pág]', m.text()); });
page.on('pageerror', (e) => console.log('[erro]', e.message));
const q = pagina.includes('?') ? '&' : '?';
await page.goto(`http://127.0.0.1:${server.address().port}/${pagina}${q}w=${w}&h=${h}`);
await page.waitForFunction(() => window.pronto === true, null, { timeout: 120000 });
await page.locator('canvas').first().screenshot({ path: saida });
console.log('ok', saida);
await browser.close(); server.close();
