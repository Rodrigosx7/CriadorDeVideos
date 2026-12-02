# Estudo @gabeberaldo (Gabriel Beraldo, diretor criativo @gommo.art)

Observado em 01/12/2026 no Instagram. Só imagem (sem áudio): falas tiradas das legendas na tela e da descrição.

## Vídeo 1 — "Editando com o Claude" ep. 1 (100 s, ~308 mil views)
Link: https://www.instagram.com/reel/DfuH7CsAv8q/

### O que ele recomenda
- Editar com o app do Claude (desktop): baixar em claude.com/download, entrar com e-mail ou Google, usar a aba **Code** (Claude Code; plano Free só conversa, Pro/Max têm Code).
- "O passo que quase ninguém faz": **organizar as pastas** antes, para o Claude achar o material sozinho:
  - `Videos Claude/` (só pros seus vídeos) → `brutos/` (tudo que vai gravar), `referencias/` (o que te inspira), `marca/` (logo, identidade visual, fonte), `finalizados/` (vídeos prontos).
  - Selecionar `Videos Claude` como pasta de trabalho no Code.
- Ele dirige, o Claude executa ("cada corte, legenda e animação saiu do Claude").
- CTA na descrição: pergunta "qual parte da edição mais te trava?" para gerar comentários e pauta. Série em episódios (ep. 2 = vídeo cru → Reel).

