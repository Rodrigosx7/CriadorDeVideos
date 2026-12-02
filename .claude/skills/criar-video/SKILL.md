---
name: criar-video
description: Produz um episódio completo do "Na Prática" (@napraticaofc) — vídeo vertical 1080x1920 em PT-BR explicando como uma máquina ou aparelho do dia a dia funciona por dentro (padrão bonecos 3D no Blender, ou desenho 2D / 2D criativo), com voz ElevenLabs e legenda palavra a palavra, e entrega o pacote de publicação (prompt de capa com título, legendas TikTok/YouTube/Instagram, comentário fixado). Use sempre que o usuário pedir um vídeo, episódio, Reels, Short ou TikTok novo, disser "faz um vídeo de como funciona X", pedir sugestões de tema ou de próximo episódio, quiser trocar o estilo visual, ou retomar um episódio em andamento (roteiro, narração, cenas, montagem, revisão), mesmo sem dizer "skill".
---

# Criar vídeo — Na Prática

Um episódio = uma pergunta sobre uma máquina do dia a dia, respondida com animação do mecanismo e vista explodida. O roteiro define a duração, de **até 3 minutos**. O espectador precisa sair entendendo **uma** ideia de verdade, sentindo curiosidade do começo ao fim e com vontade de comentar. Precisão técnica pesa mais que efeito visual.

Trabalhe dentro do projeto (raiz = pasta que contém `ferramentas/` e `episodios/`). Caminhos abaixo são relativos a ela. Não existe mascote da página nos vídeos.

## Visão geral e pausas

```
1. Sugerir temas ──────────────► PAUSA 1 (usuário escolhe o tema + se quer carrossel)
2. Pesquisa extensa (fontes.md)
3. Roteiro em diálogo ─────────► PAUSA 2 (vai e volta até aprovar)
4. Modelo + voz ───────────────► PAUSA 3 (usuário escolhe; padrão: bonecos + Mário excited)
5. Plano de cenas no modelo ───► PAUSA 4 (aprova como o vídeo vai ficar)
6. Teste rápido de visual ─────► PAUSA 5 (aprova antes do render pesado)
7. Criação: voz, cenas, montagem, QC
8. Entrega do pacote (vídeo + capa + legendas + comentário fixado + carrossel opcional)
9. Depois de postar: registrar resultados
```

As pausas existem porque refazer depois do render custa caro. Em cada pausa, resuma em poucas linhas o que foi feito, o que falta, e faça a pergunta direta. Não avance sem resposta.

Retomando um episódio: olhe a pasta, descubra em que etapa parou (qual arquivo existe e qual falta; o estilo está em `episodio.json`) e continue dali.

## Regras da casa (todas as etapas)

- **Peça autorização antes de**: instalar qualquer coisa, gastar dinheiro/créditos (inclui gerar voz na ElevenLabs), conectar contas, publicar, apagar arquivos, baixar arquivos.
- **Senha nunca**: login (ElevenLabs etc.) quem faz é o usuário, no navegador.
- **Não sobrescreva exportações**: se `exportacoes/<arquivo>.mp4` já existe, renomeie o antigo com `_v1`, `_v2`… antes.
- **Mecanismo = animação por código.** IA de imagem só para a capa, e quem gera é o usuário (você entrega o prompt).
- **Toda afirmação técnica dita no vídeo tem linha em `fontes.md` com ✅.** Sem fonte confiável, sai do roteiro.
- Recurso de terceiros (música, efeito, fonte, voz, imagem) → `recursos/registro-de-recursos.md` (origem e licença). ElevenLabs Free: sem licença comercial → "🎙️ Voz: ElevenLabs" nas legendas e não monetizar.
- Temporários vão para `episodios/<ep>/build/`.
- Responda ao usuário em PT-BR, curto.
- **Som obrigatório:** efeitos automáticos (`audio_extra.py episodio`) + trilha com ducking (`"musica"` no `episodio.json`). Detalhes em `references/audio.md`.
- **Gatilhos obrigatórios** (detalhe em `references/roteiro.md` e `references/padrao-viral.md`): gancho de curiosidade na abertura, mini-gancho a cada 10–15 s, gatilho emocional (surpresa, mito quebrado, "ninguém te conta"), CTA de comentário no final e fecho em loop.

## Equipe (delegação, custo-benefício)

O subagente não vê a conversa: todo brief leva objetivo, caminhos, decisões já tomadas, escopo, critério de pronto e formato do retorno. Nunca dois agentes no mesmo arquivo. Relatório não é prova: confira antes de dizer "pronto".

