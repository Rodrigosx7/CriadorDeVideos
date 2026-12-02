// Ouve a narração de um vídeo de referência (ElevenLabs Scribe), pra pegar a história quando ele não tem legenda na tela.
//   node ferramentas/transcrever.mjs <video ou audio> <saida.json>
// Mostra o texto com o tempo de cada trecho e quantos créditos gastou. A chave é lida do .env da Máquina, pelo mesmo
// código que ela usa, e nunca é mostrada nem copiada pra cá. A transcrição é só pra entender a história: o roteiro é
// escrito com frases próprias (LEIA-ME, "Fazer a narração").
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createRequire } from 'node:module';
import { spawnSync } from 'node:child_process';

const MAQUINA = 'C:/Users/Garapa/Desktop/VIDEOS VIRAIS 3D/maquina-preguica-3d';
const V = createRequire(import.meta.url)(`${MAQUINA}/motor/voz.js`);
const [entrada, saida] = process.argv.slice(2);
if (!entrada || !saida || !fs.existsSync(entrada)) { console.error('uso: node ferramentas/transcrever.mjs <video ou audio> <saida.json>'); process.exit(1); }

const { chave } = V.chaveElevenlabs(MAQUINA);
if (!chave) { console.error('Sem chave da ElevenLabs no .env da Máquina.'); process.exit(1); }

// Só o áudio, leve: é o que vai pra ElevenLabs
const tmp = path.join(os.tmpdir(), `transcrever-${process.pid}.mp3`);
const ff = spawnSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', entrada, '-vn', '-ac', '1', '-ar', '16000', '-b:a', '48k', tmp], { encoding: 'utf8' });
if (ff.status !== 0) { console.error('Não consegui extrair o áudio:', ff.stderr); process.exit(1); }

const antes = await V.contaElevenlabs(chave);
const form = new FormData();
form.append('model_id', 'scribe_v1');
form.append('timestamps_granularity', 'word');
form.append('file', new Blob([fs.readFileSync(tmp)], { type: 'audio/mpeg' }), 'audio.mp3');
fs.rmSync(tmp, { force: true });
const res = await fetch('https://api.elevenlabs.io/v1/speech-to-text', { method: 'POST', headers: { 'xi-api-key': chave }, body: form });
const corpo = await res.text();
if (!res.ok) { console.error('A ElevenLabs recusou:', res.status, corpo.slice(0, 300)); process.exit(1); }
const j = JSON.parse(corpo);
fs.mkdirSync(path.dirname(saida), { recursive: true });
fs.writeFileSync(saida, JSON.stringify(j, null, 1));

// Junta as palavras em trechos, separados pelas pausas
const palavras = (j.words || []).filter((w) => w.type === 'word');
let trecho = [], ini = 0;
const solta = () => { if (trecho.length) console.log(`[${ini.toFixed(1)}] ${trecho.join(' ')}`); trecho = []; };
palavras.forEach((w, i) => {
  if (!trecho.length) ini = w.start;
  trecho.push(w.text);
  const prox = palavras[i + 1];
  if (!prox || prox.start - w.end > 0.28 || /[.!?]$/.test(w.text)) solta();
});
const depois = await V.contaElevenlabs(chave);
if (antes.ok && depois.ok) console.log(`\nCréditos: ${antes.restante} -> ${depois.restante} (gastou ${antes.restante - depois.restante}).`);
console.log(`Idioma: ${j.language_code || '?'} · ${palavras.length} palavras -> ${saida}`);
