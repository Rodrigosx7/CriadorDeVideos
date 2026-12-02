# Na Prática (@napraticaofc) — instruções para qualquer agente de IA

Este arquivo vale para **Codex, Antigravity, Claude Code ou qualquer outro agente** que abrir esta pasta. Leia este arquivo inteiro antes de começar. Responda ao usuário sempre em **PT-BR**, de forma curta.

## O projeto
A página "Na Prática" (@napraticaofc) faz vídeos verticais (1080x1920) mostrando por dentro como funcionam máquinas e aparelhos do dia a dia. Os vídeos são 100% animação, e não existe mascote.
- **Metas:** crescer seguidores, monetizar depois e, mais para frente, vender um curso de como fazer estes vídeos. Documente bem o processo.
- **Redes:** TikTok, YouTube Shorts e Instagram Reels, todas com o mesmo peso.
- **Meta de ritmo:** até 3 vídeos por dia.
- **Orçamento:** zero por enquanto. Tudo deve ser grátis, exceto o que o usuário autorizar.

## Para fazer um vídeo: siga a skill
A fonte única do processo é **`.claude/skills/criar-video/SKILL.md`**. Leia esse arquivo e siga-o à risca, mesmo que você não seja o Claude. Os arquivos citados nele ficam em `.claude/skills/criar-video/references/` e `.claude/skills/criar-video/assets/`. Leia cada um na etapa em que a skill mandar.

O Codex encontra a entrada `criar-video` em `.agents/skills/criar-video/SKILL.md`, que aponta para esse mesmo processo.

Gatilhos que disparam a skill: "faz um vídeo", "novo episódio", "/criar-video", "sugere tema", "retoma o epNNN".

Resumo do fluxo:
1. Sugerir temas. O usuário escolhe o tema e diz se quer carrossel.
2. Pesquisa extensa.
3. Roteiro em diálogo até ser aprovado.
4. Escolha do modelo (padrão `bonecos`) e da voz (padrão ElevenLabs "Mário - Excited, Constant and Cheerful" com `[excited]`).
5. Plano de cenas, que o usuário aprova.
6. Teste rápido de visual, que o usuário aprova.
7. Criação: voz, cenas, som, montagem e QC.
8. Pacote: vídeo, prompt da capa com título, legendas para TikTok/YouTube/Instagram, comentário fixado e carrossel opcional.
9. Registro dos resultados em `ideias/resultados.md`.

**Não pule as pausas de aprovação.**

Se a sua ferramenta tiver subagentes, use a tabela "Equipe" da skill. Se não tiver, faça as tarefas em sequência, na mesma ordem.


## Para editar um vídeo gravado pelo usuário (com o rosto dele)

Use `.claude/skills/editar-video/SKILL.md` (entrada Codex em `.agents/skills/editar-video/SKILL.md`). Gatilhos: "edita meu vídeo", "/editar-video", ou quando o usuário entregar uma gravação própria. Projetos ficam em `edicoes/edNNN-slug/`.

## Para agendar um post

Use `.agents/skills/agendar-post/SKILL.md` (Meta Business Suite e YouTube Studio) quando o usuário pedir agendamento no Instagram Reels ou YouTube Shorts. O fluxo usa o horário de Brasília por padrão e confirma cada agendamento na plataforma.

## Regras da casa (obrigatórias)
- **Peça autorização antes de:** instalar algo, gastar dinheiro ou créditos, conectar contas, publicar, apagar arquivos ou baixar arquivos.
- **Nunca digite senha.** O usuário faz o login sozinho no navegador.
- **Nunca mostre o valor de variável de ambiente, chave ou token.** Só verifique se existe. Não abra `CONTA NAO ABRIR.txt`.
- **Não sobrescreva exportações.** Se o arquivo já existe em `exportacoes/`, renomeie o antigo com `_v1`, `_v2`… antes.
- **Backup e compartilhamento pelo Google Drive**, quando o usuário pedir. O projeto não usa GitHub. Publicação nas redes só com pedido explícito.
- **Toda afirmação técnica dita no vídeo precisa ter fonte ✅** em `episodios/<ep>/fontes.md`.
- **Recursos de terceiros** (música, efeito, voz, fonte, imagem) vão para `recursos/registro-de-recursos.md`, com origem e licença.
- **ElevenLabs Free não tem licença comercial.** Coloque "🎙️ Voz: ElevenLabs" nas legendas e não monetize esses vídeos. O usuário alterna contas Free, então os créditos não são problema. Não sugira trocar a voz por economia.
- **Som obrigatório:** efeitos automáticos mais trilha com ducking.
- **Temporários** vão para `episodios/<ep>/build/`.

