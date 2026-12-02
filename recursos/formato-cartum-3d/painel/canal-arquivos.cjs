// Ler e gravar as preferências do canal (canal/canal.md, canal/identidade.md com o bloco "No roteiro.json" e
// canal/perfil.md) sem estragar o resto deles. Adaptado do motor/canal-arquivos.js da Máquina Preguiça 3D
// (© Máquina Preguiça 3D, uso pessoal; ver painel/LICENCA-DA-MAQUINA.md).
//
// As preferências nascem de uma cópia das da Máquina (trazerDaMaquina) e depois cada pasta guarda as suas: a Máquina
// só é lida, nunca escrita. A chave da ElevenLabs continua só no .env da Máquina e não é copiada.
const fs = require('fs');
const path = require('path');

const RAIZ = path.resolve(__dirname, '..');
const MAQUINA = path.resolve(RAIZ, '..', 'maquina-preguica-3d');
const VOZ_PADRAO = { motor: 'elevenlabs', id: 'MK5tXPmT83J5SUlpUo4K', modelo: 'eleven_multilingual_v2', estabilidade: 0.45, similaridade: 0.8, estilo: 0.25, velocidade: 1.1 };
const MODELO = /\[[^\]]*\b(ex|Ex|ej|Ej|Descreva)[:.][^\]]*\]/; // campo de exemplo do modelo em branco
const REDES = {
  youtube: { titulo: 'YouTube', limite: 1000, dica: 'a descrição do canal, até 1.000 caracteres' },
  tiktok: { titulo: 'TikTok', limite: 80, dica: 'a bio, até 80 caracteres' },
  instagram: { titulo: 'Instagram', limite: 150, dica: 'a bio, até 150 caracteres' }
};
const arq = (...p) => path.join(RAIZ, ...p);
const daMaquina = (...p) => path.join(MAQUINA, ...p);
const lerDe = (f) => { try { return fs.readFileSync(f, 'utf8').replace(/^﻿/, ''); } catch { return null; } };
const ler = (...p) => lerDe(arq(...p));
const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

