# Roteiro — regras e formatos

## Por que essas regras
O vídeo é visto no celular, sem atenção total, muitas vezes sem som no começo. A pessoa decide em ~2 s se fica. Depois disso, cada frase precisa puxar a próxima. Por isso: gancho curto e estranho, uma ideia por segmento, causa antes do efeito, e a última frase responde o gancho (quem ficou até o fim ganha a resposta).

## Regras
- **Duração**: flexível, até 3 minutos. Escreva de acordo com o tema e informe a estimativa ao apresentar o roteiro (~3 palavras/s, com confirmação após gerar a voz).
- **Gancho de curiosidade (s1)**: ≤ 3 s, puxa a experiência da pessoa ou afirma algo contraintuitivo. Modelos (refine, não copie): "Se você já ___, com certeza já se perguntou ___", "Você usa isso todo dia e nunca reparou que ___", "Esse ___ não tem nenhum sensor. Mesmo assim, ele sabe ___". Escreva 3 opções e escolha uma; mostre as 3 na pausa.
- **Fórmula medida no @issoexisteig (áudio, 27/11/2026)**: começam a falar em ≤0,2 s (sem intro); gancho de ~8 s "Se você <faz do jeito ingênuo>, <consequência absurda>. Porque <imagem do cotidiano>."; depois ciclos de 13–18 s "Mas <problema>" → "Então você <solução>" → "Esse é o <nome da peça>"; fecho "Agora é só <voltar ao problema do gancho>. Parabéns, você <montou/entendeu X>. Se você não sabia disso, escreve <TERMO ENSINADO> aqui embaixo e segue o Na Prática." Ritmo médio 3 palavras/s (3,0–3,4 no começo), pausa máxima ~1,5 s.
- **Do nicho (@so.thats.how, áudio medido 27/11/2026)**: frases curtas (~4 palavras/s nos trechos de fala, 3,1 na média com pausas), pausas curtas frequentes (25–34 pausas ≥0,5 s por vídeo; o vídeo BR sem pausas foi o pior), derrubar mito com "E não, …", perguntas retóricas no meio, virada "Então o jeito certo é…", fecho "E é assim que funciona" que volta à imagem do gancho. CTA em duas partes: **pergunta binária** ("você já reparou nisso: sim ou não?") + **palavra-chave** para comentar.
- **Mini-gancho a cada 10–15 s**: uma frase que promete o que vem ("mas o mais louco vem agora", "e é aqui que quase todo mundo erra", "só que tem um detalhe").
- **Gatilho emocional**: pelo menos um momento de surpresa, mito quebrado ("o ventilador não esfria o ar"), alívio ou "ninguém te conta isso". A emoção é o que faz a pessoa ficar e mandar para alguém.
- **Falas**: escritas para serem ditas, como quem conversa com um amigo. Leia em voz alta: se tropeçar, reescreva. Nada de frase de livro.
- **Erro → rebobinar → certo**: pelo menos 1 trecho com "e se fosse assim?" → dá errado → "volta!" (a cena rebobina) → "o certo é assim". Escreva a fala pensando nisso.
- **Analogia caseira**: pelo menos 1, para a parte invisível.
- **Vista explodida**: todo roteiro tem um trecho dedicado a abrir o aparelho e apresentar as peças uma a uma (nome + função em uma frase cada).
- **CTA de comentário (último segmento, falado)**: pede uma ação simples nos comentários, ligada ao tema. Modelos: "Se você aprendeu algo, comenta CHUVEIRO", "Qual aparelho você quer ver por dentro no próximo? Escreve aí". Prefira pedir sugestão do próximo vídeo.
- **Fecho em loop**: a última frase emenda na primeira (repete a imagem ou a pergunta do gancho), para o vídeo parecer contínuo no replay.
- **Título fixo no topo**: pergunta curta (≤ 45 caracteres) com **uma** palavra de destaque (`titulo_destaque`), lida em < 1,5 s.
- **Estilo `bonecos`**: siga a estrutura de `references/estilos/bonecos.md` (situação real → dúvida do boneco → mergulho → vista explodida peça por peça → funcionando → volta à vida real → fecho). O gancho nasce da cena: o boneco se pergunta o que o título pergunta.
- **Segmentos**: 6–9. Um por ideia, 1–2 frases cada. Cada segmento vira uma cena.
- **Fala**: frases curtas, voz ativa, palavras do dia a dia. Termo técnico só se for nomeado e explicado na mesma frase ("uma borrachinha, o diafragma").
- **Números, siglas e unidades por extenso** no texto ("trinta miliampères", "cento e vinte e sete volts"), senão o Kokoro lê errado. Na etiqueta da tela pode usar a forma curta ("DR 30 mA").
- **Precisão**: só entra o que tem ✅ em `fontes.md`. Simplificou? Diga no comentário fixado.
- **Segurança**: aparelho com eletricidade/gás/pressão → uma frase ou etiqueta de cuidado e comentário fixado com "chame um profissional".
- **Encerramento**: a penúltima fala responde o gancho; a última é o CTA de comentário + loop; `cta_tela` repete o CTA em texto.
- **Etiqueta** (opcional por segmento): ≤ 24 caracteres, em MAIÚSCULAS, começando com `●` (informação) ou `✕` (erro/perigo).

## `episodio.json` (fonte da verdade do pipeline)
Exemplo completo: `assets/exemplo-episodio-ep002.json`.

```json
{
  "id": "ep003",
  "slug": "geladeira",
  "titulo": "Como a geladeira esfria sem gelo?",
  "titulo_destaque": "esfria",
  "variante": "Geladeira frost free doméstica, compressor convencional",
  "estilo": "bonecos",
  "fps": 30, "largura": 1080, "altura": 1920,
  "voz": "kokoro:pm_alex",
  "pausa_entre_segmentos": 0.22,
  "cauda_final": 1.2,
  "segmentos": [
    {"id": "s1", "cena": "gancho", "texto": "…", "etiqueta": ""},
    {"id": "s8", "cena": "final", "texto": "…", "etiqueta": "● …", "cta_tela": "Qual aparelho a gente abre no próximo?"}
  ]
}
```
- `cena`: nome curto em snake_case; é a chave da função que desenha a cena.
- `estilo`: `bonecos` (padrão), `desenho-2d` ou `2d-criativo` (escolhido na Pausa 3).
- `voz`: `"importada:narracao.mp3"` depois do `importar_voz.py` (ElevenLabs); `"kokoro:pm_alex"` só como guia.

## `roteiro.md`
Cabeçalho com título (destaque em negrito), variante, voz, estilo, duração estimada. Depois uma tabela:

| # | Narração | Na cena | Personagens | Etiqueta | Fonte |
|---|---|---|---|---|---|

- **Na cena**: o que se vê e o que se move, descrito para quem vai animar (posição, sentido do movimento, cores que mudam).
- **Personagens**: o que os personagens fazem (vale para bonecos e 2d-criativo; em desenho 2D deixe "—" ou use para mão/seta).
- **Fonte**: referência curta da linha correspondente em `fontes.md`.

Feche com **Notas**: o que ficou de fora e por quê, comentário fixado sugerido.
