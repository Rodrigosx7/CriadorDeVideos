# Composição programática, áudio, exportação e QC para vídeos verticais (1080x1920, 30fps) pós-Blender

Escopo: montar por código o vídeo final depois de renderizar os quadros 3D no Blender (caixa de título fixa com palavra destacada, legenda karaokê palavra a palavra, rótulos animados, transições, cortes de reação do mascote, música com ducking sob a narração), exportar para Reels/TikTok/Shorts e checar automaticamente. Ambiente: Windows 11, Python, FFmpeg, pipeline atual em Pillow, AMD RX 6600 (AMF), agente de IA programando. Pesquisa feita em 25/11/2026.

## 1. Comparação de ferramentas de composição (FFmpeg+ASS, MoviePy 2.x, Remotion, Motion Canvas, Revideo, Manim, MLT, Blender VSE)

### Takeaway
Para um pipeline Python local no Windows guiado por agente de IA, o caminho mais barato e rápido é: Pillow (já existente) para gerar overlays estáticos/PNG com alfa + legendas ASS (libass, tags `\k` e `\t`) queimadas pelo FFmpeg num único filtergraph. Remotion só é gratuito para indivíduos e empresas de até 3 pessoas; Motion Canvas/Revideo (MIT) e Manim (MIT) servem para animações de rótulos/diagramas, mas acrescentam um segundo runtime. O VSE do Blender mudou no 5.0 (cena própria do sequenciador) e quebrou scripts.

