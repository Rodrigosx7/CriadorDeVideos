// O painel dos vídeos cartoon: uma página no navegador da pessoa, com o menu do lado. É a parte visual: mostra o que foi
// feito e facilita as preferências; o resto a pessoa pede no chat da IA.
// Adaptado do motor/painel.js da Máquina Preguiça 3D (© Máquina Preguiça 3D, uso pessoal; ver painel/LICENCA-DA-MAQUINA.md).
//   Comece aqui: como o formato funciona e o que já está instalado e configurado (o npm run conferir)
//   Meu canal: as preferências, que vêm da Máquina e depois ficam em canal/ (a Máquina só é lida)
//   Vídeos: um card por pasta de videos/. Em cada vídeo: o vídeo pronto, o texto de postar, as cenas (uma imagem por plano,
//      do npm run cenas) e o roteiro. A opinião de cada cena fica em videos/<tema>/opiniao.json pra IA ler
//   Elenco e cenários: as fichas e os cenários dos vídeos, com a foto de cada um (do npm run catalogo)
//   Ajuda: as perguntas mais comuns, com o pedido pronto pra mandar pra IA
// Uso (quem roda é a IA):
//   npm run painel                       abre o painel e volta na hora (ele fica aberto por 12 horas; rodar de novo reabre)
//   npm run painel -- <tema>             abre direto no vídeo videos/<tema>, nas cenas
//   npm run painel -- <tema> --pronto    abre no vídeo pronto
//   npm run painel -- <tema> --opiniao   mostra aqui a opinião que a pessoa deu nas cenas e no vídeo pronto
//   npm run painel -- --canal            abre em "Meu canal"
//   npm run painel -- --link             liga o painel sem abrir aba nova e mostra o link
//   npm run painel -- --esperar          o painel preso a este comando (até 15 minutos): termina quando a pessoa clica em
//                                        "Mandar pra IA" ou "Terminei" e mostra o que ela mandou
// Sem IA e sem terminal: dois cliques no ABRIR-PAINEL.bat, na pasta do formato (roda npm run painel -- --atalho)
// Só responde pro próprio computador (127.0.0.1) e pra quem tem o código da página. A chave da voz fica no .env da
// Máquina: o painel não lê, não mostra e não copia.
const fs = require('fs');
const os = require('os');
const path = require('path');
const http = require('http');
const net = require('net');
const crypto = require('crypto');
const { spawn } = require('child_process');
const C = require('./canal-arquivos.cjs');
const { conferir: conferirTudo } = require('./conferir.cjs');
const { RAIZ, MAQUINA, MODELO, REDES, CAMPOS, LINHAS, RE_BLOCO, campo, secoes, lerCampo } = C;

const APP = 'cartum3d-painel';
const PORTA = 47393; // a da Máquina é a 47392 e a da janelinha da chave, a 47391: os dois painéis abrem juntos
const DURA = 12 * 60 * 60 * 1000;
const ESPERA_COMANDO = 15 * 60 * 1000;
// Os arquivos de um vídeo que o painel mostra (se um muda, o painel atualiza sozinho)
const DO_VIDEO = ['docs/roteiro.md', 'frases.txt', 'roteiro.json', 'film.json', 'publicacao.md', 'opiniao.json', 'testes/cenas.json', 'audio/voz.wav'];
const DO_OUT = ['final.mp4', 'video_9x16.mp4', 'capa.png'];
const COMO_LER = 'A opinião da pessoa, dada no painel (npm run painel). Em "cenas", cada cena que ela quer diferente vem com ' +
  '"opiniao": "mudar", o plano do film.js e o pedido em "mudar". Arrume esses planos, rode npm run cenas -- <tema> de novo e ' +
  'peça pra ela olhar as cenas novas no painel. "video" é a nota e o comentário do vídeo pronto.';

const arq = (...p) => path.join(RAIZ, ...p);
const ler = (...p) => { try { return fs.readFileSync(arq(...p), 'utf8').replace(/^﻿/, ''); } catch { return null; } };
const lerJson = (...p) => { try { return JSON.parse(ler(...p)); } catch { return null; } };
const quando = (...p) => { try { return fs.statSync(arq(...p)).mtimeMs; } catch { return 0; } };
const existe = (...p) => quando(...p) > 0;
const iso = (ms) => (ms ? new Date(ms).toISOString() : null);
const dataHora = (d) => new Date(d).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });

const MARCA = crypto.createHash('sha1').update(RAIZ).digest('hex').slice(0, 10);
const PORTA_SALVA = path.join(os.tmpdir(), `cartum3d-painel-${MARCA}.porta`);
// O código da página fica guardado na pasta temporária: o endereço continua valendo quando o painel é aberto de novo
function codigo() {
  const f = path.join(os.tmpdir(), `cartum3d-painel-${MARCA}.txt`);
  try { const t = fs.readFileSync(f, 'utf8').trim(); if (/^[a-f0-9]{18}$/.test(t)) return t; } catch { /* primeira vez */ }
  const t = crypto.randomBytes(9).toString('hex');
  try { fs.writeFileSync(f, t); } catch { /* sem pasta temporária: o código vale só desta vez */ }
  return t;
}

// O endereço de um arquivo da pasta, pro navegador (com a hora da última mudança, pra não mostrar a imagem velha)
let TOKEN = '';
const arquivo = (rel) => `/arquivo/${rel.split('/').map(encodeURIComponent).join('/')}?t=${TOKEN}&v=${Math.round(quando(...rel.split('/')))}`;
const humano = (id) => id.replace(/[-_]+/g, ' ').replace(/^./, (c) => c.toUpperCase());

