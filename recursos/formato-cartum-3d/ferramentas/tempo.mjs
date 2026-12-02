// Estima o tempo de cada palavra (enquanto não há voz) e grava <pasta>/roteiro.json.
//   node ferramentas/tempo.mjs <pasta do vídeo>        (lê <pasta>/frases.txt: uma frase por linha)
// Quando a narração existir, troque os tempos pelos reais (mesmo formato) e o filme se ajusta sozinho:
// os planos do film.js começam em palavras (F(i) = frase i, P(i, j) = palavra j da frase i).
// Do <pasta>/voz.json, se existir, valem a "pausa" e a "cauda" (os silêncios das cenas sem fala) e as falas dos
// personagens com "ritmo": "natural", que saem um pouco mais devagar que a narração.
import fs from 'node:fs';
import path from 'node:path';

const pasta = process.argv[2] || 'duelo';
const FRASES = fs.readFileSync(path.join(pasta, 'frases.txt'), 'utf8').split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
const arqVoz = path.join(pasta, 'voz.json');
const cfgVoz = fs.existsSync(arqVoz) ? JSON.parse(fs.readFileSync(arqVoz, 'utf8')) : {};
const PAUSA_EXTRA = cfgVoz.pausa || {}, VOZES = cfgVoz.vozes || {}, QUEM = cfgVoz.falas || {};
const SIL_POR_S = 6.6;          // ~172 palavras/min, o ritmo da voz do canal
const NATURAL = 0.86;           // fala de personagem sem a aceleração da narração
const PAUSA = { ',': 0.12, ':': 0.22, '.': 0.32, '?': 0.35, '!': 0.35, '...': 0.5 };
const ENTRE_FRASES = 0.08;
const silabas = (w) => Math.max(1, (w.toLowerCase().match(/[aeiouáéíóúâêôãõàü]+/g) || []).length);

let t = 0.12;
const frases = FRASES.map((texto, i) => {
  const quem = QUEM[i] ?? null, ritmo = quem && VOZES[quem]?.ritmo === 'natural' ? SIL_POR_S * NATURAL : SIL_POR_S;
  const palavras = texto.split(/\s+/).map((bruta) => {
    const limpa = bruta.replace(/["“”]/g, '');
    const dur = silabas(limpa.replace(/[^\p{L}-]/gu, '')) / ritmo + 0.03;
    const p = { w: limpa, t0: +t.toFixed(3), t1: +(t + dur).toFixed(3) };
    t += dur;
    const fim = limpa.endsWith('...') ? '...' : limpa.slice(-1);
    if (PAUSA[fim]) t += PAUSA[fim];
    return p;
  });
  const f = { texto, t0: palavras[0].t0, t1: palavras.at(-1).t1, palavras, ...(quem ? { quem } : {}) };
  t += ENTRE_FRASES + (PAUSA_EXTRA[i] ?? 0);
  return f;
});
const dur = +(cfgVoz.cauda !== undefined ? frases.at(-1).t1 + cfgVoz.cauda : t + 1.6).toFixed(2);
fs.writeFileSync(path.join(pasta, 'roteiro.json'), JSON.stringify({ duracao: dur, estimado: true, frases }, null, 1));
frases.forEach((f, i) => console.log(String(i).padStart(2), f.t0.toFixed(2).padStart(6), f.t1.toFixed(2).padStart(6), f.texto));
console.log('duração', dur);
