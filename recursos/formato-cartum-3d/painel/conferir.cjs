// O que precisa estar pronto pra fazer vídeo cartoon: os programas, a voz e as preferências do canal.
//   npm run conferir     mostra a lista no terminal
// O painel usa a mesma lista no quadro "Como está o formato", em "Comece aqui".
// A chave da ElevenLabs é só usada pra perguntar quantos créditos sobram: nunca aparece aqui nem sai da Máquina.
const fs = require('fs');
const path = require('path');
const { spawnSync } = require('child_process');
const C = require('./canal-arquivos.cjs');

const { RAIZ, MAQUINA, MODELO, campo, REDES, secoes } = C;
const arq = (...p) => path.join(RAIZ, ...p);
const roda = (cmd, args, ms = 15000) => { try { return spawnSync(cmd, args, { encoding: 'utf8', timeout: ms, windowsHide: true }); } catch { return { status: 1, stdout: '', stderr: '' }; } };
const mil = (n) => Math.round(n || 0).toLocaleString('pt-BR');

function it(chave, status, titulo, detalhe = '', onde = '') { return { chave, status, titulo, detalhe, onde }; }

function programas() {
  const l = [];
  const vNode = Number(process.versions.node.split('.')[0]);
  l.push(vNode >= 20 ? it('node', 'ok', 'Programa base (Node.js)', `Versão ${process.versions.node}`) : it('node', 'falta', 'Programa base (Node.js)', `Precisa do 20 ou mais novo, e este é o ${process.versions.node}. Peça pra IA: "instala o que falta".`));
  const temPacote = (n) => fs.existsSync(arq('node_modules', n, 'package.json'));
  l.push(temPacote('three') && temPacote('playwright') ? it('motor', 'ok', 'Motor de animação', 'O three.js e o Playwright, que desenham os quadros') : it('motor', 'falta', 'Motor de animação', 'Falta instalar. Peça pra IA: "roda o npm install do formato".'));
  const f = roda('ffmpeg', ['-version']);
  l.push(f.status === 0 ? it('ffmpeg', 'ok', 'Juntar o vídeo (ffmpeg)', (String(f.stdout).split('\n')[0].match(/version (\S+)/) || [, ''])[1]) : it('ffmpeg', 'falta', 'Juntar o vídeo (ffmpeg)', 'O ffmpeg não está instalado ou não está no caminho do sistema. Peça pra IA: "instala o ffmpeg".'));
  const p = roda('python', ['-I', '-c', 'import numpy, sys; print(sys.version.split()[0], numpy.__version__)']);
  l.push(p.status === 0 ? it('python', 'ok', 'Trilha e mixagem (Python)', `Python e numpy ${String(p.stdout).trim().replace(' ', ' · ')}`) : it('python', 'falta', 'Trilha e mixagem (Python)', 'Falta o Python com o numpy. Peça pra IA: "instala o Python e o numpy".'));
  return l;
}

async function navegador() {
  try {
    const { chromium } = require(arq('node_modules', 'playwright'));
    const b = await chromium.launch({ channel: 'chrome', timeout: 15000 });
    const v = b.version();
    await b.close();
    return it('navegador', 'ok', 'Navegador que desenha o vídeo', `Google Chrome ${v}`);
  } catch {
    return it('navegador', 'falta', 'Navegador que desenha o vídeo', 'O render usa o Google Chrome instalado, e não consegui abrir. Peça pra IA: "confere o Chrome do formato".');
  }
}

