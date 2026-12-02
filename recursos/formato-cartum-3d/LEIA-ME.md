# Formato cartum 3D

Este é o formato do vídeo "Quem saca por segundo": bonecos 2D de desenho animado dentro de um cenário 3D,
com desfoque de fundo, luz de cinema (meio-dia, pôr do sol e noite) e legenda palavra por palavra.
Ele roda **por fora da Máquina Preguiça 3D** e não mexe nela.

Exemplos prontos, cada um com o vídeo final na pasta equivalente em `out/videos/`:

- `videos/duelo/`: o faroeste.
- `videos/jarro/`: o jarro dos oito dragões, na China antiga. Tem modelo 3D de metal, jarro que abre ao meio, terra em corte com onda, túnicas e cavalo. O roteiro e os fatos ficam em `docs/roteiro.md`.

## O que tem aqui

| Pasta | O que é |
|---|---|
| `videos/duelo/` | O vídeo-exemplo inteiro. Pra fazer outro, copie esta pasta. |
| `videos/duelo/lib/` | O motor do formato. `cine.js` cuida da câmera e da luz (desfoque, brilho e cor). `boneco.js` desenha os personagens e `texturas.js` as madeiras, placas e nuvens. `motion.js` faz as animações. |
| `videos/duelo/sets/` | Os cenários 3D: `cidade.js` (rua de faroeste com 4 luzes), `saloon.js` (saloon por dentro) e `cabeca.js` (a "repartição dentro da cabeça"). |
| `videos/duelo/film.js` | O filme: a lista de planos, cada um começando numa palavra da narração. |
| `videos/duelo/arte.js` | A foto de perfil e o banner do canal, e a capa do vídeo. |
| `videos/duelo/frases.txt` | O texto da narração, uma frase por linha. |
| `videos/duelo/roteiro.json` | O tempo real de cada palavra, vindo da voz. Antes da voz, o `tempo.mjs` faz uma estimativa. |
| `videos/duelo/narracao/` | As falas geradas, guardadas pra não gastar crédito de novo. |
| `videos/duelo/audio/trilha.py` | A trilha e os efeitos sonoros, sintetizados e presos nas palavras. |
| `ferramentas/` | Ferramentas de render, voz, junção do som, fotos de teste, fotos das cenas, catálogo e estimativa de tempo. |
| `painel/` | O painel dos vídeos cartoon, adaptado do painel da Máquina. Abre com `ABRIR-PAINEL.bat`. |
| `canal/` | As preferências do canal, que vieram da Máquina e o painel muda. |
| `referencias/` | As fotos do elenco e dos cenários, com o catálogo (saem do `npm run catalogo`). |

## O painel

Dois cliques no `ABRIR-PAINEL.bat`, ou `npm run painel`. É o mesmo modelo do painel da Máquina, com as telas deste formato:

- **Comece aqui:** o que está instalado e configurado (`npm run conferir`).
- **Meu canal:** as preferências, em `canal/`.
- **Vídeos:** o vídeo pronto, o texto de postar, as cenas e o roteiro. A pessoa marca Gostei ou Mudar em cada cena.
- **Elenco e cenários:** tudo que já foi desenhado, com foto.
- **Ajuda:** as dúvidas de sempre, com o pedido pronto.

Os comandos: `npm run painel -- <tema>` abre nas cenas do vídeo, `npm run painel -- <tema> --pronto` abre no vídeo pronto e `npm run painel -- <tema> --opiniao` mostra a opinião que a pessoa deu. O painel usa a porta 47393, então abre junto com o da Máquina, e atualiza sozinho quando um arquivo muda.

**O que ele não copiou da Máquina:** o Potencializar, os pacotes de modelos, o importador de versão antiga, o modelo "Preencher tudo de uma vez" e o vídeo de exemplo, porque são coisas do produto Máquina. A voz e a chave continuam lá: `voz.mjs` e o painel só leem. Este painel é uma adaptação pra uso próprio: a licença da Máquina (`painel/LICENCA-DA-MAQUINA.md`) deixa modificar, mas não deixa publicar nem repassar o código.

