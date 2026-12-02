// As fotos do elenco e dos cenários, pro painel ("Elenco e cenários").
//   node ferramentas/catalogo.mjs            tira as fotos que faltam
//   node ferramentas/catalogo.mjs --tudo     tira todas de novo
// Personagens: as fichas de videos/<tema>/lib/boneco.js, desenhadas pelo próprio motor, em referencias/elenco/.
// Cenários e peças: um quadro do filme no tempo escrito em videos/<tema>/cenarios.json, recortado acima da legenda, em
// referencias/fotos/. Vídeo novo sem cenarios.json: os cenários entram no catálogo sem foto, e a IA escreve o arquivo.
// O catálogo inteiro fica em referencias/catalogo.json.
import http from 'node:http';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import crypto from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { loadChromium } from './pw.mjs';

const ROOT = process.cwd();
const TUDO = process.argv.includes('--tudo');
if (!fs.existsSync(path.join(ROOT, 'videos'))) { console.error('Rode de dentro da pasta do formato.'); process.exit(1); }
const REF = path.join(ROOT, 'referencias'), ELENCO = path.join(REF, 'elenco'), FOTOS = path.join(REF, 'fotos');
fs.mkdirSync(ELENCO, { recursive: true });
fs.mkdirSync(FOTOS, { recursive: true });
// A trava: o painel olha aqui pra dizer "tirando as fotos..."
const TRAVA = path.join(os.tmpdir(), `cartum3d-fotos-${crypto.createHash('sha1').update(ROOT).digest('hex').slice(0, 10)}.txt`);
fs.writeFileSync(TRAVA, String(process.pid));
process.on('exit', () => fs.rmSync(TRAVA, { force: true }));

const NOMES = {
  lerdao: 'Lerdão', voce: 'Você', cartola: 'Homem de cartola', xadrez: 'Camisa xadrez', moca: 'A moça', barman: 'O barman', escrivao: 'O escrivão', escrivaoVelho: 'O escrivão velho',
  zhang: 'Zhang Heng', imperador: 'O imperador', gordo: 'Ministro gordo', magro: 'Ministro magro', guarda: 'O guarda', mensageiro: 'O mensageiro',
  heroi: 'O engenheiro', chefe: 'O chefe', rival: 'O rival', soldador: 'O soldador', ze: 'Zé', ivan: 'Ivan', velhinho: 'O velhinho', pinguim: 'Pinguim', camelo: 'Camelo', cavalo: 'Cavalo',
  silas: 'Silas, o vigia', grimsby: 'Sr. Grimsby', bull: 'Bull Briggs', bullRingue: 'Bull Briggs no ringue', morto: 'O morto do caixão', doutorV: 'O doutor de monóculo', juiz: 'O juiz de boxe', pugil: 'O pugilista', corvo: 'Corvo', gato: 'Gatinho',
  kempelen: 'Wolfgang von Kempelen', imperatriz: 'A imperatriz Maria Teresa', magico: 'O mágico francês', turco: 'O Turco (boneco de madeira)', bracoTurco: 'O braço do Turco', operador: 'O mestre escondido', napoleao: 'Napoleão', franklin: 'Benjamin Franklin', maelzel: 'Maelzel, o showman', poe: 'Edgar Allan Poe',
  mason: 'Stevens T. Mason', lucas: 'Robert Lucas', wood: 'Joseph Wood, ajudante de xerife', one: 'One Stickney', two: 'Two Stickney', stickney: 'Major Stickney', wisco: 'O rapaz de Wisconsin', masonBola: 'Mason de capacete', lucasBola: 'Lucas de capacete',
};
const GRUPOS = { filha: 'Filha do Stickney', agrim: 'Agrimensor', nobre: 'Nobre da corte', dama: 'Dama da corte', vit: 'Londrino', povo: 'Gente da cidade', pass: 'Passageiro', sib: 'Siberiano', rio: 'Carioca', ban: 'Banhista', velho: 'Velho do vilarejo', ministro: 'Ministro' };
const nomeDe = (k) => NOMES[k] || (() => { const m = k.match(/^([a-z]+?)(\d+)$/i); return m && GRUPOS[m[1]] ? `${GRUPOS[m[1]]} ${m[2]}` : k.replace(/^./, (c) => c.toUpperCase()); })();
const eFigurante = (k) => { const m = k.match(/^([a-z]+?)\d+$/i); return !!(m && GRUPOS[m[1]]); };

