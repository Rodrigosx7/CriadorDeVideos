# Diagnóstico do ambiente (25/11/2026)

Registro da configuração da primeira fase do projeto.

Máquina: Windows 11 Pro (build 26200). Pasta do projeto estava **vazia**: não havia roteiros, materiais nem configurações para reaproveitar.

## Legenda dos estados
- **Ferramenta instalada**: o programa roda nesta máquina.
- **Chave presente**: a variável de ambiente existe (valor não exibido).
- **Acesso confirmado**: uma chamada real funcionou.
- **Disponível na conta**: aparece conectado nesta sessão do Claude, mas usar gera custo/créditos e precisa da sua autorização.

## Bloqueia o piloto?  NÃO. A prévia completa já renderiza.
Para **publicar** o EP001 faltam apenas: sua narração gravada e a revisão no celular.

| Já temos | Falta ou precisa verificar | Impacto no primeiro vídeo | Próxima ação |
|---|---|---|---|
| **FFmpeg 9.0.2** (full: libx264, AAC, `ass`/`subtitles`, `drawtext`) | — | Renderiza, legenda e exporta 1080×1920 | Nenhuma |
| **Python 3.14** + **Pillow** | numpy/matplotlib/manim ausentes (não necessários agora) | Anima o mecanismo quadro a quadro | Instalar manim só se a série pedir 3D/fórmulas (pedirei autorização) |
| Voz offline pt-BR **Microsoft Maria** (SAPI) + Daniel/Maria OneCore | Qualidade robótica | Serve só como guia de tempo da prévia | **Você grava a narração** (bloqueia a publicação, não a prévia) |
| Pacote **edge-tts** instalado | Usa serviço online não oficial da Microsoft; termos de uso para publicação não verificados | Vozes neurais melhores para rascunho | Opcional; não usado |
| **Git 2.56** (repo local criado) | Sem remoto | Histórico/reversão local | Commit inicial quando você aprovar |
| **Node 26 / npm 11** | Não usado | Nenhum | Futuro: Remotion (animação em React) se quiser |
| **OBS Studio** instalado | — | Gravar narração ou tela | Opcional |
| Fontes do Windows (Arial, Bahnschrift, Calibri) | Licença de uso em vídeo monetizado a revisar | Títulos e legendas | Trocar por Inter/Roboto (livres) antes de monetizar |
| Sessão Claude com conector de geração de **voz/imagem/vídeo** (ElevenLabs) | **Disponível na conta**, gasta créditos | Voz neural alternativa | Só com sua autorização |
| Pesquisa web (Firecrawl) | — | Fontes técnicas consultadas (WEG) | Nenhuma |
| — | **OPENAI_API_KEY ausente** (nem ELEVENLABS/GEMINI/REPLICATE/AZURE) | Nenhum: o mecanismo é animação própria | Só se quiser capa realista por IA (ver `fluxo-e-ferramentas.md`) |
| — | Editor de vídeo visual (CapCut, DaVinci Resolve) **não encontrado** | Nenhum: FFmpeg monta tudo | Opcional para ajustes finos manuais |
| — | Blender / Inkscape / ImageMagick ausentes | Nenhum para o EP001 | Blender só para episódios "Alta" (vista explodida 3D) |

## Pendências que dependem de você
1. Gravar `s1.wav`…`s8.wav` (roteiro em `episodios/ep001-motor-inducao/roteiro.md`).
2. Confirmar as 2 afirmações ⚠️ em `fontes.md` (material das barras; rpm típico de 2 polos).
3. Assistir a prévia **no celular** e passar o checklist.
4. Autorizar (ou não) qualquer serviço pago: chave OpenAI, créditos ElevenLabs, CapCut Pro.
