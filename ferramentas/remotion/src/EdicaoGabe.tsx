import React from 'react';
import {AbsoluteFill, OffthreadVideo, Sequence, continueRender, delayRender, interpolate, random, spring, staticFile,
  useCurrentFrame, useVideoConfig} from 'remotion';

// Edição com rosto no estilo @gabeberaldo (branco/preto/laranja, split tela, algo novo a cada 1–2 s).
// Props geradas por edicoes/<ed>/build/prep.py
type Palavra = {t: string; s: number; e: number; k: boolean};
type Seg = {o: number; d: number; m: 'F' | 'S'};
export type GabeProps = {video: string; dur: number; videoDur: number; words: Palavra[]; ev: Record<string, number>; segs: Seg[]};

const LAR = '#FF4D00', PRETO = '#111111', CINZA = '#8a8a8a', FONTE = 'MontserratXB';
const SPLIT = 880; // altura da área do card no modo S
const h = typeof window !== 'undefined' ? delayRender('fonte') : 0;
if (typeof window !== 'undefined') {
  new FontFace(FONTE, `url(${staticFile('Montserrat-ExtraBold.ttf')})`).load().then((f) => {
    (document as any).fonts.add(f); continueRender(h);
  });
}
const T: React.CSSProperties = {fontFamily: FONTE, lineHeight: 1.05, color: PRETO};
const sombra = '0 4px 18px rgba(0,0,0,.55), 0 2px 0 rgba(0,0,0,.6)';
const useT = () => {const f = useCurrentFrame(); const {fps} = useVideoConfig(); return {f, fps, t: f / fps};};
const sp = (f: number, fps: number, d = 14, st = 170) => spring({frame: f, fps, config: {damping: d, stiffness: st}});
const segAt = (segs: Seg[], t: number) => {let i = 0; segs.forEach((s, j) => {if (t >= s.o) i = j;}); return i;};

