# Estilo: Bonecos 3D

Cenas 3D no Blender com **bonequinhos de brinquedo**: cabeçudos, pele lisa tipo vinil, corpo simples, muito expressivos, num cenário 3D limpo e colorido. Os bonecos *fazem a coisa acontecer* (abrem o registro, apertam o botão, levam susto com a faísca) e o aparelho aparece **em corte** para mostrar o mecanismo. Referência de clima: Reels do @issoexisteig — **inspiração de linguagem, não cópia**: personagens próprios, com proporção, roupas e rosto nossos.

Tudo por código, sem IA de vídeo e sem custo. Referência técnica: `references/exemplo-cenas_3d-ep002.py` (EP002, chuveiro em corte) e `ferramentas/chuveiro_3d.py` (módulo do aparelho). O EP002 usava um robô-mascote; **não use mascote**.

## Ferramenta
Blender 5.2 (`%LOCALAPPDATA%/Programs/blender-5.2.5-windows-x64/blender.exe`, fora do PATH), Python `bpy`, EEVEE.

```powershell
& "$env:LOCALAPPDATA/Programs/blender-5.2.5-windows-x64/blender.exe" -b --factory-startup -P episodios/epNNN-slug/cenas_3d.py -- episodios/epNNN-slug/build [s1,s2] [--rascunho] [--blend]
```
`--blend` salva o `.blend` de cada cena para inspecionar. Render final demora: rode em segundo plano, cena por cena se precisar.

## Peças reutilizáveis (em `ferramentas/`)
- **Aparelho**: um módulo por aparelho (`<aparelho>_3d.py`) no padrão de `chuveiro_3d.py`: `construir_<aparelho>()` devolve um empty raiz; funções de estado (0..1) mexem só em propriedades (escala, posição, cor, emissão) e aceitam `frame=` para inserir keyframe. Separa "como o aparelho é" de "o que acontece na cena".
- **Bonecos**: `ferramentas/boneco_3d.py`. Se ainda não existir, crie antes do primeiro episódio e mostre ao usuário uma folha de teste (render com 2–3 bonecos em poses/expressões diferentes) para aprovar o visual:
  - `construir_boneco(local, nome, pele, cabelo, roupa_cima, roupa_baixo, tipo_cabelo)` → armature simples (raiz, quadril, tronco, cabeça, braço/antebraço L/R, coxa/canela L/R) com peças rígidas presas aos ossos (sem pintura de pesos).
  - Proporção chibi: cabeça ≈ 40% da altura, tronco em forma de gota/barril, braços e pernas curtos e grossos, mãos-luva (bola + polegar), pés arredondados.
  - Rosto: olhos ovais pretos com brilho, sobrancelhas como peças separadas (são elas que dão a expressão), boca trocável por forma (fechada, sorriso, "O" de surpresa, dentes cerrados).
  - `expressao(b, nome, frame=None)`: neutro, feliz, surpreso, assustado, pensativo, esforço.
  - `pose(b, nome, frame=None)`: parado, aponta, mão_no_queixo, susto (pulo), joinha, segura/gira (mão à frente), empurra, abana (calor).
  - `piscar(b, frame)`, `respirar(b, frame_ini, frame_fim)` para vida mesmo parado.
- Reaproveite os bonecos em todos os episódios (mesmo elenco = reconhecimento). Varie roupa/cabelo para papéis diferentes.

## Visual
- Material dos bonecos: Principled BSDF, rugosidade 0,35–0,5 (vinil acetinado), leve subsurface na pele; cores sólidas e saturadas. Bevel/subdivisão em tudo: nenhuma quina viva.
- Cenário: poucos objetos grandes e simples (parede, chão, uma planta), cores pastel um pouco dessaturadas para o boneco e o aparelho saltarem. Céu/fundo em gradiente suave.
- Luz: sol suave + luz de preenchimento + rim; sombras macias. Ambient occlusion ligado.
- Animação suave (Bézier), com antecipação → ação → pausa curta na reação. Corpo sempre com algum movimento secundário (respirar, piscar).
- Câmera em perspectiva, lente 35–50 mm, um pouco acima da altura dos olhos do boneco; movimentos lentos (aproximação, travelling lateral) que **acompanham a ação**. Para o corte do aparelho, câmera frontal e estável.

## Estrutura do episódio (formato definido pelo usuário)
A ideia central: **coisas do cotidiano funcionando numa situação real**, com bonecos e cenário de verdade — não um aparelho solto num fundo vazio. Exemplo de referência (chuveiro):

