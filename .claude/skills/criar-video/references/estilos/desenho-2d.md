# Estilo: Desenho 2D

Diagrama/ilustração plana animada por código, como uma boa explicação de quadro: corte do aparelho em vista lateral, setas, cores que mudam para mostrar calor/corrente/fluxo. É o estilo mais **preciso** e o mais rápido de produzir. Bom para mecanismos abstratos (campo magnético, circuito, termodinâmica).

Para fenômenos como o campo magnético de um motor de indução, calcule o estado físico a cada quadro. Desenhe o vetor resultante da soma dos campos das bobinas.

## Ferramenta
Python + Pillow (instalado). Script por episódio: `episodios/<ep>/cenas_2d.py`.

```powershell
python episodios/epNNN-slug/cenas_2d.py [s1,s2,...] [--rascunho]
```
Saída: `build/frames/sN/` ou `build/rascunho/sN/` (ver `references/quadros.md`).

## Estrutura do script
1. `from tempos_episodio import carregar_tempos, quadro_da_palavra` (com `sys.path` apontando para `ferramentas/`).
2. Funções de desenho de peças reutilizáveis (carcaça, fio, seta, mola…), parametrizadas por estado (0..1), não por quadro.
3. Uma função por cena: `def cena_aquece(i, n) -> Image`, que calcula o estado a partir do quadro `i` (com easing) e desenha.
4. `CENAS = {"gancho": ..., "aquece": ...}` ligando o campo `cena` do `episodio.json` à função.
5. `main()` percorre segmentos, gera `n` quadros, grava PNG.

Desenhe em 2× (2160×3840) e reduza com `Image.LANCZOS` para ter linhas suaves; em rascunho desenhe direto em 540×960.

## Visual
- Fundo azul-marinho bem escuro (≈ `#0B1A33`), peças em tons de cinza-azulado, **uma** cor de destaque por ideia (laranja = calor/energia, azul = água/frio, amarelo = corrente).
- Traço grosso (≥ 6 px na saída), cantos arredondados, sem texto dentro do desenho (o texto vem da etiqueta da montagem).
- Setas animadas (tracejado que anda) para fluxo; brilho suave (blur de uma cópia) para calor.
- Uma mão ou um objeto do cotidiano (registro, interruptor) aparecendo para mostrar a ação do usuário ajuda a ligar o diagrama à vida real.
