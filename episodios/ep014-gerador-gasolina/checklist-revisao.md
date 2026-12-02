# Checklist de revisão (copie para a pasta do episódio e marque)

## Lógica do mecanismo
- [x] A variante mostrada está identificada (tipo, polos, frequência, modelo) na tela, na fala ou no comentário fixado
- [x] Sentido de movimento coerente em TODAS as cenas (mesmo sentido de giro, mesmo lado de entrada/saída)
- [x] Causa aparece ANTES do efeito em cada corte
- [x] Nenhuma peça "impossível" (ex.: escovas em motor de indução, fios no rotor de gaiola)
- [x] Simplificações e exageros (câmera lenta, escala, escorregamento) estão sinalizados na tela
- [x] Todo número dito tem linha correspondente em `fontes.md`, sem pendência ⚠️
- [x] O gancho é respondido explicitamente antes do fim

## Áudio
- [ ] Ouvido em fone E no alto-falante do celular
- [x] Sem estouro, sem chiado; voz entre −16 e −14 LUFS (mede com `ffmpeg -i video.mp4 -af ebur128 -f null -`)
- [ ] Palavras técnicas pronunciadas com clareza (ex.: "escorregamento", "trifásico")
- [ ] Efeitos/trilha não cobrem a voz

## Legendas e tela (ver no celular, tela cheia)
- [x] Legenda em 1 linha, ≤ ~24 caracteres, sem cortar no meio de expressão ("e o / rotor")
- [x] Legenda sincronizada com a voz gravada (ajuste fino no `legendas.srt`)
- [ ] Nada importante sob a coluna de botões à direita nem sob a descrição embaixo
- [ ] Título lido em menos de 1,5 s
- [ ] Contraste legível com brilho baixo
- [ ] @napraticaofc aparece no topo durante o vídeo e na chamada "SEGUE" do encerramento

## Exportação
- [x] 1080 × 1920, 30 fps, H.264 + AAC, `+faststart`
- [x] Duração até 3 minutos, conforme o roteiro
- [x] Capa definida, textos de `publicacao.md` revisados
- [x] Recursos de terceiros registrados em `recursos/registro-de-recursos.md`

## Evidências do EP014

- Montagem revisada conferida com 13 verificações automáticas aprovadas, sem avisos ou falhas. Duração de 139,30 s, áudio integrado a −14,5 LUFS e pico de −1,9 dBTP.
- Conferência visual desktop por amostragem com legendas e etiquetas na abertura, na vista explodida, na centelha, no rebobinar, no alternador e no CTA. Conferência no aparelho celular permanece pendente.
- A geometria do alternador e os indicadores de campo e fluxo são didáticos. Comparação externa feita com a foto Toyama. Câmera lenta usada para leitura do giro.
- O episódio foi aprovado integralmente pelo usuário em 29/11/2026, incluindo roteiro, plano de cenas, narração, render e publicação no YouTube e Instagram.