| Quem | Faz | Esforço | Lê antes (caminho completo no brief) |
|---|---|---|---|
| eu (sessão principal) | temas, roteiro, conversa, voz, revisão visual, montagem, QC | — | — |
| 2 `executor` em paralelo | pesquisa (Etapa 2): ① funcionamento e peças · ② números, mitos e segurança | medium | `assets/exemplo-fontes-ep002.md` |
| 1 `executor` (pesquisador visual) | referências visuais das peças (Etapa 2, junto da pesquisa de texto) | medium | lista de peças do roteiro/pesquisa + seção "Referências visuais" da Etapa 2 |
| 1 `executor` | checagem de fatos do roteiro contra `fontes.md` (fim da Etapa 3) | medium | `fontes.md` + `roteiro.md` do episódio |
| 4 `executor` em paralelo | base 3D e cenas (fluxo em `references/estilos/bonecos.md`) | padrão | `references/estilos/<modelo>.md` + `references/quadros.md` + `references/padrao-viral.md` + `build/contrato_mundo.md` + `referencias-visuais.md` (e imagens em `build/referencias/`) |
| 1 `executor` | legendas, prompt da capa, carrossel (Etapa 8) | padrão | Etapa 8 desta skill + `references/roteiro.md` + `roteiro.md` do episódio |
| `rapido` | organizar/renomear/listar arquivos | low (fixo no agente) | só o que o brief disser |
| `especialista` | só se o `executor` travar ou surgir dúvida técnica séria | padrão | o que o `executor` já tentou + arquivos do problema |

Esforço medium (fixo no `executor`) para todo o trabalho; só suba por brief se o `executor` errar fatos ou travar.

## Etapa 1 — Sugerir temas (PAUSA 1)

Se o usuário já deu o tema, pule para fixar a *variante* concreta (ex.: "chuveiro elétrico 127 V multitemperaturas") e a *pergunta central*.

Senão: leia `ideias/backlog.md` e `ideias/resultados.md` (o que funcionou). Confira os episódios já feitos em `episodios/` e `exportacoes/` para não repetir. Consulte `ideias/backlog-inicial-2026-11-25.md` para ideias da primeira fase. Proponha 3–5 temas em tabela: tema · pergunta-gancho · por que prende · modelo sugerido. Prefira objetos que a pessoa tem em casa e que escondem um "momento surpresa" mecânico. Dê sua recomendação. Anote os não escolhidos no backlog.

Na mesma pausa, pergunte: **"Quer carrossel do Insta neste episódio?"** (sim/não; grave em `episodio.json` como `"carrossel": true/false`).

Escolhido: crie `episodios/epNNN-slug/` com `audio/` e `build/`. Use o próximo número depois do maior já registrado em `episodios/`, `exportacoes/` ou `ideias/backlog.md`. Use um slug curto sem acento.

## Etapa 2 — Pesquisa extensa → `fontes.md`

O objetivo é o vídeo mais detalhado e correto possível. Pesquise na web em várias fontes: manual do fabricante, norma (NBR), patentes, livro-texto, órgãos técnicos, autores reconhecidos. Levante:
- todas as peças do mecanismo, o nome de cada uma e o que faz (serve para a vista explodida);
- a sequência de causa → efeito;
- 2–3 números concretos (medidas, temperaturas, tempos);
- mitos comuns e curiosidades surpreendentes (viram gatilho);
- riscos de segurança.

**Referências visuais → `referencias-visuais.md`** (pesquisador visual, em paralelo). Objetivo: o 3D ficar o mais parecido possível com o aparelho real. Fontes, em ordem de valor: catálogo de peças de reposição do fabricante (vista explodida numerada), desenhos de patentes (Google Patents, domínio público), desmontagens (iFixit, vídeos de conserto), manuais de serviço, fotos de lojas de peças. Para cada peça que vai aparecer: forma e proporção, medida aproximada, cor e material (fosco, brilhante, cobre, metal escovado), como encaixa nas vizinhas e como se mexe, link. Salvar imagens em `build/referencias/` só para consulta (nunca entram no vídeo, direitos autorais) e **pedir autorização ao usuário uma vez por episódio** antes de baixar. Os agentes de base 3D e cenas recebem `referencias-visuais.md` no brief.

Formato: `assets/exemplo-fontes-ep002.md`. Registre página/item. Marque ⚠️ o que só apareceu em blog genérico — isso não entra. Liste no fim o que ficou de fora e por quê. Mostre ao usuário um resumo curto do que achou de mais forte.

