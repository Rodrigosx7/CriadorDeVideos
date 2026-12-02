# Identidade do canal nos vídeos cartoon

> É isso que faz o vídeo não parecer com o de ninguém. O painel (`npm run painel`, em "Meu canal") muda este arquivo.
> A IA lê tudo isso antes de cada vídeo novo, e `ferramentas/voz.mjs` usa a voz do bloco "No roteiro.json". Os vídeos
> prontos não mudam.

## Personagem

O rosto do canal é o Lerdão: pistoleiro velho, de chapéu de couro, sobrancelhas brancas cheias, barba branca comprida e poncho listrado. Ele está no logo e no banner.

Dentro dos vídeos, cada história tem o próprio elenco, no mesmo traço: bonecos 2D de cabeça grande e contorno grosso, desenhados como ficha em `lib/boneco.js`. Sem "personagem" no bloco, o elenco é o da história. Com ele, aquela ficha aparece em todo vídeo. As fotos ficam em "Elenco e cenários".

## Cenário e luz

Cada história tem o próprio cenário, e a luz segue a história: meio-dia, pôr do sol ou noite.

Sem "cenario" no bloco, cada história monta o seu. Prontos pra reaproveitar (fotos em "Elenco e cenários"): cidade do faroeste, saloon, repartição da cabeça, estrada e montanhas da China, palácio, terra em corte, cânion e viaduto, estação, Copacabana, cidade da Sibéria, mar aberto, globo, polos e deserto, porão do navio.

## Estilo

Bonecos 2D de desenho animado dentro de um cenário 3D, com desfoque de fundo, luz de cinema e legenda palavra por palavra.

## Voz

ElevenLabs, voz "Antonio de Jesus" (homem, meia-idade, brasileiro, confiante), id `MK5tXPmT83J5SUlpUo4K`. É a mesma voz da Máquina.

## Cor do canal

Amarelo `#ffd23f`, o mesmo da palavra em destaque na legenda dos vídeos. Vai também na capa, no selo e no botão "Seguir" do fim.

## Fim do vídeo

Em todo vídeo novo, depois do fim da história, o selo "Fundiu a cuca: X/10" bate na tela e a voz faz a chamada. Depois entra um cartão de seguir no topo da tela: o logo, o @ do canal e o botão "+ Seguir", que é apertado e vira "Seguindo". A voz fala a assinatura, e o personagem principal aponta pro cartão e acena. As duas peças estão em `canal/pecas/fechamento.js`.

"usarFechamento" liga ou desliga isso. Mesmo ligado, nunca entra em vídeo baseado em outro canal: a regra do LEIA-ME é não acrescentar nada à narração.

## Logo

`canal/logo.png`: o rosto do Lerdão na rua do faroeste, no pôr do sol, sem texto. `canal/banner.png`: a mesma rua, com o Lerdão, o Você e "CUCA CLIPS TOON".

## No roteiro.json

```json
"cor": "#ffd23f",
"arroba": "@cucaclipstoon",
"hora": "dia",
"alvoPpm": 172,
"usarFechamento": true,
"voz": {"motor": "elevenlabs", "id": "MK5tXPmT83J5SUlpUo4K", "modelo": "eleven_multilingual_v2", "estabilidade": 0.45, "similaridade": 0.8, "estilo": 0.25, "velocidade": 1.1}
```
