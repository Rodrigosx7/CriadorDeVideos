// O fechamento do Cuca Clips Toon: o selo "Fundiu a cuca" e o cartão de seguir, desenhados no canvas 2D do filme.
// O @, a cor e o logo vêm das preferências do canal. Tudo é função do tempo: nada de Math.random nem de contar quadros.
//
//   import { carregaFechamento, selo, cartaoSeguir, SEGUIR_CLIQUE } from '/canal/pecas/fechamento.js';
//   no init():   await carregaFechamento();
//   no draw():   selo(ctx, W, H, t - tSelo, 8);          (8 é a nota da história)
//                cartaoSeguir(ctx, W, H, t - tCartao);
//
// Os sons ficam na trilha: a batida do selo em tSelo e o clique do botão em tCartao + SEGUIR_CLIQUE.
export const SEGUIR_CLIQUE = 0.95;

const TINTA = '#2b1a12', PAPEL = '#f6e6c8', FONTE = '"Segoe UI Black", "Segoe UI", sans-serif';
const canal = { arroba: '@cucaclipstoon', cor: '#ffd23f', logo: null };
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const faixa = (t, a, b) => clamp((t - a) / (b - a));
const pop = (t, d) => { const u = clamp(t / d), c = 1.70158; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2; };

export async function carregaFechamento() {
  try {
    const t = await fetch('/canal/identidade.md').then((r) => r.text());
    const b = JSON.parse(`{${t.match(/## No roteiro\.json[\s\S]*?```json\s*([\s\S]*?)```/)[1].trim().replace(/,\s*$/, '')}}`);
    if (b.arroba) canal.arroba = b.arroba;
    if (b.cor) canal.cor = b.cor;
  } catch { /* sem preferências: vale o padrão */ }
  for (const nome of ['logo.png', 'logo.jpg']) {
    try {
      const img = new Image();
      img.src = `/canal/${nome}`;
      await img.decode();
      canal.logo = img;
      return;
    } catch { /* tenta o próximo */ }
  }
}

function caixa(c, x, y, w, h, r) {
  c.beginPath();
  c.moveTo(x + r, y);
  c.arcTo(x + w, y, x + w, y + h, r);
  c.arcTo(x + w, y + h, x, y + h, r);
  c.arcTo(x, y + h, x, y, r);
  c.arcTo(x, y, x + w, y, r);
  c.closePath();
}
function letra(c, texto, x, y, tam, cor, contorno = 0.2) {
  c.font = `900 ${tam}px ${FONTE}`;
  c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
  c.lineWidth = tam * contorno; c.strokeStyle = TINTA; c.strokeText(texto, x, y);
  c.fillStyle = cor; c.fillText(texto, x, y);
}