async function voz() {
  const bloco = C.blocoDoCanal(), v = bloco && bloco.voz;
  const titulo = 'Voz dos vídeos';
  if (!v || !v.id) return it('voz', 'falta', titulo, 'Falta escolher. O id da voz fica em Meu canal.', '#/canal/voz');
  if (!fs.existsSync(path.join(MAQUINA, 'motor', 'voz.js'))) return it('voz', 'falta', titulo, `A voz usa o código e a chave da Máquina, e não achei a pasta dela em ${MAQUINA}.`);
  let V;
  try { V = require(path.join(MAQUINA, 'motor', 'voz.js')); } catch { return it('voz', 'falta', titulo, 'Não consegui ler o código de voz da Máquina.'); }
  const { chave } = V.chaveElevenlabs(MAQUINA);
  if (!chave) return it('voz', 'falta', titulo, 'Falta a chave da ElevenLabs no .env da Máquina. Tem um botão pra isso em Meu canal, na voz.', '#/canal/voz');
  const c = await V.contaElevenlabs(chave);
  if (!c.ok) return it('voz', c.erro === 'rede' ? 'aviso' : 'falta', titulo, c.erro === 'rede' ? 'Sem internet agora: não deu pra perguntar pra ElevenLabs.' : 'A ElevenLabs recusou a chave. Cole de novo em Meu canal, na voz.', '#/canal/voz');
  return it('voz', 'ok', titulo, `ElevenLabs funcionando. Sobram ${mil(c.restante)} créditos no plano (cerca de 1.000 por minuto de vídeo).`, '#/canal/voz');
}

function canal() {
  const txt = C.ler('canal', 'canal.md'), id = C.ler('canal', 'identidade.md');
  const l = [];
  if (!txt || !id) return [it('canal', 'falta', 'Seu canal', 'As preferências ainda não vieram da Máquina. Clique em "Trazer de novo da Máquina", em Meu canal.', '#/canal/maquina')];
  const faltam = [];
  if (!campo(txt, 'Nome do canal')) faltam.push('o nome');
  if (MODELO.test(txt) || MODELO.test(id)) faltam.push('alguns textos ainda são o exemplo do modelo');
  l.push(faltam.length ? it('canal', 'falta', 'Seu canal', `Falta: ${faltam.join(', ')}.`, '#/canal') : it('canal', 'ok', 'Seu canal', `${campo(txt, 'Nome do canal')}: assunto, jeito de falar e o resto`, '#/canal'));
  const temLogo = ['logo.png', 'logo.jpg'].some((n) => fs.existsSync(arq('canal', n))), temBanner = ['banner.jpg', 'banner.png'].some((n) => fs.existsSync(arq('canal', n)));
  l.push(temLogo ? it('logo', 'ok', 'Logo do canal', 'A foto de perfil nas redes', '#/canal/logo') : it('logo', 'opcional', 'Logo do canal', 'Opcional. Coloque em Meu canal.', '#/canal/logo'));
  l.push(temBanner ? it('banner', 'ok', 'Capa do canal', 'O banner do YouTube', '#/canal/logo') : it('banner', 'opcional', 'Capa do canal', 'Opcional: o banner do YouTube. Tem artes prontas em Meu canal.', '#/canal/logo'));
  const s = secoes(C.ler('canal', 'perfil.md')), semTexto = Object.values(REDES).filter((r) => !s[r.titulo]).map((r) => r.titulo);
  l.push(semTexto.length ? it('redes', 'opcional', 'Descrições nas redes', `Opcional: falta ${semTexto.join(', ')}.`, '#/canal/redes') : it('redes', 'ok', 'Descrições nas redes', 'YouTube, TikTok e Instagram', '#/canal/redes'));
  return l;
}

async function conferir() {
  const [nav, vz] = await Promise.all([navegador(), voz()]);
  const itens = [...programas(), nav, ...canal(), vz];
  return { pronto: !itens.some((i) => i.status === 'falta'), itens };
}

module.exports = { conferir };

if (require.main === module) {
  conferir().then((r) => {
    for (const i of r.itens) console.log(`[${i.status}] ${i.titulo}${i.detalhe ? `: ${i.detalhe}` : ''}`);
    console.log(r.pronto ? '\nPRONTO pra fazer vídeo cartoon.' : '\nAinda falta alguma coisa (as linhas [falta]).');
    process.exit(r.pronto ? 0 : 1);
  });
}
