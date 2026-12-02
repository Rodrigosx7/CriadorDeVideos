import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
// Teste: "cada palavra sobe" (animação 01 do estudo).
export const TextoTeste = ({texto}: {texto: string}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: '#111', justifyContent: 'center', alignItems: 'center', gap: 20}}>
      {texto.split(' ').map((p, i) => {
        const s = spring({frame: f - i * 6, fps, config: {damping: 14}});
        return <div key={i} style={{fontFamily: 'Arial Black, sans-serif', fontSize: 140, color: i ? '#FFD400' : 'white',
          transform: `translateY(${(1 - s) * 200}px)`, opacity: s}}>{p}</div>;
      })}
    </AbsoluteFill>
  );
};