// A cabecinha que fundiu: olhos em espiral, boca aberta e fumaça saindo do cocuruto
function cuca(c, tempo) {
  // a fumaça vem antes, por trás da cabeça
  for (let i = 0; i < 5; i++) {
    // nuvenzinha cheia: nasce no cocuruto, cresce subindo e some encolhendo, sem ficar transparente
    const u = ((tempo * 0.55 + i / 5) % 1), x = Math.sin(u * 6 + i * 2.1) * (16 + u * 26), y = -70 - u * 170, r = (24 + u * 34) * Math.sqrt(Math.sin(Math.PI * u));
    c.beginPath(); c.arc(x, y, r, 0, 7);
    c.fillStyle = '#f4efe6'; c.strokeStyle = TINTA; c.lineWidth = 8; c.fill(); c.stroke();
  }
  c.lineWidth = 10; c.strokeStyle = TINTA;
  for (const s of [-1, 1]) { c.beginPath(); c.arc(s * 88, 8, 20, 0, 7); c.fillStyle = '#f2c6a6'; c.fill(); c.stroke(); }
  c.beginPath(); c.ellipse(0, 0, 88, 84, 0, 0, 7); c.fillStyle = '#f2c6a6'; c.fill(); c.stroke();
  // as bochechas e o nariz
  c.fillStyle = 'rgba(224, 110, 90, 0.35)';
  for (const s of [-1, 1]) { c.beginPath(); c.ellipse(s * 56, 30, 19, 12, 0, 0, 7); c.fill(); }
  c.lineWidth = 7;
  for (const s of [-1, 1]) {
    const ox = s * 34, oy = -14;
    c.beginPath(); c.arc(ox, oy, 26, 0, 7); c.fillStyle = '#fff'; c.fill(); c.stroke();
    // a espiral gira sem parar
    c.beginPath();
    for (let a = 0; a < 15; a += 0.3) { const r = a * 1.42, g = a + tempo * 7 * s; const px = ox + Math.cos(g) * r, py = oy + Math.sin(g) * r; if (a === 0) c.moveTo(px, py); else c.lineTo(px, py); }
    c.lineWidth = 4.5; c.stroke(); c.lineWidth = 7;
  }
  c.beginPath(); c.ellipse(0, 22, 13, 11, 0, 0, 7); c.fillStyle = '#e89f78'; c.fill(); c.stroke();
  c.beginPath(); c.ellipse(0, 54, 20, 15 + Math.sin(tempo * 11) * 2.5, 0, 0, 7); c.fillStyle = '#8a2d24'; c.fill(); c.stroke();
}

// O selo cai grande, bate (passa um pouco do tamanho) e assenta meio torto, como um carimbo.
// tempo: segundos desde que ele bate. nota: de 1 a 10. Opções: y (centro, 0 a 1 da altura) e titulo.
export function selo(c, W, H, tempo, nota, { y = 0.33, titulo = 'FUNDIU A CUCA' } = {}) {
  if (tempo < 0) return;
  const bate = clamp(tempo / 0.16);
  const s = bate < 1 ? 2.6 + (0.9 - 2.6) * bate * bate : 1 - 0.1 * Math.cos(clamp((tempo - 0.16) / 0.22) * Math.PI / 2);
  const cx = W / 2, cy = H * y, larg = 760, alt = 420;
  c.save();
  // a poeira da batida, em volta, desenhada antes do selo
  const u = faixa(tempo, 0.13, 0.62);
  if (u > 0 && u < 1) {
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2 + 0.3, d = (1 - (1 - u) ** 3) * 150, rx = (larg / 2 + d) * Math.cos(a), ry = (alt / 2 + d) * Math.sin(a);
      // a poeira abre e encolhe até sumir, cheia, como as nuvens do formato
      c.beginPath(); c.arc(cx + rx, cy + ry, (30 + (i % 3) * 13) * Math.sqrt(1 - u), 0, 7);
      c.fillStyle = PAPEL; c.strokeStyle = TINTA; c.lineWidth = 7; c.fill(); c.stroke();
    }
  }
  c.globalAlpha = clamp(tempo / 0.06);
  c.translate(cx, cy);
  c.scale(s, s);
  c.rotate(((-7 + 3 * (1 - bate)) * Math.PI) / 180);
  // a cabecinha, atrás da placa, saindo por cima
  c.save(); c.translate(0, -alt / 2 - 46); cuca(c, tempo); c.restore();
  // a sombra dura, a placa de tinta e a borda na cor do canal
  caixa(c, -larg / 2 + 14, -alt / 2 + 18, larg, alt, 58); c.fillStyle = 'rgba(0, 0, 0, 0.32)'; c.fill();
  caixa(c, -larg / 2, -alt / 2, larg, alt, 58); c.fillStyle = TINTA; c.fill();
  caixa(c, -larg / 2 + 16, -alt / 2 + 16, larg - 32, alt - 32, 44); c.fillStyle = '#3a2418'; c.fill(); c.lineWidth = 12; c.strokeStyle = canal.cor; c.stroke();
  letra(c, titulo, 0, -alt / 2 + 92, 74, '#fff', 0.16);
  // a nota, com o "/10" menor do lado
  const t = String(nota), grande = 216, peq = 92;
  c.font = `900 ${grande}px ${FONTE}`; const wN = c.measureText(t).width;
  c.font = `900 ${peq}px ${FONTE}`; const wD = c.measureText('/10').width;
  const x0 = -(wN + wD + 8) / 2;
  letra(c, t, x0 + wN / 2, 62, grande, canal.cor, 0.2);
  letra(c, '/10', x0 + wN + 8 + wD / 2, 96, peq, '#fff', 0.2);
  c.restore();
}