// ------------------------------------------------------------------ vídeo + split
const Base: React.FC<GabeProps> = ({video, segs, ev, videoDur}) => {
  const {f, fps, t} = useT();
  const i = segAt(segs, t), s = segs[i];
  const prev = segs[i - 1];
  // transição de modo: anima a partir do início do segmento
  const k = sp(f - s.o * fps, fps, 16, 220);
  const alvo = s.m === 'S' ? 1 : 0, antes = prev ? (prev.m === 'S' ? 1 : 0) : alvo;
  const split = antes + (alvo - antes) * k;
  // zoom: alterna nos segmentos de rosto cheio, punch no "zoom", kick em todo corte
  const fIdx = segs.slice(0, i + 1).filter((x) => x.m === 'F').length;
  let z = s.m === 'F' ? (fIdx % 2 ? 1.0 : 1.12) : 1.05;
  z *= 1 + 0.35 * sp(f - ev.zoom * fps, fps, 11, 200) * (t < ev.tudo ? 1 : 0);
  z *= 1 + 0.18 * sp(f - ev.nada * fps, fps, 12, 200) * (t < ev.cru - 0.4 ? 1 : 0);
  z *= interpolate(t - s.o, [0, 0.15], [1.04, 1], {extrapolateRight: 'clamp'});
  // tremida no "grátis"
  const sh = t > ev.gratis && t < ev.gratis + 0.35 ? (random(f) - 0.5) * 26 : 0;
  // flash branco no "corte"
  const flash = interpolate(t, [ev.corte, ev.corte + 0.04, ev.corte + 0.2], [0, 0.9, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  if (t > videoDur) return null;
  const top = SPLIT * split;
  return (
    <AbsoluteFill style={{background: 'white'}}>
      <div style={{position: 'absolute', left: 0, right: 0, top, bottom: 0, overflow: 'hidden',
        borderTopLeftRadius: 60 * split, borderTopRightRadius: 60 * split}}>
        <div style={{width: '100%', height: '100%', transform: `scale(${z}) translate(${sh}px, ${sh / 2}px)`, transformOrigin: '50% 35%'}}>
          <OffthreadVideo src={staticFile(video)} muted style={{width: '100%', height: '100%', objectFit: 'cover', objectPosition: '50% 30%'}} />
        </div>
      </div>
      <AbsoluteFill style={{background: 'white', opacity: flash}} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ legenda (3 estilos)
const chunks = (ws: Palavra[]) => {
  const out: Palavra[][] = []; let cur: Palavra[] = [];
  ws.forEach((w, i) => {
    cur.push(w); const n = ws[i + 1];
    if (cur.length >= 3 || /[.,?…!]$/.test(w.t) || !n || n.s - w.e > 0.3) {out.push(cur); cur = [];}
  });
  return out;
};
const Legenda: React.FC<GabeProps> = ({words, segs, videoDur, ev}) => {
  const {f, fps, t} = useT();
  if (t >= videoDur) return null;
  const cs = chunks(words);
  const idx = cs.findIndex((c, j) => t >= c[0].s - 0.04 && (j + 1 >= cs.length ? true : t < cs[j + 1][0].s - 0.04));
  if (idx < 0) return null;
  const c = cs[idx];
  const modo = segs[segAt(segs, t)].m;
  const e = sp(f - (c[0].s - 0.04) * fps, fps, 13, 240);
  const limpa = (s: string) => s.replace(/[.,?!]$/, '');
  if (modo === 'S') { // estilo 1: minúsculo preto na emenda, chave laranja, cada palavra sobe
    return (
      <div style={{position: 'absolute', top: SPLIT - 118, width: '100%', display: 'flex', justifyContent: 'center', gap: 16}}>
        {c.map((w, j) => {
          const s = sp(f - (w.s - 0.04) * fps, fps, 14, 260);
          return <span key={j} style={{...T, fontSize: 64, color: w.k ? LAR : PRETO, opacity: s,
            transform: `translateY(${(1 - s) * 40}px)`}}>{limpa(w.t).toLowerCase()}</span>;
        })}
      </div>
    );
  }
  const gigante = c.some((w) => w.k) && c.length === 1; // estilo 3: palavra gigante
  if (t < ev.cortou && t > 0) { /* abertura: placar já ocupa o topo; legenda segue normal */ }
  return ( // estilo 2: maiúsculo branco com sombra, pop, chave laranja
    <div style={{position: 'absolute', top: 1330, width: '100%', display: 'flex', justifyContent: 'center', flexWrap: 'wrap',
      gap: 22, transform: `scale(${0.75 + 0.25 * e})`}}>
      {c.map((w, j) => {
        const at = t >= w.s && t < w.e + 0.08;
        return <span key={j} style={{...T, fontSize: gigante ? 150 : 86, color: w.k ? LAR : 'white', textTransform: 'uppercase',
          textShadow: sombra, transform: `scale(${at ? 1.07 : 1})`}}>{limpa(w.t)}</span>;
      })}
    </div>
  );
};

// ------------------------------------------------------------------ placar de aeroporto
const ALFA = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
const Placar: React.FC<{linhas: [string, boolean][]; top?: number}> = ({linhas, top = 230}) => {
  const {f} = useT();
  let n = 0;
  return (
    <div style={{position: 'absolute', top, width: '100%', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14}}>
      {linhas.map(([l, lar], li) => (
        <div key={li} style={{display: 'flex', gap: 8}}>
          {l.split('').map((ch, ci) => {
            const ordem = n++;
            const trava = 4 + ordem * 1.6;
            const mostra = ch === ' ' ? ' ' : f >= trava ? ch : ALFA[Math.floor(random(`${ordem}-${f}`) * 26)];
            const vis = f >= ordem * 0.8;
            if (ch === ' ') return <div key={ci} style={{width: 34}} />;
            return <div key={ci} style={{...T, width: 92, height: 124, borderRadius: 14, display: 'flex', alignItems: 'center',
              justifyContent: 'center', fontSize: 92, color: 'white', background: lar ? LAR : PRETO, opacity: vis ? 1 : 0,
              boxShadow: '0 8px 24px rgba(0,0,0,.35)', borderBottom: '4px solid rgba(0,0,0,.35)',
              transform: `scaleY(${f >= trava ? 1 : 0.86})`}}>{mostra}</div>;
          })}
        </div>
      ))}
    </div>
  );
};

// ------------------------------------------------------------------ peças do card (área branca de cima)
const Titulo: React.FC<{fino: string; forte: string; lar?: string}> = ({fino, forte, lar}) => {
  const {f, fps} = useT(); const s = sp(f, fps);
  return <div style={{opacity: s, transform: `translateY(${(1 - s) * 30}px)`, marginBottom: 34}}>
    <div style={{...T, fontSize: 40, color: CINZA}}>{fino}</div>
    <div style={{...T, fontSize: 82}}>{forte} {lar && <span style={{color: LAR}}>{lar}</span>}</div>
  </div>;
};
const Card: React.FC<{children: React.ReactNode}> = ({children}) => (
  <div style={{position: 'absolute', top: 120, left: 70, right: 70, height: SPLIT - 260}}>{children}</div>
);
const Entra: React.FC<{em: number; children: React.ReactNode; de?: 'baixo' | 'esq' | 'pop'}> = ({em, children, de = 'baixo'}) => {
  const {f, fps} = useT(); const s = sp(f - em * fps, fps, 13, 200);
  const tr = de === 'esq' ? `translateX(${(1 - s) * -80}px)` : de === 'pop' ? `scale(${s})` : `translateY(${(1 - s) * 50}px)`;
  return <div style={{opacity: Math.min(1, s * 1.5), transform: tr}}>{children}</div>;
};

const Icones: React.FC<{ev: Record<string, number>; o: number}> = ({ev, o}) => {
  const itens: [string, string, number][] = [['✂', 'corte', ev.cortou - o], ['Aa', 'legenda', ev.legendou - o], ['♪', 'som', ev.som - o]];
  return <Card>
    <Titulo fino="quem editou esse vídeo?" forte="não fui eu" />
    <div style={{display: 'flex', gap: 30}}>
      {itens.map(([ic, nome, em], i) => <Entra key={i} em={em} de="pop">
        <div style={{width: 280, height: 210, borderRadius: 32, background: PRETO, display: 'flex', flexDirection: 'column',
          alignItems: 'center', justifyContent: 'center', gap: 14}}>
          <div style={{...T, fontSize: 80, color: LAR}}>{ic}</div>
          <div style={{...T, fontSize: 40, color: 'white'}}>{nome}</div>
        </div></Entra>)}
    </div>
    <Entra em={ev.ia - o} de="pop"><div style={{...T, fontSize: 70, marginTop: 40}}>
      tudo feito pela <span style={{background: LAR, color: 'white', padding: '2px 22px', borderRadius: 16}}>IA</span></div></Entra>
  </Card>;
};

const Digita: React.FC<{texto: string; em: number; cps?: number; style?: React.CSSProperties}> = ({texto, em, cps = 28, style}) => {
  const {t} = useT(); const n = Math.max(0, Math.floor((t - em) * cps));
  return <span style={style}>{texto.slice(0, n)}{n < texto.length && n > 0 ? <span style={{color: LAR}}>|</span> : null}</span>;
};
const JanelaApp: React.FC<{titulo: string; children: React.ReactNode}> = ({titulo, children}) => (
  <div style={{borderRadius: 30, background: 'white', boxShadow: '0 18px 60px rgba(0,0,0,.16)', border: '2px solid #eee', overflow: 'hidden'}}>
    <div style={{display: 'flex', alignItems: 'center', gap: 12, padding: '18px 26px', borderBottom: '2px solid #f0f0f0'}}>
      {['#ff5f57', '#febc2e', '#28c840'].map((c) => <div key={c} style={{width: 18, height: 18, borderRadius: 9, background: c}} />)}
      <div style={{...T, fontSize: 30, color: CINZA, marginLeft: 16}}>{titulo}</div>
    </div>
    <div style={{padding: '26px 34px'}}>{children}</div>
  </div>
);
const Skill: React.FC<{ev: Record<string, number>; o: number}> = ({ev, o}) => {
  const linhas = ['# editar-video', '1. corta silêncios e erros', '2. zoom no ritmo da fala', '3. legenda animada', '4. efeitos + trilha'];
  const ini = ev.claude - o + 0.3;
  return <Card>
    <Titulo fino="uma skill pro" forte="Claude" lar="Code" />
    <Entra em={ini - 0.3}>
      <JanelaApp titulo="SKILL.md  ·  manual de instruções">
        {linhas.map((l, i) => <div key={i} style={{...T, fontSize: i ? 38 : 44, color: i ? '#333' : LAR, margin: '8px 0', fontFamily: 'Consolas, monospace', fontWeight: 700}}>
          <Digita texto={l} em={ini + i * 0.75} cps={34} /></div>)}
      </JanelaApp>
    </Entra>
    <Entra em={ev.editor - o} de="pop"><div style={{...T, fontSize: 56, marginTop: 30, display: 'inline-block', background: LAR, color: 'white', padding: '8px 24px', borderRadius: 14}}>seu editor de vídeo</div></Entra>
  </Card>;
};

const AntesDepois: React.FC<{ev: Record<string, number>; o: number}> = ({ev, o}) => {
  const {f, fps} = useT();
  const arq = (nome: string, sub: string, pronto: boolean) => <div style={{width: 380, height: 380, borderRadius: 34, background: pronto ? LAR : '#e9e9e9',
    display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 16}}>
    <div style={{...T, fontSize: 110, color: pronto ? 'white' : '#9a9a9a'}}>{pronto ? '✓' : '▶'}</div>
    <div style={{...T, fontSize: 46, color: pronto ? 'white' : '#555'}}>{nome}</div>
    <div style={{...T, fontSize: 30, color: pronto ? 'rgba(255,255,255,.8)' : '#999'}}>{sub}</div></div>;
  const seta = sp(f - (ev.entrega - o - 0.3) * fps, fps);
  return <Card>
    <Titulo fino="você manda o vídeo" forte="cru" lar="→ pronto" />
    <div style={{display: 'flex', alignItems: 'center', gap: 20}}>
      <Entra em={ev.cru - o} de="esq">{arq('bruto.MOV', '47 s · sem edição', false)}</Entra>
      <div style={{...T, fontSize: 90, color: LAR, transform: `scaleX(${seta})`, opacity: seta}}>→</div>
      <Entra em={ev.entrega - o} de="pop">{arq('pronto.mp4', 'cortado · legendado', true)}</Entra>
    </div>
    <div style={{display: 'flex', gap: 18, marginTop: 34}}>
      {['TikTok', 'Reels', 'Shorts'].map((r, i) => <Entra key={r} em={ev.redes - o + i * 0.18} de="pop">
        <div style={{...T, fontSize: 40, color: 'white', background: PRETO, padding: '14px 30px', borderRadius: 40}}>{r}</div></Entra>)}
    </div>
  </Card>;
};

const Checklist: React.FC<{ev: Record<string, number>; o: number}> = ({ev, o}) => {
  const {f, fps} = useT();
  const itens = ['cortes', 'zoom', 'legenda', 'efeitos', 'trilha'];
  const ini = ev.tudo - o + 0.2;
  const arq = ev.disp - o;
  return <Card>
    <Titulo fino="tudo isso saiu do" forte="manual" lar="dela" />
    <div style={{display: 'flex', gap: 40}}>
      <div>{itens.map((it, i) => {
        const em = ini + i * 0.55; const s = sp(f - em * fps, fps, 12, 220);
        return <div key={it} style={{display: 'flex', alignItems: 'center', gap: 22, margin: '12px 0', opacity: s, transform: `translateX(${(1 - s) * -60}px)`}}>
          <div style={{width: 58, height: 58, borderRadius: 29, background: LAR, color: 'white', ...T, fontSize: 38,
            display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${s})`}}>✓</div>
          <div style={{...T, fontSize: 60}}>{it}</div></div>;
      })}</div>
      <Entra em={arq} de="pop"><div style={{width: 300, height: 360, borderRadius: 28, background: PRETO, marginTop: 20,
        display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 14, transform: 'rotate(4deg)'}}>
        <div style={{...T, fontSize: 96, color: LAR}}>📄</div>
        <div style={{...T, fontSize: 44, color: 'white'}}>SKILL.md</div>
        <div style={{...T, fontSize: 30, color: LAR}}>pra vocês</div></div></Entra>
    </div>
  </Card>;
};

const Comentario: React.FC<{ev: Record<string, number>; o: number}> = ({ev, o}) => {
  const {f, fps} = useT();
  const dm = sp(f - (ev.dm - o) * fps, fps, 12, 200);
  return <Card>
    <Titulo fino="o preço?" forte="só um" lar="comentário" />
    <Entra em={0.2}>
      <div style={{borderRadius: 30, background: '#f4f4f4', padding: '30px 34px', display: 'flex', alignItems: 'center', gap: 24}}>
        <div style={{width: 84, height: 84, borderRadius: 42, background: 'linear-gradient(135deg,#feda75,#d62976,#4f5bd5)'}} />
        <div style={{flex: 1}}>
          <div style={{...T, fontSize: 30, color: CINZA}}>adicione um comentário…</div>
          <div style={{...T, fontSize: 64}}><Digita texto="SKILL" em={ev.skill - o - 0.1} cps={14} /></div>
        </div>
        <div style={{...T, fontSize: 36, color: '#0095f6'}}>Publicar</div>
      </div>
    </Entra>
    <div style={{marginTop: 40, opacity: dm, transform: `translateY(${(1 - dm) * -60}px)`}}>
      <div style={{borderRadius: 30, background: PRETO, padding: '28px 34px', display: 'flex', alignItems: 'center', gap: 24}}>
        <div style={{...T, fontSize: 60}}>📩</div>
        <div><div style={{...T, fontSize: 32, color: CINZA}}>Direct · agora</div>
          <div style={{...T, fontSize: 46, color: 'white'}}>aqui está sua <span style={{color: LAR}}>skill</span> 🎁</div></div>
      </div>
    </div>
  </Card>;
};

const Rotulo: React.FC<{texto: string; top: number}> = ({texto, top}) => {
  const {f, fps} = useT(); const s = sp(f, fps, 10, 260);
  return <div style={{position: 'absolute', top, left: 80, ...T, fontSize: 56, color: 'white', background: LAR, padding: '12px 30px',
    borderRadius: 50, transform: `scale(${s}) rotate(-4deg)`, boxShadow: '0 10px 30px rgba(0,0,0,.35)'}}>{texto}</div>;
};
const Carimbo: React.FC = () => {
  const {f, fps} = useT(); const s = sp(f, fps, 9, 280);
  return <div style={{position: 'absolute', top: 300, width: '100%', display: 'flex', justifyContent: 'center'}}>
    <div style={{...T, fontSize: 170, color: 'white', background: LAR, padding: '14px 56px', borderRadius: 30,
      transform: `rotate(-7deg) scale(${interpolate(s, [0, 1], [2.3, 1])})`, opacity: Math.min(1, s * 2), boxShadow: '0 16px 50px rgba(0,0,0,.4)'}}>GRÁTIS</div></div>;
};
const CTA: React.FC = () => {
  const {f, fps} = useT();
  const a = sp(f, fps), b = sp(f - 6, fps, 8, 240), c = sp(f - 14, fps);
  return <AbsoluteFill style={{background: LAR, justifyContent: 'center', alignItems: 'center', flexDirection: 'column', gap: 36}}>
    <div style={{...T, fontSize: 80, color: 'white', opacity: a, transform: `translateY(${(1 - a) * 50}px)`}}>comenta</div>
    <div style={{...T, fontSize: 220, color: LAR, background: 'white', padding: '10px 60px', borderRadius: 30,
      transform: `rotate(-4deg) scale(${interpolate(b, [0, 1], [2, 1])})`, opacity: Math.min(1, b * 2)}}>SKILL</div>
    <div style={{...T, fontSize: 56, color: 'white', opacity: c}}>que eu te mando no direct 👇</div>
  </AbsoluteFill>;
};

export const EdicaoGabe: React.FC<GabeProps> = (p) => {
  const {fps} = useVideoConfig();
  const F = (s: number) => Math.max(1, Math.round(s * fps));
  const {ev, segs} = p;
  const S = (i: number, el: React.ReactNode) => <Sequence from={F(segs[i].o)} durationInFrames={F(segs[i].d)}>{el}</Sequence>;
  const placar: [string, boolean][] = [['NÃO FOI', false], ['EDITADO', false], ['POR MIM', true]];
  return (
    <AbsoluteFill style={{background: 'white'}}>
      <Base {...p} />
      {S(0, <Placar linhas={placar} />)}
      {S(1, <Icones ev={ev} o={segs[1].o} />)}
      {S(2, <Skill ev={ev} o={segs[2].o} />)}
      {S(4, <AntesDepois ev={ev} o={segs[4].o} />)}
      <Sequence from={F(ev.corte)} durationInFrames={F(segs[5].o + segs[5].d - ev.corte)}><Rotulo texto="✂ corte" top={330} /></Sequence>
      <Sequence from={F(ev.zoom)} durationInFrames={F(segs[6].o + segs[6].d - ev.zoom)}><Rotulo texto="🔍 zoom 135%" top={330} /></Sequence>
      {S(7, <Checklist ev={ev} o={segs[7].o} />)}
      <Sequence from={F(ev.gratis - 0.05)} durationInFrames={F(segs[8].o + segs[8].d - ev.gratis + 0.05)}><Carimbo /></Sequence>
      {S(9, <Comentario ev={ev} o={segs[9].o} />)}
      <Sequence from={F(ev.lembra)} durationInFrames={F(p.videoDur - ev.lembra)}><Placar linhas={placar} /></Sequence>
      <Legenda {...p} />
      <Sequence from={F(p.videoDur)}><CTA /></Sequence>
    </AbsoluteFill>
  );
};