## Etapa 3 — Roteiro em diálogo → `roteiro.md` + `episodio.json` (PAUSA 2)

Leia `references/roteiro.md` e `references/padrao-viral.md` antes de escrever. Aqui o roteiro ainda é **só texto** (narração + ideia de cada momento), sem amarrar a um modelo visual.

Mostre: título (palavra destacada), 3 ganchos de abertura e o escolhido, a narração segmento a segmento, onde estão os mini-ganchos e o gatilho emocional, o CTA final, contagem de palavras e duração estimada (~3 palavras/s).

Converse: pergunte se está bom, se quer aumentar algo, cortar, mudar o tom. Ajuste e mostre de novo quantas vezes for preciso. Não fixe uma duração antes de escrever. Só siga com "aprovado" explícito.

## Etapa 4 — Modelo e voz (PAUSA 3)

Pergunte qual modelo de vídeo usar, com sua sugestão e o porquê:

| Modelo | Como é | Bom para | Custo |
|---|---|---|---|
| `bonecos` **(padrão)** | 3D no Blender, bonequinhos cabeçudos de vinil usando o aparelho + aparelho em corte/explodido | peças físicas com movimento e situações do cotidiano | alto |
| `desenho-2d` | diagrama técnico animado, setas e cores | mecanismos abstratos (campo magnético, circuito, calor) | baixo |
| `2d-criativo` | personagem fofo do editor (`ferramentas/criativo_2d/editor.html`) falando com a câmera + gráficos que pulam | notícias, listas, comparações, dicas (não mostra mecanismo por dentro) | muito baixo |

Se o usuário pedir a aparência de Cartum 3D, ofereça personagens 2D desenhados em cenário e mecanismo 3D como direção visual de `bonecos`. Leia `references/cartum-3d.md` antes de planejar a aparência.

Na mesma pausa, pergunte a voz: padrão **ElevenLabs "Mário - Excited, Constant and Cheerful"** com tag `[excited]`; ofereça outra emoção (calmo, misterioso, sério) se o tema pedir.

## Etapa 5 — Plano de cenas (PAUSA 4)

Leia `references/quadros.md` e o arquivo do modelo (`references/estilos/bonecos.md`, `desenho-2d.md` ou `2d-criativo.md`). Descreva como o vídeo vai ficar nesse modelo, segmento a segmento: o que aparece em cada fala, personagens, movimento de câmera, **onde entra a vista explodida e como cada peça é mostrada**, etiquetas na tela. **As 3 prioridades visuais do usuário (obrigatórias em todo plano e toda cena):**
1. **Mundo completo e habitado:** em cada cena, liste o que preenche o cenário (móveis, objetos, plantas, bichos, outros bonecos, janela com céu/rua). Nada vazio, mesmo fora do foco.
2. **Toda peça citada aparece inteira e funcionando:** para cada peça falada, diga como ela aparece modelada e o movimento que faz (gira, abre, aquece, passa corrente). Nunca só etiqueta ou texto.
3. **Vários tipos de plano:** marque o tipo de cada cena (plano aberto, close, corte/explodida, drone/de cima, travelling, analogia, clímax). Pelo menos 4 tipos diferentes no vídeo e nunca dois planos iguais seguidos.

No plano mostrado ao usuário, use uma tabela por segmento: fala · tipo de plano · cenário (o que habita) · peça e movimento. Use `references/cartum-3d.md` para associar planos, peças e ações às palavras da fala. Preencha as colunas "Na cena"/"Personagens" do `roteiro.md` e grave o `episodio.json` (formato em `references/roteiro.md`). Pergunte se está aprovado.

## Etapa 6 — Teste rápido de visual (PAUSA 5)

Antes do render pesado, gere 3–4 quadros-chave em rascunho (gancho, vista explodida, funcionando, final) com a narração-guia Kokoro, se precisar de tempo:
```powershell
ferramentas/.venv-voz/Scripts/python.exe ferramentas/narrar_episodio.py episodios/epNNN-slug
```
Abra os PNGs com a leitura de imagem e confira: mecanismo visível e dentro da zona segura, causa antes do efeito, personagem não tampa a peça, mesmo sentido de movimento. Compare cada quadro lado a lado com as imagens de `build/referencias/` e liste o que está diferente do real (forma, cor, proporção, peça faltando); corrija antes do render pesado. Identifique os quadros por número e fala ou ação. Envie os quadros ao usuário e pergunte se o visual está aprovado.

## Etapa 7 — Criação

