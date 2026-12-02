# Registro de recursos (origem e licença)

Registro de 25/11/2026. Consulte também o [registro atual](registro-de-recursos.md).

Tudo que entra num vídeo e não foi feito do zero aqui precisa de uma linha.

| Data | Episódio | Recurso | Origem / ferramenta | Licença / termos | Custo | Observação |
|---|---|---|---|---|---|---|
| 2026-11-25 | EP001 | Animação do motor (todas as cenas) | Própria (`episodios/ep001-motor-inducao/cenas.py`) | Própria | 0 | — |
| 2026-11-25 | EP001 | Fonte Arial | Windows | Uso em vídeo: verificar licença da Microsoft para fontes do sistema antes de monetizar; alternativa livre: Inter ou Roboto (OFL/Apache) em `recursos/fontes/` | 0 | ⚠️ revisar |
| 2026-11-25 | EP001 | Voz provisória "Microsoft Maria" | Windows (SAPI, offline) | Só para prévia interna, **não publicar** | 0 | Substituir por voz gravada |
| 2026-11-25 | EP001 | Narração s1–s8, voz "Caio - Reliable & Explanatory" (Eleven v4) | ElevenLabs, plano **Free** (2 contas: s1, s2, s5 na 1ª; s3, s4, s6–s8 na 2ª). Originais em `audio/elevenlabs/` | Plano Free **sem licença comercial**; exige atribuição. Para monetizar: plano pago e regerar | ~830 créditos | ⚠️ não monetizar com este áudio |
| 2026-11-25 | EP001 | Zumbido 120 Hz | Sintetizado no FFmpeg | Próprio | 0 | — |
| 2026-11-25 | EP001 | Imagem de capa (motor em corte, com texto) | Gerador de imagem por IA (usuário) → `exportacoes/ep001_capa_9x16_ia.webp` | Verificar termos do gerador usado | 0 | Só capa (permitido pela regra do projeto) |
| 2026-11-25 | EP002+ | Narração: Kokoro-82M (vozes pm_alex / pm_santa / pf_dora), local | `ferramentas/voz_kokoro.py`, ambiente `ferramentas/.venv-voz` (Python 3.12, torch CPU) | Apache 2.0 (uso comercial permitido) | 0 | Voz sintética: marcar rótulo de IA nas plataformas |
| 2026-11-25 | EP002+ | Tempos por palavra: stable-ts + Whisper small (alinhamento ao roteiro) | pip, local | MIT | 0 | — |
| 2026-11-25 | EP002+ | Mascote robô 3D (modelo, esqueleto, 8 poses) | Própria, gerado por código (`ferramentas/mascote_robo.py`; prévia em `recursos/modelos-legados/mascote/`) | Própria | 0 | — |
| 2026-11-25 | EP002+ | Blender 5.2.5 LTS (render 3D por script) | blender.org, versão portátil em `%LOCALAPPDATA%\Programs\blender-5.2.5-windows-x64` (SHA-256 conferido) | GPL; imagens/vídeos renderizados são do autor, uso comercial livre | 0 | Modelos/texturas de terceiros, se usados, precisam de linha própria |
| 2026-11-25 | EP002+ | Fontes Fredoka (variável) e Montserrat (variável + ExtraBold estática) | github.com/google/fonts (ofl/fredoka, ofl/montserrat) e github.com/JulietaUla/Montserrat (fonts/ttf), salvas em `recursos/fontes/` | SIL OFL 1.1 (uso comercial permitido; cópias das licenças em `recursos/fontes/OFL-*.txt`) | 0 | Fredoka via Pillow (título/etiquetas); Montserrat ExtraBold na legenda ASS |
