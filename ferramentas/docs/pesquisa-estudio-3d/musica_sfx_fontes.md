# Música, efeitos sonoros e fontes para vídeos curtos monetizados (Reels / Shorts / TikTok)

Pesquisa feita em 25/11/2026. Preços em USD. Foco: fontes grátis e automatizáveis para um pipeline Python + FFmpeg.

## Música: quais fontes são seguras para usar em várias plataformas com monetização, e qual o risco de Content ID?

### Takeaway
Nenhuma biblioteca grátis é totalmente imune a claims. As opções mais seguras em várias plataformas são: (a) música gerada localmente com modelo de pesos comercialmente livres (ACE-Step), (b) Pixabay Music (grátis, sem atribuição, mas alguns autores registram faixas no Content ID; existe certificado para contestar), (c) assinatura paga (Epidemic Sound a partir de US$ 9,99/mês no plano anual). As bibliotecas dentro dos apps (TikTok CML, Meta Sound Collection) valem só na própria plataforma, e a YouTube Audio Library só garante proteção dentro do YouTube.

### Cited Findings
**YouTube Audio Library**
- Faixas "copyright-safe" da Audio Library não recebem claim de Content ID; participantes do YPP podem monetizar vídeos com elas — [YouTube Help](https://support.google.com/youtube/answer/3376882?hl=en)
- Faixas com licença Creative Commons exigem crédito ao artista na descrição do vídeo; o Studio tem botão "Copy" que gera o texto de atribuição; existe filtro "Attribution not required" — [YouTube Help](https://support.google.com/youtube/answer/3376882?hl=en)
- Sobre uso fora do YouTube (TikTok/Instagram), a página oficial só diz que "YouTube can't give legal guidance, including guidance on issues with music that can occur off the platform" — não há permissão explícita — [YouTube Help](https://support.google.com/youtube/answer/3376882?hl=en)

**Pixabay Music**
- Licença Pixabay: uso grátis, sem atribuição obrigatória, pode modificar; proibido revender/distribuir o conteúdo "standalone" (sem esforço criativo), usar como marca registrada, ou de forma enganosa — [Pixabay License Summary](https://pixabay.com/service/license-summary/)
- Pode usar em redes sociais: "Yes, you can use Pixabay (... music, ... and sound effects) on social media platforms" — [Pixabay FAQ](https://pixabay.com/service/faq/)
- Alguns autores/distribuidoras registram faixas no Content ID; faixas com ícone de escudo podem gerar claims, contestáveis com o "Download certificate"; certificados existem só para faixas registradas no Content ID; para as outras, guardar link, nome do arquivo e o resumo da licença como prova — [Pixabay FAQ](https://pixabay.com/service/faq/)
- Instagram/Facebook/Pinterest também usam detecção automática que pode silenciar ou bloquear; evitar vídeos "só música" (imagem estática + faixa) — [Pixabay FAQ](https://pixabay.com/service/faq/)
- Guia oficial de como contestar claim com certificado Pixabay — [Pixabay Blog](https://pixabay.com/blog/posts/how-to-clear-a-youtube-content-id-claim-with-a-pix-190/)
- Há relatos de abuso do Content ID com faixas Pixabay ("Fake Copyright Claims on Pixabay Music") e menção a "remoção de certificados de licença" — fonte fraca (título de vídeo), não confirmado; a FAQ atual ainda oferece certificado — [YouTube Music podcast](https://music.youtube.com/podcast/AgwVVUnfujg); [Pixabay FAQ](https://pixabay.com/service/faq/)

**Uppbeat (grátis)**
- Plano Free: Basic License, 3 downloads grátis, repostos com +1 por mês, acesso a 25% do catálogo; cobre posts nos seus próprios canais "com o crédito fornecido" na música; Channel Safelist (proteção contra claims) só nos planos pagos — [Uppbeat Blog 2026](https://uppbeat.io/blog/royalty-free-and-copyright-free-music/sponsored-post-music-licensing-a-2026-guide-for-creators-and-freelancers)
- Plano Essentials: US$ 6,99/mês (anual) ou US$ 8,99 (mensal) — [Uppbeat Pricing](https://uppbeat.io/pricing)
- Conflito: agregadores dizem "3 downloads por mês"; o blog oficial diz "3 grátis, repostos com um por mês" — [checkthat.ai](https://checkthat.ai/brands/uppbeat/pricing) vs [Uppbeat Blog](https://uppbeat.io/blog/royalty-free-and-copyright-free-music/sponsored-post-music-licensing-a-2026-guide-for-creators-and-freelancers)

**Epidemic Sound / Artlist (pagos)**
- Epidemic Sound: Creator US$ 9,99/mês (US$ 119,88/ano), Pro US$ 16,99/mês (US$ 203,88/ano), Pro Plus US$ 39,99/mês (US$ 479,88/ano), Business US$ 30/mês anual; catálogo 55.000 músicas e 250.000 efeitos sonoros — [Epidemic Sound Pricing](https://www.epidemicsound.com/pricing-and-plans/)
- No mensal: Creator US$ 17,99, Pro US$ 39,99, Business US$ 75 (segundo o blog da própria Epidemic) — [Epidemic Blog](https://www.epidemicsound.com/blog/artlist-vs-epidemic-sound/)
- Artlist: plano de catálogo Music & SFX a partir de US$ 9,99/mês (anual) ou US$ 14,99 (mensal); planos com IA a partir de US$ 11,99/mês anual (a própria Artlist) — [Artlist Blog](https://artlist.io/blog/artlist-pricing-and-plans-explained/). A Epidemic cita AI Starter a US$ 9,99 — números divergem entre fontes — [Epidemic Blog](https://www.epidemicsound.com/blog/artlist-vs-epidemic-sound/)

**TikTok Commercial Music Library e Instagram**
- Conta Business no TikTok fica restrita à CML (~1 milhão de faixas pré-liberadas para uso comercial no TikTok, incluindo posts orgânicos e anúncios); os termos da CML limitam os "Commercial Sounds" ao TikTok; repostar no Reels/Shorts exige outra licença — [songcreator.pro](https://songcreator.pro/blog/royalty-free-music-for-tiktok-instagram-reels); [Foxi Music](https://www.foximusic.com/blog/commercial-music-licensing-tiktok-guide/) (fontes secundárias citando os termos da CML)
- Instagram: conta Business tem biblioteca limitada; Meta Sound Collection (~14.000 músicas/sons livres de royalties) liberada para uso comercial só em Facebook/Instagram; Music Guidelines da Meta proíbem uso de música "for commercial or non-personal purposes" sem licença — [songcreator.pro](https://songcreator.pro/blog/royalty-free-music-for-tiktok-instagram-reels)
- Caso Bang Energy (2022): tribunal federal da Flórida considerou a marca responsável por usar gravações da Universal em TikToks promocionais; estar disponível no app não equivale a licença — [songcreator.pro](https://songcreator.pro/blog/royalty-free-music-for-tiktok-instagram-reels)

**Geradores de música com IA**
- Suno: termos em vigor desde 03/09/2026 — uso comercial só no Pro (US$ 10/mês, 20 downloads/mês) ou Premier (US$ 30/mês, 60 downloads/mês), e só para faixas obtidas por download oficial dentro da cota; músicas do plano Free são apenas pessoais/não comerciais mesmo se depois assinar; direitos de download são perpétuos após cancelar — [undetectr](https://undetectr.com/blog/suno-commercial-use); [Mubert Blog](https://mubert.com/blog/suno-commercial-use-plans-downloads)
- Termos oficiais da Suno: "You may commercially exploit Output solely to the extent ... provided you have obtained a permitted download ... in accordance with the download allocations for your applicable service tier"; remixes nunca podem ser usados comercialmente — [Suno Terms](https://suno.com/terms)
- Após acordo com a Warner: "Even with granted commercial use rights, you generally are not considered the owner of the songs" — [Music in Africa](https://musicinafrica.net/magazine/suno-adjusts-ai-music-ownership-terms-after-warner-music-partnership/); [Digital Music News](https://www.digitalmusicnews.com/2025/12/22/suno-warner-music-deal-changes/)
- MusicGen (Meta AudioCraft): código MIT, mas os pesos são CC BY-NC 4.0 → sem uso comercial — [boppy.me](https://boppy.me/blog/open-source-ai-music-model-licenses); [topuseai](https://www.topuseai.com/blog/free-ai-music-commercial-rights)
- ACE-Step: repositório oficial sob Apache 2.0 — [GitHub ACE-Step](https://github.com/ace-step/ACE-Step); ACE-Step 1.5 informado como MIT nos pesos (fonte secundária) — [topuseai](https://www.topuseai.com/blog/free-ai-music-commercial-rights); ~8 GB VRAM (fp16) para o modelo 3.5B — [Spheron](https://www.spheron.network/blog/deploy-open-source-ai-music-generation-gpu-cloud-2026/)
- Stable Audio Open 1.0: Stability AI Community License — uso comercial permitido com registro se a receita anual total for < US$ 1 milhão; exige cópia da licença + "Powered by Stability AI"; máx. ~47 s por geração — [boppy.me](https://boppy.me/blog/open-source-ai-music-model-licenses); [Spheron](https://www.spheron.network/blog/deploy-open-source-ai-music-generation-gpu-cloud-2026/)

### Inferences
- Para um pipeline que publica o MESMO arquivo em TikTok, Reels e Shorts, as bibliotecas internas dos apps (CML, Sound Collection, YouTube Audio Library) não servem como trilha "gravada" no vídeo. Opções mais limpas: ACE-Step local (Apache/MIT, sem terceiro para fazer claim), Pixabay evitando faixas com ícone de escudo, ou Epidemic Creator (US$ 9,99/mês anual) se a conta for monetizada e precisar de proteção.
- Alternativa prática: publicar sem música no arquivo e adicionar uma faixa da biblioteca nativa de cada app na hora de postar (só se a postagem for manual ou a API permitir).
- Pipeline deve salvar, para cada faixa usada: URL de origem, nome do arquivo, data, licença e certificado (Pixabay) num arquivo `licencas.csv` — isso é o que a Pixabay pede como prova.
- MusicGen não deve ser usado em conta monetizada (pesos NC).

### Gaps
- Não consegui ler a página oficial do Incompetech. Prática conhecida: CC BY 4.0 com crédito no formato "Música: "Nome da faixa" por Kevin MacLeod (incompetech.com) — Licenciada sob Creative Commons: By Attribution 4.0 — http://creativecommons.org/licenses/by/4.0/" (formato visto em posts que reproduzem o modelo, [Facebook](https://www.facebook.com/61563731376384/posts/-music-by-kevin-macleod-incompetechcom-cc-by-30/122109537164457712/)); não verifiquei o texto oficial nem se faixas dele geram claim de Content ID.
- Free Music Archive: não pesquisado (sem fonte). Cada faixa tem licença própria; só CC BY / CC BY-SA / CC0 servem para uso monetizado (NC não).
- Udio e Stable Audio (serviço pago online): termos e preços de 2026 não verificados.
- API da Pixabay: a FAQ não confirma se a API dá acesso a músicas/efeitos sonoros (historicamente só imagens e vídeos); downloads de música talvez precisem ser manuais.

## Efeitos sonoros (SFX): de onde baixar de forma automatizada e com licença comercial?

### Takeaway
Base ideal: Kenney (CC0, cliques, pops, UI, sci-fi), Freesound filtrado por CC0 via API, Pixabay SFX (licença Pixabay) e o bundle grátis Sonniss GDC (royalty-free, sem atribuição). Evitar BBC Sound Effects (licença RemArc, não comercial). Zapsplat grátis exige crédito.

### Cited Findings
- Freesound: cada som tem licença própria — CC0, CC BY 4.0 ou CC BY-NC 4.0 (além de uploads antigos Sampling+); CC BY exige crédito; NC não pode em produto que gera dinheiro — [HorizonX citando a FAQ do Freesound](https://horizonx.so/blog/ui-sound-effects)
- API Freesound v2: busca com token (`/apiv2/search/?query=...&token=API_KEY`) com filtros; baixar o arquivo ORIGINAL exige OAuth2 (`GET /apiv2/sounds/<id>/download/` com Bearer token) — [Freesound API Overview](https://freesound.org/docs/api/overview.html); [Freesound API Resources](https://freesound.org/docs/api/resources_apiv2.html)
- Exemplo real de pipeline: projeto open-source usa só sons Freesound com CC0 verificados um por um e baixa os "HQ previews" (que não exigem OAuth2), junto com pacotes Kenney — [GitHub Barty-Bart/motion-graphics LICENSES.md](https://github.com/Barty-Bart/motion-graphics/blob/main/skills/sound-effects/LICENSES.md)
- Kenney Interface Sounds: licença CC0 — [Kenney](https://kenney.nl/assets/interface-sounds); a página de suporte da Kenney diz que todos os assets são CC0 e atribuição não é necessária — [HorizonX](https://horizonx.so/blog/ui-sound-effects). Pacotes úteis: Interface Sounds, UI Audio, Digital Audio, Impact Sounds, Sci-fi Sounds (cliques, pops, "drop", "glitch", "computer noise", "powerup/phaser" para risers) — [GitHub LICENSES.md](https://github.com/Barty-Bart/motion-graphics/blob/main/skills/sound-effects/LICENSES.md)
- Sonniss GameAudioGDC: "completely royalty-free for any commercial work. No fees, no paperwork. Use them in ... YouTube videos you monetize" — [Sonniss](https://sonniss.com/gameaudiogdc/); bundle 2026 tem mais de 7,47 GB — [Reddit r/gamedev](https://www.reddit.com/r/gamedev/comments/1rslwd2/747gb_of_high_quality_sound_effects_the_sonniss/); sem atribuição, uso ilimitado e vitalício, mas proíbe treinar IA — [Mubert Blog](https://mubert.com/blog/free-sound-effects-video-libraries-licences)
- BBC Sound Effects: licença RemArc — só uso pessoal, educacional ou de pesquisa; não comercial — [BBC Sound Effects Licensing](https://sound-effects.bbcrewind.co.uk/licensing); [Hacker News](https://news.ycombinator.com/item?id=16864050)
- Zapsplat: sons CC0 podem ser usados sem atribuição por qualquer membro; na Standard License (grátis) os demais exigem crédito; a conta Gold paga remove a exigência — [Zapsplat FAQ](https://www.zapsplat.com/faq/); [noncopyrighted.com](https://noncopyrighted.com/creator/zapsplat/)
- Pixabay SFX segue a mesma licença Pixabay (grátis, sem atribuição, uso em redes sociais permitido) — [Pixabay FAQ](https://pixabay.com/service/faq/)
- Epidemic Sound inclui 250.000 efeitos sonoros (Soundly) em todos os planos — [Epidemic Sound Pricing](https://www.epidemicsound.com/pricing-and-plans/)

### Inferences
- Mapeamento sugerido: cliques/pops/blips → Kenney; whoosh → Freesound CC0 ou Sonniss; água/chuveiro e zumbido elétrico → Freesound CC0 (buscar "shower", "water running", "electrical hum", "transformer hum" com `filter=license:"Creative Commons 0"`) ou Sonniss; reações cartunescas (boing, slide whistle) → Freesound CC0 / Pixabay.
- Efeitos sonoros curtos quase nunca geram claim de Content ID (os riscos de Content ID estão na música), mas guardar log de licença igual.
- Síntese procedural com FFmpeg é 100% própria (sem licença de terceiros): ex. zumbido elétrico `ffmpeg -f lavfi -i "sine=frequency=60:duration=3" -f lavfi -i "sine=frequency=120:duration=3" -filter_complex amix ...`; "pop"/clique com `sine` + `afade` curtos; ruído de água/chuveiro com `anoisesrc=color=pink` + `lowpass/highpass`; whoosh com `anoisesrc` + `afade in/out` + `bandpass` variável. jsfxr/sfxr gera bips/powerups estilo 8-bit.

### Gaps
- Não verifiquei a página oficial de licença do jsfxr; sons gerados por sfxr costumam ser considerados do usuário, mas sem fonte nesta pesquisa.
- Não confirmei o filtro exato de licença na API Freesound (sintaxe `license:"Creative Commons 0"` é a usual, mas não lida na doc nesta sessão).
- Mixkit não pesquisado.

## Fontes: quais usar para títulos grossos arredondados e legendas, e as fontes do Windows podem ser queimadas no vídeo?

### Takeaway
Google Fonts podem ser usadas comercialmente, em qualquer superfície, sem atribuição (licença OFL na maioria). Fontes do Windows (Arial, Arial Black) também podem ser renderizadas em legendas/texto de vídeos comerciais, desde que viram imagem (não embutir o arquivo da fonte). Para o estilo "Isso existe?": Nunito Black, Fredoka, Baloo 2 ExtraBold; para legenda: Montserrat ExtraBold, Poppins Bold/Black ou Inter.

### Cited Findings
- Google Fonts: "Yes, you can use them commercially, and even include them within a product that is sold commercially."; "Yes, you can use Google Fonts within any logo."; "Yes, you can use the fonts on any surface." Licenças: principalmente SIL Open Font License, algumas Apache ou Ubuntu Font License — [Google Fonts FAQ](https://fonts.google.com/faq)
- Microsoft (fontes que vêm com o Windows): "Can I use the fonts to produce captions and text included in videos? We view this as the same as graphic files, providing the captions or text is rendered as a bitmap image, and the font files themselves are not embedded within the video file." — [Microsoft Font Redistribution FAQ](https://learn.microsoft.com/en-us/typography/fonts/font-faq)
- Microsoft não restringe vender itens/gráficos feitos com as fontes do Windows, exceto se o aplicativo for licenciado só para uso doméstico/estudante/não comercial; direitos extras (ex. embutir a fonte em app) via Monotype — [Microsoft Font Redistribution FAQ](https://learn.microsoft.com/en-us/typography/fonts/font-faq)
- Baloo 2 cobre Basic Latin e Latin Extended (856 caracteres mapeados) — [sinpes.com](https://sinpes.com/font/baloo-2/) (fonte secundária)

### Inferences
- Queimar texto com FFmpeg (`drawtext`/`subtitles` com libass) gera pixels no vídeo → enquadra na regra "rendered as a bitmap image" da Microsoft. Mesmo assim, preferir Google Fonts (OFL) porque o arquivo da fonte pode ficar dentro do repositório do projeto e ser redistribuído, o que não vale para Arial.
- Acentos do português (ã, ç, é, õ, â, ê, ô, à, í, ú) estão no bloco Latin-1 Supplement (U+00C0–U+00FF), incluído no subset "latin" básico do Google Fonts; Nunito, Fredoka, Baloo 2, Poppins, Montserrat e Inter devem cobrir. Verificar no pipeline com fontTools: `from fontTools.ttLib import TTFont; cmap=TTFont(p).getBestCmap(); all(ord(c) in cmap for c in "ãõçéêáâíóôúàÃÕÇÉ")`.
- Para o visual "Isso existe?" (sans grossa arredondada): Fredoka (pesos até 700, bem redonda), Nunito Black (900), Baloo 2 ExtraBold (800). Contorno preto grosso + sombra via `borderw`/`shadowx` do drawtext.
- Legenda legível em celular: Montserrat ExtraBold/Black ou Poppins Bold (estilo "legenda de Shorts"), Inter Bold para textos menores.

### Gaps
- Não verifiquei na página oficial de cada fonte (fonts.google.com/specimen/...) a lista de idiomas suportados; a cobertura do português é inferência pelo subset latin.
- Não li o texto completo da OFL (scripts.sil.org) nesta sessão; a permissão comercial vem da FAQ do Google Fonts.
- Fredoka: peso máximo (700) não confirmado nesta pesquisa.

## Orientação prática: como evitar claims de Content ID e como formatar atribuições?

### Takeaway
Os claims vêm quase sempre de música registrada por terceiros. Guardar prova de licença por faixa, evitar vídeos "só música", preferir CC0/geração própria, e colocar atribuição (quando exigida) na descrição/legenda do post.

### Cited Findings
- Música licenciada pode gerar claim mesmo assim, porque compositores registram faixas no Content ID; contestar com certificado ou contatar o criador — [Foxi Music Blog 2026](https://www.foximusic.com/blog/need-background-music-that-wont-trigger-content-id/); [Pixabay Blog](https://pixabay.com/blog/posts/how-to-clear-a-youtube-content-id-claim-with-a-pix-190/)
- Um claim de Content ID "may affect monetisation, visibility, or regional availability" — [Pixabay FAQ](https://pixabay.com/service/faq/)
- Atribuição CC BY 4.0: crédito adequado, link para a licença e indicação de mudanças — [HorizonX citando o deed CC BY 4.0](https://horizonx.so/blog/ui-sound-effects)
- YouTube permite monetizar conteúdo Creative Commons se a licença permite uso comercial; às vezes exige crédito — [YouTube License types](https://support.google.com/youtube/answer/2797468?hl=en)
- Uppbeat grátis exige o crédito fornecido; Channel Safelist só no pago — [Uppbeat Blog](https://uppbeat.io/blog/royalty-free-and-copyright-free-music/sponsored-post-music-licensing-a-2026-guide-for-creators-and-freelancers)

### Inferences
- Formato de crédito sugerido (descrição/legenda): `Música: "Título" — Autor (fonte) — Licença CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)`; `SFX: "nome" por usuário (freesound.org/s/ID) — CC BY 4.0`. CC0/Pixabay/Kenney: crédito opcional.
- O pipeline pode gerar o texto de crédito automaticamente a partir do `licencas.csv` e anexar à legenda do post.
- Regra de ouro para conta monetizada: só CC0, licença Pixabay (sem escudo), CC BY com crédito, geração própria (ACE-Step/FFmpeg) ou assinatura paga. Nunca NC, nunca RemArc (BBC), nunca MusicGen oficial, nunca Suno grátis.

### Gaps
- Não achei fonte confiável sobre o que canais educacionais estilizados (ex. estilo Kurzgesagt/infográficos) usam especificamente; a maioria parece usar trilha própria ou Epidemic/Artlist, mas sem fonte nesta pesquisa.
- Não verifiquei se o Instagram/TikTok fazem detecção automática específica contra faixas Pixabay (a FAQ só diz que essas plataformas também detectam e podem silenciar).
