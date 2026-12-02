# Contrato dos quadros (vale para todos os estilos)

A montagem (`ferramentas/montar_video.py`) não sabe qual estilo foi usado. Ela só lê uma sequência de PNGs por segmento e coloca por cima título, legenda palavra a palavra, etiquetas e CTA. Por isso qualquer estilo funciona desde que entregue isto:

- **Pasta**: `episodios/<ep>/build/frames/sN/0001.png, 0002.png, …` (final) e `build/rascunho/sN/` (rascunho).
- **Tamanho**: 1080×1920 RGB (rascunho pode ser 540×960).
- **Número de quadros**: exatamente `n` de `ferramentas/tempos_episodio.py` para aquele segmento. Ele vem da duração do áudio, então **narre antes de animar** e re-renderize se a narração mudar. Confira com `python ferramentas/tempos_episodio.py episodios/<ep>`.
- **Sincronia**: use `quadro_da_palavra(T, "s3", "contato")` para disparar o movimento no momento em que a palavra é dita. É isso que faz o vídeo parecer "explicado", não só ilustrado.
- **Rascunho**: renderize 1 quadro a cada 12 (numerando 0001, 0013, 0025… como o Blender faz com `frame_step`) em meia resolução. Serve para a Pausa C sem gastar horas.

## Zona segura (1080×1920)
O app cobre partes da tela. A montagem já põe o título no topo e a legenda no centro, então a **ação principal** da cena deve ficar em:
- x entre 65 e 888 (à direita ficam os botões curtir/comentar);
- y entre ~420 e 1248 (acima fica o título; abaixo, a descrição do post).
- O centro visual do "palco" fica por volta de y = 900.
- Evite detalhe importante exatamente atrás da legenda (faixa central, ~y 1000–1150): deixe ali algo que pode ser encoberto.

## Leitura no celular
- Fundo escuro e liso ou com pouco detalhe; o objeto em cor saturada.
- A peça que está sendo explicada deve ser a coisa mais clara/contrastante do quadro naquele momento.
- Movimento só onde a explicação está. Câmera parada ou com movimento lento; nada de girar o tempo todo.
- Simplificou ou exagerou (câmera lenta, escala, cor da água quente)? Sinalize na etiqueta ou no comentário fixado.
