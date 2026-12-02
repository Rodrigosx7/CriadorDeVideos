# Cartum 3D — práticas para o Na Prática

Material de consulta em `recursos/formato-cartum-3d/`. Leia esta referência ao fazer o plano de cenas e a revisão. Aplique as práticas abaixo ao modelo escolhido. Quando o usuário pedir a aparência de Cartum 3D, proponha **personagens 2D desenhados em cenário e mecanismo 3D**, como direção visual do modelo `bonecos`. Use o Blender já instalado e aproveite o pipeline de render, áudio e montagem do projeto. Prepare um quadro com essa aparência para a pausa visual.

## Planejamento e aprovação

- Na primeira fala, mostre o aparelho em uso e explique cedo o efeito que a pessoa percebe. A pergunta que fica em aberto pode ser o caminho até a peça que explica o efeito. Exemplo do EP010: o ar-condicionado retira calor do quarto. A revelação é como esse calor atravessa a parede.
- No roteiro ou no plano existente, associe cada plano a uma frase ou palavra, à peça que precisa ficar visível, à ação e ao efeito sonoro decisivo. Use a estimativa de duração no esboço e alinhe pelo áudio real na produção com `quadro_da_palavra`. A ação começa na palavra que a anuncia e a reação vem depois do efeito.
- Numere os quadros da folha de aprovação e coloque um nome ou trecho da fala por quadro. Isso permite pedir mudanças por cena. Use os 3–4 quadros-chave da pausa existente. Inclua um recorte curto com movimento se um giro, corte, rebobinar ou troca de estado for impossível de julgar numa imagem.
- Ao revisar a voz aprovada, preserve a tomada para reutilização. Em revisões pontuais, alinhe e renderize apenas o trecho afetado se o timbre, a transição e os tempos do restante continuarem adequados. Confira por escuta o gancho, os termos técnicos, os números e a emenda. Se uma pronúncia exigir grafia fonética, documente a forma falada e preserve a grafia correta na legenda e no roteiro.

## Enquadramento, materiais e movimento

- Em 9:16, priorize a peça e a reação em profundidades diferentes quando lado a lado ficarem apertadas. Enquadre a ação principal e o rosto fora da faixa da legenda. Use a zona segura de `quadros.md` e confira o quadro com os textos reais sobrepostos.
- Em cortes e vistas explodidas, confira se painel, tampa, filtro ou mão deixam à vista a peça citada. Mire num ponto da peça que muda de posição. Em vistas altas ou atravessando uma parede, confira o trajeto completo da câmera e abra o forro ou a parede apenas no enquadramento necessário.
- Use luz motivada pelo ambiente, reflexos suaves nos metais e desfoque de fundo moderado. Mantenha nítidos o contato e as peças que explicam a causa. Confira superfícies quase coincidentes, brilhos estourados, objetos atravessando o cenário e fluxos que parecem inverter de direção.
- Se usar personagens 2D no mundo 3D, desenhe poses e vistas próprias para os ângulos necessários, use detalhe suficiente para closes e confira a ordem entre braços, objeto segurado e corpo. Ofereça uma vista de costas quando a câmera passar atrás. Preserve a geometria e a escala do aparelho.
- Em animações distribuídas por processos, faça o estado depender do tempo ou de keyframes, inclusive partículas, letreiros e visibilidade. Confira que um quadro renderizado isoladamente bate com o mesmo quadro na sequência.
- Para rebobinar, retome o mesmo enquadramento para deixar a causa e a correção comparáveis. Uma pausa curta de voz com efeito reverso é uma opção no plano aprovado. Use o acabamento e os sons já autorizados no projeto.

## Revisão final

Amostre início, meio e fim dos planos críticos, com legendas e etiquetas já aplicadas. Veja uma sequência curta se o problema for movimento ou oclusão. Na folha final, confira se é possível identificar a peça na hora em que a fala a cita e se a pergunta do início recebe uma resposta visual. Anote no checklist o que foi checado no desktop e o que depende de reprodução no celular.

## Exemplos locais para consulta

- [LEIA-ME do formato](../../../../recursos/formato-cartum-3d/LEIA-ME.md) — iluminação, sincronização por palavra, continuidade da voz e capturas por plano.
- [Jarro, vídeo final](../../../../recursos/formato-cartum-3d/out/videos/jarro/final.mp4) — metal, corte e profundidade em um cenário contínuo.
- [Vendedor de Minutos, índice de planos](../../../../recursos/formato-cartum-3d/out/videos/vendedor-de-minutos/planos.json) — cenas e tempos para orientar a revisão.
- [Aprendizados do material](../../../../recursos/formato-cartum-3d/canal/aprendizados-da-maquina.md) — problemas de sobreposição, enquadramento e continuidade.
- [Licença do painel](../../../../recursos/formato-cartum-3d/painel/LICENCA-DA-MAQUINA.md) — o painel adaptado e os componentes cobertos por essa licença são para uso pessoal. As práticas acima foram reescritas para a `criar-video`. Use código e arte originais ou de licença conhecida, e registre qualquer recurso de terceiros antes de incorporar a um episódio.
## Reaproveitamento na produção

- **Catálogo de peças e cenários.** Use o [catálogo Cartum 3D](../../../../recursos/formato-cartum-3d/referencias/catalogo.json) como referência para inventariar os recursos próprios que apareceram de fato. Registre nome, arquivo de origem, instante representativo e onde usar. Para escolher um recurso, abra a miniatura e confira suas dimensões e interfaces antes de reaproveitar. Guarde os quadros de consulta em `build/`.
- **Biblioteca por função.** Nos episódios maiores, organize o código em cenário, aparelho, personagem, câmera e efeitos. Monte o plano chamando essas peças. Use um módulo comum para luz e câmera e passe o instante ou quadro às funções de animação. Teste a peça isolada e depois com o restante do mundo.
- **Folha dirigida pela fala.** Quando o QC automático escolher instantes que não pegam a ação, use o utilitário próprio `ferramentas/folha_revisao.py`. Passe segundos separados por espaços, por exemplo `python ferramentas/folha_revisao.py exportacoes/ep010_ar_condicionado.mp4 episodios/ep010-ar-condicionado/build/folha-abertura.png 0 3.5 12.5 18`. Para revisar um erro, indique número do quadro, instante, o que deve aparecer e a mudança pedida.
- **Som por ação.** Marque no roteiro o instante da causa (clique, contato, início da rotação) e o instante do efeito (jato, impacto ou parada). Registre efeitos no `episodio.json` e gere `audio/sfx.wav` pelo fluxo do projeto. Mantenha voz, efeitos e trilha disponíveis em separado para acertar a mixagem sem refazer o render.
- **Capa coerente com o vídeo.** Escolha um quadro em que o aparelho, a peça-chave e a reação se leiam juntos. Use o quadro para descrever a composição no prompt da capa. O título pode repetir a pergunta do gancho, e a legenda pode adiantar o fenômeno sem entregar a revelação.
- **Ritmo medido.** Use os tempos reais da voz para estimar tanto a duração do plano quanto o custo de render. Ao ajustar o ritmo, confira uma transição curta em vídeo e compare com o quadro isolado. Antes de renderizar a fila completa, confira uma amostra no tamanho final para pegar textura borrada, ruído, z-fighting e cortes de câmera ruins.

[Auditoria original do acervo Cartum 3D](auditoria-cartum-3d.md).