// ---------- O canal ----------
function lerCanal() {
  const txt = ler('canal', 'canal.md') || '';
  const id = ler('canal', 'identidade.md') || '';
  const m = id.match(RE_BLOCO);
  const bloco = C.blocoDoCanal();
  const p = secoes(ler('canal', 'perfil.md'));
  const logo = ['logo.png', 'logo.jpg'].find((n) => existe('canal', n));
  const banner = ['banner.jpg', 'banner.png'].find((n) => existe('canal', n));
  const evitar = (txt.match(/^\*\*Evitar:?\*\*:?[ \t]*(.*)$/m) || [])[1] || '';
  const linhaDe = (l) => ({ valor: campo(txt, l.rotulo) || '', exemplo: '' });
  let testesVoz = [], artes = [];
  try { testesVoz = fs.readdirSync(arq('canal', 'testes-de-voz')).filter((f) => /\.(mp3|wav)$/i.test(f)).map((f) => ({ nome: f.replace(/\.[^.]+$/, '').replace(/[-_]+/g, ' '), url: arquivo(`canal/testes-de-voz/${f}`) })); } catch { /* sem testes */ }
  try {
    artes = fs.readdirSync(arq('out', 'canal')).filter((f) => /\.(png|jpe?g)$/i.test(f)).map((f) => ({ nome: f, url: arquivo(`out/canal/${f}`), tipo: /perfil|logo/i.test(f) ? 'logo' : 'banner' }));
  } catch { /* sem artes */ }
  return {
    nome: campo(txt, 'Nome do canal') || '',
    arroba: campo(txt, '@ nas redes') || '',
    assinatura: campo(txt, 'Assinatura do fim do vídeo') || '',
    configurado: [txt, id].every((t) => t && !MODELO.test(t)),
    logo: logo ? arquivo(`canal/${logo}`) : null,
    banner: banner ? arquivo(`canal/${banner}`) : null,
    descricoes: Object.fromEntries(Object.entries(REDES).map(([k, r]) => [k, p[r.titulo] || ''])),
    limites: Object.fromEntries(Object.entries(REDES).map(([k, r]) => [k, r.limite])),
    campos: {
      ...Object.fromEntries(Object.entries(CAMPOS).map(([k, c]) => [k, lerCampo(c.arq === 'canal.md' ? txt : id, c)])),
      evitar: { valor: evitar.trim(), exemplo: '' },
      fechamento: linhaDe(LINHAS.fechamento),
      chamada: linhaDe(LINHAS.chamada)
    },
    bloco: bloco || {},
    erroNoBloco: !!m && !bloco,
    origem: lerJson('canal', 'origem.json'),
    temMaquina: C.temMaquina(),
    testesVoz,
    artes,
    previaFechamento: existe('canal', 'pecas', 'previa-fechamento.jpg') ? arquivo('canal/pecas/previa-fechamento.jpg') : null
  };
}

// A janelinha de colar a chave da ElevenLabs é a da própria Máquina: a chave fica no .env de lá
function abrirChave() {
  const f = path.join(MAQUINA, 'motor', 'chave.js');
  if (!fs.existsSync(f)) return { ok: false, mensagem: 'Não achei a Máquina, e é nela que a chave fica.' };
  spawn(process.execPath, [f], { cwd: MAQUINA, detached: true, stdio: 'ignore', windowsHide: true }).unref();
  return { ok: true };
}

// O logo vem em PNG quadrado e o banner em JPG 2560x1440 (a página recorta e converte antes de mandar)
function salvarImagem(tipo, dados) {
  const nomes = tipo === 'logo' ? ['logo.png', 'logo.jpg'] : tipo === 'banner' ? ['banner.jpg', 'banner.png'] : null;
  if (!nomes) return { ok: false, mensagem: 'Imagem de quê?' };
  if (!dados) { nomes.forEach((n) => fs.rmSync(arq('canal', n), { force: true })); return { ok: true }; }
  const m = String(dados).match(/^data:image\/(png|jpeg);base64,([A-Za-z0-9+/=]+)$/);
  const buf = m ? Buffer.from(m[2], 'base64') : Buffer.alloc(0);
  const png = buf.subarray(0, 4).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47])), jpg = buf[0] === 0xff && buf[1] === 0xd8;
  if (!(tipo === 'logo' ? png : jpg)) return { ok: false, mensagem: 'Não consegui ler essa imagem. Tente outra, em PNG ou JPG.' };
  fs.mkdirSync(arq('canal'), { recursive: true });
  fs.writeFileSync(arq('canal', nomes[0]), buf);
  fs.rmSync(arq('canal', nomes[1]), { force: true });
  return { ok: true };
}
// Uma das artes prontas de out/canal vira o logo ou a capa do canal
function usarArte(d) {
  const nome = path.basename(String(d.nome || '')), tipo = d.tipo;
  const de = arq('out', 'canal', nome), ext = path.extname(nome).toLowerCase();
  if (!/^[\w.-]+$/.test(nome) || !['.png', '.jpg', '.jpeg'].includes(ext) || !fs.existsSync(de)) return { ok: false, mensagem: 'Não achei essa arte.' };
  if (!['logo', 'banner'].includes(tipo)) return { ok: false, mensagem: 'Usar como o quê?' };
  const novo = `${tipo}${ext === '.png' ? '.png' : '.jpg'}`, outro = tipo === 'logo' ? ['logo.png', 'logo.jpg'] : ['banner.jpg', 'banner.png'];
  fs.mkdirSync(arq('canal'), { recursive: true });
  fs.copyFileSync(de, arq('canal', novo));
  outro.filter((n) => n !== novo).forEach((n) => fs.rmSync(arq('canal', n), { force: true }));
  return { ok: true };
}

// ---------- Os vídeos ----------
const idValido = (id) => typeof id === 'string' && /^[^/\\.][^/\\]*$/.test(id) && fs.existsSync(arq('videos', id));
function pastasDeVideo() {
  try {
    return fs.readdirSync(arq('videos'), { withFileTypes: true }).filter((d) => d.isDirectory() && !/^[._]/.test(d.name) && (existe('videos', d.name, 'film.js') || existe('videos', d.name, 'frases.txt'))).map((d) => d.name);
  } catch { return []; }
}

