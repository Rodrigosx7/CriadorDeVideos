# O que a IA aprendeu com você

> A IA lê isto antes de todo vídeo e atualiza sozinha, com o que você pede, elogia e corrige. Pode abrir e editar
> quando quiser: apagou uma linha, a IA esquece aquilo. O registro de tudo, conversa por conversa, fica em
> `historico.md`.
>
> Formato: `- a regra, curta (de onde veio: vídeo ou "você pediu", data)`
>
> **Última revisão:** 05/11/2026 (15 vídeos): juntei as regras do começo do vídeo e as do ⏪ mudo, tirei o que
> ficou velho (a abertura "Isso... existe" e o ritmo de 190 palavras/min), agrupei as lições técnicas por assunto e
> anotei o que fez o vídeo do poço de Tóquio viralizar (em "O que dá resultado nas redes")

## Jeito de trabalhar

- Guiado é o padrão: mostrar o roteiro, as prévias e o vídeo pronto e pedir a sua opinião em cada etapa
- Pedido completo ("faça bem elaborado... no final faça validação", "faça aí e me mostre depois"): seguir do roteiro
  até o vídeo pronto e mostrar tudo no fim (poco-gigante-toquio, 03/11; vertedouro-duplo-oroville, 05/11/2026)
- **Sempre bem elaborado e conferido de perto antes de entregar**: roteiro completo, ficha de cena caprichada e,
  no fim, nenhum texto em cima de outro, da legenda ou do rosto do personagem, nada tampando o que a frase mostra e
  nenhuma peça atravessando outra (você pediu em 3 vídeos seguidos: posto, casas de madeira e poço, 03 e 04/11/2026)

## Roteiro e narração

- **Começa direto com a pergunta**, a mesma da capa, falada no primeiro segundo (~3 s), com a cena já mostrando o
  assunto, e o assunto já na 2ª frase, sem rodeio. **Nunca** "Isso... existe. E é mais estranho do que parece.". O
  resto da identidade continua: o selo "Nível de bizarro", o "Pra você, que nota seria? Comenta aí." e o "E segue o
  Isso Existe." (você pediu no posto e no poço, 03 e 04/11; o começo curto, no imposto-caindo, 04/11/2026)
- Tema amplo (como imposto): o foco é a ideia do vídeo, sem virar aula de cada item (imposto-caindo, 04/11/2026)
- **Formato "efeito reverso"** (o seu favorito): ideia 1 → a consequência na tela → ⏪ → ideia 2 → a consequência →
  ⏪ → o jeito certo, com a câmera no encaixe exato (poço, 03/11; pedido de novo no oroville, 05/11/2026)
- **No ⏪ o narrador fica calado, sempre**: nada de "Volta tudo!". A cena volta só com o som de rebobinar e a trilha
  tocando ao contrário, e a fala volta já na ideia seguinte ("Segunda ideia: ...") (você pediu na rede-mesh e
  confirmou "para sempre fazer assim", 04/11/2026)
- **Falas extrovertidas e engraçadas, sérias na hora grave:** narrador empolgado, com exclamação, piada curta e
  comparação de casa ("Um palmo!", "sem botão, sem nada", "Prego de gigante!"), e tom sério quando o assunto pesa
  (gente em risco, desastre de verdade), voltando ao leve depois ("Respira.") (você pediu, oroville, 05/11/2026)

## Visual (personagem, cena, câmera)

- **A cena 1 (o gancho) sempre com o personagem bem visível**: grande, de frente, reagindo e apontando o assunto
  atrás dele, com o rosto acima da legenda; só depois a câmera recua e mostra a obra inteira (você pediu,
  vertedouro-itaipu, 04/11/2026)

## Voz e som

- **Narração a ~172 palavras por minuto**, respeitando as vírgulas: 190 ficou rápido demais (poço) e o natural do
  Antonio, ~151 a 158, lento demais (imposto). Já está no bloco "No roteiro.json" de `canal/identidade.md`
  (`"alvoPpm": 172` e `"acelerar": "auto"`). Frases curtas, uma ideia cada: ~430 palavras dão uns 2:30, e mais de
  ~500 passa dos 3:00 do Shorts (você pediu, 04/11/2026)