### Linguagem visual / animações
- **Abertura tipográfica:** fundo branco, texto grande preto em caixa alta, palavras entrando com motion blur ("TODO MUNDO ESTÁ…", "MAS A ÚNICA COISA QUE EU…"), palavra de virada em **caixa laranja** ("VAI!"). Hierarquia: linha fina pequena + palavra gigante em negrito.
- **Transição de flash/cor:** tela laranja cheia com o avatar passando borrado (whip/motion blur).
- **Tela dividida (split vertical):** metade de cima = card animado explicativo (UI fake: janela de app com bolinhas de janela, botão "Download", tela de login, tabela de planos Free/Pro/Max), metade de baixo = rosto falando.
- **Legenda na emenda do split:** 2–4 palavras, minúscula, preta, com **a palavra-chave em laranja** ("você entra em **claude.com/download**", "quase **ninguém** faz").
- **Título de pergunta na parte de cima:** linha pequena + frase grande em negrito ("multa gente me pergunta: **é de graça?**").
- **Árvore de pastas animada:** itens aparecendo um a um conforme ele fala, com ícone de pasta laranja preenchendo, subtítulo cinza e chips/tags ("logo", "identidade visual", "fonte"), check no último.
- **Checklist de etapa:** "etapa 1 [pronta]" com selo laranja e itens com check laranja ticando.
- **Avatar ilustrado** (caricatura dele em círculo) no canto inferior direito nas telas de texto cheio — mantém presença quando o rosto sai.
- **Paleta fixa:** branco, preto, laranja (#FF4A0x aprox.), fonte sans geométrica (tipo Montserrat/Inter). Visual limpo, estilo UI/Apple.
- **Encerramento:** card laranja de marca com avatar + "Editando com **O CLAUDE**" + @gabeberaldo.
- Barra de progresso/scrubber vertical à direita (do player, não do vídeo).

### O que levar para a nossa skill (vídeo 1)
- Split tela: card animado em cima + rosto embaixo quando explicar algo.
- Palavra-chave colorida na legenda (para nós: amarelo ou cor da marca).
- Cards de UI e listas que montam item a item sincronizados com a fala.
- Avatar/mascote no canto nas telas sem rosto; card de marca no fim.
- Paleta de 3 cores fixa por série.

## Vídeo 2 — "Combinações de soundFX + Texto" parte 1 (23 s)
Link: https://www.instagram.com/reel/DgYSy54B1Ez/

### O que ele recomenda
- Copiar uma referência (reel do @adsonugc) e pedir ao Claude para **refazer na sua identidade**, com os mesmos sons e animações.
- O Claude desmontou o original **quadro a quadro** para achar o instante em que cada som entra e quanto tempo cada palavra fica na tela.
- Na edição: **alinhar o ponto de impacto do som com a entrada do texto** (o pack dele tem um leia-me com o ponto exato de cada som).
- Pack grátis em WAV na bio ("arquivos") = isca para seguir; CTA "salva pra usar no próximo vídeo"; série em partes (parte 2 com mais 8).

### As 7 combinações som + animação de texto
| # | Animação do texto | Som |
|---|---|---|
| 01 | cada palavra sobe (entra de baixo, uma por vez) | bipes |
| 02 | desliza pra esquerda | cliques secos |
| 03 | surge do desfoque (blur → nítido) | estalos |
| 04 | letras quicando (bounce por letra) | boing |
| 05 | desfoque por palavra | pings |
| 06 | letras piscando (flicker, letra a letra) | faísca |
| 07 | desfoque aleatório (letras em ordem aleatória) | brilho cintilante |

### Linguagem visual
- Layout de "demo": título no topo ("Combinações de soundFX **+** Texto", "+" laranja), card preto com o texto animado (palavra-chave em laranja), e embaixo uma **timeline fake** estilo editor (faixa de texto laranja + faixa de áudio com waveform, playhead vermelho) mostrando o som batendo junto com o texto.
- Abre com "🔊 liga o som". Fecha com "link na **minha bio** / é só me seguir" + lista numerada das 7 combinações + botão laranja "link na bio".
- Mesma paleta branco/preto/laranja e avatar ilustrado no canto.

### O que levar para a nossa skill (vídeo 2)
- Cada entrada de texto tem um som casado; o pico do som cai no frame em que o texto aparece.
- Ter uma biblioteca de pares animação+som (as 7 acima) e escolher 2–3 por vídeo, sem misturar demais.
- Gerar os sons sinteticamente (bipe, clique, estalo, boing, ping, faísca, brilho) em `recursos/sfx/` — já temos clique, pop, ding, faísca.

## Vídeos 3–5 — "20 animações de texto" partes 1, 2 e 3 (~48 s cada)
Links: parte 1 https://www.instagram.com/reel/Df-4HVxgegw/ · parte 2 https://www.instagram.com/reel/DgIwihkgwMe/ · parte 3 https://www.instagram.com/reel/DgTGFtggwRZ/

### O que ele recomenda
- "Texto parado não segura ninguém no feed."
- Jeito de usar: escolhe uma animação, **descreve o efeito pro Claude** e ele monta na sua fonte e nas suas cores (sem After Effects).
- Formato do post: catálogo numerado (cada animação demonstrada num card preto 01/20 → grade final com as 20), "salva pra usar depois", CTA "comenta o número da sua favorita / qual quer que eu ensine". Série em partes (60 no total).
- Layout: título "20 animações de texto" + selo laranja "parte N" + "pra usar editando com **claude**", logo "Gabe" no canto.

### Catálogo (60 animações) — nome como ele usa
**Parte 1 (básicas → impacto)**
01 máquina de escrever · 02 fade up · 03 blur in · 04 espaçamento abrindo · 05 marca-texto · 06 palavra por palavra · 07 contador (número subindo, ex. 9.626+) · 08 embaralhar (letras aleatórias até formar) · 09 glitch RGB · 10 letras virando (flip) · 11 onda · 12 texto partido (cortado ao meio, metades deslizam) · 13 texto em 3D · 14 preenchimento líquido · 15 marcador revelando (barra cobre e revela) · 16 pulo com desfoque · 17 zoom tremido · 18 riscar e girar · 19 rabisco subindo · 20 contorno 3D

**Parte 2**
01 máscara subindo · 02 pop por letra · 03 caça-níquel (roleta vertical) · 04 neon acendendo · 05 brilho passando · 06 contorno se desenhando · 07 cortina abrindo · 08 fatiado · 09 letra se arrastando (troca/arrasta letra, "encai x e") · 10 explosão de letras · 11 digita e corrige · 12 legenda karaokê (palavra atual destacada) · 13 foco que anda (desfoque, só uma palavra nítida) · 14 efeito rastro (trail) · 15 carimbo · 16 texto em círculo · 17 letreiro correndo (marquee) · 18 cubo girando · 19 imagem dentro do texto · 20 atravessar a tela

**Parte 3 (as "difíceis")**
01 placar de aeroporto (cada letra gira pelo alfabeto até travar, uma depois da outra) · 02 pixelando · 03 letreiro em perspectiva · 04 elástico · 05 palavra gigante · 06 kinetic empilhado · 07 letras caindo · 08 sombra longa · 09 degradê passando · 10 íris abrindo · 11 troca de palavras · 12 sublinhado desenhado · 13 reflexo no chão · 14 tinta escorrendo (pingos saem das letras e se juntam como líquido) · 15 código matrix · 16 lupa passando (lente atravessa e aumenta só o trecho embaixo) · 17 adesivo (sticker) · 18 caixa se desenhando · 19 cor por letra · 20 corte diagonal

### Como usar no Na Prática / editar-video
- Escolher 2–4 por vídeo, coerentes; casar cada uma com um som (tabela do vídeo 2).
- Abertura/gancho: palavra gigante, kinetic empilhado, zoom tremido, placar de aeroporto.
- Números e dados: contador, caça-níquel.
- Destaque de palavra na fala: marca-texto, sublinhado desenhado, karaokê, foco que anda, cor por letra.
- Erro/correção (nosso "erro → rebobinar → certo"): digita e corrige, riscar e girar.
- Tecnologia/raio-X: glitch RGB, código matrix, pixelando, lupa passando.
- Água/líquido: preenchimento líquido, tinta escorrendo.

## Vídeo 6 — "As 5 ferramentas pro Claude editar de verdade" (ep. 2, 114 s)
Link: https://www.instagram.com/reel/Df2KAsQx0Rz/

### As 5 ferramentas ("o Claude precisa de ferramentas"; sem elas "só conversa", com elas "edita de verdade")
1. **Remotion** — monta o vídeo e as animações (vídeo em React/código).
2. **FFmpeg** — corta e exporta no formato certo.
3. **Whisper** — ouve a sua voz e cria a legenda (transcrição com tempo por palavra).
4. **yt-dlp** — baixa as referências pra estudar.
5. **Hyperframes** — outra opção pra montar (alternativa ao Remotion).

### Outras recomendações
- Bastidor (descrição): ele gravou **7 min de takes** (errou, repetiu frase, olhou o roteiro) e o Claude ouviu tudo, **ficou com a melhor versão de cada fala, tirou repetições e cortou antes dele virar pra tela**; animações, legenda e mixagem também saíram do Claude.
- Pasta `Videos Claude` + `marca/` (logo "Gabe", cor laranja) para o Claude usar logo e cores sozinho: "é só pedir".
- Fluxo mostrado: o vídeo gravado vai na pasta → pede → Claude edita com a marca.
- Kit gratuito no link da bio (isca); CTA "me segue" com botão "Seguir" animado no fim.

### Animações vistas
- Abertura kinetic empilhada: "TODO / MUNDO / ESTÁ / **EDITANDO** (faixa laranja) / VÍDEO COM / **CLAUDE**", pesos e tamanhos alternados, selo "episódio 2".
- Vinheta laranja com avatar entrando com motion blur.
- Lista de ferramentas montando item a item (ícone em quadrado preto + nome grande + descrição cinza), contador "5" em círculo laranja.
- Cards comparativos "sem ferramentas / só conversa" (apagado) vs "com ferramentas / edita de verdade" (destacado).
- Pasta laranja, card de marca (logo + bolinha da cor), botão "Seguir" azul do Instagram simulado.

### Para nós (já temos ou falta)
- FFmpeg ✅ no PATH. Whisper ✅ (`stable_whisper` em `ferramentas/.venv-voz/`).
- Remotion / Hyperframes: não instalados (Remotion precisa de Node; pedir autorização antes de instalar). Alternativa já existente: animações por código Python (Pillow/ffmpeg) ou `ferramentas/criativo_2d/`.
- yt-dlp: não instalado; útil para baixar referências (pedir autorização; baixar só para estudo).