// O cartão de seguir, no topo da tela: o logo, o @ e o botão, que é apertado em SEGUIR_CLIQUE segundos e vira "Seguindo".
export function cartaoSeguir(c, W, H, tempo, { y = 0.1, arroba = canal.arroba, seguir = '+ Seguir', seguindo = 'Seguindo ✓' } = {}) {
  if (tempo < 0) return;
  const larg = 940, alt = 196, cx = W / 2, cy = H * y, s = 0.6 + 0.4 * pop(tempo, 0.45);
  c.save();
  c.globalAlpha = clamp(tempo / 0.2);
  c.translate(cx, cy); c.scale(s, s);
  caixa(c, -larg / 2 + 10, -alt / 2 + 14, larg, alt, 98); c.fillStyle = 'rgba(0, 0, 0, 0.3)'; c.fill();
  caixa(c, -larg / 2, -alt / 2, larg, alt, 98); c.fillStyle = PAPEL; c.fill(); c.lineWidth = 12; c.strokeStyle = TINTA; c.stroke();
  // o logo, redondo
  const lx = -larg / 2 + 98, r = 72;
  c.save(); c.beginPath(); c.arc(lx, 0, r, 0, 7); c.clip();
  if (canal.logo) c.drawImage(canal.logo, lx - r, -r, r * 2, r * 2); else { c.fillStyle = canal.cor; c.fill(); }
  c.restore();
  c.beginPath(); c.arc(lx, 0, r, 0, 7); c.lineWidth = 10; c.strokeStyle = TINTA; c.stroke();
  // o botão: pulsa, é apertado e muda
  const feito = tempo >= SEGUIR_CLIQUE;
  const aperto = faixa(tempo, SEGUIR_CLIQUE - 0.08, SEGUIR_CLIQUE) * (1 - faixa(tempo, SEGUIR_CLIQUE, SEGUIR_CLIQUE + 0.16));
  const pulso = feito ? 0 : 0.04 * Math.sin(tempo * 9) * faixa(tempo, 0.4, 0.5);
  const bw = 312, bh = 104, bx = larg / 2 - bw / 2 - 40;
  // o @ ocupa o que sobra entre o logo e o botão
  const espaco = larg - 196 - bw - 80;
  let tam = 62;
  c.font = `900 ${tam}px ${FONTE}`;
  const w = c.measureText(arroba).width;
  if (w > espaco) tam = Math.floor((tam * espaco) / w);
  c.font = `900 ${tam}px ${FONTE}`; c.textAlign = 'left'; c.textBaseline = 'middle'; c.fillStyle = TINTA;
  c.fillText(arroba, lx + r + 22, 2);
  c.save(); c.translate(bx, 0); c.scale(1 + pulso - 0.12 * aperto, 1 + pulso - 0.12 * aperto);
  caixa(c, -bw / 2 + 5, -bh / 2 + 8, bw, bh, 52); c.fillStyle = TINTA; c.fill();
  caixa(c, -bw / 2, -bh / 2, bw, bh, 52); c.fillStyle = feito ? '#fff' : canal.cor; c.fill(); c.lineWidth = 9; c.strokeStyle = TINTA; c.stroke();
  c.font = `900 ${feito ? 50 : 56}px ${FONTE}`; c.textAlign = 'center'; c.fillStyle = TINTA;
  c.fillText(feito ? seguindo : seguir, 0, 3);
  c.restore();
  c.restore();
}