**As preferências:** o canal destes vídeos é o **Cuca Clips Toon**, e a Máquina é do Isso Existe. `canal/canal.md`, `canal/identidade.md` e `canal/perfil.md` nasceram de uma cópia das da Máquina. Depois, cada pasta guarda as suas. Depois, cada preferência ganhou a sua versão, no mesmo modelo, com a cara dos cartoons: o selo "Nível de bizarro" virou "Fundiu a cuca", por exemplo. A voz, o ritmo e os aprendizados são os mesmos: só eles voltam com o botão "Trazer de novo da Máquina", em Meu canal. A pauta e o histórico ficam em `canal/pauta.md` e `canal/historico.md`. `ferramentas/voz.mjs` lê a voz e o ritmo do bloco "No roteiro.json" de `canal/identidade.md`. O resto a IA lê antes de cada vídeo novo. Os vídeos prontos não mudam.

## Fazer um vídeo novo neste formato

Rode todos os comandos de dentro desta pasta.

0. Leia `canal/canal.md`, `canal/identidade.md`, `canal/aprendizados.md`, `canal/aprendizados-da-maquina.md` e `canal/pauta.md`.
1. Copie `videos/duelo` para `videos/<tema>` e escreva o texto em `videos/<tema>/frases.txt`, uma frase por linha.
2. Estime o tempo de cada palavra (cria o `roteiro.json`):
   ```
   node ferramentas/tempo.mjs videos/<tema>
   ```
3. Edite o `film.js`. Cada plano é uma função `PL.nome`, e a lista `montaPlanos()` diz em que palavra ele começa: `F(i)` é o começo da frase i e `P(i, j)` é a palavra j da frase i. Os bonecos novos entram em `FICHAS` no `lib/boneco.js`.
4. Tire fotos de teste, uma por plano (ficam em `out/videos/<tema>/stills/`):
   ```
   node ferramentas/render.mjs --film videos/<tema> --format 9x16 --gpu --fps 30 --noblur --at 1.2,3.8,6.1
   ```
   Pra montar uma folha com todas: `python ferramentas/folha.py out/videos/<tema>/stills out/videos/<tema>/folha.jpg 8`
5. Gere a trilha:
   ```
   python -I videos/<tema>/audio/trilha.py videos/<tema>/roteiro.json videos/<tema>/audio
   ```
6. Renderize o vídeo (cerca de 4 minutos pra 1 minuto de vídeo):
   ```
   node ferramentas/render.mjs --film videos/<tema> --format 9x16 --gpu --fps 30 --workers 4 --video-only
   ```
7. Junte imagem e som (sai também a versão leve pro celular):
   ```
   python -I ferramentas/juntar.py out/videos/<tema>/video_9x16.mp4 videos/<tema>/audio/trilha.wav out/videos/<tema>/final.mp4
   ```
8. Fechamento do canal, com `"usarFechamento": true` em `canal/identidade.md` e fora de vídeo baseado em outro canal: acrescente em `frases.txt`, depois do fim da história, a chamada e a assinatura de `canal/canal.md`. No `film.js`, use as duas peças prontas, que leem o @, a cor e o logo do canal:
   ```js
   import { carregaFechamento, selo, cartaoSeguir, SEGUIR_CLIQUE } from '/canal/pecas/fechamento.js';
   // no init(): await carregaFechamento();
   // no draw(): selo(ctx, W, H, t - tSelo, 8);  cartaoSeguir(ctx, W, H, t - tCartao);
   ```
   A batida do selo e o clique do botão (`tCartao + SEGUIR_CLIQUE`) entram na `audio/trilha.py`. Pra revisar as peças: `node ferramentas/olhar.mjs ferramentas/ver-fechamento.html saida.png 2160 1280`.
