# ed001 — Plano de edição

Bruto: 37,3 s, vertical 720x960 (WhatsApp, rotação 90°), 30 fps, áudio estéreo 44,1 kHz.
Saída: 1080x1920 (escala + preenchimento com fundo desfocado em cima/embaixo, ou crop 9:16 com zoom — ver decisão 1).
Duração final estimada: ~30 s.

| Tempo bruto | Fala | Ação | Visual | Som |
|---|---|---|---|---|
| 0,52–2,01 | "Tá vendo esse vídeo que eu tô gravando agora?" | manter | 100%; texto kinetic empilhado | whoosh |
| 2,64–4,36 | "Esse vídeo não foi editado por mim." | manter | punch-in 115%; "NÃO FOI EDITADO POR MIM" palavra por palavra | bipes |
| 5,08–7,86 | "Quem editou, cortou, colocou som, foi tudo a IA." | manter | 100%; "IA" marca-texto amarelo | estalo |
| 8,32–13,59 | "…soltando essa skill pra quem comentar… de forma gratuita." | manter, cortar respiro 11,1–11,8 | 115%; "GRÁTIS" carimbo | impacto |
| 14,26–18,44 | "Tem gente cobrando… vou te mandar de graça." | manter | 100% → zoom rápido em "gratuita" | pop |
| 18,66–24,80 | "Olha o que essa skill faz. Zoom, efeitos, legendas… feito pela IA." | manter | checklist montando: ✓ zoom ✓ efeitos ✓ legendas (card em cima, rosto embaixo); zoom real ao dizer "zoom" | clique a cada item |
| 25,44–28,53 | "E de forma gratuita, a única coisa que você precisa…" | manter | 115% | — |
| 28,53–32,00 | "pra estar… conseguindo" (hesitação) | **cortar a pausa** (28,6–29,7 e 30,5–32,0) | — | — |
| 32,00–36,12 | "…é ter uma assinatura do Claude Code paga." | manter | card "Claude Code (plano pago)" | ding |
| fim | — | **acrescentar** card CTA: "Comenta **SKILL** 👇" | carimbo + bounce | impacto + trilha sobe |

Legenda: 2–4 palavras, Montserrat ExtraBold, branca com contorno, palavra-chave amarela. Correções da transcrição: "uma assinatura do Claude Code paga" (whisper ouviu "nature cloud code").
Trilha: `recursos/musica/curiosidade.wav` com ducking. Voz: limpeza leve + -14 LUFS.

## Decisões para o usuário
1. Enquadramento: crop 9:16 com zoom no rosto (perde um pouco de nitidez, vídeo veio em 720x960) **ou** vídeo inteiro com fundo desfocado em cima/embaixo.
2. A fala não tem CTA "comenta SKILL" — ok resolver com o card no final + legenda da publicação?
