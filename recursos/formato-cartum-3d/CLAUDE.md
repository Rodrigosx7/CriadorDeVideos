@LEIA-ME.md

As instruções deste formato ficam no `LEIA-ME.md`.

## Sempre

- Antes de escrever um roteiro, leia as preferências, nesta ordem:
  1. `canal/canal.md` e `canal/identidade.md`: o que a pessoa escolheu no painel.
  2. `canal/aprendizados.md`: o que ela ensinou neste formato.
  3. `canal/aprendizados-da-maquina.md`: o que ela ensinou na Máquina. Vale o que é gosto (gancho, jeito de falar, ritmo, capa, título, o que deu resultado nas redes). Não vale o que depende do motor da Máquina (`cena.js`, `K.*`, efeito ⏪).
- Se duas regras brigarem, vale a primeira desta lista:
  1. A regra de narração do `LEIA-ME.md`.
  2. O bloco "No roteiro.json" de `canal/identidade.md`.
  3. `canal/aprendizados.md`.
  4. `canal/aprendizados-da-maquina.md`.
- `"usarFechamento": true` no bloco: em todo vídeo novo, depois do fim da história, entram o selo, a chamada, a assinatura e o cartão de seguir (`canal/pecas/fechamento.js`; passo 8 do `LEIA-ME.md`). Com `false`, ou em vídeo baseado em outro canal, nada disso entra.
- Onde `canal/aprendizados-da-maquina.md` disser "Isso Existe" ou "Nível de bizarro", aqui vale "Cuca Clips Toon" e "Fundiu a cuca".
- Para escolher tema, use `canal/pauta.md`. Confira os fatos na internet antes do roteiro.
- `"personagem"` e `"cenario"` fora do bloco: a história escolhe o elenco e o lugar.
- `"cor"` é a cor da palavra em destaque na legenda e na capa dos vídeos novos.
- Quando a pessoa ensinar algo que vale pros próximos vídeos, anote em `canal/aprendizados.md`, no formato que está lá. O que ela pedir, opinar ou aprovar vai em `canal/historico.md`, e o andamento do vídeo vai em `canal/pauta.md`.
- A pessoa não abre terminal: você roda os comandos.
- Toda resposta que entrega um vídeo ou uma cena termina com o link do painel, clicável. `npm run painel -- <tema>` abre na tela dela e mostra o link.
- Quando ela disser que mandou a opinião, rode `npm run painel -- <tema> --opiniao` e siga a linha `PRA IA` da saída.
- Não publique nem repasse o código de `painel/`: é adaptado da Máquina, que tem licença de uso pessoal.
- A chave da ElevenLabs fica só no `.env` da Máquina. Não leia, não mostre e não copie.
