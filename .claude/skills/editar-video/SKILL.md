---
name: editar-video
description: Edita vídeos gravados pelo próprio usuário (com o rosto dele, falando para a câmera) para TikTok, Shorts e Reels — corta silêncios e erros, dá ritmo, aplica zoom/punch-in, legenda palavra a palavra, efeitos sonoros, trilha com ducking e efeitos visuais, exportando 1080x1920. Use quando o usuário pedir "edita meu vídeo", "edita essa gravação", "coloca legenda nesse vídeo", "/editar-video", ou entregar um arquivo de vídeo gravado por ele, mesmo sem dizer "skill". Não use para episódios 100% animados (use criar-video).
---

# Editar vídeo gravado (rosto na câmera)

Leia `AGENTS.md` antes. Regras da casa valem aqui: não sobrescrever exportações, recursos de terceiros no `recursos/registro-de-recursos.md`, pedir autorização antes de instalar/baixar/publicar. Responda em PT-BR, curto.

## Pastas
- Projeto de edição: `edicoes/edNNN-slug/` com `bruto/` (vídeo original, **nunca alterar**), `build/` (temporários), `transcricao.json`, `plano-edicao.md`, `publicacao.md`.
- Saída: `exportacoes/edNNN-slug.mp4` (se existir, renomeie o antigo para `_v1`, `_v2`…).

## Fluxo (não pule as pausas ⏸)

1. **Receber o material.** Peça o caminho do vídeo (ou vídeos). Copie para `bruto/`. Rode `ffprobe` e anote resolução, fps, duração, orientação (rotação de celular) e se o áudio é estéreo/mono.
2. **Briefing ⏸.** Pergunte só o que faltar: objetivo do vídeo, rede principal, duração-alvo, nível de energia (calmo / médio / frenético), se quer humor, e se há trechos a remover. Padrões se o usuário não souber: ritmo médio-rápido, até 60 s, as 3 redes.
3. **Transcrever.** Use o Python de `ferramentas/.venv-voz/` com `stable_whisper` (modelo `medium`, idioma `pt`, timestamps por palavra) e salve `transcricao.json`.
4. **Plano de edição ⏸.** Escreva `plano-edicao.md` com uma tabela por trecho: tempo original → manter/cortar, motivo (silêncio > 0,35 s, gaguejo, frase repetida, take ruim — fica o último take bom), zoom, efeito sonoro, efeito visual, B-roll/texto na tela. Inclua: gancho nos 3 primeiros segundos (se a melhor frase estiver no meio, sugira trazê-la para o início), duração final estimada e trilha sugerida. Mostre o resumo e espere aprovação.
5. **Prévia ⏸.** Renderize só os primeiros ~8 s com tudo aplicado (corte, zoom, legenda, som) em `build/previa.mp4`, mande com SendUserFile e espere aprovação do estilo.
6. **Edição completa** (ffmpeg, scripts temporários em `build/`):
   - **Cortes:** jump cuts pelos tempos aprovados; micro-fade de áudio de 10 ms em cada corte para não estalar.
   - **Enquadramento:** 1080x1920, crop centrado no rosto (se o vídeo for horizontal, crop 9:16 acompanhando o rosto; se não der, fundo desfocado).
   - **Zoom/ritmo:** alterne enquadramento a cada corte (100% ↔ 110–120% punch-in) para esconder o jump cut; zoom rápido (ease) em palavras de ênfase; nunca 2 cortes seguidos no mesmo zoom.
   - **Legenda:** palavra a palavra ou 2–4 palavras por vez, Montserrat ExtraBold (`recursos/fontes/`), branca com contorno preto, palavra-chave destacada em amarelo, no terço inferior acima da zona de UI das redes (deixe ~350 px livres embaixo e ~200 px à direita). Sem erro de português: revise a transcrição antes de queimar.
   - **Som:** voz normalizada (-14 LUFS final, picos ≤ -1 dBTP), redução leve de ruído (`afftdn`) e compressor; efeitos de `recursos/sfx/` (whoosh/pop nos zooms e textos, ding em revelação); trilha de `recursos/musica/` com ducking sob a voz (sidechain), mais alta só em pausas e no final.
   - **Efeitos visuais:** textos/emojis de apoio, flash ou shake leve em clímax, barra de progresso opcional. Use com moderação — o rosto é o protagonista.
7. **QC.** Rode `ferramentas/qc_video.py` no MP4 e `ferramentas/folha_revisao.py` em ~8 instantes; confira: legenda sincronizada e dentro da área segura, sem corte cortando palavra, sem estalo, áudio sem clipping, duração e 30 fps. Mande o vídeo com SendUserFile.
8. **Pacote.** `publicacao.md` com legendas para TikTok / YouTube / Instagram, hashtags e comentário fixado (mesmo padrão da criar-video). Publicar ou agendar só com pedido explícito (skill `agendar-post`).
9. **Registro.** Anote em `ideias/resultados.md` quando houver métricas.

## Ferramentas instaladas
- **FFmpeg** (PATH): cortes, mixagem, exportação.
- **Whisper** (`stable_whisper` em `ferramentas/.venv-voz/`): transcrição por palavra.
- **Remotion** (`ferramentas/remotion/`, Node 26): animações de texto, cards, listas e legendas em React. Composições em `src/`, registradas em `src/Root.tsx`. Render: `cd ferramentas/remotion; npx remotion render src/index.ts <Composicao> <saida.mp4> --props='{...}'`. Prévia interativa: `npm run studio`. Exemplo pronto: `TextoTeste` ("cada palavra sobe"). Gere overlays com fundo transparente (`--codec=prores --prores-profile=4444` ou sequência PNG) e componha sobre o vídeo com ffmpeg.
- **yt-dlp** (`python -m yt_dlp`): baixar referências só para estudo, com autorização do usuário, em `edicoes/referencias/` (não republicar).

## Padrão aprovado pelo usuário (01/12/2026, após o ed001 ser achado "fraco")
- **Estilo @gabeberaldo:** paleta branco / preto / laranja (#FF4D00 aprox.), fundo branco nos cards, palavra-chave em laranja.
- **Algo novo na tela a cada 1–2 s.** Nunca 4+ s só de rosto com legenda.
- **Split tela na maior parte:** card animado grande em cima (metade), rosto embaixo; tela cheia de rosto só em momentos de emoção/ênfase.
- **Mostrar prova** do que é dito (UI fake de app, timeline, antes × depois, listas que montam).
- **Legenda variada:** 2–3 estilos de animação do catálogo (não um só), palavra-chave laranja.
- **Ritmo:** zooms fortes (até 130%) em ênfases, transições com motion blur, shake leve em impactos; abertura com animação forte (ex.: placar de aeroporto, kinetic empilhado).
- **Som:** cada animação com seu som casado, **mas trilha bem baixinha e efeitos discretos — nunca atrapalhar a voz.** Voz sempre em primeiro plano.

## Referências de estilo
- `references/estudo-gabeberaldo.md`: split tela card+rosto, palavra-chave colorida, listas montando com a fala, pares som+animação de texto, catálogo de 60 animações de texto e as 5 ferramentas (Remotion, FFmpeg, Whisper, yt-dlp, Hyperframes). Leia antes do plano de edição (etapa 4).

## Dicas
- Áudio é o que mais segura a pessoa: priorize voz limpa e sem silêncio antes de enfeitar.
- Se algum recurso (fonte, música, efeito) vier de fora, registre a licença antes de usar.
- Melhorias que virarem padrão: atualize esta skill e o `AGENTS.md`.