// "**Outra opção:** ..." → a outra opção. Tira marcação, "Título:" e aspas
const limparLinha = (l) => l.replace(/^#+\s*/, '').replace(/^[-*]\s+|^\d+[.)]\s+/, '').replace(/^\**\s*(principal|t[íi]tulo( principal)?)\s*:?\s*\**\s*:?\s*/i, '')
  .replace(/\*\*/g, '').replace(/^["“]+|["”]+$/g, '').trim();
// O publicacao.md: o título e a outra opção, a descrição e o comentário fixado
function lerPublicacao(txt) {
  if (!txt) return null;
  const s = secoes(txt);
  const pega = (re) => { const k = Object.keys(s).find((n) => re.test(n)); return k ? s[k] : ''; };
  const linhas = pega(/^t[íi]tulo/i).split('\n').map((l) => l.trim()).filter(Boolean);
  let titulo = '', outra = '';
  for (let i = 0; i < linhas.length; i++) {
    const o = linhas[i].match(/^#*\s*(?:[-*]\s*)?\**\s*outra op[çc][ãa]o\s*:?\s*\**\s*:?\s*(.*)$/i);
    if (o) { outra = limparLinha(o[1] || linhas[i + 1] || ''); if (!o[1]) i++; continue; }
    if (!titulo) titulo = limparLinha(linhas[i]);
  }
  return { titulo, outra, descricao: pega(/^descri/i), comentario: pega(/coment/i) };
}

// A capa do card: a capa de verdade, ou a cena mais perto do "poster" do film.json
function capaDoVideo(id, fj, cenas) {
  for (const rel of [`out/videos/${id}/capa.png`, `videos/${id}/capa.png`]) if (existe(...rel.split('/'))) return arquivo(rel);
  const lista = (cenas && cenas.cenas) || [];
  if (!lista.length) return null;
  const alvo = Number(fj.poster ?? 0);
  const c = lista.reduce((m, x) => (Math.abs((x.t ?? 0) - alvo) < Math.abs((m.t ?? 0) - alvo) ? x : m), lista[0]);
  return existe('videos', id, ...c.imagem.split('/')) ? arquivo(`videos/${id}/${c.imagem}`) : null;
}
function resumoDoVideo(id) {
  const fj = lerJson('videos', id, 'film.json') || {};
  const pub = lerPublicacao(ler('videos', id, 'publicacao.md'));
  const cenas = lerJson('videos', id, 'testes', 'cenas.json');
  const op = lerJson('videos', id, 'opiniao.json') || {};
  const doMesmo = cenas && op.cenasDe === cenas.feito;
  return {
    id,
    titulo: (pub && pub.titulo) || fj.title || humano(id),
    filme: fj.title || humano(id),
    capa: capaDoVideo(id, fj, cenas),
    etapas: {
      roteiro: existe('videos', id, 'frases.txt') || existe('videos', id, 'docs', 'roteiro.md'),
      cenas: !!cenas,
      video: existe('out', 'videos', id, 'final.mp4') ? 'pronto' : existe('out', 'videos', id, 'video_9x16.mp4') ? 'teste' : '',
      texto: !!pub
    },
    duracao: fj.duration ? Math.round(fj.duration) : null,
    mudar: doMesmo ? (op.cenas || []).filter((c) => c.opiniao === 'mudar').length : 0,
    semOpiniao: !!(cenas && !doMesmo),
    atualizado: Math.max(...DO_VIDEO.map((f) => quando('videos', id, ...f.split('/'))), ...DO_OUT.map((f) => quando('out', 'videos', id, f)), quando('videos', id, 'film.js'))
  };
}

// Quanto a voz do vídeo gastou: 1 crédito por letra, contada como o voz.mjs conta (sem aspas e com a pronúncia trocada)
function custosDoVideo(id) {
  const t = ler('videos', id, 'frases.txt');
  if (!t || !existe('videos', id, 'audio', 'voz.wav')) return null;
  const cfg = lerJson('videos', id, 'voz.json') || {};
  const brutas = t.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  const textos = brutas.map((b) => Object.entries(cfg.pronuncia || {}).reduce((s, [de, para]) => s.replace(new RegExp(`\\b${de}\\b`, 'g'), para), b.replace(/["“”]/g, '')));
  let caracteres = 0;
  for (let i = 0; i < textos.length; i++) {
    const g = (cfg.juntar || []).find((b) => b[0] === i);
    if (g) { caracteres += g.map((k) => textos[k]).join(' ').length; i = g[g.length - 1]; } else caracteres += textos[i].length;
  }
  return { elevenlabs: { creditos: caracteres, caracteres } };
}

function detalheDoVideo(id) {
  const r = resumoDoVideo(id);
  const c = lerJson('videos', id, 'testes', 'cenas.json');
  const frases = (ler('videos', id, 'frases.txt') || '').split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  const temFinal = existe('out', 'videos', id, 'final.mp4');
  const capaPng = ['out/videos', 'videos'].map((b) => `${b}/${id}/capa.png`).find((rel) => existe(...rel.split('/')));
  return {
    ...r,
    roteiroMd: ler('videos', id, 'docs', 'roteiro.md'),
    frases: frases.map((texto, i) => ({ n: i + 1, texto })),
    cenas: c && Array.isArray(c.cenas) ? {
      feito: c.feito,
      lista: c.cenas.map((x) => ({ n: x.n, texto: x.texto || '', plano: x.plano || '', t: x.t, img: x.imagem && existe('videos', id, ...x.imagem.split('/')) ? arquivo(`videos/${id}/${x.imagem}`) : null }))
    } : null,
    video: temFinal ? { url: arquivo(`out/videos/${id}/final.mp4`), feito: iso(quando('out', 'videos', id, 'final.mp4')) } : null,
    teste: existe('out', 'videos', id, 'video_9x16.mp4') ? arquivo(`out/videos/${id}/video_9x16.mp4`) : null,
    capaPng: capaPng ? arquivo(capaPng) : null,
    publicacao: lerPublicacao(ler('videos', id, 'publicacao.md')),
    opiniao: lerJson('videos', id, 'opiniao.json'),
    custos: custosDoVideo(id)
  };
}

// A opinião da pessoa vai pra videos/<tema>/opiniao.json. A opinião das cenas vale pra uma rodada de cenas (o "feito"
// do testes/cenas.json): quando a IA refaz as cenas, a opinião anterior vai pra "anteriores" e começa outra
function salvarOpiniao(id, d) {
  if (!idValido(id)) return { ok: false, mensagem: 'Não achei esse vídeo.' };
  const op = lerJson('videos', id, 'opiniao.json') || {};
  const agora = new Date().toISOString();
  if (Array.isArray(d.cenas)) {
    const c = lerJson('videos', id, 'testes', 'cenas.json') || {};
    const porCena = Object.fromEntries((c.cenas || []).map((x) => [x.n, x]));
    if ((op.cenas || []).length && op.cenasDe !== (c.feito || null)) {
      op.anteriores = [{ cenasDe: op.cenasDe, atualizado: op.atualizado, mandado: op.mandado || null, cenas: op.cenas, geral: op.geral || '' },
        ...(op.anteriores || [])].slice(0, 10);
      op.mandado = null;
    }
    op.cenasDe = c.feito || null;
    op.cenas = d.cenas.filter((x) => Number.isInteger(x.cena) && ['gostei', 'mudar'].includes(x.opiniao)).sort((a, b) => a.cena - b.cena)
      .map((x) => ({ cena: x.cena, plano: (porCena[x.cena] || {}).plano || '', frase: (porCena[x.cena] || {}).texto || '', opiniao: x.opiniao,
        ...(x.opiniao === 'mudar' ? { mudar: String(x.mudar || '').trim().slice(0, 2000) } : {}) }));
    op.geral = String(d.geral || '').trim().slice(0, 4000);
    op.atualizado = agora;
    if (d.mandar) op.mandado = agora;
  }
  if (d.video) {
    const nota = Number(d.video.nota);
    op.video = { nota: nota >= 1 && nota <= 5 ? Math.round(nota) : null, comentario: String(d.video.comentario || '').trim().slice(0, 4000),
      videoDe: iso(quando('out', 'videos', id, 'final.mp4')), atualizado: agora, ...(d.mandar ? { mandado: agora } : {}) };
  }
  const { comoLer, ...resto } = op;
  fs.writeFileSync(arq('videos', id, 'opiniao.json'), JSON.stringify({ comoLer: COMO_LER, ...resto }, null, 2) + '\n');
  return { ok: true };
}

// A opinião em texto, pra IA (npm run painel -- <tema> --opiniao)
function textoDaOpiniao(id) {
  const op = lerJson('videos', id, 'opiniao.json');
  const c = lerJson('videos', id, 'testes', 'cenas.json');
  const l = [];
  if (!op || (!(op.cenas || []).length && !op.video)) {
    l.push(`OPINIÃO: a pessoa ainda não deu opinião no painel sobre o vídeo videos/${id}.`);
    l.push(`PRA IA: abra o painel nas cenas (npm run painel -- ${id}) e peça pra ela marcar Gostei ou Mudar em cada cena, ou pergunte aqui na conversa.`);
    return l.join('\n');
  }
  if ((op.cenas || []).length) {
    const velha = c && op.cenasDe !== c.feito;
    l.push(`OPINIÃO DAS CENAS: videos/${id} (${op.mandado ? `mandada em ${dataHora(op.mandado)}` : `rascunho de ${dataHora(op.atualizado)}, ainda sem clicar em "Mandar pra IA"`})`);
    if (velha) l.push(`ATENÇÃO: essa opinião é das cenas de ${dataHora(op.cenasDe)}, e as cenas foram refeitas depois (${dataHora(c.feito)}).`);
    const total = c && c.cenas ? c.cenas.length : null;
    for (const x of op.cenas.filter((y) => y.opiniao === 'mudar')) l.push(`- cena ${x.cena}${x.plano ? ` (plano ${x.plano})` : ''} "${x.frase}": MUDAR: ${x.mudar || '(não disse o quê: pergunte)'}`);
    const gostei = op.cenas.filter((x) => x.opiniao === 'gostei').map((x) => x.cena);
    if (gostei.length) l.push(`- gostou ${gostei.length > 1 ? `das cenas ${gostei.join(', ')}` : `da cena ${gostei[0]}`}`);
    if (total && op.cenas.length < total && !velha) l.push(`(${total - op.cenas.length} de ${total} cenas ainda sem opinião)`);
    if (op.geral) l.push(`No geral: ${op.geral}`);
    const mudar = op.cenas.filter((x) => x.opiniao === 'mudar').map((x) => x.cena);
    if (velha) l.push(`PRA IA: peça pra pessoa olhar as cenas novas no painel (npm run painel -- ${id}).`);
    else if (mudar.length) l.push(`PRA IA: arrume no film.js ${mudar.length > 1 ? `as cenas ${mudar.join(', ')}` : `a cena ${mudar[0]}`} (o pedido de cada uma está acima), anote o que vale pra sempre em canal/aprendizados.md, rode npm run cenas -- ${id} e abra o painel nas cenas novas (npm run painel -- ${id}) pra ela conferir.`);
    else l.push('PRA IA: ela gostou de todas as cenas que viu. Anote em canal/aprendizados.md e, se não falta nenhuma, siga pro vídeo completo.');
  }
  if (op.video) {
    const velho = op.video.videoDe && existe('out', 'videos', id, 'final.mp4') && op.video.videoDe !== iso(quando('out', 'videos', id, 'final.mp4'));
    l.push(`OPINIÃO DO VÍDEO PRONTO: ${op.video.nota ? `nota ${op.video.nota} de 5` : 'sem nota'}${op.video.comentario ? ` · "${op.video.comentario}"` : ''}${velho ? ' (sobre uma versão anterior do vídeo)' : ''}`);
    l.push('PRA IA: anote em canal/aprendizados.md o que vale pros próximos vídeos.');
  }
  return l.join('\n');
}

// ---------- Elenco e cenários ----------
const CATEGORIAS = [['cenarios', 'Cenários'], ['pecas', 'Peças 3D'], ['personagens', 'Personagens'], ['bichos', 'Bichos'], ['figurantes', 'Figurantes']];
const TRAVA_FOTOS = path.join(os.tmpdir(), `cartum3d-fotos-${MARCA}.txt`);
function fotografando() {
  try { process.kill(Number(fs.readFileSync(TRAVA_FOTOS, 'utf8')), 0); return true; } catch { return false; }
}
function tirarFotos() {
  if (!fotografando()) spawn(process.execPath, [arq('ferramentas', 'catalogo.mjs')], { cwd: RAIZ, detached: true, stdio: 'ignore', windowsHide: true }).unref();
  return { ok: true };
}
function catalogo() {
  const cat = lerJson('referencias', 'catalogo.json') || {};
  const itens = (cat.itens || []).map((i) => ({ ...i, foto: i.foto && existe('referencias', ...i.foto.split('/')) ? arquivo(`referencias/${i.foto}`) : null }));
  return { categorias: CATEGORIAS.map(([id, titulo]) => ({ id, titulo })), itens, fotografando: fotografando(), feito: cat.feito || null };
}
const nomesValidos = () => {
  const itens = (lerJson('referencias', 'catalogo.json') || {}).itens || [];
  return { personagens: itens.filter((i) => i.categoria === 'personagens' || i.categoria === 'bichos').map((i) => i.chave), cenarios: itens.filter((i) => i.categoria === 'cenarios').map((i) => i.chave) };
};

// O que o painel mostra muda quando algum destes arquivos muda
function versao() {
  const h = crypto.createHash('sha1');
  for (const f of ['canal.md', 'identidade.md', 'perfil.md', 'origem.json', 'logo.png', 'logo.jpg', 'banner.jpg', 'banner.png']) h.update(f + quando('canal', f));
  h.update('previa' + quando('canal', 'pecas', 'previa-fechamento.jpg'));
  h.update('fotos' + quando('referencias', 'catalogo.json') + fotografando());
  for (const id of pastasDeVideo()) {
    for (const f of DO_VIDEO) h.update(id + f + quando('videos', id, ...f.split('/')));
    for (const f of DO_OUT) h.update(id + f + quando('out', 'videos', id, f));
  }
  return h.digest('hex').slice(0, 12);
}

// O npm run conferir, pro quadro "Como está o formato" (guardado por 30 s: ele abre o Chrome e fala com a ElevenLabs)
let conferido = null, conferindo = null;
function conferir() {
  if (conferido && Date.now() - conferido.em < 30000) return Promise.resolve(conferido.r);
  if (conferindo) return conferindo;
  conferindo = conferirTudo().catch(() => ({ erro: true })).then((r) => { conferido = { em: Date.now(), r }; conferindo = null; return r; });
  return conferindo;
}

// ---------- O servidor ----------
const TIPOS = { '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.gif': 'image/gif',
  '.mp4': 'video/mp4', '.webm': 'video/webm', '.mov': 'video/quicktime', '.mp3': 'audio/mpeg', '.wav': 'audio/wav',
  '.md': 'text/plain; charset=utf-8', '.txt': 'text/plain; charset=utf-8', '.json': 'application/json; charset=utf-8', '.pdf': 'application/pdf' };

// Só arquivos de videos/, de canal/ e de out/ e as fotos de referencias/, sem arquivo escondido
function servirArquivo(req, res, rel, baixar) {
  const partes = rel.split('/').filter(Boolean).map((p) => { try { return decodeURIComponent(p); } catch { return '..'; } });
  const tipo = TIPOS[path.extname(partes[partes.length - 1] || '').toLowerCase()];
  const pasta = partes[0] === 'referencias' ? /^image\//.test(tipo || '') : ['videos', 'canal', 'out'].includes(partes[0]);
  if (!pasta || partes.some((p) => p.startsWith('.') || /[\\/]/.test(p)) || !tipo) { res.writeHead(404); return res.end(); }
  const f = arq(...partes);
  let st;
  try { st = fs.statSync(f); } catch { res.writeHead(404); return res.end(); }
  if (!st.isFile()) { res.writeHead(404); return res.end(); }
  const cab = { 'Content-Type': tipo, 'Accept-Ranges': 'bytes', 'Cache-Control': 'no-cache' };
  if (baixar) {
    const iV = partes.indexOf('videos');
    const nome = iV >= 0 && partes.length > iV + 2 ? `${partes[iV + 1]}-${partes[partes.length - 1]}` : partes[partes.length - 1];
    cab['Content-Disposition'] = `attachment; filename="${nome.replace(/[^\w.-]/g, '_')}"; filename*=UTF-8''${encodeURIComponent(nome)}`;
  }
  // Pedaço do arquivo (o navegador pede assim pra tocar e avançar o vídeo)
  const m = String(req.headers.range || '').match(/^bytes=(\d*)-(\d*)$/);
  if (m && (m[1] || m[2])) {
    const ini = m[1] ? Number(m[1]) : Math.max(0, st.size - Number(m[2]));
    const fim = m[1] && m[2] ? Math.min(Number(m[2]), st.size - 1) : st.size - 1;
    if (ini > fim || ini >= st.size) { res.writeHead(416, { 'Content-Range': `bytes */${st.size}` }); return res.end(); }
    res.writeHead(206, { ...cab, 'Content-Range': `bytes ${ini}-${fim}/${st.size}`, 'Content-Length': fim - ini + 1 });
    if (req.method === 'HEAD') return res.end();
    return fs.createReadStream(f, { start: ini, end: fim }).pipe(res);
  }
  res.writeHead(200, { ...cab, 'Content-Length': st.size });
  if (req.method === 'HEAD') return res.end();
  fs.createReadStream(f).pipe(res);
}

function lerCorpo(req, limite) {
  return new Promise((ok) => {
    const partes = [];
    let n = 0;
    req.on('data', (d) => { n += d.length; if (n > limite) { req.destroy(); ok(null); } else partes.push(d); });
    req.on('end', () => { try { ok(JSON.parse(Buffer.concat(partes).toString('utf8'))); } catch { ok(null); } });
    req.on('error', () => ok(null));
  });
}

// As abas do painel abertas agora. Com uma aba na tela, o npm run painel não abre aba nova: manda a tela pedida pra ela
const abas = new Map(); // id → { visto, visivel }
let pedidoIr = null;    // { n, rota, em, entregue }
const abaNaTela = () => [...abas.values()].some((a) => a.visivel && Date.now() - a.visto < 5000);

// aoAcabar(motivo, dados): no modo --esperar, quando a pessoa clica em "Mandar pra IA" ou "Terminei"
function servir(porta, token, { esperando = false, aoAcabar = () => {} } = {}) {
  TOKEN = token;
  C.garantirCanal();
  const pagina = fs.readFileSync(path.join(__dirname, 'painel.html'), 'utf8');
  const srv = http.createServer(async (req, res) => {
    const host = String(req.headers.host || '').replace(/:\d+$/, '');
    if (!['127.0.0.1', 'localhost'].includes(host)) { res.writeHead(403); return res.end(); }
    const url = new URL(req.url, `http://127.0.0.1:${porta}`);
    const json = (status, obj) => { res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' }); res.end(JSON.stringify(obj)); };
    if (url.pathname === '/ping') return json(200, { app: APP, pasta: RAIZ, token, esperando, naTela: abaNaTela(), ir: pedidoIr && { n: pedidoIr.n, entregue: pedidoIr.entregue } });
    if (url.searchParams.get('t') !== token) {
      if (url.pathname === '/') { res.writeHead(403, { 'Content-Type': 'text/html; charset=utf-8' }); return res.end('<p style="font:18px system-ui;margin:40px">Abra o painel pelo endereço que a IA mostrou (ou peça pra ela: "abre o painel dos cartoons").</p>'); }
      return json(403, { ok: false, mensagem: 'Abra o painel de novo pelo endereço que a IA mostrou.' });
    }
    try {
      if (req.method === 'GET' || req.method === 'HEAD') {
        if (url.pathname === '/') {
          res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' });
          return res.end(pagina.replace('__TOKEN__', token));
        }
        if (url.pathname.startsWith('/arquivo/')) return servirArquivo(req, res, url.pathname.slice('/arquivo/'.length), url.searchParams.has('baixar'));
        if (url.pathname === '/api/versao') {
          const aba = String(url.searchParams.get('aba') || '').slice(0, 20), visivel = url.searchParams.get('visivel') === '1';
          if (aba) abas.set(aba, { visto: Date.now(), visivel });
          let ir = null;
          if (aba && visivel && pedidoIr && !pedidoIr.entregue && Date.now() - pedidoIr.em < 8000) { pedidoIr.entregue = true; ir = pedidoIr.rota; }
          return json(200, { versao: versao(), ...(ir != null ? { ir } : {}) });
        }
        if (url.pathname === '/api/estado') {
          return json(200, { versao: versao(), esperando, canal: lerCanal(), modelos: catalogo(),
            videos: pastasDeVideo().map(resumoDoVideo).sort((a, b) => b.atualizado - a.atualizado) });
        }
        if (url.pathname === '/api/video') {
          const id = url.searchParams.get('id');
          return idValido(id) ? json(200, { versao: versao(), video: detalheDoVideo(id) }) : json(404, { ok: false, mensagem: 'Não achei esse vídeo.' });
        }
        if (url.pathname === '/api/conferir') return json(200, await conferir());
        return json(404, { ok: false });
      }
      if (req.method !== 'POST' || !/^application\/json/.test(String(req.headers['content-type']))) return json(405, { ok: false });
      const d = await lerCorpo(req, 30 * 1024 * 1024);
      if (!d) return json(400, { ok: false, mensagem: 'Não deu pra salvar (a imagem é grande demais?).' });
      let r;
      if (url.pathname === '/api/canal') { r = C.salvarCanal(d); conferido = null; }
      else if (url.pathname === '/api/descricoes') { r = C.salvarDescricoes(d); conferido = null; }
      else if (url.pathname === '/api/campos') { r = C.salvarCampos(d); conferido = null; }
      else if (url.pathname === '/api/bloco') { r = C.salvarBloco(d, nomesValidos()); conferido = null; }
      else if (url.pathname === '/api/trazer') { r = C.trazerDaMaquina(); conferido = null; }
      else if (url.pathname === '/api/chave') { r = abrirChave(); conferido = null; }
      else if (url.pathname === '/api/fotos') r = tirarFotos();
      else if (url.pathname === '/api/imagem') { r = salvarImagem(d.tipo, d.dados); conferido = null; }
      else if (url.pathname === '/api/usar-arte') { r = usarArte(d); conferido = null; }
      else if (url.pathname === '/api/opiniao') r = salvarOpiniao(d.id, d);
      else if (url.pathname === '/api/terminei') r = { ok: true };
      else if (url.pathname === '/api/ir') { pedidoIr = { n: ((pedidoIr && pedidoIr.n) || 0) + 1, rota: String(d.rota || ''), em: Date.now(), entregue: false }; r = { ok: true, n: pedidoIr.n }; }
      else if (url.pathname === '/api/fechar') { json(200, { ok: true }); srv.close(); return setTimeout(() => process.exit(0), 300); }
      else return json(404, { ok: false });
      json(r.ok ? 200 : 400, { ...r, versao: versao() });
      if (r.ok && esperando && (url.pathname === '/api/terminei' || (url.pathname === '/api/opiniao' && d.mandar))) aoAcabar(url.pathname === '/api/terminei' ? 'terminei' : 'opiniao', d);
    } catch (e) {
      json(500, { ok: false, mensagem: `Deu um erro aqui: ${e.message}. Conte pra IA.` });
    }
  });
  srv.listen(porta, '127.0.0.1');
  return srv;
}

// ---------- O comando ----------
function abrirNoNavegador(url) {
  const op = { detached: true, stdio: 'ignore', windowsHide: true };
  try {
    const p = process.platform === 'win32' ? spawn('rundll32', ['url.dll,FileProtocolHandler', url], op)
      : spawn(process.platform === 'darwin' ? 'open' : 'xdg-open', [url], op);
    p.on('error', () => {}); // sem navegador: a IA passa o endereço pra pessoa
    p.unref();
  } catch { /* idem */ }
}
const ping = (porta) => new Promise((ok) => {
  const req = http.get({ host: '127.0.0.1', port: porta, path: '/ping', timeout: 1500 }, (res) => {
    let d = '';
    res.on('data', (x) => { d += x; });
    res.on('end', () => { try { const j = JSON.parse(d); ok(j.app === APP ? j : null); } catch { ok(null); } });
  });
  req.on('error', () => ok(null));
  req.on('timeout', () => { req.destroy(); ok(null); });
});
const livre = (porta) => new Promise((ok) => {
  const s = net.createServer();
  s.once('error', () => ok(null));
  s.listen(porta, '127.0.0.1', () => { const p = s.address().port; s.close(() => ok(p)); });
});
const dormir = (ms) => new Promise((ok) => setTimeout(ok, ms));
// A aba do painel que está na tela da pessoa troca pra rota pedida, sem abrir aba nova. true se ela recebeu (até ~5 s)
async function irNaAba(porta, token, rota) {
  const n = await new Promise((ok) => {
    const req = http.request({ host: '127.0.0.1', port: porta, path: `/api/ir?t=${token}`, method: 'POST', headers: { 'Content-Type': 'application/json' }, timeout: 2000 }, (res) => {
      let d = '';
      res.on('data', (x) => { d += x; });
      res.on('end', () => { try { ok(JSON.parse(d).n || 0); } catch { ok(0); } });
    });
    req.on('error', () => ok(0));
    req.on('timeout', () => { req.destroy(); ok(0); });
    req.end(JSON.stringify({ rota }));
  });
  if (!n) return false;
  for (let i = 0; i < 22; i++) {
    await dormir(250);
    const j = await ping(porta);
    if (j && j.ir && j.ir.n === n && j.ir.entregue) return true;
  }
  return false;
}
const fechar = (porta, token) => new Promise((ok) => {
  const req = http.request({ host: '127.0.0.1', port: porta, path: `/api/fechar?t=${token}`, method: 'POST', headers: { 'Content-Type': 'application/json' }, timeout: 2000 }, (res) => { res.resume(); res.on('end', ok); });
  req.on('error', ok);
  req.on('timeout', () => { req.destroy(); ok(); });
  req.end('{}');
});

function instrucoes(url, tema, temCenas, esperando, naAba) {
  if (naAba) console.log(`\nO painel já estava aberto na tela da pessoa: mudei ele pra ${tema ? `o vídeo videos/${tema}` : 'a tela pedida'}, sem abrir aba nova.`);
  else console.log(`\nAbri o painel dos cartoons no navegador${tema ? `, no vídeo videos/${tema}` : ''} (se já tinha uma aba dele, ela se fecha sozinha).`);
  console.log(`Se ele não apareceu, o endereço é: ${url}`);
  if (tema && temCenas) {
    console.log('\nPRA IA: diga pra pessoa, com as suas palavras: "Abri o painel nas cenas do vídeo, uma imagem por plano. Em cada');
    console.log(`cena, clique em Gostei ou em Mudar (e escreva o que mudar). No fim, clique em Mandar pra IA${esperando ? ': eu recebo na hora."' : ' e me diga \'mandei\'.'}`);
    if (!esperando) console.log(`Quando ela disser que mandou, rode npm run painel -- ${tema} --opiniao e siga a linha PRA IA de lá.`);
  } else if (tema) {
    console.log('\nPRA IA: diga pra pessoa, com as suas palavras: "Abri o painel no seu vídeo: lá ficam o roteiro, as cenas, o vídeo');
    console.log('pronto e o texto de postar, com botão de copiar."');
  } else {
    console.log('\nPRA IA: diga pra pessoa, com as suas palavras: "Abri o painel dos cartoons. Em Comece aqui você vê o que já está');
    console.log('pronto; em Meu canal, as preferências; em Vídeos, todos os vídeos cartoon; e em Elenco e cenários, tudo que já foi desenhado."');
  }
  console.log('Se a página não abriu, mande o endereço acima pra pessoa clicar e diga que também dá pra abrir com dois cliques no');
  console.log('ABRIR-PAINEL.bat, na pasta do formato. Nunca peça pra ela abrir o terminal.');
}

function textoDoCanal() {
  const c = lerCanal();
  const faltam = Object.entries(REDES).filter(([k]) => !c.descricoes[k]).map(([, r]) => r.titulo);
  return [
    `CANAL: ${c.nome || '(sem nome)'} ${c.arroba || ''}`.trim(),
    `logo: ${c.logo ? 'tem' : 'não tem'} · banner do YouTube: ${c.banner ? 'tem' : 'não tem'} · descrições: ${faltam.length ? `faltam ${faltam.join(', ')}` : 'as 3 prontas'}`
  ].join('\n');
}

(async () => {
  const args = process.argv.slice(2);
  if (args[0] === '--servidor') {
    const srv = servir(Number(args[1]), args[2]);
    try { fs.writeFileSync(PORTA_SALVA, args[1]); } catch { /* sem pasta temporária: só a porta de sempre */ }
    setTimeout(() => { srv.close(); process.exit(0); }, DURA).unref();
    return;
  }
  const esperar = args.includes('--esperar');
  const tema = (args.find((a) => !a.startsWith('--')) || '').replace(/\\/g, '/').replace(/^\.?\/?(videos\/)?/, '').replace(/\/+$/, '');
  if (tema && !idValido(tema)) {
    const ids = pastasDeVideo();
    console.log(`Não achei o vídeo videos/${tema}.${ids.length ? ` Os vídeos que existem: ${ids.join(', ')}.` : ''}`);
    if (args.includes('--opiniao')) process.exit(1);
  }
  const id = tema && idValido(tema) ? tema : '';
  if (args.includes('--opiniao')) {
    if (!id) { console.log('Uso: npm run painel -- <tema> --opiniao'); process.exit(1); }
    console.log(textoDaOpiniao(id));
    return;
  }
  const temCenas = !!(id && existe('videos', id, 'testes', 'cenas.json'));
  const token = codigo();
  const rota = id ? `#/video/${encodeURIComponent(id)}${temCenas && !args.includes('--pronto') ? '/cenas' : ''}` : args.includes('--canal') ? '#/canal' : '';
  // O painel desta pasta já ligado (na porta de sempre ou na guardada)
  let ja = null;
  for (const p of [PORTA, Number((() => { try { return fs.readFileSync(PORTA_SALVA, 'utf8'); } catch { return 0; } })())]) {
    const j = p && !ja ? await ping(p) : null;
    if (j && j.pasta === RAIZ) ja = { ...j, porta: p };
  }
  const link = args.includes('--link');
  const mostrar = (url, naAba = false) => {
    if (args.includes('--atalho')) {
      if (!naAba) abrirNoNavegador(url);
      console.log(`\n${naAba ? 'O painel dos cartoons já estava aberto no seu navegador.' : 'Abri o painel dos cartoons no seu navegador.'}\nSe ele não apareceu, copie este endereço e cole no navegador:\n\n   ${url}\n\nPode fechar esta janela: o painel continua aberto.`);
      return;
    }
    if (!link) { if (!naAba) abrirNoNavegador(url); return instrucoes(url, id, temCenas && !args.includes('--pronto'), false, naAba); }
    console.log(`O painel dos cartoons está ligado. O endereço é: ${url}`);
    console.log('PRA IA: termine a sua resposta com este link, clicável, e uma frase do que a pessoa vê lá.');
  };

  if (!esperar) {
    if (ja) {
      const url = `http://127.0.0.1:${ja.porta}/?t=${ja.token}${rota}`;
      return mostrar(url, !link && ja.naTela && (await irNaAba(ja.porta, ja.token, rota)));
    }
    const porta = (await livre(PORTA)) || (await livre(0));
    spawn(process.execPath, [__filename, '--servidor', String(porta), token], { cwd: RAIZ, detached: true, stdio: 'ignore', windowsHide: true }).unref();
    for (let i = 0; i < 40 && !(await ping(porta)); i++) await dormir(150);
    if (await ping(porta)) return mostrar(`http://127.0.0.1:${porta}/?t=${token}${rota}`);
    if (link) { console.log('O painel não conseguiu ficar ligado sozinho. PRA IA: quando a pessoa quiser ver, rode npm run painel -- --esperar.'); return; }
    console.log('O painel não conseguiu ficar aberto sozinho. Abrindo preso a este comando (até 15 minutos)...');
  }

  // --esperar (ou o painel à parte não subiu): o painel fica com este comando
  if (ja) {
    await fechar(ja.porta, ja.token);
    for (let i = 0; i < 20 && (await ping(ja.porta)); i++) await dormir(150);
  }
  const porta = (await livre(PORTA)) || (await livre(0));
  const url = `http://127.0.0.1:${porta}/?t=${token}${rota}`;
  const limite = setTimeout(() => {
    console.log('\nPassaram 15 minutos. O painel fechou junto com este comando.');
    console.log('PRA IA: pergunte pra pessoa se ela terminou. Pra abrir o painel de novo: npm run painel (ou com --esperar).');
    process.exit(1);
  }, ESPERA_COMANDO);
  const srv = servir(porta, token, {
    esperando: true,
    aoAcabar: (motivo, d) => {
      clearTimeout(limite);
      if (motivo === 'opiniao') console.log(`\nA pessoa clicou em "Mandar pra IA".\n${textoDaOpiniao(d.id)}`);
      else {
        console.log(`\nA pessoa clicou em "Terminei".\n${textoDoCanal()}`);
        console.log('PRA IA: conte pra ela em uma frase o que ficou salvo. Pra abrir o painel de novo: npm run painel.');
      }
      setTimeout(() => { srv.close(); process.exit(0); }, 1500);
    }
  });
  abrirNoNavegador(url);
  instrucoes(url, id, temCenas, true);
  console.log('\nEsperando a pessoa clicar em "Mandar pra IA" ou "Terminei" (até 15 minutos)...');
})();
