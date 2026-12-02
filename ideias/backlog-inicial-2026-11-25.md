# Backlog inicial de episódios (25/11/2026)

As pautas atuais ficam no [backlog do Na Prática](backlog.md).

Dificuldade = esforço de produção com o pipeline atual (animação procedural em Python + FFmpeg).
**Baixa:** reaproveita peças já desenhadas ou é diagrama 2D simples. **Média:** novo desenho 2D com movimento. **Alta:** precisa de 3D, vista explodida detalhada ou filmagem.

| # | Episódio | Gancho (≤ 2 s) | Recurso visual principal | Dificuldade | Onde você contribui |
|---|---|---|---|---|---|
| 1 | Por que o ventilador de teto precisa de capacitor? | "Tira esse capacitor e o ventilador só zumbe. Não gira." | Reaproveita o corte do EP001: 1 fase pulsa (campo não gira) → capacitor defasa a 2ª bobina → campo gira | **Baixa** | Teste real: ventilador com capacitor ruim |
| 2 | Como o DR percebe um choque antes de você sentir? | "Esse botão de teste simula você levando um choque." | Toroide com fase e neutro passando por dentro; correntes iguais se anulam; fuga = sobra → bobina dispara | Média | Quadro de casa, norma, experiência de eletricista |
| 3 | Por que o disjuntor desarma? (2 jeitos diferentes) | "Esse disjuntor tem dois gatilhos. Um é lento, outro é instantâneo." | Corte do disjuntor: bimetal curvando (sobrecarga) × bobina puxando o pino (curto) | Média | Disjuntor aberto real para foto |
| 4 | Como o teclado sabe qual tecla você apertou? | "Seu teclado não tem um fio para cada tecla." | Matriz de linhas e colunas sendo varrida; ponto acende no cruzamento | **Baixa** | Teclado mecânico desmontado |
| 5 | Como um heat pipe tira o calor do processador sem bomba? | "Esse tubo de cobre não tem nada se mexendo dentro. E leva o calor embora." | Corte do tubo: líquido evapora na CPU, vapor viaja, condensa no dissipador, volta pelo pavio | Média | Cooler de PC real |
| 6 | Por que o carregador de celular ficou tão pequeno? | "Esse carregador antigo e esse novo fazem a mesma coisa. Um pesa 5 vezes mais." | Transformador grande 60 Hz × fonte chaveada em alta frequência (núcleo encolhe) | Média | Abrir dois carregadores |
| 7 | Como o micro-ondas esquenta a comida por dentro? | "O prato gira por um motivo que pouca gente sabe." | Ondas estacionárias com pontos quentes/frios; molécula de água girando | Média | Teste do chocolate no micro-ondas |
| 8 | Como a geladeira joga o calor para fora? | "Encosta a mão atrás da geladeira: aquele calor veio de dentro dela." | Ciclo: compressor → condensador → expansão → evaporador, com cores de temperatura | Média | Medição com termômetro |
| 9 | Como o SSD guarda um bit sem energia? | "Desliga da tomada e o arquivo continua aqui. Onde ele fica?" | Transistor de porta flutuante: elétrons presos atrás de isolante | Alta | Hardware |
| 10 | Como o alternador do carro gera energia? | "O motor do carro também é uma usina." | Rotor com eletroímã girando dentro de 3 bobinas → 3 fases → ponte retificadora | Média (reaproveita EP001 ao contrário) | Elétrica automotiva |

## Os 3 próximos (depois do piloto)
1. **Capacitor do ventilador (#1).** É continuação natural do EP001 (o público acabou de aprender "campo girante") e quase tudo já está desenhado. Produção mais barata da lista e problema que muita gente já viu em casa.
2. **DR (#2).** Apelo alto (segurança, "salva vidas"), mecanismo simples de mostrar (somatório de correntes) e é onde seu conhecimento de elétrica faz diferença. Antes de gravar, confirmar o limiar de 30 mA e a exigência na NBR 5410 (⚠️ pendente).
3. **Teclado (#4).** Puxa o público de tecnologia/hardware, diagrama 2D trivial, e alterna o tema para a série não ficar só de elétrica.

## Um teste para o vídeo seguinte
**Mudar só o gancho visual:** no EP002, abrir com o **defeito acontecendo** (ventilador só zumbindo, parado) em vez de uma pergunta sobre o mecanismo funcionando. Todo o resto mantém o padrão do EP001 (duração, estilo, legendas, horário).

**Sinal observado:** a fatia de quem **passa dos primeiros segundos**:
- YouTube Shorts: "Visualizado × deslizado" (viewed vs. swiped away)
- TikTok: retenção no segundo 2–3 na curva de retenção
- Instagram: taxa de pulo (skip rate) nos insights do Reels

**Regra de decisão:** compare com o EP001 na mesma plataforma, 48 h depois da publicação. Se a taxa de permanência subir **5 pontos percentuais ou mais** em pelo menos 2 das 3 plataformas, o "defeito na abertura" vira padrão. Senão, volte para a pergunta. Com poucos vídeos, a comparação é indicativa, não estatística; repita o teste antes de virar regra.

O teste usava o [modelo de métricas da primeira fase](modelo-metricas-2026-11-25.md). Os resultados do Na Prática ficam em [resultados.md](resultados.md).