// "**Nome do canal:** Motor Curioso" → 'Motor Curioso' ('' se ainda é o exemplo do modelo; null se a linha não existe)
function campo(txt, rotulo) {
  const m = (txt || '').match(new RegExp(`^\\*\\*${escRe(rotulo)}:?\\*\\*:?[ \\t]*(.*)$`, 'm'));
  if (!m) return null;
  return MODELO.test(m[1]) ? '' : m[1].trim();
}
function trocarCampo(txt, rotulo, valor) {
  const re = new RegExp(`^(\\*\\*${escRe(rotulo)}:?\\*\\*:?)[ \\t]*.*$`, 'm');
  if (re.test(txt)) return txt.replace(re, (_, r) => `${r} ${valor}`);
  const linhas = txt.split('\n'), i = linhas.findIndex((l) => l.startsWith('# '));
  linhas.splice(i + 1, 0, ...(i >= 0 ? ['', `**${rotulo}:** ${valor}`] : [`**${rotulo}:** ${valor}`]));
  return linhas.join('\n');
}
// As seções "## Título" de um .md → { 'Título': 'texto' }, sem as linhas de aviso ("> ...") e os comentários <!-- -->
function secoes(txt) {
  const r = {};
  let atual = null;
  for (const l of (txt || '').replace(/<!--[\s\S]*?-->/g, '').split('\n')) {
    const m = l.match(/^##\s+(.+?)\s*$/);
    if (m) { atual = m[1]; r[atual] = []; continue; }
    if (atual && !l.startsWith('>')) r[atual].push(l);
  }
  for (const k of Object.keys(r)) r[k] = r[k].join('\n').trim();
  return r;
}
// Os textos do canal que o painel mostra e deixa mudar. so1: só o 1º parágrafo é da pessoa (o resto da seção é a
// explicação pra IA, que fica); manter: linhas da seção que ficam como estão
const CAMPOS = {
  tema: { arq: 'canal.md', secoes: ['Tema'] },
  quemAssiste: { arq: 'canal.md', secoes: ['Quem assiste'] },
  jeito: { arq: 'canal.md', secoes: ['Jeito de falar'], manter: /^\*\*Evitar:?\*\*/ },
  mecanismo: { arq: 'canal.md', secoes: ['Mecanismo único'] },
  capa: { arq: 'canal.md', secoes: ['Estilo da capa'] },
  estiloVideo: { arq: 'canal.md', secoes: ['Estilo do vídeo'] },
  hashtags: { arq: 'canal.md', secoes: ['Hashtags (até 5)', 'Hashtags'] },
  personagem: { arq: 'identidade.md', secoes: ['Personagem'], so1: true },
  lugar: { arq: 'identidade.md', secoes: ['Cenário e luz', 'Cenário e hora padrão'], so1: true },
  voz: { arq: 'identidade.md', secoes: ['Voz'], so1: true }
};
// Os campos que são uma linha "**Rótulo:** valor" dentro de uma seção
const LINHAS = {
  evitar: { rotulo: 'Evitar', secao: CAMPOS.jeito },
  fechamento: { rotulo: 'Fechamento', secao: { arq: 'canal.md', secoes: ['Fechamento e chamada'] } },
  chamada: { rotulo: 'Chamada (CTA)', secao: { arq: 'canal.md', secoes: ['Fechamento e chamada'] } }
};
function acharSecao(L, titulos) {
  const i = L.findIndex((l) => { const m = l.match(/^##\s+(.+?)\s*$/); return m && titulos.includes(m[1]); });
  if (i < 0) return null;
  const fim = L.findIndex((l, k) => k > i && /^##\s/.test(l));
  return { i, fim: fim < 0 ? L.length : fim };
}
function primeiroParagrafo(corpo) {
  let a = 0;
  while (a < corpo.length && (!corpo[a].trim() || corpo[a].startsWith('>'))) a++;
  let b = a;
  while (b < corpo.length && corpo[b].trim()) b++;
  return [a, b];
}
// O texto de um campo: { valor, exemplo }
function lerCampo(txt, c) {
  const L = (txt || '').split('\n'), s = acharSecao(L, c.secoes);
  if (!s) return { valor: '', exemplo: '' };
  let corpo = L.slice(s.i + 1, s.fim).filter((l) => !(c.manter && c.manter.test(l)));
  if (c.so1) { const [a, b] = primeiroParagrafo(corpo); corpo = corpo.slice(a, b); }
  const t = corpo.filter((l) => !l.startsWith('>')).join('\n').replace(/<!--[\s\S]*?-->/g, '').trim();
  if (MODELO.test(t)) {
    const ex = t.match(/\b(?:ex|Ex|ej|Ej)[:.]\s*([^\]]*)/);
    return { valor: '', exemplo: (ex ? ex[1] : t.replace(/^\[|\]$/g, '')).replace(/`/g, '').trim() };
  }
  return { valor: t.replace(/^\[([\s\S]*)\]$/, '$1'), exemplo: '' };
}
function trocarCampoLongo(txt, c, valor) {
  const L = txt.split('\n');
  let v = String(valor).replace(/\r/g, '').trim();
  if (c.so1) v = v.replace(/\n\s*\n+/g, '\n'); // um parágrafo só: o 2º seria lido como explicação
  const novo = v.split('\n');
  const s = acharSecao(L, c.secoes);
  if (!s) {
    let k = L.findIndex((l) => /^##\s+No roteiro\.json/.test(l));
    if (k < 0) { while (L.length && !L[L.length - 1].trim()) L.pop(); k = L.length; L.push(''); }
    L.splice(k, 0, `## ${c.secoes[0]}`, '', ...novo, '');
    return L.join('\n');
  }
  const corpo = L.slice(s.i + 1, s.fim);
  let saida;
  if (c.so1) {
    const [a, b] = primeiroParagrafo(corpo);
    saida = [...corpo.slice(0, a), ...novo, ...corpo.slice(b)];
    if (!saida.length || saida[saida.length - 1].trim()) saida.push('');
  } else {
    const fica = corpo.filter((l) => l.startsWith('>') || (c.manter && c.manter.test(l)));
    saida = ['', ...novo, '', ...(fica.length ? [...fica, ''] : [])];
  }
  L.splice(s.i + 1, s.fim - s.i - 1, ...saida);
  return L.join('\n');
}

// O bloco "No roteiro.json" de canal/identidade.md: é o que as ferramentas leem (voz.mjs) e a IA segue
const RE_BLOCO = /(## No roteiro\.json[\s\S]*?```json\s*)([\s\S]*?)(```)/;
const emLinha = (v) => (Array.isArray(v) ? `[${v.map(emLinha).join(', ')}]`
  : v && typeof v === 'object' ? `{${Object.entries(v).map(([k, x]) => `${JSON.stringify(k)}: ${emLinha(x)}`).join(', ')}}` : JSON.stringify(v));
function blocoDe(txt) {
  const m = (txt || '').match(RE_BLOCO);
  if (!m) return null;
  try { return JSON.parse(`{${m[2].trim().replace(/,\s*$/, '')}}`); } catch { return null; }
}
const blocoDoCanal = () => blocoDe(ler('canal', 'identidade.md'));
function trocarNoBloco(txt, mudancas) {
  const m = txt.match(RE_BLOCO);
  let obj = {};
  if (m) { try { obj = JSON.parse(`{${m[2].trim().replace(/,\s*$/, '')}}`); } catch { return null; } }
  for (const [k, v] of Object.entries(mudancas)) if (v === null) delete obj[k]; else if (v !== undefined) obj[k] = v;
  const corpo = Object.entries(obj).map(([k, v]) => `${JSON.stringify(k)}: ${emLinha(v)}`).join(',\n') + '\n';
  if (m) return txt.replace(m[0], () => m[1] + corpo + m[3]);
  return `${txt.replace(/\s*$/, '')}\n\n## No roteiro.json\n\n\`\`\`json\n${corpo}\`\`\`\n`;
}
function trocarCorNoTexto(txt, cor) {
  const L = txt.split('\n'), s = acharSecao(L, ['Cor do canal']);
  if (!s) return trocarCampoLongo(txt, { secoes: ['Cor do canal'] }, `\`${cor}\``);
  const corpo = L.slice(s.i + 1, s.fim), [a] = primeiroParagrafo(corpo), k = s.i + 1 + a;
  if (a >= corpo.length) return trocarCampoLongo(txt, { secoes: ['Cor do canal'], so1: true }, `\`${cor}\``);
  if (/#[0-9a-f]{6}\b/i.test(L[k])) L[k] = L[k].replace(/#[0-9a-f]{6}\b/i, cor);
  else L[k] = `\`${cor}\`. ${L[k]}`;
  return L.join('\n');
}

// ---------- Trazer as preferências da Máquina ----------
const TOPO_CANAL = `# Meu canal

> Veio da Máquina Preguiça 3D (o botão "Trazer de novo da Máquina", no painel, copia de novo). Pode editar quando quiser,
> aqui ou no painel, em "Meu canal". A IA lê isso antes de escrever qualquer roteiro cartoon.
`;
function canalDaMaquina(txt) {
  const i = txt.search(/^\*\*Nome do canal/m);
  let t = `${TOPO_CANAL}\n${i >= 0 ? txt.slice(i) : txt}`;
  if (!/^##\s+Fechamento e chamada/m.test(t)) t = `${t.replace(/\s*$/, '')}\n\n## Fechamento e chamada\n\n`;
  return t.replace(/\r/g, '');
}
// A identidade do cartoon: os gostos vêm da Máquina, e o que depende do motor 3D dela (estúdio, visual redondo) vira a
// explicação do formato. O que é só daqui (o personagem fixo, o cenário e a luz, o fechamento) fica como estava
function identidadeDoCartoon(idMaquina, atual) {
  const bM = blocoDe(idMaquina) || {}, bA = blocoDe(atual) || {};
  const vM = bM.voz && bM.voz.motor === 'elevenlabs' ? bM.voz : {}, vA = bA.voz || {};
  const mesmaVoz = vA.id && vA.id === vM.id;
  const voz = { motor: 'elevenlabs', id: vM.id || vA.id || VOZ_PADRAO.id,
    modelo: (mesmaVoz && vA.modelo) || VOZ_PADRAO.modelo,
    estabilidade: mesmaVoz && vA.estabilidade != null ? vA.estabilidade : VOZ_PADRAO.estabilidade,
    similaridade: mesmaVoz && vA.similaridade != null ? vA.similaridade : VOZ_PADRAO.similaridade,
    estilo: mesmaVoz && vA.estilo != null ? vA.estilo : VOZ_PADRAO.estilo,
    velocidade: vM.velocidade != null ? vM.velocidade : VOZ_PADRAO.velocidade };
  const cor = /^#[0-9a-f]{6}$/i.test(bM.cor || '') ? bM.cor.toLowerCase() : bA.cor || '#ffd23f';
  const texto = (t, c) => lerCampo(t, c).valor;
  const personagem = texto(idMaquina, CAMPOS.personagem) || 'Cada história tem o próprio elenco.';
  const lugar = texto(atual, CAMPOS.lugar) || 'Cada história tem o próprio cenário, e a luz segue a história: meio-dia, pôr do sol ou noite.';
  const vozTxt = texto(idMaquina, CAMPOS.voz) || 'ElevenLabs, a voz do canal.';
  const COR = { secoes: ['Cor do canal'], so1: true }, corAtual = lerCampo(atual, COR).valor;
  const corTxt = corAtual ? corAtual.replace(/#[0-9a-f]{6}\b/i, cor) : (lerCampo(idMaquina, COR).valor || `\`${cor}\`.`);
  const bloco = { cor, ...(bA.arroba ? { arroba: bA.arroba } : bM.arroba ? { arroba: bM.arroba } : {}),
    ...(bA.personagem ? { personagem: bA.personagem } : {}), ...(bA.cenario ? { cenario: bA.cenario } : {}),
    hora: bA.hora || bM.hora || 'dia', alvoPpm: bM.alvoPpm || bA.alvoPpm || 172,
    usarFechamento: bA.usarFechamento === true, voz };
  const corpo = Object.entries(bloco).map(([k, v]) => `${JSON.stringify(k)}: ${emLinha(v)}`).join(',\n');
  return `# Identidade do canal nos vídeos cartoon

> O painel (\`npm run painel\`, em "Meu canal") muda este arquivo. A IA lê tudo isso antes de cada vídeo novo, e
> \`ferramentas/voz.mjs\` usa a voz do bloco "No roteiro.json". Os vídeos prontos não mudam.

## Personagem

${personagem}

Nos vídeos cartoon, cada história costuma ter o próprio elenco, desenhado como ficha em \`lib/boneco.js\`. Sem "personagem"
no bloco, o elenco é o da história. Com ele, aquela ficha aparece em todo vídeo. As fotos ficam em "Elenco e cenários".

## Cenário e luz

${lugar}

Sem "cenario" no bloco, cada história monta o seu. Na Máquina, o padrão é o estúdio de dia, que não existe neste motor.

## Estilo

Bonecos 2D de desenho animado dentro de um cenário 3D, com desfoque de fundo, luz de cinema e legenda palavra por palavra.

## Voz

${vozTxt}

## Cor do canal

${corTxt}

## Fechamento

"usarFechamento" diz se a assinatura, o selo e a chamada do canal entram no fim dos vídeos cartoon. Mesmo ligado, nunca
entra em vídeo baseado em outro canal: a regra do LEIA-ME é não acrescentar nada à narração.

## No roteiro.json

\`\`\`json
${corpo}
\`\`\`
`;
}
function copiarSeExiste(de, para) {
  if (!fs.existsSync(de)) return false;
  fs.mkdirSync(path.dirname(para), { recursive: true });
  fs.copyFileSync(de, para);
  return true;
}
const temMaquina = () => fs.existsSync(daMaquina('canal', 'canal.md'));
function trazerDaMaquina() {
  if (!temMaquina()) return { ok: false, mensagem: `Não achei o canal da Máquina em ${MAQUINA}.` };
  const canalM = lerDe(daMaquina('canal', 'canal.md')), idM = lerDe(daMaquina('canal', 'identidade.md')) || '', perfilM = lerDe(daMaquina('canal', 'perfil.md'));
  const idAtual = ler('canal', 'identidade.md'), primeiraVez = ler('canal', 'canal.md') == null || idAtual == null;
  fs.mkdirSync(arq('canal'), { recursive: true });
  if (primeiraVez) {
    fs.writeFileSync(arq('canal', 'canal.md'), canalDaMaquina(canalM));
    fs.writeFileSync(arq('canal', 'identidade.md'), identidadeDoCartoon(idM, idAtual));
  } else {
    // O Cuca Clips Toon tem cada preferência na sua versão, com a cara dos cartoons. Trazer de novo atualiza só o que é
    // o mesmo nos dois canais: a voz, o ritmo e os aprendizados
    const bM = blocoDe(idM) || {}, bA = blocoDe(idAtual) || {}, vM = bM.voz && bM.voz.motor === 'elevenlabs' ? bM.voz : {}, vA = bA.voz || {};
    const voz = { ...VOZ_PADRAO, ...vA, motor: 'elevenlabs', ...(vM.id ? { id: vM.id } : {}), ...(vM.velocidade != null ? { velocidade: vM.velocidade } : {}) };
    let novo = trocarNoBloco(idAtual, { voz, ...(bM.alvoPpm ? { alvoPpm: bM.alvoPpm } : {}) });
    if (!novo) return { ok: false, mensagem: 'O bloco "No roteiro.json" do canal/identidade.md está com um erro. Peça pra IA: "arruma o bloco do canal".' };
    const vozTxt = lerCampo(idM, CAMPOS.voz).valor;
    if (vozTxt && vM.id !== vA.id) novo = trocarCampoLongo(novo, CAMPOS.voz, vozTxt);
    fs.writeFileSync(arq('canal', 'identidade.md'), novo);
  }
  if (perfilM != null && (primeiraVez || !fs.existsSync(arq('canal', 'perfil.md')))) fs.writeFileSync(arq('canal', 'perfil.md'), perfilM.replace(/\r/g, ''));
  for (const n of primeiraVez ? ['logo.png', 'logo.jpg', 'banner.jpg', 'banner.png'] : []) {
    if (fs.existsSync(daMaquina('canal', n))) {
      copiarSeExiste(daMaquina('canal', n), arq('canal', n));
      for (const irma of n.startsWith('logo') ? ['logo.png', 'logo.jpg'] : ['banner.jpg', 'banner.png']) if (irma !== n) fs.rmSync(arq('canal', irma), { force: true });
    }
  }
  copiarSeExiste(daMaquina('canal', 'aprendizados.md'), arq('canal', 'aprendizados-da-maquina.md'));
  try {
    for (const f of fs.readdirSync(daMaquina('canal', 'testes-de-voz'))) if (/\.(mp3|wav)$/i.test(f)) copiarSeExiste(daMaquina('canal', 'testes-de-voz', f), arq('canal', 'testes-de-voz', f));
  } catch { /* sem testes de voz */ }
  const origem = { de: 'maquina-preguica-3d', trazidoEm: new Date().toISOString() };
  fs.writeFileSync(arq('canal', 'origem.json'), JSON.stringify(origem, null, 2) + '\n');
  return { ok: true, ...origem };
}
const garantirCanal = () => { if (!fs.existsSync(arq('canal', 'canal.md'))) return trazerDaMaquina(); return { ok: true }; };

// ---------- Salvar o que vem do painel ----------
function salvarCanal(d) {
  const limpo = (v, n) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, n);
  const nome = limpo(d.nome, 80), assinatura = limpo(d.assinatura, 160);
  let arroba = limpo(d.arroba, 60).replace(/\s/g, '');
  if (arroba && !arroba.startsWith('@')) arroba = '@' + arroba;
  if (!nome) return { ok: false, mensagem: 'Escreva o nome do canal.' };
  let txt = ler('canal', 'canal.md');
  if (txt == null) return { ok: false, mensagem: 'Não achei o arquivo canal/canal.md. Clique em "Trazer de novo da Máquina".' };
  txt = trocarCampo(txt, 'Nome do canal', nome);
  if (arroba) txt = trocarCampo(txt, '@ nas redes', arroba);
  if (assinatura) txt = trocarCampo(txt, 'Assinatura do fim do vídeo', assinatura);
  fs.writeFileSync(arq('canal', 'canal.md'), txt);
  const id = ler('canal', 'identidade.md');
  if (id != null && arroba) {
    const novo = trocarNoBloco(id, { arroba });
    if (novo && novo !== id) fs.writeFileSync(arq('canal', 'identidade.md'), novo);
  }
  return { ok: true };
}

// Os textos do canal: { campos: { tema: '...', evitar: '...' } }. Campo vazio não é salvo
function salvarCampos(d) {
  const campos = d && d.campos && typeof d.campos === 'object' ? d.campos : {};
  const txts = { 'canal.md': ler('canal', 'canal.md'), 'identidade.md': ler('canal', 'identidade.md') };
  if (txts['canal.md'] == null || txts['identidade.md'] == null) return { ok: false, mensagem: 'Não achei os arquivos do canal. Clique em "Trazer de novo da Máquina".' };
  for (const [k, v] of Object.entries(campos)) {
    const valor = String(v ?? '').trim().slice(0, 4000);
    if (!valor) continue;
    const l = LINHAS[k];
    if (l) {
      const t = txts[l.secao.arq], linha = valor.replace(/\s+/g, ' ');
      txts[l.secao.arq] = campo(t, l.rotulo) !== null ? trocarCampo(t, l.rotulo, linha)
        : trocarCampoLongo(t, { ...l.secao, manter: null }, `${lerCampo(t, l.secao).valor || ''}\n\n**${l.rotulo}:** ${linha}`.trim());
      continue;
    }
    const c = CAMPOS[k];
    if (c) txts[c.arq] = trocarCampoLongo(txts[c.arq], c, valor);
  }
  for (const [f, t] of Object.entries(txts)) if (t !== ler('canal', f)) fs.writeFileSync(arq('canal', f), t);
  return { ok: true };
}

const HEX = /^#[0-9a-f]{6}$/i;
const LIMITES = { velocidade: [0.7, 1.2], estabilidade: [0, 1], similaridade: [0, 1], estilo: [0, 1] };
const NOME_AJUSTE = { velocidade: 'A velocidade', estabilidade: 'A estabilidade', similaridade: 'A similaridade', estilo: 'O estilo' };
// O bloco: a cor, o personagem fixo, o cenário e a luz, a voz e o fechamento. Só muda o que veio
function salvarBloco(d, nomesValidos = {}) {
  const id = ler('canal', 'identidade.md');
  if (id == null) return { ok: false, mensagem: 'Não achei o canal/identidade.md. Clique em "Trazer de novo da Máquina".' };
  const atual = blocoDe(id);
  if (RE_BLOCO.test(id) && !atual) return { ok: false, mensagem: 'O bloco "No roteiro.json" do canal/identidade.md está com um erro. Peça pra IA: "arruma o bloco do canal".' };
  const b = atual || {}, m = {};
  let txt = id;
  if (d.cor !== undefined) {
    if (!HEX.test(d.cor)) return { ok: false, mensagem: 'Essa cor não está certa: escolha uma no seletor.' };
    m.cor = d.cor.toLowerCase();
    txt = trocarCorNoTexto(txt, m.cor);
  }
  if (d.personagem !== undefined) {
    if (d.personagem && !(nomesValidos.personagens || []).includes(d.personagem)) return { ok: false, mensagem: 'Escolha um dos personagens.' };
    m.personagem = d.personagem ? { ficha: d.personagem } : null;
  }
  if (d.cenario !== undefined) {
    if (d.cenario && !(nomesValidos.cenarios || []).includes(d.cenario)) return { ok: false, mensagem: 'Escolha um dos cenários.' };
    m.cenario = d.cenario || null;
  }
  if (d.hora !== undefined) {
    if (!['dia', 'tarde', 'noite'].includes(d.hora)) return { ok: false, mensagem: 'A luz é meio-dia, pôr do sol ou noite.' };
    m.hora = d.hora;
  }
  if (d.usarFechamento !== undefined) m.usarFechamento = d.usarFechamento === true;
  if (d.alvoPpm !== undefined) {
    const n = Number(d.alvoPpm);
    if (!(n >= 120 && n <= 220)) return { ok: false, mensagem: 'O ritmo fica entre 120 e 220 palavras por minuto.' };
    m.alvoPpm = Math.round(n);
  }
  if (d.voz) {
    const vid = String(d.voz.id || '').trim().slice(0, 120);
    if (!vid) return { ok: false, mensagem: 'Falta o id da voz da ElevenLabs.' };
    const v = { ...VOZ_PADRAO, ...(b.voz || {}), motor: 'elevenlabs', id: vid };
    if (d.voz.modelo !== undefined) { const mod = String(d.voz.modelo).trim().slice(0, 80); if (mod) v.modelo = mod; }
    for (const [k, [a, z]] of Object.entries(LIMITES)) {
      if (d.voz[k] === undefined || d.voz[k] === '') continue;
      const n = Number(String(d.voz[k]).replace(',', '.'));
      const br = (x) => String(x).replace('.', ',');
      if (!(n >= a && n <= z)) return { ok: false, mensagem: `${NOME_AJUSTE[k]} fica entre ${br(a)} e ${br(z)}.` };
      v[k] = n;
    }
    m.voz = v;
  }
  const novo = trocarNoBloco(txt, m);
  if (!novo) return { ok: false, mensagem: 'O bloco "No roteiro.json" do canal/identidade.md está com um erro. Peça pra IA: "arruma o bloco do canal".' };
  if (novo !== id) fs.writeFileSync(arq('canal', 'identidade.md'), novo);
  return { ok: true };
}

const PERFIL_TOPO = `# Perfil do canal nas redes

> O que vai na página do canal em cada rede. O painel (\`npm run painel\`, em "Meu canal") mostra com o botão de copiar.
> O logo fica em \`canal/logo.png\` e o banner do YouTube em \`canal/banner.jpg\`.
`;
function salvarDescricoes(d) {
  const s = secoes(ler('canal', 'perfil.md'));
  const nomes = Object.values(REDES).map((r) => r.titulo);
  const partes = [PERFIL_TOPO];
  for (const [k, r] of Object.entries(REDES)) {
    const v = d[k] != null ? String(d[k]).replace(/\r/g, '').trim().slice(0, 5000) : s[r.titulo] || '';
    partes.push(`## ${r.titulo}\n\n${v || `<!-- ${r.dica} -->`}\n`);
  }
  for (const [k, v] of Object.entries(s)) if (!nomes.includes(k)) partes.push(`## ${k}\n\n${v}\n`);
  fs.mkdirSync(arq('canal'), { recursive: true });
  fs.writeFileSync(arq('canal', 'perfil.md'), partes.join('\n'));
  return { ok: true };
}

module.exports = {
  RAIZ, MAQUINA, MODELO, REDES, CAMPOS, LINHAS, RE_BLOCO, HEX, VOZ_PADRAO, garantirCanal, temMaquina, trazerDaMaquina, blocoDoCanal,
  ler, campo, trocarCampo, secoes, lerCampo, trocarCampoLongo, trocarNoBloco, salvarCanal, salvarCampos, salvarBloco, salvarDescricoes
};