1. **Situação real** (s1): cenário completo do lugar onde o aparelho é usado (banheiro com azulejo, box, toalha, vapor), boneco no meio da ação (tomando banho). Câmera aberta, mostra o ambiente.
2. **A dúvida** (s1–s2): do nada o boneco para e se pergunta como aquilo funciona (expressão pensativa/surpresa, olha para o aparelho). É o gancho: a pergunta do título nasce da cena.
3. **Mergulho no objeto**: câmera aproxima do aparelho no próprio cenário; o resto do ambiente desfoca/escurece levemente.
4. **Vista explodida**: o aparelho se desmonta no ar — as peças se separam ao longo de um eixo, com pequenas etiquetas — e depois cada peça é mostrada **uma por vez** (as outras ficam translúcidas/apagadas) enquanto a narração explica o que ela faz. Ordem = ordem do caminho real (ex.: água entra → câmara → diafragma → contato → resistência → crivo).
5. **Funcionando**: peças se juntam de novo em corte e o mecanismo trabalha de verdade (água, corrente, calor), com causa antes do efeito.
6. **De volta à vida real**: corta para o boneco no cenário vivendo a consequência (fecha um pouco o registro e a água esquenta; reação feliz). Alterna entre plano do cenário e foco no aparelho sempre que a explicação se ligar a algo que o boneco faz.
7. **Fecho**: resposta clara à pergunta do início + dica prática/segurança + CTA na tela.

Regras de cena: o aparelho precisa de módulo com **estado explodido** (`explodir(c, 0..1, frame=)`: cada peça tem um vetor de explosão) e **destaque por peça** (`destacar(c, "diafragma", frame=)`: as outras ficam com alpha baixo), além do corte e das funções de estado. O cenário é um módulo reutilizável por ambiente (`ferramentas/cenario_<lugar>.py`: banheiro, cozinha, lavanderia…). Boneco nunca na frente da peça explicada; reação 0,2–0,4 s **depois** do evento (causa → efeito → reação).

Confira os quadros de rascunho com a leitura de imagem antes da Pausa C.

## Fluxo aprovado (EP004 v3, 26/11/2026): use por padrão
O usuário aprovou o resultado e o fluxo. Pediu ainda MAIS detalhe nas coisas.

**Mundo detalhado.**
- Construa o lugar real completo e habitado: casa inteira por fora (varanda, portão, muro, varal), o cômodo mobiliado com objetos de uso e desgaste, e a hidráulica/elétrica de verdade. Luz natural coerente com as janelas.
- Planos internos, externos, vista explodida e cortes saem da MESMA geometria.
- Só código (materiais procedurais com variação, bevel, imperfeições); sem baixar assets, salvo autorização.
- Reserve agente/tempo para cenografia e acabamento.

**Produção em paralelo** (nunca dois agentes no mesmo arquivo):
1. `build/contrato_mundo.md`: coordenadas em metros e dono de cada módulo. Salve o pedido do usuário em `build/prompt_*.md`.
2. Base com 4 agentes, um módulo cada em `ferramentas/`:
   - cenário/casa (`casa_brasileira.py`);
   - interior + instalações (`banheiro_ep004.py`);
   - aparelho com modo externo e modo corte (`chuveiro_compacto_3d.py`);
   - água + sons sintéticos (`agua_3d.py`, `sfx_sintetico.py`).
   Reaproveite e estenda esses módulos quando servirem.
3. Você escreve:
   - `comum_vN.py`, com `mundo()` que junta tudo, `nova_cena`, câmera, `corte_camera` e `tp()` por palavra;
   - o despachante `cenas_3d.py`.
   Teste 1 quadro.
4. Cenas com 4 agentes, um `cenas_vN_<grupo>.py` cada, e um brief comum em `build/brief_vN_cenas.md`. Plano reaproveitado por outra cena vira função exportada.
5. Rascunho em 4 filas de Blender em paralelo, uma cena por processo (o handler do `agua_3d` quebra com várias cenas no mesmo processo).

**Voz.**
- Se a voz final for do ElevenLabs, gere ANTES de animar: o usuário escolheu "Mário - Excited, Constant and Cheerful" com a tag `[excited]`, numa tomada contínua.
- Importe com `ferramentas/importar_voz.py`, que alinha as palavras, corta por segmento e grava "duracao".
- Senão, use o Kokoro como guia com `ferramentas/aparar_narracao.py`, para pausas de ~0,3 s.

**Montagem.**
- `episodio.json` aceita:
  - `sem_titulo`;
  - `legenda_estilo: "frases"`, com `legenda_y` ou `legenda_y_tempos` por segmento;
  - `marca_canto`;
  - `textos_tela` (com `de`/`ate`).
- `audio/sfx.wav` é mixado sob a voz.

**Render final.** 1080×1920 leva ~7–11 s/quadro na RX 6600. 4 processos dão ~1,3–1,5x, porque a GPU é o gargalo.

**Pontos a melhorar no próximo:**
- jato rígido perto dos furos;
- cano translúcido sem a cor do PVC;
- céu esbranquiçado;
- legenda sobre o rosto do boneco;
- toalha/objetos fora do caminho da câmera.
