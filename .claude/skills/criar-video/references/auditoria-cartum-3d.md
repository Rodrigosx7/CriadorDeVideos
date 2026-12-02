# Auditoria de formato-cartum-3d

Este registro descreve o acervo antes da limpeza. Os vídeos renderizados e o catálogo disponíveis para consulta ficam em `recursos/formato-cartum-3d/`. A pasta `videos/` está vazia.

Consulta local em `recursos/formato-cartum-3d/`. Inventário de 3.232 arquivos, dos quais 1.136 são dependências instaladas. Fora das dependências, 217 arquivos de código e documentação correspondem a 140 conteúdos distintos. A validação abriu 1.058 imagens e sondou os 35 MP4s. A pasta `videos/` contém 12 projetos, 11 com planos e um com roteiro. As durações variam de 61,8 a 158,6 s. Servem para estudar o que cada plano resolve. Para o Na Prática, mantenha a duração aprovada para o episódio.

## O que levar de cada área

| Onde | O que vale aproveitar | Aplicação no Na Prática |
|---|---|---|
| `canal/` | Pauta ligada a problema humano, virada e resposta. Registro de opinião e de resultados. | Na Etapa 1, escolher tema com situação reconhecível, mecanismo que mude o que a pessoa esperava e uma explicação em uma frase. Registrar feedback confirmado no episódio ou em AGENTS.md e métricas em ideias/resultados.md. |
| `film.js`, `roteiro.json`, `roteiro-estimado.json`, `ancoras.json` | Tempo provisório separado do alinhado, corte preso a palavra e mapa de âncoras para versões em outro idioma. | Planejar antes da voz e fechar cortes com o áudio real. Quando houver adaptação aprovada para outro idioma, mapear pela ideia e ação, porque a ordem das palavras pode mudar. |
| `lib/cine.js`, `gl.js`, `texturas.js`, `sets/` | Luz, câmera e materiais dependentes do ambiente. Cenários reutilizáveis com enquadramentos distintos. | Usar uma base de luz por cômodo e outra por horário quando a história pedir. Reaproveitar o cenário por módulos e testar o reflexo, a textura e a escala no macro. |
| `lib/boneco.js`, `motion.js`, `fx.js`, `ficha.html` | Fichas de personagem, poses específicas, reação e efeitos separados. | Guardar poses e vistas originais reaproveitáveis. Coordenar mão e objeto pelo mesmo ponto de encaixe. Em Cartum 3D, ensaiar frente, perfil e costas antes de fechar o enquadramento. |
| `cenarios.json`, `catalogo.mjs`, `referencias/` | Catálogo visual com origem, descrição e instante útil. | Registrar peças, conjuntos e ambientes próprios que valem reaproveitar. Anotar a procedência e a licença antes de usar recursos externos. |
| `cenas.mjs`, `olhar.mjs`, `folha.py`, revisões em `testes/` | Captura curta, folha numerada, plano associado ao trecho falado. | Usar o PNG de teste do Blender e a folha do MP4 com as ferramentas do projeto. Revisar começo, meio, fim, e os instantes exatos de causa e efeito. |
| `render.mjs`, `medir.mjs`, logs e `out/` | Medição por amostra, render de intervalo, retomada e verificação do backend. | Medir alguns quadros a 1080 × 1920 antes de enfileirar. Separar logs por cena, contar quadros e retomar só os ausentes ou inválidos. Respeitar até três processos Blender. |
| `voz.json`, `voz.mjs`, `narracao/`, `transcrever.mjs` | Guardar tomadas, tratar nomes difíceis, conferir a fala e manter contexto nas frases consecutivas. | Arquivar o áudio escolhido e o alinhamento. Registrar a tomada, voz e tag. Comparar transcrição local e ouvir palavras suspeitas antes de finalizar. Em revisão pequena, reaproveitar tomada e quadros que continuam sincronizados. |
| `beats.json`, `audio/trilha.py`, `juntar.py` | Marcas de batida opcionais, eventos presos à palavra, trilha e efeitos em pistas próprias, loudness e ducking. | Usar efeitos por palavra com o alinhamento local e registrar os instantes em que a batida reforça a ação. Manter a voz à frente e conferir a mixagem no QC. |
| `arte.js`, `film.json` (`poster`), `publicacao.md`, `canal/pecas/` | Instante de capa documentado, unidade entre render e capa, comentário com pergunta simples, encerramento reconhecível. | Usar o melhor quadro como descrição para o prompt que o usuário gera. Manter identidade, CTA, créditos e publicação no fluxo do Na Prática. |
| `painel/`, `ABRIR-PAINEL.bat`, dependências | Conceito de pré-checagem e revisão por cena. | Usar checagens locais e folha numerada. O painel adaptado é material de consulta com licença de uso pessoal. Dependências e integrações externas ficam na pasta de origem. |

## Mapa dos exemplos

| Exemplo | Aplicação prática |
|---|---|
| `jarro` | Abrir uma máquina por etapas, pôr um corte do meio em que ela funciona e usar metal com ambiente visível no reflexo. |
| `turco-do-xadrez` e `sino-do-cemiterio` | Construir a revelação por portas e camadas. Ligar a ação externa ao mecanismo oculto antes de mostrar o conjunto inteiro. |
| `ferrovia` e `guerra-de-toledo` | Usar mapa quando a escala ou a direção do movimento for confusa, seguido de um plano local com a mesma orientação. |
| `duelo` | Fazer uma ação muito rápida ser entendida com antecipação, macro do ponto de contato e reação posterior. |
| `avesso` | Alternar comparação física, analogia e indicador visual para explicar uma mudança que a câmera não vê. |
| `bala` | Apresentar a dúvida pelo objeto inteiro, aproximar do mecanismo e retomar o contexto depois do detalhe. |
| `arroz-da-vo` e `arroz-da-vo-en` | Separar cenário, atuação e sincronização da fala para adaptar duração sem refazer a geometria. |
| `vendedor-de-minutos` | Manter lista de quadros numerada com plano, tempo e trecho narrado. Usar como modelo de revisão, com conteúdos e personagens próprios. |
| `choveu-dinheiro` | Exemplo de material em estágio de roteiro. Em tema ainda em pesquisa, preservar o rascunho e confirmar os fatos antes de partir para animação. |

A integração reaproveita conceitos, exemplos de consulta e ferramentas originais do projeto. O material de outros canais, personagens, trilhas, vozes, renderizações e o código do painel continuam associados às suas origens e licenças. Aplicam-se o rigor factual, a identidade, as aprovações e o limite de gastos da `criar-video`.
