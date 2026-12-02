import React from 'react';
import {AbsoluteFill, OffthreadVideo, Sequence, continueRender, delayRender, interpolate, spring, staticFile,
  useCurrentFrame, useVideoConfig} from 'remotion';

// Edição de vídeo com rosto (skill editar-video). Props geradas por edicoes/<ed>/build/prep.py
export type Palavra = {t: string; s: number; e: number; k: boolean};
export type EdicaoProps = {
  video: string; dur: number; videoDur: number; words: Palavra[];
  ev: Record<string, number>; cuts: number[]; zooms: number[];
};

const AMARELO = '#FFD400';
const FONTE = 'MontserratXB';
const fontHandle = typeof window !== 'undefined' ? delayRender('fonte') : 0;
if (typeof window !== 'undefined') {
  const f = new FontFace(FONTE, `url(${staticFile('Montserrat-ExtraBold.ttf')})`);
  f.load().then((ff) => { (document as any).fonts.add(ff); continueRender(fontHandle); });
}

const txt: React.CSSProperties = {fontFamily: FONTE, color: 'white', textTransform: 'uppercase', lineHeight: 1};
const contorno = '0 0 2px #000, 0 6px 0 rgba(0,0,0,.55), 3px 3px 0 #000, -3px -3px 0 #000, 3px -3px 0 #000, -3px 3px 0 #000';

const useT = () => { const f = useCurrentFrame(); const {fps} = useVideoConfig(); return {f, fps, t: f / fps}; };

// ---------- vídeo com zoom alternado + punch no "zoom" ----------
const Video: React.FC<EdicaoProps> = ({video, cuts, zooms, ev, videoDur}) => {
  const {f, fps, t} = useT();
  let i = 0; cuts.forEach((c, j) => { if (t >= c) i = j; });
  const punchIn = spring({frame: f - ev.zoom * fps, fps, config: {damping: 12, stiffness: 180}});
  const punchOut = spring({frame: f - ev.listaFim * fps, fps, config: {damping: 200}});
  const punch = 1 + 0.28 * punchIn * (1 - punchOut);
  // micro "pulo" a cada corte
  const sinceCut = t - cuts[i];
  const kick = interpolate(sinceCut, [0, 0.12], [1.03, 1], {extrapolateRight: 'clamp'});
  if (t > videoDur) return null;
  return (
    <AbsoluteFill style={{transform: `scale(${zooms[i] * punch * kick})`, transformOrigin: '50% 38%'}}>
      <OffthreadVideo src={staticFile(video)} muted style={{width: '100%', height: '100%'}} />
    </AbsoluteFill>
  );
};

// ---------- legenda 1–3 palavras, palavra-chave amarela ----------
const chunks = (ws: Palavra[]) => {
  const out: Palavra[][] = []; let cur: Palavra[] = [];
  ws.forEach((w, idx) => {
    cur.push(w);
    const prox = ws[idx + 1];
    if (cur.length >= 3 || /[.,?…!]$/.test(w.t) || !prox || prox.s - w.e > 0.35) { out.push(cur); cur = []; }
  });
  return out;
};
const Legenda: React.FC<EdicaoProps> = ({words, videoDur}) => {
  const {f, fps, t} = useT();
  const cs = chunks(words);
  const idx = cs.findIndex((c, j) => t >= c[0].s - 0.05 && (j + 1 >= cs.length ? t < videoDur : t < cs[j + 1][0].s - 0.05));
  if (idx < 0) return null;
  const c = cs[idx];
  const ent = spring({frame: f - (c[0].s - 0.05) * fps, fps, config: {damping: 13, stiffness: 220}});
  return (
    <AbsoluteFill style={{justifyContent: 'flex-start', alignItems: 'center', top: 1260}}>
      <div style={{display: 'flex', gap: 34, flexWrap: 'wrap', justifyContent: 'center', width: 900,
        transform: `scale(${0.7 + 0.3 * ent}) translateY(${(1 - ent) * 30}px)`}}>
        {c.map((w, j) => {
          const ativa = t >= w.s && t < w.e + 0.1;
          return <span key={j} style={{...txt, fontSize: 92, textShadow: contorno,
            color: w.k ? AMARELO : 'white', transform: `scale(${ativa ? 1.08 : 1})`}}>
            {w.t.replace(/[.,?]$/, '')}</span>;
        })}
      </div>
    </AbsoluteFill>
  );
};

// ---------- "NÃO FOI EDITADO POR MIM" kinetic empilhado ----------
const NaoEditado: React.FC = () => {
  const {f, fps} = useT();
  const linhas = [['NÃO FOI', 70], ['EDITADO', 150], ['POR MIM', 70]] as const;
  return (
    <AbsoluteFill style={{alignItems: 'center', top: 260, gap: 10, flexDirection: 'column'}}>
      {linhas.map(([l, sz], i) => {
        const s = spring({frame: f - i * 5, fps, config: {damping: 12}});
        const destaque = l === 'EDITADO';
        return <div key={i} style={{...txt, fontSize: sz, opacity: s, transform: `translateY(${(1 - s) * 120}px)`,
          textShadow: destaque ? 'none' : contorno, color: destaque ? '#111' : 'white',
          background: destaque ? AMARELO : 'transparent', padding: destaque ? '10px 26px' : 0, borderRadius: 14}}>{l}</div>;
      })}
    </AbsoluteFill>
  );
};