1. **Voz ElevenLabs** (gasta créditos → já autorizado na Pausa 3? senão peça). Abra o navegador para o usuário logar; cole o texto com a tag de emoção; gere; o usuário escolhe a geração; baixe (pedir autorização do download) para `audio/elevenlabs/narracao.mp3`. Depois:
   ```powershell
   ferramentas/.venv-voz/Scripts/python.exe ferramentas/importar_voz.py episodios/epNNN-slug audio/elevenlabs/narracao.mp3
   python ferramentas/tempos_episodio.py episodios/epNNN-slug
   ```
   Corta em `audio/kokoro/sN.wav` + `.palavras.json` (guia antigo vai para `audio/kokoro_guia/`). Se passar de 3 minutos, ajuste as pausas quando isso preservar o ritmo. Se for preciso mudar a narração, revise o texto e peça autorização antes de gerar outra voz.
2. **Cenas finais** no modelo escolhido (bonecos: até 3 Blenders em paralelo, em segundo plano).
3. **Som:** `python ferramentas/audio_extra.py episodio episodios/epNNN-slug` e `"musica"` no `episodio.json`.
4. **Montagem:** `python ferramentas/montar_video.py episodios/epNNN-slug --saida exportacoes/epNNN_slug.mp4` (usa as fontes de `recursos/fontes/`).
5. **QC:** `python ferramentas/qc_video.py exportacoes/epNNN_slug.mp4` — FALHA precisa ser corrigida; AVISO você relata. Confira os planos críticos com legenda e etiquetas já aplicadas, incluindo movimento dos trechos em corte ou rebobina. Para checar instantes específicos da fala no MP4, use `ferramentas/folha_revisao.py` conforme `references/cartum-3d.md`. Copie `assets/checklist-revisao.md` para a pasta do episódio e marque (o que só dá para checar no celular fica desmarcado, e você diz isso).

Só diga "pronto" com a saída do QC na mão.

## Etapa 8 — Entrega do pacote → `publicacao.md` + `prompt-capa.md`

Entregue tudo de uma vez (uma única versão do vídeo, sem cópia para celular):
1. **Vídeo final** (envie o arquivo ao usuário).
2. **Prompt da capa com título** em `prompt-capa.md`: prompt em inglês para gerador de imagem, 9:16, cena forte do tema no modelo escolhido, título em PT-BR exato em 2 linhas com a palavra de destaque em laranja #FF5A0A, fundo azul-marinho #0B1A33, + prompt negativo. O usuário gera numa IA de imagem.
3. **Legendas** em `publicacao.md`: Reels (Instagram), TikTok e YouTube Shorts (título ≤ 60 caracteres + descrição), 5–8 hashtags, "Segue @napraticaofc", pedido para mandar a alguém, "🎙️ Voz: ElevenLabs".
4. **Comentário fixado do Instagram**: pergunta que puxa comentários + simplificações feitas + fontes + aviso de segurança se houver eletricidade/gás/pressão + crédito da voz.

5. **Carrossel do Insta** (só se `"carrossel": true`): 5–7 imagens 1080x1350 (4:5) em `exportacoes/epNNN_slug_carrossel/01.png…`, tiradas dos quadros finais mais fortes (gancho → peças da vista explodida → funcionando → final), cada uma com uma frase curta grande (Montserrat Black, branco com contorno, palavra-chave em laranja), dentro da zona segura. Primeira imagem = capa com a pergunta; última = CTA ("Comenta ___" / "Segue @napraticaofc"). Inclua a legenda do carrossel no `publicacao.md`. Abra as imagens e confira antes de entregar; envie junto do vídeo.

Publicar (`ferramentas/instagram.py publicar ...`) **só se o usuário pedir explicitamente** nesta conversa. Marque o episódio no `ideias/backlog.md`. Registre a voz/recursos em `recursos/registro-de-recursos.md`.

## Etapa 9 — Resultados (depois de postar)

Quando o usuário mandar views, retenção, comentários ou envios, anote em `ideias/resultados.md` (episódio · data · números · o que funcionou · o que não funcionou · ideias pedidas nos comentários). Use isso na Etapa 1 dos próximos.

## Erros comuns

- Blender fora do PATH: `%LOCALAPPDATA%/Programs/blender-*/blender.exe`.
- Texto mudou depois da voz → gere a voz de novo e re-renderize as cenas daquele segmento (quadros dependem do áudio).
- Botão "Usar" da ElevenLabs só toca a prévia; selecione a voz pelo botão "Selecionar …". O download chega como `.tmp` em Downloads: confira com ffprobe e renomeie.
- Etiqueta/legenda saindo da zona segura → encurte o texto em vez de diminuir a fonte.