## Preferências do usuário (já decididas)
- **Modelo padrão:** `bonecos` (3D no Blender, bonequinhos de vinil + aparelho em corte e vista explodida caprichada). Os outros modelos são `desenho-2d` e `2d-criativo`. Quando solicitado, Cartum 3D é uma direção visual de `bonecos`, com personagens 2D desenhados em cenário e mecanismo 3D no Blender. O fluxo e as práticas reaproveitadas estão na [referência Cartum 3D](.claude/skills/criar-video/references/cartum-3d.md).
- **Prioridade visual nº 1:** mundo completo e habitado, toda peça citada aparece inteira e funcionando, e vários tipos de plano (aberto, close, corte, drone, travelling, analogia, clímax).
- **Recursos obrigatórios nas cenas:**
  - erro → rebobinar (reverse) → certo;
  - analogia caseira;
  - raio-X de transição;
  - câmera lenta no clímax;
  - fluxos coloridos;
  - boneco reagindo;
  - mesma geometria do começo ao fim.

  Detalhes em `.claude/skills/criar-video/references/padrao-viral.md`.
- **Referências visuais:** antes de modelar, pesquise imagens reais das peças (catálogo de peças com vista explodida, patentes, desmontagens). Faça o `referencias-visuais.md` e compare o render com o real. Peça autorização antes de baixar imagens.
- **Nível de detalhe:** cenário completo e habitado. O usuário sempre quer mais detalhe. O padrão de referência é o @issoexisteig (`.claude/skills/criar-video/references/padrao-viral.md` e `ideias/analise-issoexisteig-2026-11-26.md`).
- **Duração:** flexível, sem tempo fixado antes do roteiro. Use o tempo que o tema pedir, até 3 minutos, e informe a duração estimada ao apresentar o roteiro.
- **Roteiro:**
  - gancho de curiosidade no começo ("se você já…");
  - mini-gancho a cada 10–15 s;
  - gatilho emocional;
  - falas naturais;
  - CTA de comentário falado no final, pedindo sugestão do próximo vídeo;
  - fecho em loop.
- **Humor:** às vezes, não sempre.
- **Marcas:** pode citar.
- **Entrega:** uma única versão do vídeo, sem cópia para celular. A capa é gerada pelo próprio usuário numa IA de imagem, a partir do prompt que você entrega.
- **Ideias rejeitadas (não sugerir de novo):** voz Kokoro para economizar, cortes curtos extras, modelo mais leve para aumentar o volume e anunciar o próximo episódio no CTA.

## Mapa da pasta
- `.claude/skills/criar-video/`: o processo completo (a skill).
- `episodios/epNNN-slug/`: fontes de produção de cada episódio, com `episodio.json`, `roteiro.md`, `fontes.md`, `publicacao.md`, `prompt-capa.md`, `audio/` e `build/`. Os exemplos de ficha e fontes ficam em `.claude/skills/criar-video/assets/`.
- `ferramentas/`: os scripts.
  - `narrar_episodio.py`: narração Kokoro (guia).
  - `importar_voz.py`: importa a voz ElevenLabs.
  - `tempos_episodio.py`
  - `audio_extra.py` (efeitos e trilha; efeito preso a palavra com `"palavra"`)
  - `folha_revisao.py`: folha de quadros do MP4 em instantes dados
  - `sfx_sintetico.py`, `aparar_narracao.py`
  - `montar_video.py`
  - `qc_video.py`
  - `capa_9x16.py`
  - `instagram.py`: só publica com pedido explícito.
  - `criativo_2d/`
  - Os módulos 3D.
- `ferramentas/.venv-voz/`: o Python do Kokoro, do stable_whisper e do importar_voz.
- `exportacoes/`: os vídeos finais.
- `ideias/`: `backlog.md` (temas) e `resultados.md` (métricas dos posts).
- `recursos/`: fontes tipográficas, músicas e o registro de licenças.
- `recursos/formato-cartum-3d/`: vídeos, imagens e catálogo de referência para a direção Cartum 3D.
- Os documentos de 25/11/2026 ficam em `ferramentas/docs/`, `ideias/` e `recursos/`, identificados pela data. Os modelos legados (chuveiro e mascote) e o `.git` foram removidos em 29/11/2026; o projeto não usa Git.

## Ambiente
- Windows 11 e PowerShell.
- Blender: `%LOCALAPPDATA%/Programs/blender-5.2.5-windows-x64/blender.exe`. Rode até 3 processos em paralelo, uma cena por processo. A GPU (RX 6600) é o gargalo.
- ffmpeg/ffprobe estão no PATH.
- Remotion (animações em React) em `ferramentas/remotion/` (Node 26; `npx remotion render src/index.ts <Comp> <saida>`). yt-dlp via `python -m yt_dlp`. Instalados em 01/12/2026 com autorização.

## Ao terminar uma sessão
Se você decidir algo novo com o usuário (uma preferência, uma regra ou uma mudança de fluxo), atualize **este arquivo** e/ou a skill, para que o próximo agente (Claude, Codex ou Antigravity) já saiba.