// ---------- carimbo ----------
const Carimbo: React.FC<{texto: string; top?: number}> = ({texto, top = 330}) => {
  const {f, fps} = useT();
  const s = spring({frame: f, fps, config: {damping: 9, stiffness: 260}});
  return (
    <AbsoluteFill style={{alignItems: 'center', top}}>
      <div style={{...txt, fontSize: 150, color: AMARELO, border: `12px solid ${AMARELO}`, borderRadius: 24,
        padding: '10px 40px', transform: `rotate(-8deg) scale(${interpolate(s, [0, 1], [2.4, 1])})`,
        opacity: Math.min(1, s * 2), textShadow: contorno, boxShadow: '0 10px 40px rgba(0,0,0,.5)', background: 'rgba(0,0,0,.35)'}}>
        {texto}</div>
    </AbsoluteFill>
  );
};

// ---------- checklist ----------
const Checklist: React.FC<{itens: [string, number][]}> = ({itens}) => {
  const {f, fps} = useT();
  const card = spring({frame: f, fps, config: {damping: 14}});
  return (
    <AbsoluteFill style={{alignItems: 'center', top: 170}}>
      <div style={{background: 'rgba(17,17,17,.88)', borderRadius: 36, padding: '36px 56px', width: 720,
        transform: `translateY(${(1 - card) * -300}px)`, opacity: card, boxShadow: '0 20px 60px rgba(0,0,0,.5)'}}>
        <div style={{...txt, fontSize: 40, color: '#bbb', marginBottom: 20}}>a skill faz:</div>
        {itens.map(([nome, ini], i) => {
          const s = spring({frame: f - ini * fps, fps, config: {damping: 12}});
          return <div key={i} style={{display: 'flex', alignItems: 'center', gap: 26, margin: '14px 0',
            opacity: s, transform: `translateX(${(1 - s) * -80}px)`}}>
            <div style={{width: 64, height: 64, borderRadius: 32, background: AMARELO, display: 'flex',
              alignItems: 'center', justifyContent: 'center', fontSize: 44, color: '#111', fontFamily: FONTE,
              transform: `scale(${s})`}}>✓</div>
            <div style={{...txt, fontSize: 72}}>{nome}</div>
          </div>;
        })}
      </div>
    </AbsoluteFill>
  );
};

// ---------- card Claude Code ----------
const CardClaude: React.FC = () => {
  const {f, fps} = useT();
  const s = spring({frame: f, fps, config: {damping: 14}});
  return (
    <AbsoluteFill style={{alignItems: 'center', top: 220}}>
      <div style={{background: 'white', borderRadius: 36, padding: '34px 54px', textAlign: 'center',
        transform: `scale(${0.6 + 0.4 * s})`, opacity: s, boxShadow: '0 20px 60px rgba(0,0,0,.45)'}}>
        <div style={{...txt, fontSize: 38, color: '#666', textTransform: 'none'}}>você só precisa de</div>
        <div style={{...txt, fontSize: 96, color: '#D97757', marginTop: 12}}>Claude Code</div>
        <div style={{...txt, fontSize: 40, color: '#111', marginTop: 10}}>plano pago</div>
      </div>
    </AbsoluteFill>
  );
};

// ---------- CTA final ----------
const CTA: React.FC = () => {
  const {f, fps} = useT();
  const a = spring({frame: f, fps, config: {damping: 14}});
  const b = spring({frame: f - 6, fps, config: {damping: 8, stiffness: 240}});
  const c = spring({frame: f - 16, fps, config: {damping: 12}});
  return (
    <AbsoluteFill style={{background: '#111', justifyContent: 'center', alignItems: 'center', gap: 40, flexDirection: 'column'}}>
      <div style={{...txt, fontSize: 100, opacity: a, transform: `translateY(${(1 - a) * 60}px)`}}>COMENTA</div>
      <div style={{...txt, fontSize: 210, color: '#111', background: AMARELO, padding: '20px 60px', borderRadius: 30,
        transform: `rotate(-4deg) scale(${interpolate(b, [0, 1], [2.2, 1])})`, opacity: Math.min(1, b * 2)}}>SKILL</div>
      <div style={{...txt, fontSize: 60, textTransform: 'none', opacity: c, transform: `translateY(${(1 - c) * 40}px)`}}>
        que eu te mando no direct 👇</div>
    </AbsoluteFill>
  );
};

export const Edicao: React.FC<EdicaoProps> = (p) => {
  const {fps} = useVideoConfig();
  const F = (s: number) => Math.round(s * fps);
  const {ev} = p;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Video {...p} />
      <Sequence from={F(ev.naoEditado)} durationInFrames={F(2.6)}><NaoEditado /></Sequence>
      <Sequence from={F(ev.gratis)} durationInFrames={F(1.6)}><Carimbo texto="GRÁTIS" /></Sequence>
      <Sequence from={F(ev.gratis2)} durationInFrames={F(1.4)}><Carimbo texto="DE GRAÇA" /></Sequence>
      <Sequence from={F(ev.zoom)} durationInFrames={F(ev.listaFim - ev.zoom)}>
        <Checklist itens={[['Zoom', 0], ['Efeitos', ev.efeitos - ev.zoom], ['Legendas', ev.legendas - ev.zoom]]} />
      </Sequence>
      <Sequence from={F(ev.claude)} durationInFrames={F(ev.fim - ev.claude)}><CardClaude /></Sequence>
      <Legenda {...p} />
      <Sequence from={F(p.videoDur)}><CTA /></Sequence>
    </AbsoluteFill>
  );
};