- Trilha própria, casada com a história: corta nas falhas, toca ao contrário no ⏪ e muda de clima por trecho. Feita
  no poço, na rede mesh, no imposto e no oroville; no Itaipu você aceitou sem (03 a 05/11/2026)

## Capa e texto de postar

- Título = a pergunta do gancho. A capa do vídeo que viralizou está em "O que dá resultado nas redes"

## Cenas que funcionaram

> Pra IA: cenas que a pessoa elogiou ou que tiraram nota alta, pra reaproveitar o jeito nos próximos vídeos (sem
> repetir igual). Formato: `- o que a cena faz → videos/<tema>/cena.js, plano <nome> (o que ela disse, data)`

- História real contada como "você montando do zero", tudo no mesmo ponto do mundo: o Camp Nou que voa em setores e volta com uma pecinha por pessoa (92.522), a tesoura recortando o campo, os 12 tronos caindo, as cartas que viram, o dado gigante, o galpão montado peça por peça, a cidade acendendo em onda, o recuo da tela do celular até a mão dele e a capa de cima, com o estádio dominando → videos/kings-league/cena.js, planos `kings`, `corta`, `donos`, `cartas`, `dado`, `galpao`, `internet`, `virada`, `camp_nou`, `gol` e `capa` (nota 5, 09/11/2026)
- **O poço de Tóquio inteiro em corte, em tamanho real** (o vídeo que viralizou): o poço de 70 m com o prédio de 23
  andares fantasma dentro, a água despencando e arrebentando o piso, o gêiser, o caracol e o redemoinho colado na
  parede, o salão de pilares com o jumbo em cima, a piscina de escola no campo de futebol → videos/poco-gigante-toquio/
  cena.js (viralizou, você contou em 05/11/2026)
- Oroville em corte, em tamanho real: o macaco de carro fantasma levantando a laje feito tampa, a piscina saindo boiando, a cratera com o campo de futebol fantasma por cima, o buraco que anda de ré no morro cortado, a fuga da cidade com a fila de faróis e o celular com o alerta, e o conserto (rocha raspada, piso armado subindo, chumbadores, cortina de estacas em raio-x) → videos/vertedouro-duplo-oroville/cena.js, planos `macaco`, `piscina`, `cratera`, `buraco_anda`, `fugir`, `aviso`, `raspa` a `cortina_rotulo` (nota 10, 05/11/2026)
- Barragem montada do zero a partir de um vídeo de referência (só a ordem das ideias, texto e cenas nossos), em
  tamanho real e em corte no eixo do rio: o muro na lama balançando com o pudim fantasma, a fila de 40 carrinhos
  fantasma empurrando 1 m², o triângulo crescendo do muro fino, as rachaduras azuis e a cortina cinza descendo da
  galeria, o telejornal "PLANTÃO" com ele de repórter, a bacia com blocos e a seta rodopiando, a escadinha de piscinas
  com os peixes pulando → videos/barragem-sem-cair/cena.js, planos `pudim`, `carros`, `grossao`, `boia` a `drenos`,
  `vertedouro_rotulo`, `tanque` e `escadinha` (nota 5, 06/11/2026)
- Bicho do cenário como plateia do "é por isso que": o cachorro numa cadeira, vidrado no objeto, com a câmera atrás
  do objeto, como se fosse a TV → videos/churrasqueira-eletrica/cena.js, plano `tv_cachorro` (nota 5, 01/11/2026)
- Raio-x da peça que falha e ⏪ pra peça que resolve (a caixa do motor transparente, o rotor travando e esquentando,
  as engrenagens de frente) → churrasqueira-eletrica, planos `trava` e `engrenagens` (nota 5, 01/11/2026)
- O céu virando tarde enquanto um contador sobe, pra mostrar o tempo passando → churrasqueira-eletrica, plano `cansa`
  (nota 5, 01/11/2026)
- Secador de cabelo: ventilador de mesa com cara de tédio, resistência em cruz de mica com raio-x e o cachorro curtindo
  o ar frio → videos/secador-de-cabelo/cena.js (gostou de todas de primeira, 01/11/2026)
