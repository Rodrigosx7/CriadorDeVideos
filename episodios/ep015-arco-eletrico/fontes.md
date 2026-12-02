# Fontes — EP015 Arco elétrico

Junção de build/pesquisa-funcionamento.md (F#) e build/pesquisa-numeros.md (N). Só ✅ / ✅2 entram no roteiro.

## Afirmações usadas no roteiro
| Ref | Afirmação | Fonte | ✅ |
|---|---|---|---|
| A | Ar é isolante, quase sem elétrons livres; rompe com ~3 kV/mm (ar seco, pressão normal) | Tipler p.467; Wikipedia Electrical breakdown (F1, F2) | ✅ |
| B | Ao abrir contato: área diminui, último ponto derrete, ponte de metal fundido explode, folga cheia de íons e ar ~5.000 K (≈4.700 °C), arco se forma | TE Connectivity, contact arc phenomenon (F seção plugue) | ✅ |
| C | Avalanche de Townsend: elétron acelerado ioniza molécula, cascata | Wikipedia Electrical breakdown/Townsend (F3) | ✅2 |
| D | Canal vira plasma (gás ionizado, conduz); emite luz e som | Wikipedia Electric arc, Plasma (F7, F8, F16, F18) | ✅2 |
| E | Raio: ar ~28.000 °C, 5× superfície do Sol; trovão = onda de choque do ar aquecido | NWS what_is_lightning (F24, F25) | ✅ |
| F | Arco depois de aberto tem queda de tensão baixa; solda ~20 V e ~100–150 A (E6013 3,2 mm) | Wikipedia Arc welding; Lincoln Fleetweld 37 (F12, N) | ✅/✅2 |
| G | Arco de solda ~6.000 °C (dado de TIG, Jeffus via Hypertextbook) ≈ superfície do Sol ~5.500 °C | Jeffus p.48; NASA/JPL (N) | ✅ |
| H | Solda: encosta e afasta o eletrodo para abrir o arco; revestimento queima e gera gás que protege a poça | Wikipedia SMAW, resumo Lincoln (F seção solda) | ✅2 |
| I | Arco emite luz intensa e UV (máscara: ⚠️ só distribuidor/Wikipedia Arc eye) | Wikipedia Electric arc (OSHA) (F16) | ✅2 |
| J | Arc flash > 19.400 °C | OSHA Flash Hazards (N) | ✅ |

## Pesquisa completa

# EP015 — Pesquisa ① Funcionamento e peças (arco elétrico)

Data da pesquisa: 29/11/2026. Legenda: ✅ conferido em fonte aberta e lida agora; ✅2 conferido só em fonte secundária (enciclopédia/whitepaper que cita livro-texto; o livro em si NÃO foi aberto); ⚠️ só blog/patente/resumo de busca/conhecimento geral, não usar como afirmação sem checar.

Observação honesta: os sites da Lincoln Electric e da ESAB devolveram 403 (bloqueio), então **não há citação direta de fabricante de solda**. A parte de solda usa a Wikipedia (que cita Lincoln *Procedure Handbook of Arc Welding*, Cary & Helzer) e um resumo de busca de manual Lincoln (não aberto por inteiro). As páginas da Wikipedia serviram de "ponte" para os livros citados; ver seção 8.

## 1. Mecanismo: do ar isolante ao plasma (sequência causa→efeito)

| # | Afirmação (candidata ao vídeo) | Fonte / item | Status |
|---|---|---|---|
| 1 | Ar é isolante, mas não perfeito: sempre há alguns elétrons livres (radiação natural, fotoionização) | Wikipedia, *Electrical breakdown* (cita Ray, *An Introduction to High Voltage Engineering*, 2013) | ✅2 |
| 2 | O ar começa a "quebrar" com campo da ordem de 3 MV/m (= 3 kV/mm, ≈ 30 kV/cm) | Wikipedia, *Electrical breakdown* (cita Hong, *The Physics Factbook*, 2000); Wikipedia, *Electric arc* (Lowke 1992, *J. Phys. D*, ~30 kV/cm) | ✅2 (valor de referência; varia com umidade, forma do eletrodo e pressão. Dizer "da ordem de") |
| 3 | O campo acelera os elétrons livres; ao baterem em moléculas arrancam outros elétrons (ionização por impacto); os novos elétrons repetem o processo: reação em cadeia = **avalanche de Townsend** | Wikipedia, *Electrical breakdown* e *Paschen's law* (cita Townsend 1910 *The Theory of Ionization of Gases by Collision*; Townsend 1915 *Electricity in Gases*; Lieberman & Lichtenberg 2005; Wadhwa 2007) | ✅2 |
| 4 | Íons positivos que batem no cátodo liberam elétrons secundários, ajudando a sustentar a descarga (coeficiente γ). Condição: αd = ln(1+1/γ) | Wikipedia, *Paschen's law* (a página tem etiqueta de "exatidão disputada" na equação: não falar a fórmula no vídeo) | ✅2 (conceito) |
| 5 | Lei de Paschen: a tensão de ruptura depende do produto pressão × distância; mínimo no ar ≈ 327 V com ≈ 7,5 µm (1 atm). Em gaps grandes a lei falha (usa-se o critério de Meek/streamer) | Wikipedia, *Paschen's law* (Paschen 1889, *Annalen der Physik* 273(5); Meek 1940, *Phys. Rev.* 57) | ✅2. Curiosidade, não corpo do roteiro |
| 6 | Em ar à pressão normal e distâncias de centímetros, a ruptura vira streamer/líder (canal fino), não Townsend "puro" | Resumo de busca de arXiv 2007.08184 (https://arxiv.org/pdf/2007.08184, não lido) | ⚠️. Para o vídeo: "uma avalanche que vira um canal condutor" |
| 7 | Quando o canal atravessa a folga, aquece por efeito Joule e o gás ionizado vira **plasma térmico** | Wikipedia, *Electric arc* (refs: Howatson 1965 *An Introduction to Gas Discharges*; Mehta 2005 *Principles of Electronics*; OSHA *Electric-Arc Flash Hazards*) | ✅2 |
| 8 | Plasma = gás com grau apreciável de ionização, cheio de íons e elétrons livres | Wikipedia, *Plasma (physics)* (cita Chen 1984; Piel 2010) | ✅2 |
| 9 | O arco pode nascer de uma descarga luminescente (glow) quando a corrente aumenta, ou quando eletrodos se tocam e se afastam | Wikipedia, *Electric arc* | ✅2 |

## 2. Por que o arco se sustenta

| # | Afirmação | Fonte / item | Status |
|---|---|---|---|
| 10 | Depois de formado, o arco depende da **emissão termiônica** (e de campo) de elétrons no cátodo, concentrada num ponto quente de densidade de corrente altíssima | Wikipedia, *Electric arc* (Howatson 1965). Busca: solda TIG, spot catódico ~100 A/mm² (aliah.ac.in e ualberta Mendez 2001, não abertos) | ✅2 (detalhes de solda ⚠️) |
| 11 | No arco, aumentar a corrente **diminui** a tensão sobre ele: "resistência negativa". Precisa de um elemento estabilizador (lastro/resistor/indutor), senão a corrente dispara | Wikipedia, *Electric arc*: a frase **não tem citação** e a página tem etiqueta "needs more citations" | ⚠️ conceito clássico, mas **sem livro-texto conferido**. Buscar Howatson ou Cobine, *Gaseous Conductors*. No vídeo, usar só "uma vez aberto o caminho, conduz cada vez melhor; sem limite, a corrente cresce" |
| 12 | A queda de tensão do arco é baixa (cátodo e ânodo: poucos volts cada), bem menor que na descarga luminescente | Wikipedia, *Electric arc* (Howatson) | ✅2 |
| 13 | Temperatura do arco no ar: da ordem de 3.500 K a 19.600 K conforme meio e corrente; derrete/vaporiza a maioria dos materiais | Wikipedia, *Electric arc* (cita OSHA). Estudo de arco TIG 100 A: ~11.000 K perto do cátodo, ~8.000 K perto do ânodo (core.ac.uk/download/357578287.pdf, só resumo de busca) | ✅2 / ⚠️ |
| 14 | Em AC o arco se apaga a cada passagem por zero da corrente e pode reacender; em DC não há zero, então o arco é mais difícil de apagar | TE Connectivity, "Fenômeno de arco de contato" (lido); Wikipedia, *Contactor* | ✅ (TE) / ✅2 |
| 15 | Relé de 120 V AC costuma ter classificação DC bem menor (28 a 30 V DC): um arco DC de 110 V não se extingue | TE Connectivity, mesma página | ✅ (fabricante de componentes) |

## 3. Cor, luz e som

| # | Afirmação | Fonte | Status |
|---|---|---|---|
| 16 | O arco emite luz visível (branca a azulada), além de UV e raios X | Wikipedia, *Electric arc* (OSHA) | ✅2 |
| 17 | Como o ar ionizado emite luz: átomos/íons excitados voltam ao estado base e emitem fótons; a cor depende do gás e do metal vaporizado | Nenhuma fonte lida (a Wikipedia *Plasma (physics)* não explica a emissão) | ⚠️ conhecimento geral. **Pendente**. No vídeo: "o ar superaquecido brilha" até achar fonte |
| 18 | Som: ao ionizar, o arco produz energia acústica intensa; no raio, o ar aquecido expande e gera onda de choque (trovão) | Wikipedia, *Electric arc* (OSHA) para o arco ✅2; NWS para o trovão (item 25) ✅ | ✅ / ✅2 |

## 4. Raio (NOAA / NWS / Wikipedia)

| # | Afirmação | Fonte | Status |
|---|---|---|---|
| 19 | Separação de cargas: correntes ascendentes levam gotículas a 35.000–70.000 pés; colisões entre graupel, gelo e gotículas deixam a base da nuvem negativa e o topo positivo | NOAA JetStream, "How lightning is created": https://www.noaa.gov/jetstream/lightning/how-lightning-is-created | ✅ |
| 20 | Líder escalonado: canal fraco, invisível, de carga negativa, desce em passos rápidos. Passo típico ~50 m; ~200.000 mph (≈ 320.000 km/h) | NWS: https://www.weather.gov/safety/lightning-science-negative-charged-flash | ✅ |
| 21 | O líder carrega cerca de 5 coulombs de carga negativa ao se aproximar do solo | NWS: https://www.weather.gov/mlb/what_is_lightning | ✅ |
| 22 | Perto do solo, cargas positivas de objetos enviam um canal ascendente (streamer); quando se encontram, o canal se completa | NOAA JetStream (mesma do item 19) | ✅ |
| 23 | A descarga de retorno sobe pelo canal a ~200 milhões de mph; pico típico ~30.000 A, podendo chegar a 300.000 A | NWS (negative-charged flash) para a velocidade; NWS (what_is_lightning) para a corrente | ✅ |
| 24 | O ar em volta do canal chega a ~50.000 °F (≈ 28.000 °C), "5 vezes a superfície do Sol" | NWS, what_is_lightning. Outra fonte: ~30.000 K de pico (Wikipedia *Thunder*, cita Rakov & Uman 2007 e Cooray 2003) | ✅ / ✅2 (dizer "~30.000 °C") |
| 25 | Trovão = onda de choque acústica causada pelo calor extremo: o ar expande mais rápido que o som | NWS, what_is_lightning ✅; Wikipedia *Thunder* ✅2 (165–180 dB perto da fonte; ~3 s por km para estimar a distância) | ✅ |
| 26 | Descargas seguintes seguem o mesmo canal, por isso o raio "pisca" | NOAA JetStream (mesma do item 19) | ✅ |
| 27 | ~75–80% dos raios ocorrem dentro da nuvem | NOAA JetStream | ✅ |
| 28 | A NOAA admite que o mecanismo exato de início do raio ainda não foi verificado | Resumo de busca do portal noaa.gov; não confirmei em página aberta | ⚠️ (evitar "sabemos exatamente como") |

## 5. Exemplos do dia a dia: peças e sequência causa→efeito

### 5.1 Faísca ao puxar o plugue da tomada
**Peças (nomes de conhecimento geral):** pinos do plugue, contatos (molas) da tomada, fiação, carga (aparelho), rede 127/220 V.
**Sequência:**
1. O aparelho ligado puxa corrente pelos contatos.
2. Ao puxar, a área de contato diminui até um último ponto; a densidade de corrente ali dispara e aquece por I²R; o ponto derrete e forma uma ponte de metal fundido. ✅ TE Connectivity (abertura de contatos)
3. A ponte explode, enchendo a folga de íons metálicos e ar superaquecido (~5.000 K ou mais). ✅ TE
4. Se a tensão basta, o arco se forma. Limiar: prata fina precisa de ~12 V (abaixo disso não há arco). ✅ TE
5. A indutância da carga e da fiação ajuda a manter a corrente e a gerar arco quando se puxa sob carga. ⚠️ **só patentes** (US 8,472,152 e US 7,952,840, resumo de busca, não lidas por inteiro)
6. Patente cita avalanche de Townsend com arcos de vários milímetros na tensão da rede e plugue de 3 pinos removido em até 6 ms. ⚠️ **só patente**. Não usar o "6 ms".
Aparelho de baixa corrente faz faísca fraca: ⚠️ conhecimento geral.

### 5.2 Interruptor / contator
**Peças (Wikipedia *Contactor*):** contato fixo e contato móvel, bobina (eletroímã), mola, câmara de extinção (arc chute), bobina de sopro magnético (em DC), contatos bifurcados.
**Sequência:**
1. Os contatos se separam sob corrente: o arco de abertura ("break arc") é o mais danoso; o arco de fechamento ("make arc") ocorre ao fechar. ✅2
2. O calor erode o metal e pode gerar ozônio e monóxido de carbono. ✅2
3. Vida elétrica dos contatos: 10.000 a 100.000 manobras com carga, contra mais de 20 milhões mecânicas. ✅2 (página com etiqueta "needs more citations"; cita Holm 1958 *Elektrische Kontakte*)
4. Soluções: abertura rápida com mecanismo de ponto de virada; sopro magnético estica o arco (exemplo: de 600 A para 1.500 A de capacidade de ruptura); câmaras de extinção; no AC o arco morre no zero da corrente; vácuo ou gás inerte em média tensão. ✅2

### 5.3 Solda a eletrodo revestido (SMAW)
**Peças (Wikipedia *SMAW*, que cita Lincoln *Procedure Handbook of Arc Welding* 1994, Cary & Helzer 2005, Jeffus 1999; mais resumo de manual Lincoln):**
- Máquina (fonte de corrente constante: transformador, retificador/inversor ou gerador): mantém o calor estável quando o comprimento do arco varia. ✅2
- Porta-eletrodo (isolado, "stinger"): segura o eletrodo e leva a corrente. ✅2
- Garra terra / garra de trabalho (*work clamp*; o termo "terra" é impreciso): fecha o circuito na peça, com contato firme em metal limpo. ⚠️ resumo de busca de manual Lincoln, não aberto
- Cabos e eletrodo revestido (alma metálica + revestimento/fluxo). ✅2
- Tensão de saída ~17–45 V com correntes até 600 A. ✅2
**Sequência:**
1. Toca-se levemente o eletrodo na peça (curto) e se afasta um pouco: o arco abre. ✅2
2. Eletrodo e peça derretem e formam a poça. ✅2
3. O revestimento queima, libera gás que protege do ar e forma escória; também estabiliza o arco e pode adicionar desoxidantes e elementos de liga. ✅2 (e resumo de manual Lincoln)
4. Arco com comprimento próximo ao diâmetro do eletrodo. ⚠️ resumo de busca de manual Lincoln, não aberto
5. Polaridade: DC eletrodo negativo = mais penetração; eletrodo positivo = mais desgaste do eletrodo. ✅2 (pode ser omitido)
Temperatura do arco de solda: a Wikipedia *SMAW* não dá número; usar item 13 (faixa ampla, ⚠️).

### 5.4 Acendedor piezoelétrico (isqueiro de fogão/churrasco)
**Peças (Wikipedia *Piezo ignition*, cita APC International, *Piezoelectric Generators*):** botão/alavanca, mola, martelo, cristal piezoelétrico (PZT; também quartzo), fio/eletrodos, folga de faísca, gás.
**Sequência:**
1. Aperta o botão: a mola dispara o martelo. ✅2
2. O martelo bate no cristal; a deformação súbita gera alta tensão. ✅2
3. A tensão cruza a folga, ioniza o ar e a faísca acende o gás. ✅2
4. Sem bateria; uma faísca por acionamento; o cristal dura dezenas de milhares de acionamentos. ✅2
O valor da tensão (kV) **não consta** na fonte lida: pendente.

### 5.5 Vela de ignição
**Peças (Wikipedia *Spark plug*, cita Bosch *Automotive Handbook*, catálogos Champion/AC Delco e artigo NIST):** terminal, isolador de alumina (com nervuras para alongar o caminho e evitar fuga), eletrodo central (às vezes com resistor; ponta de cobre, níquel, irídio ou platina), eletrodo lateral (massa), carcaça metálica rosqueada, vedações, folga (gap).
**Sequência:**
1. A bobina ou magneto eleva a tensão até exceder a rigidez dielétrica do gás na folga. ✅2
2. O gás ioniza e fica condutor; a faísca atravessa. ✅2
3. Tensão típica 12.000–25.000 V (às vezes até 45.000 V); folga 0,6–1,8 mm. ✅2
4. O canal chega a ~60.000 K e expande rápido, causando o estalo; calor e pressão iniciam a reação e formam o "núcleo" de chama. ✅2 (trechos da página com "citation needed"; conferir o 60.000 K no artigo NIST antes de falar)

### 5.6 Raio
Peças do cenário: base negativa da nuvem, topo positivo, líder escalonado, streamers ascendentes (árvore, para-raios, prédio), canal, solo. Sequência nos itens 19 a 27. ✅

## 6. Referência cruzada
- Supressão de arco com capacitor + resistor em série (o resistor limita o surto de descarga): TE Connectivity ✅.
- Segurança: a fonte citada pela Wikipedia para temperatura, luz e som do arco é OSHA, "Electric-Arc Flash Hazards"; não abri o original.

## 7. Links
- NOAA JetStream: https://www.noaa.gov/jetstream/lightning/how-lightning-is-created
- NWS (líder, retorno): https://www.weather.gov/safety/lightning-science-negative-charged-flash
- NWS (temperatura, trovão, corrente, carga): https://www.weather.gov/mlb/what_is_lightning
- TE Connectivity, arco de contato: https://www.te.com/pt/products/relays-and-contactors/relays/intersection/contact-arc-phenomenon.html
- Wikipedia (ponte para os livros-texto): https://en.wikipedia.org/wiki/Electric_arc ; https://en.wikipedia.org/wiki/Electrical_breakdown ; https://en.wikipedia.org/wiki/Paschen%27s_law ; https://en.wikipedia.org/wiki/Shielded_metal_arc_welding ; https://en.wikipedia.org/wiki/Contactor ; https://en.wikipedia.org/wiki/Piezo_ignition ; https://en.wikipedia.org/wiki/Spark_plug ; https://en.wikipedia.org/wiki/Thunder ; https://en.wikipedia.org/wiki/Plasma_(physics)
- Lincoln Electric (só resumo de busca; abertura deu 403): https://www.lincolnelectric.com/en/welding-and-cutting-resource-center/welding-how-tos/stick-welding---creating-high-quality-stick-welds
- Patentes (só resumo de busca): https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/8472152 e https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/7952840

## 8. O que ficou de fora e por quê
- **Fonte direta de fabricante de solda (Lincoln/ESAB):** 403 ao abrir; só resumo de busca. Falta abrir o manual/PDF por outro caminho.
- **Livros-texto originais** (Howatson, Cobine, Lieberman & Lichtenberg, Rakov & Uman, Ray): citados via Wikipedia, não abertos; sem página/item.
- **Resistência negativa** com fonte forte: não achada.
- **Por que o ar brilha (cores por gás/metal):** sem fonte.
- **Tensão (kV) do acendedor piezoelétrico** e conferência NIST da vela: não achados.
- **Fonte em PT-BR (Newton C. Braga, WEG, Steck, normas ABNT):** não pesquisada nesta rodada.
- **Faísca em cargas resistivas vs. indutivas:** só patentes; falta fonte didática.
- **Corona, extinção em disjuntores, arc flash (segurança):** fora do foco ①.
- **`fontes.md` oficial:** não editado, por instrução; este arquivo é rascunho de pesquisa.

# EP015 — Arco elétrico: pesquisa ② NÚMEROS, MITOS E SEGURANÇA

Pesquisado em 29/11/2026. Legenda: ✅ fonte confiável (órgão oficial, norma, livro/universidade, fabricante) | ⚠️ só blog, fórum ou enciclopédia colaborativa; não usar como afirmação seca | ❓ fontes discordam.
Obs.: livros citados via Hypertextbook (projeto de alunos de Nova York) são fonte de segunda mão; o livro original não foi aberto. Onde digo "só resumo da busca", a página não foi lida por inteiro.

## 1. Números

| Afirmação possível no vídeo | Valor | Fonte (página/item/link) | Status |
|---|---|---|---|
| Rigidez dielétrica do ar (campo que "rasga" o ar) | ~3 kV/mm (= 3 MV/m = 3×10⁶ V/m), ar seco, pressão normal | Tipler, *College Physics* (Worth, 1987), p. 467 ("Emax = 3×10⁶ V/m"); Rigden, *Macmillan Encyclopedia of Physics* (1996), p. 353 (3 kV/mm), ambos via Hypertextbook https://hypertextbook.com/facts/2000/AliceHong.shtml . Tabela da Wikipedia https://en.wikipedia.org/wiki/Dielectric_strength (3 MV/m, sem condições) | ✅ como ordem de grandeza. Dizer "cerca de 3 mil volts por milímetro" |
| O valor muda com formato dos eletrodos, tipo de tensão e pressão | Hodgman & Lange, *Handbook of Chemistry and Physics*, 10ª ed. (1925), p. 547: 3,7 a 4,5 MV/m para 1 mm; ponta 3.720 V; esferas de 1 cm 4.560 V (contínua) e 4.400 V (alternada). Pressão: a rigidez sobe com a pressão (sem números) | Hypertextbook (Alice Hong); Wikipedia, Dielectric strength | ✅ (dado antigo, serve para mostrar que o número não é fixo) |
| Discrepância: outras páginas da Wikipedia dão ~1 kV/mm (Static electricity) e ~3 kV/mm (Electric arc, "30 kV/cm") | | https://en.wikipedia.org/wiki/Static_electricity ; https://en.wikipedia.org/wiki/Electric_arc | ❓ usar 3 kV/mm (livros-texto). Em vão de 1 m a média cai para ~3,4 kV/mm (Wikipedia, Paschen's law), onde Paschen deixa de valer |
| Mínimo de Paschen no ar | 327 V em vão de 7,5 µm a 1 atm (pd = 0,567 Torr·cm; campo ~43 MV/m naquele vão minúsculo) | Wikipedia, Paschen's law https://en.wikipedia.org/wiki/Paschen%27s_law (conferido). Original: F. Paschen, 1889 (não aberto) | ✅ valor consagrado, mas fonte consultada é enciclopédia |
| Por que a pressão muda a ruptura (Paschen) | O que conta é pressão × distância. Ar denso/vão longo: elétron colide muito, perde energia, exige campo maior. Ar rarefeito/vão curto: caminho livre longo, poucas colisões ionizantes, exige tensão maior. Caminho livre do elétron no ar a 1 atm ≈ 0,5 µm | Wikipedia, Paschen's law | ✅ conceito (curva em "U") |
| Temperatura do arco de solda | ~6.000 °C (≈11.000 °F) no arco de TIG; tungstênio funde a 3.400 °C e ferve a ~5.900 °C | Jeffus, *Welding Principles and Applications* (Thomson Delmar, 2002), p. 48; Cary & Helzer, *Modern Welding Technology* (Pearson, 1979), pp. 74–80 (~11.000 °F); via Hypertextbook https://hypertextbook.com/facts/2007/AnthonyHo.shtml | ✅ ordem de grandeza (segunda mão) |
| Outras faixas para o arco de solda | 10–20 mil °F (5.500–11.000 °C) conforme corrente (Francoeur, RIA, 2005); até 35.000 °F (~19.400 °C) (Miller, *TIG Handbook*, 2007); centro do arco GMAW > 8.000 K (J-STAGE, Japan Welding Society, só resumo da busca) https://www.jstage.jst.go.jp/article/qjjws/35/2/35_103s/_article | Hypertextbook; J-STAGE | ❓ varia com processo e ponto medido. No vídeo: "uns 6.000 °C ou mais" |
| Arco elétrico em geral, no ar | 3.500 K a 19.600 K | Wikipedia, Electric arc | ⚠️ |
| Temperatura da superfície do Sol (fotosfera) | ~5.500 °C (≈10.000 °F); 5.772 K de temperatura efetiva | NASA/JPL https://www.jpl.nasa.gov/nmp/st5/SCIENCE/sun.html ("only about 10,000 degrees F", conferido); NASA litografia solar https://www.nasa.gov/wp-content/uploads/2009/12/sun_lithograph.pdf (só resumo da busca); UCAR SciEd https://scied.ucar.edu/learning-zone/sun-space-weather/sun-photosphere | ✅ |
| Solda x Sol | O arco de solda (~6.000 °C) é parecido com a superfície do Sol (~5.500 °C), só que num ponto minúsculo | Cálculo a partir das duas linhas acima | ✅ derivado |
| Temperatura do raio | O ar ao redor do canal chega a ~50.000 °F (~27.800 °C), "5 vezes mais quente que a superfície do Sol" | NOAA/NWS https://weather.gov/safety/lightning-temperature (frase conferida); NOAA NSSL https://www.nssl.noaa.gov/education/svrwx101/lightning/ ("around 50,000 °F", sem razão) | ✅ NWS (nota do NWS: o raio em si "não tem temperatura"; é o ar aquecido). Em kelvin: ~28.100 K / 5.770 K ≈ 4,9× |
| Plasma do raio > 27.800 °C; ar do entorno ~30.000 °C | | Wikipedia, Lightning https://en.wikipedia.org/wiki/Lightning | ⚠️ confere com o NWS |
| Corrente do raio | ~30 kA (descarga de retorno negativa nuvem-solo); cada descarga dura ~60–70 µs; relâmpago completo, mediana 0,52 s | Wikipedia, Lightning | ⚠️ NSSL não quantifica |
| Velocidade da descarga de retorno do raio | ~100.000 km/s (≈ 1/3 da luz) | Wikipedia, Lightning | ⚠️ |
| Velocidade do som (para comparar com o raio e o trovão) | ~1/5 de milha por segundo (~320 m/s); luz ~1 milhão de vezes mais rápida | NOAA NSSL | ✅ |
| Energia do raio | média ~1 GJ (200 MJ a 7 GJ) | Wikipedia, Lightning | ⚠️ |
| Temperatura do arc flash (arco acidental) | > 35.000 °F (19.400 °C), "quase 4 vezes o calor da superfície do Sol" | OSHA, Flash Hazards https://www.osha.gov/electrical/flash-hazards (conferido) | ✅ (é o gás quente nos terminais do arco, não a temperatura no corpo da pessoa; Safety+Health Magazine diz "3 vezes") |
| Tensão do arco de solda em operação | ~20 V (eletrodo revestido, arco de comprimento normal); faixa 20–40 V conforme o comprimento do arco | Wikipedia, Arc welding https://en.wikipedia.org/wiki/Arc_welding ("about 20 volts", conferido); WA Open Textbook, *Welding Power* https://openwa.pressbooks.pub/welding1/chapter/wa5-1/ (20–40 V só no resumo da busca; página deu 403) | ✅ 20 V / ⚠️ faixa 20–40 V |
| Tensão em vazio da máquina de solda | "algumas dezenas de volts até ~120 V"; ~80 V em muitas máquinas | Wikipedia, Arc welding (120 V, conferido); 80 V só no resumo do WA Open Textbook | ✅ até 120 V / ⚠️ 80 V |
| Corrente de solda, eletrodo E6013 de 3,2 mm | ~100 a 150 A (Lincoln Fleetweld 37: 110–140 A em CA, 100–135 A em CC; Murex 6013D: 95–150 A em CA) | Lincoln Electric https://www.lincolnelectric.com/en/Products/fleetweld37_smaw ; https://www.lincolnelectric.com/en/products/murex6013d_smaw (só resumo da busca; páginas não abertas) | ✅ ordem de grandeza (fabricante). ~20 V × ~120 A ≈ 2–3 kW |
| Contraste: solda = tensão baixa e corrente ALTA; raio e faísca = tensão ALTA | | Derivado das linhas acima | ✅ derivado |
| Corrente no cátodo do arco | ~1 milhão de A/cm² | Wikipedia, Electric arc | ⚠️ |
| Tensão da vela de ignição | 15 a 35 kV segundo Lai (1999); os livros listados vão de 6 a 40 kV; sistemas modernos 20–40 kV | Hypertextbook (Denise Lai, 1999) https://hypertextbook.com/facts/1999/DeniseLai.shtml : Zitzewitz & Neff, *Physics* (1995), p. 482, até 35 kV; Kim, *World Book* (1987), p. 936, 15–20 kV; Halderman & Ellinger, *Automotive Engines* (1997), p. 40, 20–40 kV; Consoliver & Mitchell (1920), p. 60, ~6 kV | ❓ ✅ para "dezenas de milhares de volts (cerca de 20 a 40 mil)" |
| Bateria 12 V; a bobina eleva até a vela | 12 V → ~20–40 kV | Hypertextbook (Denise Lai) | ✅ |
| Tensão do isqueiro piezo | Fontes discordam muito: ~800 V (Wikipedia, Gas lighter), 2.000 V (demonstração da Idaho State University https://www.isu.edu/physics/outreach/physics-class-demos/electricity-and-magnetism/piezoelectric-sparker/ , só resumo da busca), 3.000 V (patente US3167687), 15–25 kV (blog Firgelli) | ver coluna | ❓ **Não usar número exato.** No vídeo: "milhares de volts" (coerente com ~3 kV/mm para faísca de 1 a 3 mm). Mecanismo ✅: martelinho com mola bate num cristal PZT (Wikipedia, Piezo ignition https://en.wikipedia.org/wiki/Piezo_ignition ) |
| Tamanho do vão da faísca (isqueiro e vela) | Não achei milímetros precisos. Lai diz só que depende do vão, compressão, rotação e eletrodos | Hypertextbook (Denise Lai) | ❓ pendente |
| Choque estático (maçaneta): tensão no corpo | tipicamente 1 a 10 kV, até 20–25 kV em condição ótima; limite ~35–40 kV por descarga corona. Abaixo de ~3 kV em geral não se sente | Wikipedia, Static electricity (cita normas IEC) ; AccuWeather ("4.000 a 35.000 V") https://www.accuweather.com/en/weather-news/how-to-avoid-getting-shocked-by-static-electricity-during-winter/70003963 | ⚠️ (modelo de corpo humano da norma IEC 61000-4-2 não aberto) |
| Umidade e estática | andar 6 m em vinil: 12 kV a 15% de umidade relativa; só 1,5 kV a 80% | Wikipedia, Static electricity | ⚠️ |
| Energia da descarga estática | corpo ≈ 100 pF, 4–35 kV, descarga em < 1 µs; até ~60 mJ a 20 kV. IEC 60065: limite de 350 mJ em produtos de consumo; IEC 479-2: acima de 5.000 mJ é risco direto | Wikipedia, Static electricity | ⚠️ |
| UV que causa "olho de soldador" | UVB e UVC; sintomas 6–12 h depois; duram 1–3 dias (cura em 24–72 h) | Wikipedia, Arc eye https://en.wikipedia.org/wiki/Arc_eye ; NHS 111 Wales https://111.wales.nhs.uk/pdfs/arc.pdf (só resumo da busca); NIOSH (arquivado 2012) https://webarchive.library.unt.edu/web/20120924230413/http://www.cdc.gov/niosh/topics/eye | ⚠️ Wikipedia / ✅ NIOSH só confirma que a queimadura UV é rotineira em soldadores, ajudantes e vizinhos |
| Número de sombra do filtro da máscara | de 4 (corte a plasma) a 11 (eletrodo revestido a 250 A), segundo guia da OSHA | Só via MSC Direct (distribuidor), não abri a tabela original OSHA / ANSI Z49.1 / Z87.1 | ⚠️ |
| Limiar de dano UV na córnea | 0,12 J/m² (Dublin Institute of Technology, 2010) vs 50 J/m² (EUA, 1975) | Wikipedia, Arc eye | ❓ valores discordantes, não usar |

## 2. Mitos e curiosidades

| Tema | O que apurei | Fonte | Status |
|---|---|---|---|
| "O ar é isolante; como conduz?" | O ar isola até o campo passar de ~3 kV/mm. Aí elétrons livres aceleram, colidem e ionizam moléculas em cascata (avalanche) e o gás vira plasma condutor. Depois que o arco abre, a queda de tensão é de poucos volts e a corrente é alta (arco x descarga luminescente) | Wikipedia, Dielectric strength / Paschen's law / Electric arc | ✅ conceito (fontes enciclopédicas) |
| Faísca x arco | Faísca é momentânea (o raio é faísca, pulso breve); arco é contínuo, com baixa queda de tensão e alta densidade de corrente | Wikipedia, Electric arc | ⚠️ |
| Por que tirar o plugue faz faísca e ligar quase não | Desligando carga indutiva (motor, transformador, fonte), a corrente não vai a zero na hora e gera tensão alta entre os contatos que se afastam, abrindo arco transitório. Ligando, o ar não conduz antes do contato e o arco só nasce quando os contatos quase se tocam, vindo de corrente zero. Em CA o arco apaga no cruzamento por zero; em CC é bem mais difícil apagar | Wikipedia, Electric arc ("Arcing when inductive loads are switched off"); kickback também em Physics Girl (PBS) https://www.pbs.org/video/why-outlets-spark-when-unplugging-emf-inductors-owtdhx | ✅ mecanismo geral / ⚠️ detalhe de plugue só em fórum e vídeo. Ligar também pode faiscar por "quique" dos contatos (⚠️ só fórum) |
| Por que umidade "pouco" muda a ruptura do ar | Para o ar, a rigidez sobe levemente com a umidade absoluta e cai com a relativa (efeito pequeno, sem números). O grande efeito da umidade é na estática: ar úmido deixa a carga escoar, então você não acumula milhares de volts (12 kV a 15% UR vs 1,5 kV a 80% UR) | Wikipedia, Dielectric strength; Wikipedia, Static electricity | ⚠️ só qualitativo |
| Choque na maçaneta | O corpo acumula carga por atrito (sapato no carpete) a milhares de volts; a faísca de ~1–3 mm salta quando o campo na ponta do dedo passa de ~3 kV/mm. Energia de poucos a dezenas de mJ, duração < 1 µs, por isso é só um susto | Wikipedia, Static electricity | ⚠️ |
| Inverno seco dá mais choque | Ar seco isola mais, a carga acumula e a tensão sobe antes de saltar; recomenda-se 40–50% de umidade | AccuWeather (link acima); ANSI Blog https://blog.ansi.org/ansi/preventing-electrostatic-discharge-esd/ | ⚠️ blogs |
| "O arco de solda é quente como o Sol" | Verdade como ordem de grandeza (~6.000 °C vs 5.500 °C). O raio é ~5× mais quente que a superfície do Sol (NWS) | seção 1 | ✅ |

## 3. Segurança

| Afirmação | Fonte | Status |
|---|---|---|
| Arc flash: > 35.000 °F (19.400 °C); a maioria das queimaduras vem de roupa inflamável pegando fogo, não do arco em si | OSHA, Flash Hazards https://www.osha.gov/electrical/flash-hazards | ✅ (conferido) |
| NFPA 70E: padrão de práticas seguras de trabalho elétrico, criado a pedido da OSHA | OSHA (mesma página); OSHA 4472/4474/4475 https://osha.gov/sites/default/files/publications/OSHA4472.pdf | ✅ |
| Arc flash pode causar queimaduras graves, perda auditiva, cegueira, ossos quebrados e morte | Texas Dept. of Insurance https://agate.tdi.texas.gov/pubs/videoresource/fsarcflash.pdf | ⚠️ só resumo da busca |
| Queimadura de 2º grau a partir de 1,2 cal/cm² (= 5 J/cm²) | NR-10, Portaria MTE nº 737/2026 (nova redação), Anexo I, Glossário, "distância segura contra os efeitos do arco elétrico" https://www.normaslegais.com.br/legislacao/portaria-mte-737-2026.htm ; mesmo valor no NFPA 70E | ✅ (lido via site normaslegais, não no DOU) |
| NR-10 e arco elétrico (nova redação): vale com risco de arco mesmo sem entrar na zona controlada (10.2.3); identificação de perigos considera choque e arco (10.3.1 a); estudo de energia incidente no projeto (10.4.12); proteção coletiva contra arco (10.6.5); aviso de choque e arco nos painéis (10.7.7.1 b) | Portaria MTE nº 737, de 29/05/2026, publicada no DOU em 01/06/2026; vigência em 1 ano (Art. 5, ~jun/2027). Até lá vale a NR-10 de 2004 (Portaria 598), consolidada em 2019: https://www.gov.br/trabalho-e-emprego/pt-br/acesso-a-informacao/participacao-social/conselhos-e-orgaos-colegiados/comissao-tripartite-partitaria-permanente/arquivos/normas-regulamentadoras/nr-10-atualizada-2019-1.pdf (não aberta) | ✅ no vídeo dizer só "a NR-10 trata do risco de arco elétrico"; não citar número de item sem conferir a versão vigente |
| EPI contra arco por categoria (NR-10 nova, Anexo IV, baseado em NFPA 70E 2024): Cat. 1 ≥ 4 cal/cm²; Cat. 2 ≥ 8; Cat. 3 ≥ 25; Cat. 4 ≥ 40 | Portaria 737/2026, Anexo IV, Quadro III (mesma URL) | ✅ mas ainda não em vigor |
| Roupa no risco elétrico: sem materiais condutivos; considerar inflamabilidade | Portaria 737/2026, 10.7.8.1 e 10.11.3 | ✅ |
| Olho de soldador (fotoqueratite): UV; sintomas 6–12 h depois; cura em 1–3 dias; exposição repetida pode cicatrizar a córnea | Wikipedia, Arc eye; NIOSH arquivado (link acima); WorkSafe Victoria https://www.worksafe.vic.gov.au/controlling-exposure-ultraviolet-uv-radiation-when-welding (só título na busca) | ⚠️ / ✅ NIOSH só confirma ocorrência |
| UV do arco reflete em superfícies; quem está ao lado, sem olhar o arco, também se queima | MSC Direct (distribuidor) | ⚠️ |
| Capacete de solda filtra UV e escurece a luz; óculos de segurança por baixo | MSC Direct https://www.mscdirect.com/knowledge-center/articles/welders-flash-or-arc-eye-causes-symptoms-and-treatment | ⚠️ |
| Máquina de solda em vazio pode dar choque (até ~120 V) | Wikipedia, Arc welding | ⚠️ |
| Não mexer em tomada/quadro ligado; faísca de tomada pode virar arco | Sem fonte nesta rodada. **Pendente fonte ✅** (ex.: NBR 14136, Procobre, Inmetro) | ⚠️ |

## 4. O que ficou de fora / pendências

- Fonte primária de solda com amperagem e tensão por processo (MIG, TIG, eletrodo) e tabela de sombras (AWS, ANSI Z49.1, ANSI Z87.1, OSHA Eye and Face Selection Guide): não consegui abrir (403 ou só resumo).
- Livros originais (Tipler, Rigden, Hodgman & Lange, Jeffus, Cary & Helzer, Paschen 1889): só via Hypertextbook; páginas não conferidas.
- Tensão exata do isqueiro piezo e vão em mm da faísca do isqueiro e da vela: sem fonte boa.
- Tensão do raio (centenas de milhões de volts, popular): o NSSL não traz; sem fonte limpa. Corrente (30 kA), velocidade (1/3 c) e energia do raio só na Wikipedia.
- Umidade x ruptura do ar: sem número ✅, só afirmação qualitativa.
- Plugue x tomada: só explicação qualitativa (Wikipedia, fóruns, Physics Girl).
- NFPA 70E original (paga) e NBR 14136 não abertos. NR-10 integral (DOU) não aberta; usei resumo do site normaslegais.com.br da Portaria 737/2026 (conferir vigência).
- Medições de arc flash em cal/cm² por distância e pressão do arc blast (cobre vaporizando e se expandindo): não pesquisadas.
- Não pesquisados: "raio nunca cai duas vezes no mesmo lugar", cheiro de ozônio da faísca, som do arco.
