// Gera a narração com a voz do canal (ElevenLabs) e grava os tempos reais de cada palavra no roteiro.json.
//   node ferramentas/voz.mjs <pasta do vídeo>     (lê <pasta>/frases.txt)
// Saídas: <pasta>/audio/voz.wav, <pasta>/roteiro.json e <pasta>/film.json (duração nova).
// Cada frase fica guardada em <pasta>/narracao/: rodar de novo com o mesmo texto não gasta crédito.
// A chave é lida do .env da Máquina, pelo mesmo código que ela usa, e nunca é mostrada nem copiada pra cá.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';

const MAQUINA = 'C:/Users/Garapa/Desktop/VIDEOS VIRAIS 3D/maquina-preguica-3d';
const V = createRequire(import.meta.url)(`${MAQUINA}/motor/voz.js`);
const pasta = process.argv[2];
if (!pasta || !fs.existsSync(path.join(pasta, 'frases.txt'))) { console.error('uso: node ferramentas/voz.mjs <pasta do vídeo com frases.txt>'); process.exit(1); }

// A voz do canal vem das preferências (canal/identidade.md, o bloco "No roteiro.json"; o painel muda lá). Sem o arquivo,
// vale o padrão: a voz do "Isso Existe" (Antonio de Jesus), com os mesmos ajustes dos vídeos da Máquina.
// A ordem das chaves do CFG não muda: ela entra no nome das falas guardadas em narracao/.
const blocoDoCanal = (() => {
  try {
    const t = fs.readFileSync(new URL('../canal/identidade.md', import.meta.url), 'utf8');
    return JSON.parse(`{${t.match(/## No roteiro\.json[\s\S]*?```json\s*([\s\S]*?)```/)[1].trim().replace(/,\s*$/, '')}}`);
  } catch { return {}; }
})();
const vozCanal = blocoDoCanal.voz || {};
const CFG = {
  id: vozCanal.id || 'MK5tXPmT83J5SUlpUo4K', modelo: vozCanal.modelo || 'eleven_multilingual_v2',
  estabilidade: vozCanal.estabilidade ?? 0.45, similaridade: vozCanal.similaridade ?? 0.8, estilo: vozCanal.estilo ?? 0.25, velocidade: vozCanal.velocidade ?? 1.1,
};
const ALVO_PPM = blocoDoCanal.alvoPpm || 172, FATOR_MAX = 1.35, INICIO = 0.12, CAUDA = 2.0, SR = 48000;
const PAUSA = { ':': 0.12, '.': 0.24, '?': 0.3, '!': 0.26, ',': 0.1, '...': 0.3 };

