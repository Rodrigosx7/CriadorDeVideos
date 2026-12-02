# Como Funciona — produção de vídeos curtos

Registro do fluxo inicial de 25/11/2026. O processo vigente está na [skill de criação de vídeo](../../.claude/skills/criar-video/SKILL.md).

Vídeos verticais (Reels, Shorts, TikTok) em português do Brasil mostrando o que acontece **por dentro** de máquinas do dia a dia: elétrica, motores, hardware e tecnologia.
Formato: 1080 × 1920, 30 fps, 35–50 s, narração natural, legenda queimada.

## Estrutura
```
ideias/            backlog.md (próximos episódios), metricas.md (resultados por plataforma)
episodios/
  _modelo/         copie esta pasta para começar um episódio novo
  ep001-motor-inducao/
    episodio.json  ← roteiro em segmentos (fonte da verdade do pipeline)
    roteiro.md     ganchos, roteiro para gravar, duração
    storyboard.md  tempo · visual · movimento · narração · texto · som
    prompts-cenas.md  especificação visual e prompts de IA (opcional)
    cenas.py       animação do mecanismo (Python + Pillow)
    legendas.srt   gerado pelo pipeline
    publicacao.md  capa, título, descrições
    fontes.md      afirmação → fonte → status
    checklist-revisao.md
    audio/gravado/ coloque aqui s1.wav … s8.wav (sua voz)
    build/         arquivos intermediários (pode apagar)
recursos/          fontes, música/sfx, referências, registro-de-recursos.md (origem e licença)
ferramentas/       previa.py (pipeline), tts_windows.ps1 (voz provisória)
exportacoes/       vídeos finais e prévias
docs/              diagnostico.md, fluxo-e-ferramentas.md
```

## Modo de trabalhar (por episódio)
1. **Escolher** o tema em `ideias/backlog.md`; copiar `episodios/_modelo` → `episodios/epXXX-slug`.
2. **Pesquisar** e preencher `fontes.md`. Nada vai para o roteiro sem fonte (ou marcado ⚠️).
3. **Roteirizar** em `episodio.json`: um segmento por ideia, frase curta, causa antes do efeito. `legenda` opcional para escrever números como dígitos.
4. **Storyboard** em `storyboard.md`: cada corte precisa ensinar algo.
5. **Animar** em `cenas.py` (o modelo já funciona com texto + imagens de `visuais/`).
6. **Prévia rápida** com voz provisória:
   ```powershell
   python ferramentas/previa.py episodios/ep001-motor-inducao --rascunho
   ```
7. **Gravar** a narração, um arquivo por segmento em `audio/gravado/` (`s1.wav`, `s2.wav`…). O pipeline usa sua voz automaticamente e recalcula cortes e legendas.
8. **Versão final**:
   ```powershell
   python ferramentas/previa.py episodios/ep001-motor-inducao
   ```
9. **Revisar** no celular com `checklist-revisao.md`; ajustar `legendas.srt` se necessário.
10. **Publicar** com os textos de `publicacao.md`; anotar números em `ideias/metricas.md` após 48 h e 7 dias.

## Comandos úteis
```powershell
# medir loudness (alvo −16 a −14 LUFS)
ffmpeg -i exportacoes/ep001_motor-inducao_previa.mp4 -af ebur128 -f null -
# extrair um quadro para capa (aos 20 s)
ffmpeg -ss 20 -i exportacoes/ep001_motor-inducao_previa.mp4 -frames:v 1 exportacoes/ep001_capa.png
```

## Regras
- Mecanismo = animação controlável; IA generativa só para capa/ambiente, revisada.
- Exageros didáticos (câmera lenta, escala) sempre sinalizados na tela.
- Todo recurso de terceiros registrado em `recursos/registro-de-recursos.md`.
- Voz provisória do Windows **não** vai para publicação.
- Nada pago, nenhuma conta conectada e nada publicado sem autorização explícita.