const quando = (f) => { try { return fs.statSync(f).mtimeMs; } catch { return 0; } };
const lerJson = (f, p) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return p; } };
// Do mais antigo pro mais novo: cada vídeo copia o boneco.js do anterior e acrescenta, então o mais novo desenha por último
const videos = fs.readdirSync(path.join(ROOT, 'videos'), { withFileTypes: true }).filter((d) => d.isDirectory() && !/^[._]/.test(d.name)).map((d) => d.name)
  .filter((v) => fs.existsSync(path.join(ROOT, 'videos', v, 'film.js')))
  .sort((a, b) => quando(path.join(ROOT, 'videos', a, 'lib', 'boneco.js')) - quando(path.join(ROOT, 'videos', b, 'lib', 'boneco.js')));

const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg' };
const PAGINA = `<!doctype html><html><head><meta charset="utf-8">
<script type="importmap">{ "imports": { "three": "/node_modules/three/build/three.module.js", "three/addons/": "/node_modules/three/examples/jsm/" } }</script></head>
<body><script type="module">
window.fichas = async (video) => { const B = await import('/videos/' + video + '/lib/boneco.js'); return Object.keys(B.FICHAS); };
// Desenha numa folha grande, acha o contorno e centraliza num quadrado de 640 x 640, de fundo transparente
window.foto = async (video, chave) => {
  const B = await import('/videos/' + video + '/lib/boneco.js');
  const cv = document.createElement('canvas'); cv.width = 1800; cv.height = 1500;
  const c = cv.getContext('2d', { willReadFrequently: true });
  c.save(); c.translate(900, 1250); c.scale(3, 3);
  B.desenhaBoneco(c, B.FICHAS[chave], { boca: 'sorriso', olhar: [0, 0] });
  c.restore();
  const d = c.getImageData(0, 0, 1800, 1500).data;
  let x0 = 1800, x1 = 0, y0 = 1500, y1 = 0;
  for (let y = 0; y < 1500; y++) for (let x = 0; x < 1800; x++) if (d[(y * 1800 + x) * 4 + 3] > 8) { if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
  if (x1 <= x0 || y1 <= y0) return null;
  const s = document.createElement('canvas'); s.width = s.height = 640;
  const k = Math.min(584 / (x1 - x0 + 1), 584 / (y1 - y0 + 1)), w = (x1 - x0 + 1) * k, h = (y1 - y0 + 1) * k, g = s.getContext('2d');
  g.imageSmoothingQuality = 'high';
  g.drawImage(cv, x0, y0, x1 - x0 + 1, y1 - y0 + 1, (640 - w) / 2, 612 - h, w, h);
  return s.toDataURL('image/png');
};
window.pronto = true;
</script></body></html>`;
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  if (u === '/__elenco') { res.writeHead(200, { 'Content-Type': 'text/html' }); return res.end(PAGINA); }
  const p = path.join(ROOT, u);
  if (!p.startsWith(ROOT) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'Content-Type': MIME[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));

const chromium = await loadChromium();
const browser = await chromium.launch({ channel: 'chrome' });
const itens = new Map();
let tiradas = 0;
try {
  const page = await browser.newPage();
  page.on('pageerror', (e) => console.error('[página]', e.message));
  await page.goto(`http://127.0.0.1:${server.address().port}/__elenco`);
  await page.waitForFunction(() => window.pronto === true);
  // A última versão de cada ficha é a do vídeo mais novo que tem ela
  const dono = new Map(), bichos = new Set(['pinguim', 'camelo', 'cavalo']);
  for (const v of videos) {
    if (!fs.existsSync(path.join(ROOT, 'videos', v, 'lib', 'boneco.js'))) continue;
    for (const k of await page.evaluate((x) => window.fichas(x), v)) dono.set(k, v);
  }
  const filmes = Object.fromEntries(videos.map((v) => [v, fs.readFileSync(path.join(ROOT, 'videos', v, 'film.js'), 'utf8')]));
  const usaEm = (k) => videos.filter((v) => new RegExp(`['"\`]${k}['"\`]|FICHAS\\.${k}\\b`).test(filmes[v]));
  for (const [k, v] of dono) {
    const rel = `elenco/${k}.png`, f = path.join(REF, rel);
    if (TUDO || !fs.existsSync(f) || quando(f) < quando(path.join(ROOT, 'videos', v, 'lib', 'boneco.js'))) {
      const url = await page.evaluate(([a, b]) => window.foto(a, b), [v, k]);
      if (!url) { console.error(`Não consegui desenhar a ficha ${k}.`); continue; }
      fs.writeFileSync(f, Buffer.from(url.slice(url.indexOf(',') + 1), 'base64'));
      tiradas++;
    }
    const categoria = bichos.has(k) ? 'bichos' : eFigurante(k) ? 'figurantes' : 'personagens', nome = nomeDe(k);
    itens.set(`${categoria}/${k}`, { id: `${categoria}/${k}`, categoria, chave: k, nome, foto: rel, videos: usaEm(k), uso: `FICHAS.${k}, do lib/boneco.js de videos/${v}`,
      pedir: `usa ${nome.toLowerCase().startsWith('o ') || nome.toLowerCase().startsWith('a ') ? nome.toLowerCase() : nome} no vídeo` });
  }
} finally {
  await browser.close();
  server.close();
}