- Casa em corte vista "de planta" (os 3 cômodos em pé na tela) com o sinal do Wi-Fi em anéis de pontinhos que
  enfraquecem em cada parede → videos/rede-mesh/cena.js, planos `paredes`, `modulos` e `faixa` (nota 5, 04/11/2026)
- Piada física logo no começo (o celular-troféu cai na cara dele, com estrelinhas) e o bicho da casa com o "melhor
  Wi-Fi" → rede-mesh, planos `trofeu` e `cachorro`; e o ⏪ mudo, planos `rebobina1` e `rebobina2` (nota 5, 04/11/2026)
- Tema "e se...?" contado como contagem regressiva: um placar de rua caindo dia a dia, cada marco numa cena da vida
  real com o preço rolando, depois o "mas" honesto e o ⏪ dos 40 dias de ré → videos/imposto-caindo/cena.js, planos
  `por_dia` a `rico`, `lixo` a `buraco` e `rebobina` ("ficou muito bom", 04/11/2026)

## O que dá resultado nas redes

> Com 1 vídeo viral é palpite, não lei: aplicar nos próximos e confirmar com os números que você trouxer.

**O poço gigante de Tóquio viralizou** (você contou, 05/11/2026). O que ele tem e dá pra repetir:
- **O tema:** um lugar de verdade, famoso e gigante, que parece mentira ("isso existe?"), resolvendo uma ameaça que
  todo mundo entende (enchente). Obra secreta que ninguém vê ("debaixo de um campo de futebol") puxa muito
