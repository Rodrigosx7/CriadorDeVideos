# Checklist de revisão (copie para a pasta do episódio e marque)

## Lógica do mecanismo
- [ ] A variante mostrada está identificada (tipo, polos, frequência, modelo) na tela, na fala ou no comentário fixado
- [ ] Sentido de movimento coerente em TODAS as cenas (mesmo sentido de giro, mesmo lado de entrada/saída)
- [ ] Causa aparece ANTES do efeito em cada corte
- [ ] Nenhuma peça "impossível" (ex.: escovas em motor de indução, fios no rotor de gaiola)
- [ ] Simplificações e exageros (câmera lenta, escala, escorregamento) estão sinalizados na tela
- [ ] Todo número dito tem linha correspondente em `fontes.md`, sem pendência ⚠️
- [ ] O gancho é respondido explicitamente antes do fim

## Áudio
- [ ] Ouvido em fone E no alto-falante do celular
- [ ] Sem estouro, sem chiado; voz entre −16 e −14 LUFS (mede com `ffmpeg -i video.mp4 -af ebur128 -f null -`)
- [ ] Palavras técnicas pronunciadas com clareza (ex.: "escorregamento", "trifásico")
- [ ] Efeitos/trilha não cobrem a voz

## Legendas e tela (ver no celular, tela cheia)
- [ ] Legenda em 1 linha, ≤ ~24 caracteres, sem cortar no meio de expressão ("e o / rotor")
- [ ] Legenda sincronizada com a voz gravada (ajuste fino no `legendas.srt`)
- [ ] Nada importante sob a coluna de botões à direita nem sob a descrição embaixo
- [ ] Título lido em menos de 1,5 s
- [ ] Contraste legível com brilho baixo
- [ ] @napraticaofc aparece no topo durante o vídeo e na chamada "SEGUE" do encerramento

## Exportação
- [ ] 1080 × 1920, 30 fps, H.264 + AAC, `+faststart`
- [ ] Duração até 3 minutos, conforme o roteiro
- [ ] Capa definida, textos de `publicacao.md` revisados
- [ ] Recursos de terceiros registrados em `recursos/registro-de-recursos.md`