### Cited Findings
**FFmpeg + ASS (libass)**
- ASS tem tags de karaokê: `\k<dur>` troca instantaneamente da cor secundária para a primária quando a sílaba começa; `\K`/`\kf` fazem varredura da esquerda para a direita; `\ko` remove a borda até a sílaba começar; `\kt` define o início da próxima sílaba relativo ao início do evento. A duração do `\k` é em centésimos de segundo (100 = 1 s). — [Aegisub ASS Override Tags](https://aegisub.org/docs/latest/ass_tags/)
- `\t(t1,t2,accel,modificadores)` anima a transição de estilo; t1/t2 em milissegundos relativos ao início da linha. Exemplo oficial de "pop": `{\an5\fscx0\fscy0\t(0,500,\fscx100\fscy100)}Boo!` (cresce de 0 a 100%). A doc recomenda animar escala com `\fscx/\fscy` via `\t` em vez de `\fs` (que mexe no hinting da fonte). — [Aegisub ASS Override Tags](https://aegisub.org/docs/latest/ass_tags/)
- Outras tags úteis: `\an1..9` (alinhamento estilo teclado numérico, 5 = centro), `\pos(x,y)` (coordenadas na resolução do script), `\move(x1,y1,x2,y2,t1,t2)` (ms), `\fad(in,out)` (ms), `\bord`, `\shad`, cor `\1c&HBBGGRR&` (ordem azul-verde-vermelho, inversa ao HTML), alfa `\alpha&Haa` (00 = opaco, FF = transparente). — [Aegisub ASS Override Tags](https://aegisub.org/docs/latest/ass_tags/)

**MoviePy 2.x**
- MoviePy v2.0 introduziu mudanças incompatíveis com a v1 para tornar a API mais consistente; existe guia oficial de migração. — [MoviePy docs: Updating from v1.X to v2.X](https://zulko.github.io/moviepy/getting_started/updating_to_v2.html)
- O próprio projeto declara ser "mais lento do que usar o ffmpeg diretamente devido a operações mais pesadas de importação/exportação de dados" (cada quadro passa por numpy em Python). — [PyPI moviepy](https://pypi.org/project/moviepy/); [Codeline review](https://www.codeline.co/thoughts/repo-review/2025/moviepy-video-editing-with-python)

**Remotion (React)**
- Licença: "completamente gratuito para qualquer indivíduo ou pequena empresa". Free License = indivíduos e empresas de até 3 pessoas, todos os recursos, uso comercial ilimitado (termos se aplicam). — [Remotion License & Pricing](https://www.remotion.dev/docs/license/pricing)
- Acima disso, Company License: "Remotion for Automators" US$ 0,01 por render com mínimo de US$ 100/mês (para renderização em lote/automação), "Remotion for Creators" US$ 25/mês por assento; Enterprise a partir de US$ 500/mês. Há telemetria de uso de renderização e cobrança automática. — [Remotion License & Pricing](https://www.remotion.dev/docs/license/pricing); [Remotion License and terms](https://www.remotion.dev/docs/license)

**Motion Canvas / Revideo**
- Revideo é fork MIT do Motion Canvas (mantém copyright do Motion Canvas de 2022 e as cenas por funções geradoras), adicionando API de renderização headless (`renderVideo()`), renderização paralela e player React. — [snapcn: Remotion vs Revideo](https://snapcn.dev/remotion-vs-revideo); [Fluos](https://www.fluos.io/blog/motion-canvas-vs-remotion)
- Revideo agora mantido em `midrender/revideo`, versão 0.11.0 lançada em 10/07/2026; envia telemetria anônima de renderização por padrão. — [metavert: Motion Canvas](https://metavert.io/motion-canvas); [metavert: Remotion vs Motion Canvas](https://metavert.io/compare/remotion-vs-motion-canvas)
- Motion Canvas renderiza pelo editor no navegador (localhost:9000) ou via CLI; `@revideo/core` tem ~3 mil downloads semanais. — [PkgPulse 2026](https://www.pkgpulse.com/guides/remotion-vs-motion-canvas-vs-revideo-programmatic-video-2026)
- Relato de um projeto que testou o Revideo e reverteu (motivo não detalhado no trecho). — [Algorithmics ARCHITECTURE.md](https://github.com/akash-aman/Algorithmics/blob/main/docs/ARCHITECTURE.md)

**Manim Community**
- Licença MIT (dupla: 3Blue1Brown LLC e Manim Community Developers); versão estável v0.22.1; instalação recomendada via `uv` com aba específica para Windows; LaTeX é opcional; pode exigir Microsoft Visual C++. — [docs.manim.community](https://docs.manim.community/en/stable/index.html); [GitHub ManimCommunity](https://github.com/manimCommunity/manim); [Instalação](https://docs.manim.community/en/stable/installation/macos.html)

**MLT / melt**
- MLT permite criar, gerenciar e rodar composições multipista de áudio/vídeo; contribuições a melt/melted devem ser GPL v2 ou v3. — [MLT Copyright Policy](https://www.mltframework.org/docs/copyrightpolicy/)

**Blender VSE via Python**
- No Blender 5.0 o VSE passou a usar sua própria cena ("sequencer scene"); scripts que funcionavam no 4.5 travaram ao adicionar strips. A recomendação dos devs é usar as funções da API Python do VSE (ex.: `bpy.types.StripsTopLevel.new_sound`) em vez de operadores; issue fechada. — [Blender issue #148985](https://projects.blender.org/blender/blender/issues/148985)
- Há tutoriais e até uma "skill" para agentes automatizando VSE (strips de vídeo/imagem/áudio/texto, transições). — [ojambo: VSE text strip](https://www.ojambo.com/generate-blender-vse-text-strip-using-python-script); [terminalskills: blender-vse-pipeline](https://terminalskills.io/skills/blender-vse-pipeline)

### Inferences
- Recomendação: manter Pillow para desenhar a caixa de título (com palavra destacada), rótulos "● PESO PELAS BARRAS" e quadros do mascote como PNG/sequências RGBA; gerar um `.ass` por vídeo para o karaokê; e compor tudo num único comando FFmpeg (`overlay` com `enable='between(t,a,b)'`, `xfade` para transições, filtro `subtitles`/`ass`). Isso evita um runtime Node (Remotion/Revideo) e o gargalo numpy do MoviePy, e é texto puro, fácil de gerar e depurar para um agente.
- MoviePy 2.x é aceitável para protótipos, mas as mudanças de API v1→v2 fazem com que muitos exemplos da internet (e do conhecimento de modelos de IA) estejam desatualizados — risco para um agente.
- Remotion: o usuário (indivíduo/equipe ≤3) cai na licença gratuita, mas exige Node + Chromium headless; ótimo para animação tipográfica rica, mais pesado de manter.
- Manim é forte para diagramas/setas de força (ex.: vetores de peso numa barra), pode renderizar clipes com fundo transparente para sobrepor; não é ideal como editor geral.
- Blender VSE: tentador por já estar no Blender, mas a quebra no 5.0 mostra instabilidade da API; preferir usar o Blender só para o 3D e o FFmpeg para a montagem.

### Gaps
- Não encontrei benchmark direto de velocidade comparando FFmpeg vs MoviePy vs Remotion vs Revideo em 1080x1920.
- Não verifiquei documentação oficial do Motion Canvas (motioncanvas.io) sobre status atual de manutenção nem detalhes do suporte a Windows do Revideo.
- Não verifiquei suporte a Windows/binários do MLT nem a licença exata da biblioteca (a página citada trata de contribuições a melt/melted).

## 2. Estilo de legenda palavra a palavra e zonas seguras (1080x1920)

### Takeaway
Não existe zona segura oficial única para posts orgânicos; os números publicados vêm de guias de anúncios. A área comum mais conservadora para as três plataformas fica aproximadamente em: topo 288 px, base 672 px, esquerda 65 px, direita 192 px (área útil ~823x960). Legendas karaokê no centro (y ≈ 960) ficam dentro dela; a caixa de título fixa no topo precisa começar abaixo de ~270–290 px para ficar segura em anúncios, ou ~110–180 px para posts orgânicos segundo guias menos conservadores.

### Cited Findings
- Valores de anúncios oficiais convertidos para 1080x1920: TikTok 240 px topo, 660 px base, 120 px de cada lado (botões ocupam 300 px à direita a partir de y=840) — fonte TikTok Ads Manager; Instagram Reels 269 px topo (14%), 672 px base (35%), 65 px laterais (6%) — Meta Ads Guide; Reels com aviso legal devem deixar 40% inferior (768 px) livre; YouTube Shorts 288 px topo (15%), 672 px base (35%), 48 px esquerda, 192 px direita — Google Ads Help. — [Upload-Post Safe Zone Checker](https://www.upload-post.com/tools/safe-zone-checker/)
- Outra tabela: Shorts 288/672/48/192 (área 840x960); TikTok 220/480/60/140 (880x1220); Reels 270/670/65/120 (895x980); interseção das três: 288 topo, 672 base, 65 esquerda, 192 direita → área 823x960 (há PNGs-modelo 1080x1920 para download). — [Revid.ai Shorts Safe Zone](https://www.revid.ai/youtube-shorts-safe-zone)
- Para posts normais (não anúncios), guia menos conservador: TikTok 130/320/44/140 (896x1470), Reels 108/320/60/120 (900x1492); resumo "evite os 110–180 px do topo, 320–380 px da base e 120–150 px da direita". — [Vidova 2026](https://vidova.ai/blog/instagram-reels-tiktok-youtube-shorts-safe-zones)
- Meta, Google e TikTok publicam safe zones principalmente para anúncios; não devem ser tratadas como regras permanentes de pixel para conteúdo orgânico. Recomendação editorial: ~15% topo, 10–15% laterais, 25–35% base; centro como área principal. — [Reap](https://reap.video/blog/short-form-video-safe-zones)
- Sprout Social confirma Reels ads ~270 px topo, 670 px base, 65 px laterais; formato padrão MP4 H.264 + AAC 1080x1920. — [Sprout Social](https://sproutsocial.com/insights/social-media-video-specs-guide/)

### Inferences
- Configurar o arquivo ASS com `PlayResX: 1080`, `PlayResY: 1920` e posicionar a legenda com `\an5\pos(540,960)` (ou um pouco acima, ~y 900–1000) mantém a legenda no centro seguro; largura máxima de texto ~820 px (interseção).
- "Pop" por palavra: um evento ASS por palavra com `{\an5\pos(540,960)\fscx70\fscy70\t(0,80,\fscx110\fscy110)\t(80,160,\fscx100\fscy100)}PALAVRA`, cor de destaque via `\1c&HBBGGRR&`, borda grossa (`\bord`) para legibilidade sobre o 3D.
- Para a caixa de título fixa no topo: posicionar o topo da caixa em y ≥ ~270 px se quiser segurança também em formatos de anúncio; ~180 px é aceitável para orgânico segundo a Vidova.
- Gerar automaticamente uma máscara PNG da interseção (288/672/65/192) e usá-la no QC (ver seção 5).

### Gaps
- Não encontrei fonte confiável e específica sobre tamanho ideal de fonte (px) para legendas palavra a palavra, cor de destaque mais eficaz ou duração ideal do "pop"; recomendações acima são inferências, não dados citados.
- Não verifiquei diretamente as páginas oficiais de Meta/TikTok/Google (os números vêm de agregadores que citam essas fontes).

## 3. Áudio: ducking com sidechaincompress, metas de loudness, loudnorm em duas passagens, ebur128

### Takeaway
O ducking se faz no FFmpeg com `asplit` da voz → segunda entrada (chave) do `sidechaincompress`, música na primeira entrada, depois `amix normalize=0`. Para loudness, a meta prática é -14 LUFS integrado com true peak ≤ -1 dBTP (muitos usam -1,5), em duas passagens com `loudnorm ... linear=true`. As fontes divergem sobre se TikTok normaliza.

### Cited Findings
- Comando de referência: `[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[voice][key]; [1:a]aformat=...,volume=0.4[music]; [music][key]sidechaincompress=threshold=0.03:ratio=8:attack=5:release=400:makeup=1[ducked]; [voice][ducked]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[aout]`. Ordem importa: primeira entrada = sinal comprimido (música), segunda = chave (voz). Attack 5 ms evita cortar a primeira sílaba; release 400 ms (800 ms se "respirar"). Música começa em volume 0.4 e é puxada 8–12 dB durante a fala. Forçar mesma taxa/layout (`aformat`) evita falhas intermitentes. — [ffmpeg-micro: background music](https://www.ffmpeg-micro.com/blog/add-background-music-to-video-with-ffmpeg-or-one-api-call)
- Variante com `apad` na música (evita mix terminar cedo quando a música é mais curta que a narração), `attack=20:release=500`, `duration=first` + `-shortest`; se trocar a ordem das entradas, o comando roda mas abaixa a voz. `sidechaincompress` não separa voz e música já mixadas no mesmo arquivo. — [ffmpeg-micro: ducking](https://www.ffmpeg-micro.com/blog/fixed-music-volume-is-a-compromise-ffmpeg-audio-ducking-isn-t)
- `loudnorm` em uma passagem aplica processamento dinâmico (pode "bombear"); em duas passagens: passe 1 com `print_format=json -f null -` para medir `input_i, input_tp, input_lra, input_thresh, target_offset`; passe 2 com `measured_*`, `offset` e `linear=true` aplica ganho linear. `loudnorm` reamostra internamente para 192 kHz, então definir `-ar 48000` na saída. Inclui script Python completo. — [dev.to: two-pass loudnorm](https://dev.to/masonwritescode/two-pass-loudness-normalization-with-ffmpeg-loudnorm-the-right-way-1nm3); [ffmpeglab](http://www.ffmpeglab.com/articles/ffmpeg-advanced-audio-processing.html)
- FFmpeg tem `ebur128` para medir loudness EBU R128. — [metavert: Automated Video QC](https://metavert.io/video-quality-control)
- YouTube: áudio AAC-LC ou Opus, 48 kHz, estéreo; bitrate recomendado 384 kbps estéreo (128 kbps mono). — [YouTube Help 1722171](https://support.google.com/youtube/answer/1722171?hl=en)
- Metas de loudness (conflitantes):
  - Instagram Reels -14 LUFS / -1 dBTP; TikTok "efetivamente sem normalização" (masters de -9 a -7 LUFS). — [SongBrain 2026](https://www.songbrain.ai/guides/lufs-for-spotify-and-tiktok)
  - Postagem de usuário que mediu 135 vídeos: título afirma que Instagram normaliza para -14 LUFS (92% dos Reels dentro de 1 LU de -14, nenhum acima de -14,0) e que o TikTok não altera os níveis (não consegui abrir a página completa; dados apenas do trecho de busca). — [Reddit r/VideoEditing](https://www.reddit.com/r/VideoEditing/comments/1xe5pj6/i_measured_135_reels_tiktoks_and_shorts_instagram/)
  - Contradição: TikTok aplica sua própria normalização (~-14 LUFS); recomenda -14 LUFS com limitador em -1 dBTP. — [Critical Listening Lab](https://www.criticallisteninglab.com/en/learn/loudness/social-media)
  - Meta de -16 LUFS para TikTok/Reels em uma ferramenta comercial. — [APU Software](https://apu.software/tiktok-instagram-reels-loudness/)
  - Alerta: TikTok e Instagram não deveriam receber uma meta universal de -14 LUFS. — [Loopdesk](https://loopdesk.ai/glossary/lufs)

### Inferences
- Usar -14 LUFS integrado, TP -1,5 dBTP, LRA 11 como meta única: bate com Instagram/YouTube e, se o TikTok não normaliza, fica só um pouco mais baixo que conteúdos muito comprimidos (aceitável para narração educativa). Opcional: versão TikTok a ~-12/-11 LUFS se os testes mostrarem que fica baixa no feed.
- Pipeline: (1) mixar voz + música com ducking em WAV; (2) loudnorm passe 1 (medir); (3) passe 2 linear para -14; (4) muxar AAC 48 kHz 192–320 kbps no vídeo final; (5) `ebur128` no arquivo final como QC.

### Gaps
- Nenhuma página oficial de Instagram, TikTok ou YouTube com meta de loudness para Shorts/Reels foi encontrada; as metas vêm de terceiros e medições informais, que se contradizem para o TikTok.

## 4. Exportação: codec/bitrate/perfil por plataforma, +faststart, AMD AMF vs libx264

### Takeaway
Um único master serve às três plataformas: MP4, H.264 High, 1080x1920, 30 fps constante, yuv420p, BT.709, GOP fechado de ~15 quadros (metade do fps), 2 B-frames, VBR ~8–16 Mbps, moov no início (`-movflags +faststart`), áudio AAC 48 kHz. libx264 (CRF ~18, preset slow) dá a melhor qualidade por bit; h264_amf é muito mais rápido, mas em testes VMAF fica atrás e precisa de bitrate maior.

### Cited Findings
- YouTube (recomendado oficial): MP4, sem edit lists, moov atom na frente (Fast Start); H.264, progressivo, High Profile, 2 B-frames consecutivos, GOP fechado de metade do frame rate, CABAC, VBR sem limite obrigatório, chroma 4:2:0; 1080p SDR 24/25/30 fps = 8 Mbps (48/50/60 fps = 12 Mbps); cor BT.709; YouTube converte full range para limited range e não recomenda matriz RGB. — [YouTube Help 1722171](https://support.google.com/youtube/answer/1722171?hl=en)
- Shorts/Reels/TikTok: 1080x1920 9:16, MP4 com H.264 e AAC; Shorts até 3 minutos; Reels até 20 min (3 min para alcance de novos públicos); TikTok até 60 min enviados. — [Sprout Social](https://sproutsocial.com/insights/social-media-video-specs-guide/)
- TikTok: sem bitrate oficial; criadores recomendam 1080p 30 fps H.264 com bitrate alto (~15–16 Mbps), não enviar 4K porque é reduzido, e ativar upload em HD. — [buycoverartwork](https://buycoverartwork.com/tiktok-video-size/); [fb-answers: TikTok compression](https://www.facebook.com/fb-answers/tiktok-video-compression-explained/) (fontes de baixa autoridade)
- AMD AMF (wiki oficial GPUOpen) — perfil "Archive": `-c:v h264_amf -preset quality -rc vbr_peak -b:v 4000000 -maxrate 16000000 -bufsize 16000000 -vbaq true -preencode true -high_motion_quality_boost_enable true -preanalysis true -max_b_frames 3 -pa_adaptive_mini_gop true -pa_lookahead_buffer_depth 40 -pa_taq_mode 2`; também há exemplos para `hevc_amf`. — [AMF Wiki: Recommended FFmpeg Encoder Settings](https://github.com/GPUOpen-LibrariesAndSDKs/AMF/wiki/Recommended-FFmpeg-Encoder-Settings)
- Teste VMAF do h264_amf (2023): VMAF 99 em QP 24 e 99,5 em QP 20; piora nos piores quadros acima de QP 25; diferença pequena entre presets de "quality"; na curva qualidade x bitrate o h264_amf fica no nível do libvpx na faixa de 4–7 Mbit/s (ou seja, inferior ao x264). Comando de teste: `-c:v h264_amf -rc 0 -qp_p N -qp_i N -qp_b N -quality ... -profile:v 100 -level:v 41`. — [Gough Lui: Codec Round-Up 2023 Part 10](https://goughlui.com/2023/12/30/video-codec-round-up-2023-part-10-h264_amf-h-264-amd-advanced-media-framework/)
- Usuários relatam que o h264_amf, com configuração padrão, gera ~1/3 do bitrate do libx264 (qualidade inferior) se não forem definidos bitrate/QP. — [Reddit r/ffmpeg](https://www.reddit.com/r/ffmpeg/comments/x854jt/why_does_h264_amf_have_almost_3x_smaller_bitrate/)

### Inferences
- Master recomendado (libx264, qualidade máxima, vídeos curtos renderizam rápido mesmo em CPU):
  `-c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -r 30 -g 15 -keyint_min 15 -sc_threshold 0 -bf 2 -maxrate 16M -bufsize 32M -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 192k -ar 48000 -movflags +faststart`.
- Prévias rápidas: `h264_amf` com o perfil "Archive" da AMD e `-b:v 12M -maxrate 20M` (ou `-rc cqp -qp_i 20 -qp_p 20 -qp_b 22`), já que QP ≤ 20–24 deu VMAF ≥ 99 nos testes.
- Ao converter PNGs RGB (Pillow/Blender) para yuv420p, explicitar a matriz BT.709 (`scale=out_color_matrix=bt709:out_range=tv` ou `zscale`) para evitar desvio de cor.
- Um único arquivo serve às três plataformas; não há ganho comprovado em versões separadas por plataforma.

### Gaps
- Páginas oficiais da Meta e do TikTok com codec/bitrate recomendados para Reels/TikTok orgânico não foram verificadas; os dados de TikTok vêm de fontes de baixa autoridade.
- Não encontrei teste VMAF específico da geração RDNA2 (RX 6600) comparando h264_amf/hevc_amf com libx264 em 2025–2026; o teste citado é de 2023 e não especifica a GPU no trecho lido.

## 5. Automação de QC e fluxo de pré-visualização

### Takeaway
Um "portão de QC" em Python pode rodar ffprobe (conformidade: resolução, fps, codec, perfil, duração, faststart) e uma única decodificação com `blackdetect` + `freezedetect` + `silencedetect` + `ebur128`, comparar o resultado com o plano (roteiro/legendas) e gerar folha de contato para revisão visual. Sobreposição de legendas com a zona segura pode ser checada geometricamente a partir do próprio `.ass`/layout gerado.

### Cited Findings
- FFmpeg tem filtros para intervalos pretos (`blackdetect`), vídeo congelado (`freezedetect`), silêncio (`silencedetect`), entrelaçamento (`idet`), loudness EBU R128 (`ebur128`) e estatísticas por quadro incluindo pixels fora da faixa broadcast (`signalstats`); `ffprobe` informa contêiner, codec, fps, duração e número de quadros; uma decodificação única com vários filtros basta para um primeiro relatório. — [metavert: Automated Video QC](https://metavert.io/video-quality-control)
- Em pipelines de IA, o relatório "terminei" do agente não é medição; um estudo de 2026 achou que "falso sucesso" foi 44–52% das falhas num benchmark e 75,8% em outro. QC deve verificar o arquivo contra o plano (quadros, falas, posição de legendas), separando achados "observados" de "heurísticos". — [metavert: Automated Video QC](https://metavert.io/video-quality-control)
- Portão de QC encadeando `blackdetect + freezedetect + silencedetect` numa só passada (requer FFmpeg 7.0+ e Python). — [dev.to: video QC gate](https://dev.to/masonwritescode/build-a-video-qc-gate-that-catches-black-frames-before-your-viewers-do-19j9)
- `blackdetect=d=0.5:pic_th=0.90:pix_th=0.12` com `-an -sn -f null -` (no Windows `-f null NUL`); padrão `d=2.0` é longo demais para fades editoriais; saída JSON via `ffprobe -f lavfi -i "movie=input.mp4,blackdetect=d=0.5" -show_entries frame_tags=lavfi.black_start,lavfi.black_end -of json`. — [ffmpeg-micro: blackdetect](https://www.ffmpeg-micro.com/blog/ffmpeg-blackdetect-find-black-frames-and-split-video-automatically)
- Parâmetros oficiais do blackdetect: `d` (padrão 2.0 s), `pic_th` (padrão 0.98), `pix_th` (padrão 0.10), opção `alpha` para detectar quadros transparentes (útil para checar PNGs de overlay vazios). — [FFmpeg 8.0 filters: blackdetect](https://ayosec.github.io/ffmpeg-filters-docs/8.0/Filters/Video/blackdetect.html)
- `silencedetect=noise=-40dB:duration=0.5`; com música de fundo acima do limiar, pausas não são detectadas — rodar na trilha de voz isolada antes da mixagem. — [FFmpeg Cookbook: silencedetect](https://ffmpeg-cookbook.com/en/articles/silence-detect/)
- Modelos PNG transparentes 1080x1920 de zona segura (Shorts, TikTok, Reels e combinado) disponíveis para sobrepor em prévias. — [Revid.ai](https://www.revid.ai/youtube-shorts-safe-zone)

### Inferences
- Checklist automático sugerido: (1) ffprobe: 1080x1920, 30/1 fps constante, h264 High, yuv420p, AAC 48 kHz, duração esperada ±1 quadro, `moov` antes de `mdat`; (2) blackdetect/freezedetect sem ocorrências fora de transições planejadas; (3) silencedetect na voz: sem buracos > 0,7 s não planejados; (4) ebur128/loudnorm: I = -14 ±1 LUFS, TP ≤ -1 dBTP; (5) geometria: bounding box de cada palavra/rótulo (calculada com Pillow `ImageFont.getbbox` usando a mesma fonte) dentro do retângulo 65..888 x 288..1248; (6) contraste: razão de luminância texto/fundo (WCAG) medida amostrando o quadro sob a caixa da legenda.
- Pré-visualização: extrair 1 quadro a cada N segundos e montar folha de contato (filtro `tile` do FFmpeg ou Pillow) com a máscara de zona segura sobreposta; também um proxy de baixa resolução via `h264_amf` para revisão rápida.

### Gaps
- Não encontrei ferramenta pronta e mantida que verifique automaticamente sobreposição de legendas com a UI das plataformas ou contraste de texto em vídeo; isso precisa ser script próprio.
- Não verifiquei a documentação oficial dos filtros `tile`, `thumbnail`, `freezedetect` e `ebur128` diretamente em ffmpeg.org nesta rodada.

## 6. Atalhos opcionais (easing, paletas, thumbnails)

### Takeaway
As próprias ferramentas já trazem curvas de easing (ASS `\t` com parâmetro `accel`; Revideo/Motion Canvas `easeOutCubic` etc.), o que cobre o "pop" das legendas sem biblioteca extra. Não houve tempo de verificar bibliotecas Python específicas.

### Cited Findings
- ASS `\t` aceita parâmetro `accel` para aceleração não linear da animação. — [Aegisub ASS Override Tags](https://aegisub.org/docs/latest/ass_tags/)
- Revideo/Motion Canvas expõem funções de easing como `easeOutCubic` em `@revideo/core`. — [snapcn: Remotion vs Revideo](https://snapcn.dev/remotion-vs-revideo)

### Inferences
- Para animar rótulos desenhados com Pillow quadro a quadro, funções de easing (easeOutBack para "pop", easeOutCubic para deslizes) podem ser escritas em poucas linhas de Python, sem dependência.
- Thumbnail: reaproveitar o quadro de maior impacto do Blender (render em resolução cheia) + caixa de título do Pillow, em vez de extrair do vídeo comprimido.

### Gaps
- Não verifiquei bibliotecas Python de easing (ex.: pytweening, easing-functions), ferramentas de paleta de cores ou geradores de thumbnail, nem suas licenças; fica pendente.