// Cenários e peças: o quadro do filme, recortado acima da legenda (ela fica a 70% da altura)
for (const v of videos) {
  const dir = path.join(ROOT, 'videos', v), cfg = lerJson(path.join(dir, 'cenarios.json'), null);
  let arquivos = [];
  try { arquivos = fs.readdirSync(path.join(dir, 'sets')).filter((f) => f.endsWith('.js')).map((f) => f.slice(0, -3)); } catch { /* sem cenários 3D */ }
  const lista = [...Object.entries((cfg && cfg.cenarios) || {}).map(([k, x]) => ['cenarios', k, x]), ...Object.entries((cfg && cfg.pecas) || {}).map(([k, x]) => ['pecas', k, x])];
  for (const a of arquivos) if (!lista.some(([cat, , x]) => cat === 'cenarios' && (x.arquivo || '') === a) && !lista.some(([cat, k]) => cat === 'cenarios' && k === a)) lista.push(['cenarios', a, { nome: a.replace(/^./, (c) => c.toUpperCase()) }]);
  const faltam = lista.filter(([cat, k, x]) => x.t != null && (TUDO || !fs.existsSync(path.join(FOTOS, `${cat}-${v}-${k}.jpg`)) || quando(path.join(FOTOS, `${cat}-${v}-${k}.jpg`)) < quando(path.join(dir, 'cenarios.json'))));
  if (faltam.length) {
    const noQuadro = (t) => Math.round(t * 30) / 30;
    const tempos = [...new Set(faltam.map(([, , x]) => noQuadro(x.t)))];
    const r = spawnSync(process.execPath, ['ferramentas/render.mjs', '--film', `videos/${v}`, '--format', '9x16', '--gpu', '--fps', '30', '--noblur', '--workers', '3', '--at', tempos.map((t) => t.toFixed(3)).join(',')], { cwd: ROOT, encoding: 'utf8' });
    if (r.status !== 0) { console.error(r.stdout, r.stderr); process.exit(1); }
    for (const [cat, k, x] of faltam) {
      const still = path.join(ROOT, 'out', 'videos', v, 'stills', `t${noQuadro(x.t).toFixed(3)}_9x16.png`);
      const c = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', still, '-vf', 'crop=1080:1290:0:0,scale=600:-2:flags=lanczos', '-q:v', '3', path.join(FOTOS, `${cat}-${v}-${k}.jpg`)], { encoding: 'utf8' });
      if (c.status !== 0) { console.error(c.stderr); process.exit(1); }
      tiradas++;
    }
    for (const t of tempos) fs.rmSync(path.join(ROOT, 'out', 'videos', v, 'stills', `t${t.toFixed(3)}_9x16.png`), { force: true });
  }
  for (const [cat, k, x] of lista) {
    const rel = `fotos/${cat}-${v}-${k}.jpg`;
    itens.set(`${cat}/${v}-${k}`, { id: `${cat}/${v}-${k}`, categoria: cat, chave: `${v}-${k}`, nome: x.nome || k, sobre: x.sobre || '', foto: fs.existsSync(path.join(REF, rel)) ? rel : null, videos: [v],
      uso: x.uso || `sets/${x.arquivo || k}.js de videos/${v}`, pedir: x.pedir || `usa ${x.nome ? x.nome.toLowerCase() : k}, do vídeo ${v}, no vídeo novo` });
  }
}

const ordem = { cenarios: 0, pecas: 1, personagens: 2, bichos: 3, figurantes: 4 };
const saida = [...itens.values()].sort((a, b) => ordem[a.categoria] - ordem[b.categoria]);
fs.writeFileSync(path.join(REF, 'catalogo.json'), JSON.stringify({ feito: new Date().toISOString(), itens: saida }, null, 1) + '\n');
console.log(`${saida.length} itens no catálogo (${tiradas} fotos novas) -> referencias/catalogo.json`);
