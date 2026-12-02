# Estilo: 2D criativo

Modelo separado dos outros três, baseado no fluxo "personagem montado fora + código + roteiro/áudio → vídeo pronto". Um ou mais **personagens fofos de traço grosso** (inspiração: canais de animação "paper" que estão em alta) falam direto com a câmera, num cenário simples, com **gráficos que pulam na tela** na palavra certa (card, contador, ✓/✗, lista, barras). É o estilo mais **rápido e barato**: não tem modelagem, e um vídeo de 45 s renderiza em poucos minutos.

Bom para: notícias, listas, comparações, "vale a pena?", dicas e opinião. Não serve para mostrar mecanismo por dentro: para isso use `desenho-2d` ou `bonecos`.

## Ferramentas (`ferramentas/criativo_2d/`)
| Arquivo | Para quê |
|---|---|
| `editor.html` | Editor de personagem (abre no PC ou no celular, sem instalar nada). 5 passos: corpo (tipo, corpo, expressão), cabeça (penteado, pele, cor do cabelo), roupa (cor, camisa, gravata), detalhes (óculos, bigode, chapéu/boné/capacete) e finalizar (nome, estilo do vídeo, quem entra). Tem botões 🎲 Sortear e ＋ Personagem. No fim, **Copiar código** gera `NP2D1:...`. |
| `personagem.py` | Desenha o personagem no Pillow. A geometria é **a mesma do editor**: mudou uma, mude a outra. |
| `animar.py` | Gera os quadros a partir do `episodio.json` e do áudio. A boca mexe pelo volume do áudio, o personagem pisca e respira, os gráficos entram com mola e a câmera dá um zoom lento com um pulso quando um gráfico entra. |

- **Tipos de personagem:** homem, mulher, menino, menina, idoso, idosa, gato, cachorro.
- **Expressões:** normal, feliz, piscando, malandro, choque, bravo, pensativo.
- **Estilos de vídeo (tema):** `fofo`, `dia`, `noturno`, `caderno`, `gibi`, `minimalista`, `palito`.

## Fluxo (encaixa nas etapas da skill)
1. **Etapa 0:** o usuário abre `ferramentas/criativo_2d/editor.html`, monta o personagem e cola o código. Se ele não tiver código, monte um com `PADRAO` de `personagem.py` e mostre uma prévia (`--storyboard`).
2. **Etapa 2:** `episodio.json` com `"estilo": "2d-criativo"` e o bloco abaixo. Por segmento, preencha `pose`, `expressao`, `cenario` e `graficos`.
3. **Etapa 3, voz:** escolha uma.
   - Kokoro: `narrar_episodio.py`.
   - Áudio próprio ou do ElevenLabs: `importar_voz.py <ep> <arquivo>`. O texto do `episodio.json` precisa bater com o que foi falado.
   - A recomendação do vídeo de referência é usar a voz do próprio criador quando der.
4. **Etapa 4:** `python ferramentas/criativo_2d/animar.py episodios/<ep> --storyboard` gera `build/storyboard.png`, com 1 quadro por cena. Mostre ao usuário. Depois rode `--rascunho` ou a versão final.
   - Se o usuário pediu "pode seguir direto", pule o storyboard.
5. **Etapas 5 e 6:** montagem e QC normais, com `montar_video.py` e `qc_video.py`. A legenda palavra a palavra vem da montagem.

```json
"estilo": "2d-criativo",
"criativo": {"codigo": "NP2D1:...", "tema": "fofo"},
"segmentos": [
  {"id": "s1", "texto": "...", "pose": "pensa", "expressao": "pensativo", "cenario": "sala",
   "graficos": [{"tipo": "card", "texto": "IA de graça?", "palavra": "graça"}]},
  {"id": "s2", "texto": "...", "pose": "aponta", "cenario": "escritorio",
   "graficos": [{"tipo": "contador", "valor": 66, "texto": "créditos por dia", "palavra": "sessenta"}]},
  {"id": "s3", "texto": "...", "pose": "choque", "ouvinte": "Lia", "expressao_ouvinte": "bravo",
   "graficos": [{"tipo": "errado", "texto": "Uso comercial", "palavra": "comercial"}]}
]
```

**Valores aceitos por campo:**
- `pose`: parado, aponta, acena, pensa, choque, comemora, ou auto (aponta quando há gráfico).
- `cenario`: estudio, sala, escritorio, rua, palco, cozinha, nada.
- `graficos[].tipo`: card, contador (com `valor`, `prefixo`, `sufixo`), certo, errado, lista (com `itens`) e barra (com `itens`: [["nome", valor]]). O gráfico entra na `palavra` e fica até o próximo.
- `personagem` e `ouvinte`: nomes que vêm do código. O padrão é o primeiro personagem do código.

## Regras
- Mesmo neste estilo vale o `padrao-viral.md` no que couber: pergunta na capa, uma cena por frase (troque `cenario`, `pose` ou gráfico a cada frase), números concretos com fonte, ✓/✗ e CTA de envio.
- Mude a **pose ou a expressão a cada segmento**. Personagem parado por mais de 3 s cansa.
- Um vídeo longo (acima de cerca de 5 min) deve ser dividido em partes. O render leva cerca de 1 min para cada 15 s de vídeo.
- Personagens que copiem um canal ou marca existente não entram. A inspiração é o estilo, não o personagem.