9. Prepare o vídeo pro painel:
   - Tire uma foto por plano, pra pessoa dar a opinião (precisa do `window.PLANOS` no `film.js`, que os exemplos já têm):
     ```
     npm run cenas -- <tema>
     ```
   - Faça a capa em `videos/<tema>/arte.js`, como em `videos/avesso/arte.js`, seguindo o estilo de `canal/canal.md`. O painel mostra o botão de baixar assim que ela existir:
     ```
     node ferramentas/olhar.mjs "videos/<tema>/arte.html?peca=capa&format=9x16" out/videos/<tema>/capa.png 1080 1920
     ```
   - Escreva `videos/<tema>/publicacao.md`, com `## Título`, `**Outra opção:**`, `## Descrição` e, se fizer sentido, `## Comentário fixado`.
   - Marque em `videos/<tema>/cenarios.json` um quadro de cada cenário e peça nova, como em `videos/avesso/cenarios.json`, e atualize as fotos:
     ```
     npm run catalogo
     ```
   - Marque o vídeo em `canal/pauta.md` e anote o que a pessoa pediu em `canal/historico.md`.

## Fazer a narração

**Regra do formato: não mude nada da narração.** A voz é sempre a do canal, e o texto escrito pelo dono do canal entra exatamente como está. Num vídeo baseado em outro canal, mantenha a mesma história, a mesma ordem e os mesmos fatos, com frases próprias: não copie o texto palavra por palavra, mesmo traduzido. A história não muda em nada: mesmo que um fato seja errado ou inventado, ele fica como está. Não acrescente nada: nem piada, nem fala, nem frase. O trabalho criativo fica só nos gráficos, e a imagem mostra o que a narração diz.

1. Gere a voz do canal (gasta créditos da ElevenLabs: 1 por letra, cerca de 1.000 por minuto):
   ```
   node ferramentas/voz.mjs videos/<tema>
   ```
   Ele cria `audio/voz.wav`, grava o tempo real de cada palavra no `roteiro.json` e atualiza a duração no `film.json`. A chave vem do `.env` da Máquina e nunca é copiada pra cá. Cada fala fica guardada em `narracao/`, então rodar de novo com o mesmo texto não gasta nada.
2. Se uma frase continua a anterior, gere as duas de uma vez. Separada, a segunda pode sair baixa ou com outro tom. Crie `videos/<tema>/voz.json` com os números das frases, contando a partir de 0: `{ "juntar": [[0, 1]] }`.
   Nomes difíceis entram no mesmo arquivo: `{ "pronuncia": { "Zhang": "Djâng" } }`. A voz lê a grafia da direita e a legenda mostra a da esquerda. Troque sempre uma palavra por uma palavra.
   Cena sem fala (o mundo parado, uma corrida, um cartão de texto) ganha silêncio no mesmo arquivo: `{ "pausa": { "11": 5.5 }, "cauda": 5 }` põe 5,5 s depois da frase 11 e deixa o vídeo seguir 5 s depois da última palavra (o padrão é 2). Em frases juntas, a pausa vai na última do grupo. O `tempo.mjs` também lê isso.
   Quando a pessoa liberar outras vozes pros personagens, elas também entram ali: `{ "vozes": { "vo": { "id": "...", "ritmo": "natural" } }, "falas": { "7": "vo" } }`. A narração continua na voz do canal, e a legenda mostra quem fala (exemplo em `videos/arroz-da-vo/voz.json`; pra procurar vozes de português na biblioteca: `node ferramentas/vozes-biblioteca.mjs female old`).
3. Rode de novo a trilha (passo 5) e o render (passo 6). Os planos, a legenda e os sons acompanham a voz sozinhos.
4. Junte com a voz:
   ```
   python -I ferramentas/juntar.py out/videos/<tema>/video_9x16.mp4 videos/<tema>/audio/trilha.wav out/videos/<tema>/final.mp4 videos/<tema>/audio/voz.wav
   ```
   A música abaixa bastante quando a voz fala e os efeitos abaixam só um pouco. O volume final sai em −14 LUFS.
5. Escute antes de postar. As medidas confirmam o volume e o sincronismo, mas não a pronúncia nem a interpretação.

## Artes do canal e capa do vídeo

As artes usam os mesmos cenários e bonecos do vídeo, e o código fica em `videos/duelo/arte.js`. A foto de perfil e o banner ficam em `out/canal/`.

