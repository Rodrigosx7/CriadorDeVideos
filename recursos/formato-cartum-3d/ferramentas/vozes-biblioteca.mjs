// Procura vozes de português do Brasil na biblioteca da ElevenLabs (Voice Library), sem mostrar a chave.
//   node ferramentas/vozes-biblioteca.mjs [female|male] [young|middle_aged|old] [palavra de busca]
// A chave é lida do .env da Máquina, pelo mesmo código que ela usa, e nunca é mostrada nem copiada pra cá.
import { createRequire } from 'node:module';

const MAQUINA = 'C:/Users/Garapa/Desktop/VIDEOS VIRAIS 3D/maquina-preguica-3d';
const V = createRequire(import.meta.url)(`${MAQUINA}/motor/voz.js`);
const chave = V.carregarEnv(MAQUINA);
if (!chave) { console.error('Sem chave da ElevenLabs no .env da Máquina.'); process.exit(1); }

// Outra língua (opcional): --lingua=en e, pra filtrar o sotaque, --sotaque=british. Sem elas, é o mesmo de sempre.
const opc = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => a.slice(2).split('=')));
const [genero, idade, busca] = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const lingua = opc.lingua || 'pt', filtro = lingua === 'pt' ? /bra|pt-br/i : opc.sotaque ? new RegExp(opc.sotaque, 'i') : null;
const q = new URLSearchParams({ page_size: '100', language: lingua, sort: 'cloned_by_count' });
if (genero) q.set('gender', genero);
if (idade) q.set('age', idade);
if (busca) q.set('search', busca);
const r = await fetch(`https://api.elevenlabs.io/v1/shared-voices?${q}`, { headers: { 'xi-api-key': chave }, signal: AbortSignal.timeout(20000) });
if (!r.ok) { const e = V.erroElevenlabs(r.status, await r.text()); console.error('ElevenLabs recusou:', e.tipo, e.msg || ''); process.exit(1); }
const { voices = [] } = await r.json();
const br = voices.filter((v) => !filtro || filtro.test(lingua === 'pt' ? `${v.accent} ${v.locale} ${JSON.stringify(v.verified_languages || [])}` : `${v.accent} ${v.locale}`));
for (const v of br) {
  console.log([
    v.name, `id ${v.voice_id}`, `dono ${v.public_owner_id}`, [v.gender, v.age, v.accent, v.locale].join('/'),
    v.descriptive || '', v.use_case || '', `clonada ${v.cloned_by_count ?? '?'}x`, `uso1a ${v.usage_character_count_1y ?? '?'}`,
    v.free_users_allowed ? 'livre' : 'pago', v.category || '',
  ].join(' · '));
  if (v.description) console.log('   ', v.description.replace(/\s+/g, ' ').slice(0, 220));
  if (v.preview_url) console.log('    previa:', v.preview_url);
}
console.log(`\n${br.length} de ${voices.length} ${lingua === 'pt' ? 'com sotaque brasileiro' : opc.sotaque ? `com sotaque ${opc.sotaque}` : `em ${lingua}`}.`);
