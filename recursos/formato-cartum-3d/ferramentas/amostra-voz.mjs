// Amostras curtas de voz (ElevenLabs) pra escolher as vozes dos personagens, sem mostrar a chave.
//   node ferramentas/amostra-voz.mjs <lista.json>
// lista.json: [{ "arquivo": "saida.mp3", "id": "<voice_id>", "texto": "...", "estabilidade": 0.45, "estilo": 0.35, "velocidade": 1 }]
// Cada amostra gasta os caracteres do texto. A que já existe não é gerada de novo.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

const MAQUINA = 'C:/Users/Garapa/Desktop/VIDEOS VIRAIS 3D/maquina-preguica-3d';
const V = createRequire(import.meta.url)(`${MAQUINA}/motor/voz.js`);
const chave = V.carregarEnv(MAQUINA);
if (!chave) { console.error('Sem chave da ElevenLabs no .env da Máquina.'); process.exit(1); }
const lista = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));

const antes = await V.contaElevenlabs(chave);
for (const a of lista) {
  if (fs.existsSync(a.arquivo)) { console.log(`já existe: ${a.arquivo}`); continue; }
  const res = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${a.id}?output_format=mp3_44100_128`, {
    method: 'POST',
    headers: { 'xi-api-key': chave, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      text: a.texto, model_id: a.modelo || 'eleven_multilingual_v2',
      voice_settings: { stability: a.estabilidade ?? 0.45, similarity_boost: a.similaridade ?? 0.8, style: a.estilo ?? 0.35, speed: a.velocidade ?? 1, use_speaker_boost: true },
    }),
    signal: AbortSignal.timeout(90000),
  });
  if (!res.ok) { const e = V.erroElevenlabs(res.status, await res.text()); console.log(`FALHOU ${a.arquivo}: ${res.status} ${e.tipo} ${e.msg || ''}`); continue; }
  fs.mkdirSync(path.dirname(a.arquivo), { recursive: true });
  fs.writeFileSync(a.arquivo, Buffer.from(await res.arrayBuffer()));
  console.log(`ok: ${a.arquivo} (${a.texto.length} letras)`);
}
const depois = await V.contaElevenlabs(chave);
if (antes.ok && depois.ok) console.log(`Créditos: ${antes.restante} -> ${depois.restante} (gastou ${antes.restante - depois.restante}).`);