Foto de perfil (depois, reduza pra 800×800):
```
node ferramentas/olhar.mjs "videos/duelo/arte.html?peca=perfil&format=1x1" out/canal/foto-de-perfil.png 1080 1080
```
Banner:
```
node ferramentas/olhar.mjs "videos/duelo/arte.html?peca=banner&format=banner&nome=CUCA|CLIPS|TOON&sub=hist%C3%B3rias%20curtas%20que%20explicam%20o%20mundo" out/canal/banner.png 2560 1440
```
Capa do vídeo:
```
node ferramentas/olhar.mjs "videos/duelo/arte.html?peca=capa&format=9x16" out/videos/duelo/capa.png 1080 1920
```

- **Trocar o nome do banner:** mude o `nome=`, separando as palavras com `|`. A palavra do meio fica amarela. Sem `nome=`, sai só a cena.
- **Banner:** no celular só aparece o miolo de 1546×423 no centro, então nome e chamada ficam ali. No computador aparece a faixa inteira de 2560×423, com os dois pistoleiros. Na TV aparece a imagem toda.
- **Foto de perfil:** o YouTube corta em círculo e mostra bem pequena. Por isso ela não tem texto, só o rosto do Lerdão.

## Padrão da imagem

Cada efeito precisa ser bem feito, bem legal e bem elegante, e cada detalhe precisa sair melhor que no vídeo anterior. Revise cada efeito em sequência de quadros, não só numa foto, e refaça o que parecer barato ou exagerado.

## Cuidados que já custaram um render

- **A tela em pé é estreita.** A largura que a câmera vê é só uns 56% da altura. Personagens lado a lado precisam de câmera mais longe ou mais juntos.
- **Rosto acima da legenda.** A legenda fica a 70% da altura. Em close, mire a câmera abaixo do rosto, pra ele ficar perto de 38% da altura. Senão a legenda cobre a boca.
- **Metal precisa de ambiente fraco.** O metal só mostra o que reflete: com o ambiente forte, o ouro vira amarelo puro. Comece pelo `ambiente()` do `lib/jarro.js`.
- **Câmera alta passa do teto.** Nas vistas de cima, esconda as vigas, como faz o `S.forro` do jarro.
- **Close precisa de mais resolução no boneco.** Use as regiões `rosto`, `busto` ou `cintura` do `film.js`. Com a região do corpo inteiro, o close fica borrado.
- **Nada encostado no mesmo plano.** Duas superfícies no mesmo lugar piscam e brilham. Foi isso que fez uma bola de luz aparecer no telão.
- **Câmera dentro da sala.** Passou da parede, a tela fica de uma cor só. Se os personagens não cabem, abra a lente (50°) em vez de recuar.
- **Região até a cintura só serve de muito perto.** Com a câmera mais longe aparece o corte reto do corpo: use a região até os pés.
- **Olho não é lâmpada.** Com bloom forte, o branco do olho brilha como farol. Nas cenas de noite e de vela, deixe o limiar do bloom acima de 0,94.
- **Tudo é função do tempo.** Nada de `Math.random` nem de contar quadros: o render desenha os quadros fora de ordem, em várias abas ao mesmo tempo.
- **O navegador é o Google Chrome instalado** (`channel: 'chrome'`). O render usa a placa de vídeo com `--gpu`.
- **Objeto na mão de trás some.** O braço de trás é desenhado antes do corpo: se a mão direita segura alguma coisa, ponha `frente: 'D'` na pose.
- **Câmera colada nas costas tapa a tela.** O boneco é um cartão virado pra câmera: atrás dele, só com `costas: true`, e a mais de 1,5 m.
- **Conta inválida no shader deixa a tela branca.** Um `pow` de número negativo vira NaN, e o brilho espalha isso pela imagem toda. Use `max(x, 0.0)` antes.
- **Personagens e cenários devem ser próprios.** De um vídeo de referência, aproveite a história como ela é, não o visual. Para o texto, siga a regra de "Fazer a narração".