const brutas = fs.readFileSync(path.join(pasta, 'frases.txt'), 'utf8').split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
// <pasta>/voz.json (opcional):
//   { "juntar": [[0, 1]] } fala essas frases de uma vez só, sem emenda no meio
//   (use quando uma frase continua a outra: separada, a segunda pode sair baixa ou com outro tom)
//   { "pronuncia": { "Zhang": "Djâng" } } a voz lê a grafia da direita e a legenda continua mostrando a da esquerda
//   (troque sempre uma palavra por uma palavra, senão os tempos da legenda não batem)
//   { "vozes": { "vo": { "id": "<voice_id>", "estabilidade": 0.4, "estilo": 0.45, "velocidade": 1,
//                        "ritmo": "natural", "efeito": "<filtro do ffmpeg>" } },
//     "falas": { "7": "vo" } }
//   dá outra voz às falas dos personagens (a frase 7 com a voz "vo"). A narração continua com a voz do canal.
//   "ritmo": "natural" deixa a fala sem a aceleração da narração; "efeito" passa a fala por um filtro do ffmpeg
//   que não muda a duração (ex.: voz de monstro).
//   { "narrador": { "id": "<voice_id>" } } troca a voz da narração só neste vídeo (ex.: a versão em outra língua);
//   aceita as mesmas chaves da voz do canal (id, modelo, estabilidade, similaridade, estilo, velocidade)
//   { "pausa": { "11": 5.5 }, "cauda": 5 } dá segundos de silêncio depois da frase 11, pra cena sem fala, e o tempo
//   do vídeo depois da última palavra (o padrão é 2). Em frases juntas, a pausa vale depois da última do grupo.
const arqVoz = path.join(pasta, 'voz.json');
const cfgVoz = fs.existsSync(arqVoz) ? JSON.parse(fs.readFileSync(arqVoz, 'utf8')) : {};
if (cfgVoz.narrador) for (const k of Object.keys(CFG)) if (cfgVoz.narrador[k] !== undefined) CFG[k] = cfgVoz.narrador[k];
const juntar = cfgVoz.juntar || [];
const PAUSA_EXTRA = cfgVoz.pausa || {}, CAUDA_VIDEO = cfgVoz.cauda ?? CAUDA;
const pronuncia = Object.entries(cfgVoz.pronuncia || {});
const VOZES = cfgVoz.vozes || {}, QUEM = cfgVoz.falas || {};
const textos = brutas.map((t) => pronuncia.reduce((s, [de, para]) => s.replace(new RegExp(`\\b${de}\\b`, 'g'), para), t.replace(/["“”]/g, '')));
const blocos = [];
for (let i = 0; i < textos.length; i++) {
  const g = juntar.find((b) => b[0] === i);
  if (g) { blocos.push(g); i = g.at(-1); } else blocos.push([i]);
}
const falas = blocos.map((b) => b.map((i) => textos[i]).join(' '));
for (const k of Object.keys(PAUSA_EXTRA)) if (!blocos.some((b) => b.at(-1) === +k)) { console.error(`A pausa da frase ${k} não vale: ela está no meio de frases juntas (ponha na última do grupo).`); process.exit(1); }
// quem fala cada bloco (null = narrador) e com que ajustes; a ordem das chaves do CFG não muda
const quemBloco = blocos.map((b) => {
  const q = [...new Set(b.map((i) => QUEM[i] ?? null))];
  if (q.length > 1) { console.error(`As frases ${b.join(', ')} estão juntas mas têm vozes diferentes.`); process.exit(1); }
  if (q[0] && !VOZES[q[0]]) { console.error(`A voz "${q[0]}" não está em "vozes" no voz.json.`); process.exit(1); }
  return q[0];
});
const cfgDe = (q) => {
  if (!q) return CFG;
  const v = VOZES[q];
  return { id: v.id, modelo: v.modelo || CFG.modelo, estabilidade: v.estabilidade ?? CFG.estabilidade, similaridade: v.similaridade ?? CFG.similaridade, estilo: v.estilo ?? CFG.estilo, velocidade: v.velocidade ?? 1 };
};
const cfgBloco = quemBloco.map(cfgDe);
const ALVO_ATIVO = -16, CORRECAO = 0.85, TETO = -1;   // nivela o volume de cada fala, sem apagar toda a variação

const chave = V.carregarEnv(MAQUINA);
if (!chave) { console.error('Sem chave da ElevenLabs no .env da Máquina.'); process.exit(1); }

const dir = path.join(pasta, 'narracao');
fs.mkdirSync(dir, { recursive: true });
const guardado = (t, cfg = CFG) => {
  const h = crypto.createHash('sha1').update(JSON.stringify([cfg, t])).digest('hex').slice(0, 16);
  return { mp3: path.join(dir, `${h}.mp3`), json: path.join(dir, `${h}.json`) };
};
const falta = falas.filter((t, i) => !fs.existsSync(guardado(t, cfgBloco[i]).mp3)).reduce((n, t) => n + t.length, 0);
if (falta) {
  const c = await V.contaElevenlabs(chave);
  if (!c.ok) { console.error('ElevenLabs recusou a conta:', c.erro, c.msg || ''); process.exit(1); }
  if (c.restante < falta && !c.estende) { console.error(`Faltam créditos: precisa de ${falta}, sobram ${c.restante}.`); process.exit(1); }
  console.log(`ElevenLabs: vai gastar uns ${falta} créditos (sobram ${c.restante} no plano).`);
}

async function falar(texto, anterior, proximo, cfg = CFG) {
  const g = guardado(texto, cfg);
  if (fs.existsSync(g.mp3) && fs.existsSync(g.json)) return { ...g, al: JSON.parse(fs.readFileSync(g.json, 'utf8')) };
  for (let tentativa = 1; ; tentativa++) {
    let res, erro = null;
    try {
      res = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${cfg.id}/with-timestamps?output_format=mp3_44100_128`, {
        method: 'POST',
        headers: { 'xi-api-key': chave, 'Content-Type': 'application/json' },
        body: JSON.stringify({
          text: texto, model_id: cfg.modelo, previous_text: anterior || undefined, next_text: proximo || undefined,
          voice_settings: { stability: cfg.estabilidade, similarity_boost: cfg.similaridade, style: cfg.estilo, speed: cfg.velocidade, use_speaker_boost: true },
        }),
        signal: AbortSignal.timeout(120000),
      });
    } catch (e) { erro = e; }
    if (res && res.ok) {
      const r = await res.json();
      fs.writeFileSync(g.mp3, Buffer.from(r.audio_base64, 'base64'));
      fs.writeFileSync(g.json, JSON.stringify(r.alignment));
      return { ...g, al: r.alignment };
    }
    if (tentativa >= 3 || (res && res.status < 500 && res.status !== 429)) {
      const info = res ? V.erroElevenlabs(res.status, await res.text()) : { tipo: 'rede', msg: erro.message };
      console.error(`Falhou na frase "${texto}": ${info.tipo} ${info.msg || ''}`); process.exit(1);
    }
    await new Promise((ok) => setTimeout(ok, 5000 * tentativa));
  }
}

// 1. fala cada frase e separa as palavras pelo tempo de cada letra
const fatias = [];
const mesma = (i, j) => j >= 0 && j < falas.length && quemBloco[i] === quemBloco[j];   // contexto só da mesma voz
for (let i = 0; i < falas.length; i++) {
  const r = await falar(falas[i], mesma(i, i - 1) ? falas[i - 1] : undefined, mesma(i, i + 1) ? falas[i + 1] : undefined, cfgBloco[i]);
  const { characters: ch, character_start_times_seconds: ini, character_end_times_seconds: fim } = r.al;
  const pal = []; let atual = null;
  ch.forEach((c, k) => {
    if (/\s/.test(c)) { atual = null; return; }
    if (!atual) { atual = { w: '', ini: ini[k], fim: fim[k] }; pal.push(atual); }
    atual.w += c; atual.fim = fim[k];
  });
  const esperadas = falas[i].split(/\s+/).length;
  if (pal.length !== esperadas) { console.error(`Fala ${i}: ${esperadas} palavras no texto, ${pal.length} no áudio.`); process.exit(1); }
  fatias.push({ mp3: r.mp3, pal, s0: Math.max(0, pal[0].ini - 0.03), e0: pal.at(-1).fim + 0.1 });
}

// 2. acelera pra chegar no ritmo do canal (no máximo 1,35x), como a Máquina faz
// o ritmo é medido só na narração; as falas dos personagens seguem a narração, ou o próprio ritmo com "ritmo": "natural"
const doNarrador = fatias.filter((f, i) => !quemBloco[i]);
const base = doNarrador.length ? doNarrador : fatias;
const nPal = base.reduce((n, f) => n + f.pal.length, 0);
const natural = base.reduce((s, f) => s + (f.e0 - f.s0) + 0.1, 0);
const ppm = nPal / (natural / 60);
const fator = Math.min(FATOR_MAX, Math.max(1, ALVO_PPM / ppm));
const fatorBloco = quemBloco.map((q) => (q && VOZES[q].ritmo === 'natural' ? 1 : fator));
console.log(`voz: ${ppm.toFixed(0)} palavras/min natural -> ${fator.toFixed(3)}x -> ${(ppm * fator).toFixed(0)} palavras/min`);

// 3. monta a faixa inteira e os tempos reais
const pedacos = []; let t = INICIO; const frases = [];
fatias.forEach((f, i) => {
  const fb = fatorBloco[i], efeito = quemBloco[i] && VOZES[quemBloco[i]].efeito ? `,${VOZES[quemBloco[i]].efeito}` : '';
  const r = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-i', f.mp3, '-af',
    `atrim=${f.s0.toFixed(3)}:${f.e0.toFixed(3)},asetpts=PTS-STARTPTS,atempo=${fb.toFixed(4)}${efeito},atrim=0:${((f.e0 - f.s0) / fb).toFixed(3)},afade=t=out:st=${Math.max(0, (f.e0 - f.s0) / fb - 0.03).toFixed(3)}:d=0.03`,
    '-ar', String(SR), '-ac', '1', '-f', 's16le', '-'], { maxBuffer: 1 << 28 });
  if (r.status !== 0) { console.error(String(r.stderr)); process.exit(1); }
  // nivela: mede só os trechos com fala e aplica o ganho, sem passar do teto
  const n = r.stdout.length / 2, jan = Math.round(0.02 * SR), rmsJ = [];
  let pico = 0;
  for (let k = 0; k + jan <= n; k += jan) {
    let s = 0;
    for (let q = 0; q < jan; q++) { const v = r.stdout.readInt16LE((k + q) * 2) / 32768; s += v * v; pico = Math.max(pico, Math.abs(v)); }
    rmsJ.push(Math.sqrt(s / jan));
  }
  const lim = Math.max(...rmsJ) * 0.1, ativos = rmsJ.filter((v) => v > lim);
  const ativo = 20 * Math.log10(Math.sqrt(ativos.reduce((a, v) => a + v * v, 0) / ativos.length));
  const ganho = Math.min((ALVO_ATIVO - ativo) * CORRECAO, TETO - 20 * Math.log10(pico));
  const g = 10 ** (ganho / 20);
  for (let k = 0; k < n; k++) r.stdout.writeInt16LE(Math.max(-32768, Math.min(32767, Math.round(r.stdout.readInt16LE(k * 2) * g))), k * 2);
  console.log(`fala ${String(i).padStart(2)}: ${ativo.toFixed(1)} dB, ganho ${ganho >= 0 ? '+' : ''}${ganho.toFixed(1)} dB${quemBloco[i] ? ` (${quemBloco[i]})` : ''}`);
  pedacos.push({ em: t, pcm: r.stdout });
  // reparte as palavras da fala entre as frases do bloco
  let w0 = 0;
  for (const fi of blocos[i]) {
    const brutasPal = brutas[fi].split(/\s+/);
    const palavras = f.pal.slice(w0, w0 + brutasPal.length).map((p, j) => ({
      w: brutasPal[j].replace(/["“”]/g, ''),
      t0: +(t + (p.ini - f.s0) / fb).toFixed(3), t1: +(t + (p.fim - f.s0) / fb).toFixed(3),
    }));
    w0 += brutasPal.length;
    frases.push({ texto: brutas[fi], t0: palavras[0].t0, t1: palavras.at(-1).t1, palavras, ...(quemBloco[i] ? { quem: quemBloco[i] } : {}) });
  }
  const fimTxt = falas[i].endsWith('...') ? '...' : falas[i].slice(-1);
  t += n / SR + (PAUSA[fimTxt] ?? 0.1) + (PAUSA_EXTRA[blocos[i].at(-1)] ?? 0);
});
const duracao = +(frases.at(-1).t1 + CAUDA_VIDEO).toFixed(2);

const nAmostras = Math.ceil(duracao * SR);
const dados = Buffer.alloc(nAmostras * 2);
for (const { em, pcm } of pedacos) pcm.copy(dados, Math.floor(em * SR) * 2);
const cab = Buffer.alloc(44);
cab.write('RIFF', 0); cab.writeUInt32LE(36 + dados.length, 4); cab.write('WAVEfmt ', 8); cab.writeUInt32LE(16, 16);
cab.writeUInt16LE(1, 20); cab.writeUInt16LE(1, 22); cab.writeUInt32LE(SR, 24); cab.writeUInt32LE(SR * 2, 28); cab.writeUInt16LE(2, 32); cab.writeUInt16LE(16, 34);
cab.write('data', 36); cab.writeUInt32LE(dados.length, 40);
fs.mkdirSync(path.join(pasta, 'audio'), { recursive: true });
fs.writeFileSync(path.join(pasta, 'audio', 'voz.wav'), Buffer.concat([cab, dados]));

// 4. roteiro e duração (guarda o estimado uma vez, pra comparar)
const arq = path.join(pasta, 'roteiro.json'), est = path.join(pasta, 'roteiro-estimado.json');
if (fs.existsSync(arq) && !fs.existsSync(est) && JSON.parse(fs.readFileSync(arq, 'utf8')).estimado) fs.copyFileSync(arq, est);
const vozesUsadas = Object.fromEntries([...new Set(quemBloco.filter(Boolean))].map((q) => [q, { ...cfgDe(q), ritmo: VOZES[q].ritmo || 'narracao' }]));
fs.writeFileSync(arq, JSON.stringify({ duracao, estimado: false, voz: { ...CFG, fator: +fator.toFixed(4), ...(Object.keys(vozesUsadas).length ? { personagens: vozesUsadas } : {}) }, frases }, null, 1));
const fj = path.join(pasta, 'film.json');
const cfgFilm = JSON.parse(fs.readFileSync(fj, 'utf8')); cfgFilm.duration = duracao;
fs.writeFileSync(fj, JSON.stringify(cfgFilm, null, 1));
frases.forEach((f, i) => console.log(String(i).padStart(2), f.t0.toFixed(2).padStart(6), f.t1.toFixed(2).padStart(6), f.texto));
console.log('duração', duracao);
if (falta) { const c = await V.contaElevenlabs(chave); if (c.ok) console.log(`Créditos gastos: ${falta}. Sobraram ${c.restante}.`); }