- **O gancho e o título:** uma pergunta de 10 palavras com número grande + lugar famoso + paradoxo ("um *buraco*
  *salva* Tóquio"), respondida no vídeo
- **A capa:** a pergunta com a palavra do objeto em destaque e **o objeto dominando a imagem** num ângulo de
  vertigem (olhando pra dentro do poço), de dia, com cores vivas e o personagem pequeno na beira, pra dar escala
- **O ritmo:** um problema novo a cada ~10 s (5 ciclos de "Mas..." → "Então você...", 2 deles com ⏪) e uma
  revelação "uau" atrás da outra: redemoinho de 70 m, mais fundo que o metrô, templo subterrâneo, turbina de avião,
  uma piscina de escola por segundo, salvou a região mais de 100 vezes
- **A escala com coisas conhecidas, quase uma por frase e mostrada na cena:** prédio de 23 andares dentro do poço,
  jumbo lotado em cima dos pilares, piscina de escola no campo, vagão de trem no tubo, "força de cem carros"
- **A virada que ninguém espera:** "O segredo não tá no fundo: tá na boca do poço"
- **O visual:** um objeto alto que enche o 9:16 (o poço em pé, cortado ao meio), muita água se mexendo, dia claro e
  cores vivas, cada frase com uma cena diferente e textos grandes de número ("+100 KM/H", "59 PILARES")
- **A trilha com a cara do lugar:** escala japonesa, koto, taiko e coral no templo
- **O fecho:** três imagens fortes numa frase só ("redemoinho de setenta metros, templo de pilares e turbina de avião
  bebendo enchente")
- Cuidado notado no oroville (05/11): muita cena de chuva e céu cinza, e a obra deitada (uma calha de 930 m) não
  enche o 9:16 como o poço em pé. Preferir dia claro e chuva só nas falhas, e enquadrar o objeto em pé ou em corte
  vertical

## Lições técnicas

> Pra IA: erros da cena ou do motor que já deram trabalho neste canal, e como resolver.

**Revisão e conferência**
- A revisão só confere regras: depois dela, tirar 2 quadros de cada frase com `--previa` e juntar em mosaicos
  grandes (Python/PIL); no vídeo pronto, `ffmpeg -ss <segundo> -frames:v 1`. O `--previa` grava o nome com o tempo
  em 1 casa (`previa-58.8s.jpg`) (posto, poço, imposto)
- A revisão confere o `mostra` em 37%, 63% e 90% da frase: cada peça tem que estar parada no quadro em pelo menos um
  desses instantes. Coisa sem peça (um buraco) ou peça enorme (um lago de 2,7 km, cuja caixa fica "fora do quadro"):
  um marcador invisível (`colorWrite: false`) do tamanho certo, perto da ação. Depois da voz de verdade, rodar o
  `--revisar` sem `--voz-teste` (não gasta crédito): o tempo muda (poço, oroville)
- Com a voz de teste a frase "⏪" dura só o `rebobina` e o 90% cai no meio da volta: `"rebobina": 1.6` deixa um
  respiro (oroville)

- No PowerShell em português, `$lista -join ','` escreve "0,3" com vírgula e o `--previa` lê outros tempos: passe os tempos num texto já pronto ("0.3,1.2,2.6") (kings-league)
- A voz às vezes inventa palavra (saiu um "né" que não estava no texto): transcreva a narração na ElevenLabs, com `videos/kings-league/testes/transcrever.js`, e compare com o roteiro. Pra refazer só uma fala, apague o mp3 e o json dela em narracao/ (`testes/achar-fala.js` acha) (kings-league)
- A revisão acusa "personagem colado" também quando um boneco visível está atrás da câmera: esconda quem ficou fora de quadro (kings-league)

**Textos na tela**
- A legenda fica na faixa de 1165 a 1315 px: rosto e peça principal acima ou abaixo dela. Câmera um pouco acima,
  olhando pra baixo, põe o rosto acima da legenda (poço, oroville)
- Gancho com a pergunta de 3 linhas no topo (até ~520 px): o rosto entre ~600 e ~1100 px. Funciona com a câmera ~2 m
  acima dos pés, a ~6 m dele, olhando ~7° pra baixo. Precipício atrás do personagem não cabe junto com a pergunta no
  topo e o rosto acima da legenda: no gancho, prefira o lugar famoso atrás dele (hoover)
- Contador e etiqueta presos na tela encostam na borda da obra ou na ponta de uma medida quando a câmera põe o chão
  na altura deles: subir pro céu (y ~200). ✓/✗ em y ~140, acima das etiquetas (y ~300). Medida perto da borda corta o
  texto: centralize a peça. Placa ou visor desenhado em canvas também é texto: nada em cima dele (poço, imposto)
- Selo "Nível de bizarro": `fx.selo = K.selo()` no montar e `fx.selo.em(nota, tc - t0, { y: 300 })` no plano (o `y` é
  o topo; o selo ocupa uns 320 px pra baixo; já toca o estrondo) (`canal/pecas/selo.js`)

**Câmera, personagem e peças**
- Peça escondida (`visible = false`) dentro de um grupo ainda conta na caixa que o `K.filmar` mede: a árvore de 10 m
  guardada na garra deixou todas as câmeras do caminhão longe demais. Carga presa numa peça que se mexe: deixar fora
  do grupo (no `K.scene`) e copiar a posição de um "soquete" a cada quadro (`matrixWorld.decompose`), e filmar com
  pontos (`onde(peça, [x, y, z])`) em vez do grupo inteiro (caminhao-munck)
- Máquina com braço articulado: uma função de pose (giro, ângulos, extensão) e um "alcançar" que acha os ângulos a
  partir do ponto onde a garra tem que ir deixa cada cena com poucas linhas; o tombamento de lado se vê melhor pela
  traseira, com a câmera na mão (`K.plano`) (caminhao-munck)
- Peça de `K.pecas`/`K.peca` ou grupo com `K.lugar` fica visível desde o 1º quadro: esconder no começo de todo quadro
  e mostrar só no plano que precisa. A câmera mede a peça "em casa": peça que anda vai no alvo como ponto, e peça
  dentro de outra pede `K.scene.updateMatrixWorld(true)` antes do `K.filmar` (posto, churrasqueira)
- Personagem perto de peça grande: ~1 m de folga, senão parece preso na lataria. Bicho sentado some atrás da mesa:
  ponha numa cadeira. Personagem deitado: a revisão mede ele em pé, então câmera alta, olhando de cima (posto,
  churrasqueira, rede-mesh)
- Câmera descendo pra dentro da rocha: esconda o personagem quando ele sair por cima do quadro (senão "cabeça
  cortada") (oroville)
- Personagem entrando pelo alto da tela fica embaixo do contador do topo: tire o contador ou faça ele andar de lado
  (imposto). `K.carro()` de frente: `rotation.y = -Math.PI / 2`; pontos da lataria com `localToWorld` (imposto)
- Ponto `[x, y, z]` no alvo do `K.filmar` vira uma caixa de 1 m: no `detalhe`, passe `tam: 0.25` (churrasqueira)
- Peça gigante no `mostra` (um túnel de 500 m, um revestimento inteiro): a revisão acusa "cortada" ou "não mostra".
  Tire o nome da peça e use um marcador invisível que o plano põe perto da ação (`marca('tunel', ponto, tamanho)` em
  videos/vertedouro-tunel-hoover/cena.js) (hoover)
- `Object.assign(malha, { position: ... })` quebra a cena (o `position` é só leitura): use `position.set` (hoover)
- Conversa do Claude Code aberta noutra pasta: o `npm run custos` não acha o registro e diz que não dá pra medir.
  Copie o `.jsonl` da conversa (e a pasta dela) de `~/.claude/projects/<pasta de onde abriu>/` pra
  `<rascunho>/projects/C--Users-Garapa-Desktop-VIDEOS-VIRAIS-3D-maquina-preguica-3d/` e rode com
  `CLAUDE_CONFIG_DIR=<rascunho>` (hoover)
- Buraco no asfalto sem mexer no chão: disco preto (`MeshBasicMaterial`) logo acima do asfalto, com lascas em volta;
  o personagem afunda descendo o y, e a queda acaba antes do congela da falha (85% da frase, ou `"congela": 0.94`)
  (imposto)

**Obra gigante em tamanho real** (poço, Itaipu, oroville)
- Obra enterrada em corte: o chão do cenário cortado com `clippingPlanes` (`K.renderer.localClippingEnabled = true`) e
  a terra numa face de retângulos com os buracos (`corteDaTerra` em videos/poco-gigante-toquio/cena.js). Seta e texto
  do corte em z > 0; câmera embaixo da terra pede `chao: false`; teto virado pra baixo pede `emissive` cinza
- Obra a céu aberto: esconder o `C.grupo` (fica o céu e a luz) e fazer o terreno próprio (`hT`, fino perto da obra),
  cada peça em metades (z < 0 e z > 0) com a da frente num grupo que some no corte, e a tampa do `ExtrudeGeometry`
  com hachura. Vários cortes no mesmo mundo: o terreno em faixas de z, uma por corte (videos/vertedouro-duplo-oroville)
- Terreno que a cena cava (buraco, cratera): malha própria, com o terreno de baixo mais fundo ali, e a face do corte
  refeita quando o buraco anda. A lâmina d'água com profundidade 0 ainda desenha uma faixa: onde está seco, encolher a
  largura pra zero (senão tampa a cratera) (oroville)
- Túnel em corte pelo eixo: meia casca do tubo (phi de 0 a pi do lado de longe), a face de rocha em 2 pedaços (embaixo
  e em cima do túnel) com as faixas do revestimento hachuradas, e o buraco do piso com `discard` no shader (atributo
  `aSP` = [s, phi]) e uma tigela com `clippingPlanes`. Personagem do lado de fora do corte: uma varandinha de aço presa
  na face cortada, na altura do piso (videos/vertedouro-tunel-hoover/cena.js) (hoover)
- Detalhe pequeno numa obra em corte (a rampa de 90 cm): a varandinha de fora tampa o detalhe e corta o personagem.
  Ponha um andaime de madeira dentro do túnel, colado no detalhe, com o personagem nele, e pinte o detalhe no corte
  com uma cor própria que acende na hora da frase (`O.plataforma` e `M.corteNovo` em
  videos/vertedouro-tunel-hoover/cena.js) (hoover)
- Vertedouro de canal lateral: passarela em cima das comportas tampa tudo nas câmeras de cima, e a cachoeira some de
  perfil. Filme de dentro do canal, ao longo da crista (comportas e cachoeira em perspectiva), ou na diagonal de cima
  (hoover)
- Depois de cada câmera, subir a lente se ela ficou dentro do morro (`semEnterrar`); personagem em laje, nunca em
  encosta; água grande com `roughness` 0,6 a 0,85 (senão o sol vira uma faixa branca); `K.falhar` numa peça enorme
  balança metros: tremer só a posição (Itaipu)
- Pontos (`THREE.Points`) e `K.nuvem` perto da câmera viram bolas gigantes: tamanho na tela entre 4 e 30 px, nuvens
  fora, e a câmera a uns 30 m de qualquer respingo (rede-mesh, oroville)
- Corte num plano só (z = 0) sem dividir o mundo em grupos: um `THREE.Plane` compartilhado no `clippingPlanes` de todo
  material do mundo (constante 1e6 de fora, 0 no corte) e as tampas do corte em faces planas com `ShapeGeometry` em
  z −0,05 (água em −0,15, rachaduras e cortina na frente). Setas, textos e o personagem ficam fora do recorte. As tampas
  acesas com `emissiveMap` = a própria textura (0,45 a 0,55), senão o corte fica escuro (barragem-sem-cair, 06/11/2026)
- Lama/aluvião do fundo do vale: malha própria por cima da rocha, verde por fora e marrom só onde foi cavada (cor por
  vértice refeita junto com a altura); cavada até a rocha, desce 0,35 abaixo dela, senão briga com a rocha e fica
  marrom. Nuvem de chuva: sprites macios, nunca icosaedro achatado (vira disco voador) (barragem-sem-cair)
- Mirante em encosta íngreme deixa a câmera dentro do morro: ponha a varanda presa na crista, do lado de baixo, com a
  câmera no ar. Personagem na crista de frente pra câmera: rosto acima da legenda com a câmera 1,6 m acima dos pés e
  mirando 1 m abaixo do rosto (barragem-sem-cair)

**Mundo próprio em volta do centro** (kings-league)
- Um estádio real em 9:16: olhar de cima, pelo eixo comprido do campo (câmera em [190, 205, 4]): o campo fica em pé na tela e o anel enche o quadro. Com uma pecinha por pessoa (InstancedMesh com shader próprio, 92 mil por setor sem pesar), a torcida pula e acende em blocos por uniforme
- Montar tudo no mesmo ponto do mundo, trocando só a visibilidade dos grupos (campo, tronos, galpão, estádio), dá a sensação de "montando" sem corte de lugar. Estado guardado em canvas (telão, placar) precisa ser escrito em todo plano, senão o quadro desenhado fora de ordem mostra o placar errado
- Tela de celular com o filme de verdade: `WebGLRenderTarget`, render da cena dentro do plano e câmera que começa com a tela enchendo o quadro (distância = metade da altura da tela / tan(FOV/2)) e recua até mostrar a mão. Parece que o vídeo inteiro estava dentro do celular
- Depois de copiar a cidade pra longe, conferir o que caiu em cima do palco: telhado visto de cima parece chão laranja

**Cenários prontos**
- `casa` em corte: esconder `C.objetos.casa`, tirar de `K.obstaculos` as caixas que cruzam a casa nova, esconder varal
  e canteiro (achados pela posição) e zerar a grama que cai no piso; casa larga só cabe "de planta" (rede-mesh)
- `cidade`: os postes (x −10,5, 3,5 e 17,5; z −2,6) e o semáforo (x 5,2) entram na frente da câmera de lente fechada;
  a placa "ÔNIBUS" (x −6,2) fica atrás do selo e do cartão no fim (imposto)

**Som e ⏪**
- ⏪ mudo: a frase "⏪" ganha um silêncio em narracao/ (`node canal/ferramentas/silencio-no-rebobina.js
  videos/<tema>`), `f.palavras = []` no montar tira a legenda dela, e a frase seguinte com `"jogo": "play"` mostra o
  ▶. O `"volta"` da frase com `falha` diz até onde a cena volta (rede-mesh, oroville)
- Trilha própria: o `trilha.arquivo` só lê `motor/sons/`. O vídeo sai sem `"trilha"` e a música é sintetizada em
  videos/<tema>/trilha/ (`compor_trilha.py`, a partir da timeline) e mixada depois com `mixar.py`, abaixando sob a
  voz, em −14 LUFS. Renderizou de novo? Mixar de novo (poço, rede-mesh, imposto, oroville)
- `K.cano(...).atualizar(pontos)` exige a mesma quantidade de pontos da criação e deixa o cano visível (rede-mesh)
