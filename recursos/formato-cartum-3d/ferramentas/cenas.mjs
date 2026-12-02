// A revisão das cenas: uma foto por plano do vídeo, pro painel (a pessoa marca Gostei ou Mudar em cada uma).
//   node ferramentas/cenas.mjs <tema>          (ou videos/<tema>; rode de dentro da pasta do formato)
// Saídas: videos/<tema>/testes/cena-01.jpg, cena-02.jpg... e videos/<tema>/testes/cenas.json
// Cada foto sai do próprio filme, com o seek(t) de sempre, a 60% do plano: é o mesmo quadro que vai pro vídeo.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

const FPS = 30;
const tema = String(process.argv[2] || '').replace(/\\/g, '/').replace(/^\.?\/?(videos\/)?/, '').replace(/\/+$/, '');
const film = `videos/${tema}`;
if (!tema || !fs.existsSync(path.join(film, 'index.html'))) {
  console.error('uso: node ferramentas/cenas.mjs <tema>   (precisa de videos/<tema>/index.html; rode de dentro da pasta do formato)');
  process.exit(1);
}

const render = (...a) => {
  const r = spawnSync(process.execPath, ['ferramentas/render.mjs', '--film', film, '--format', '9x16', '--gpu', '--fps', String(FPS), '--noblur', ...a], { encoding: 'utf8' });
  if (r.status !== 0) { console.error(r.stdout, r.stderr); process.exit(1); }
  if (r.stderr.trim()) console.error(r.stderr.trim());   // erro de plano não derruba o render: tem que aparecer aqui
  return r.stdout;
};
const lerJson = (f, padrao) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return padrao; } };

const roteiro = lerJson(path.join(film, 'roteiro.json'), {});
const frases = roteiro.frases || [];
const duracao = Number(lerJson(path.join(film, 'film.json'), {}).duration || roteiro.duracao || 0);
const fraseEm = (t) => {
  let melhor = null, dist = Infinity;
  for (const f of frases) {
    const d = t < f.t0 ? f.t0 - t : t > f.t1 ? t - f.t1 : 0;
    if (d < dist) { dist = d; melhor = f; }
  }
  return melhor ? melhor.texto : '';
};

render('--planos');
const planos = lerJson(path.join('out', film, 'planos.json'), []);
const noQuadro = (t) => Math.round(Math.min(Math.max(t, 0), Math.max(duracao - 0.1, 0)) * FPS) / FPS;
// Sem a lista de planos no film.js (window.PLANOS), sai uma foto por frase
const cenas = (planos.length
  ? planos.map((p) => ({ plano: p.nome || '', t: noQuadro(p.a + (Math.min(p.b, duracao || p.b) - p.a) * 0.6) }))
  : frases.map((f) => ({ plano: '', t: noQuadro((f.t0 + f.t1) / 2) })))
  .map((c, i) => ({ n: i + 1, ...c, texto: fraseEm(c.t), imagem: `testes/cena-${String(i + 1).padStart(2, '0')}.jpg` }));
if (!cenas.length) { console.error('Esse vídeo não tem planos nem frases.'); process.exit(1); }

const tempos = [...new Set(cenas.map((c) => c.t))];
console.log(`${film}: ${cenas.length} cenas (${planos.length ? 'uma por plano' : 'uma por frase'}).`);
render('--at', tempos.map((t) => t.toFixed(3)).join(','), '--workers', '4');

const testes = path.join(film, 'testes');
fs.mkdirSync(testes, { recursive: true });
for (const f of fs.readdirSync(testes)) if (/^cena-\d+\.jpg$/.test(f)) fs.rmSync(path.join(testes, f));
const still = (t) => path.join('out', film, 'stills', `t${t.toFixed(3)}_9x16.png`);
for (const c of cenas) {
  const r = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', still(c.t), '-vf', 'scale=540:960:flags=lanczos', '-q:v', '3', path.join(film, c.imagem)], { encoding: 'utf8' });
  if (r.status !== 0) { console.error(`Não consegui converter a cena ${c.n}:`, r.stderr); process.exit(1); }
}
for (const t of tempos) fs.rmSync(still(t), { force: true });

fs.writeFileSync(path.join(testes, 'cenas.json'), JSON.stringify({ feito: new Date().toISOString(), cenas }, null, 1) + '\n');
console.log(`Pronto: ${path.join(testes, 'cenas.json')}`);
console.log(`PRA IA: mostre as cenas no painel (npm run painel -- ${tema}) e peça pra pessoa marcar Gostei ou Mudar em cada uma.`);
