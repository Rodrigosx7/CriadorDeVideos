# TTS em pt-BR e alinhamento palavra a palavra para pipeline de Shorts/Reels (Python + FFmpeg, Windows 11, AMD RX 6600)

Pesquisa feita em 25/11/2026. Os preços estão em USD. Não encontrei preço oficial em BRL em nenhuma das páginas consultadas (lacuna). Como regra prática, 1 vídeo de 35 a 50 s tem cerca de 500 a 800 caracteres de roteiro em pt-BR. Isso é estimativa minha, não vem de fonte.

## TTS pago na nuvem com direito comercial: preço, vozes masculinas pt-BR e timestamps por palavra

### Takeaway
O ElevenLabs Starter (US$ 6/mês, 30k créditos) é o plano mais barato que dá licença comercial e já devolve timestamps por caractere. O Azure Neural é a opção mais barata com bastante volume: 0,5M caracteres grátis por mês dão algo como 600 a 1000 vídeos curtos, e o evento WordBoundary entrega o tempo de cada palavra sem precisar de alinhador. O Amazon Polly (Thiago Neural) também devolve marcas por palavra. Nas fontes que consultei, o OpenAI TTS e o Google Chirp 3 HD não mostram timestamps por palavra.

### Cited Findings
**ElevenLabs**
- Planos mensais: Free US$ 0 (10k créditos), Starter US$ 6 (30k), Creator US$ 22 (121k), Pro US$ 99 (600k), Scale US$ 299 (1,8M), Business US$ 990 (6M). No anual são 2 meses grátis (Starter sai por US$ 60/ano). — [ElevenLabs Pricing](https://elevenlabs.io/pricing)
- O Starter traz "Commercial License", uso comercial de música e Dubbing Studio. Na Black Friday de 2026 o primeiro mês custa US$ 1 (até 1º/dez), e a página fala em até 55% de desconto. — [ElevenLabs Pricing](https://elevenlabs.io/pricing)
- O plano Free não inclui licença comercial e "cannot be used for any commercial purpose". — [ElevenLabs Help Center](https://elevenlabs.io/docs/help-center/legal/can-i-publish-the-content-i-generate-on-the-platform)
- O Free exige atribuição, com "elevenlabs.io" ou "11.ai" no título do que for publicado. — [mrktcorrect (secundária)](https://mrktcorrect.com/blog/elevenlabs-free-plan); confirmado por [Licenseware wiki (secundária)](https://wiki.licenseware.io/wiki/elevenlabs-terms-commercial-rights-and-prohibited-use/). A licença comercial dos planos pagos continua valendo para o conteúdo criado enquanto a assinatura estava ativa. — mesma fonte Licenseware
- O Starter rende cerca de 150k caracteres nos modelos Flash/Turbo (0,5 crédito por caractere) e 75k nos Multilingual v2/v3 (1 crédito por caractere). — [BenchLM (secundária, cita a página oficial)](https://benchlm.ai/elevenlabs/pricing)
- A 1 crédito por caractere, 30k créditos dão cerca de 30 minutos de fala. O Free (10k) dá cerca de 10 min. — [Cartesia (secundária, concorrente)](https://www.cartesia.ai/learn/elevenlabs-pricing)
- O endpoint "Create speech with timing" (`/v1/text-to-speech/{voice_id}/with-timestamps`) devolve "timestamp information for each character" do texto original e do texto normalizado (campos `alignment` e `normalized_alignment`). Os timestamps são por caractere, e é preciso juntar em palavras do lado do cliente. — [ElevenLabs Docs](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps)

**Azure Speech (Microsoft)**
- O tier Free (F0) dá 0,5 milhão de caracteres Neural grátis por mês. — [Azure pricing (oficial)](https://azure.microsoft.com/en-us/pricing/details/speech/)
- O Neural pago custa cerca de US$ 15 por 1M de caracteres (preço US East), com tiers de compromisso a partir de US$ 960 por 80M. — [Bland AI (secundária)](https://www.bland.ai/blog/azure-text-to-speech-review); [PyAI (secundária)](https://pyai.com/blog/azure-speech-pricing)
- O evento `WordBoundary` "is raised at the beginning of each new spoken word, punctuation, and sentence" e informa o offset em ticks desde o início do áudio, além da posição do caractere no texto/SSML. A documentação cita como uso típico "decide when and for how long to highlight words as they're spoken". — [Azure docs: How to synthesize speech](https://docs.azure.cn/en-us/ai-services/speech-service/how-to-speech-synthesis)
- Há amostra oficial em Python (`speech_synthesis_word_boundary_event`, com `speech_synthesizer.synthesis_word_boundary.connect(...)`). — [Azure-Samples GitHub](https://github.com/Azure-Samples/cognitive-services-speech-sdk/blob/master/samples/python/console/speech_synthesis_sample.py)
- O Speech CLI 1.33/1.34 passou a gerar os eventos de word boundary na saída. — [Azure release notes](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/releasenotes)
- Quem pergunta sobre uso comercial do edge-tts recebe da equipe Microsoft a orientação de usar o Azure AI Speech, "which provides commercial usage rights for audio generated through its paid text-to-speech service". — [Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/6073502/commercial-licensing-clarification-edge-read-aloud)

**Google Cloud TTS**
- Chirp 3: HD custa US$ 30 por 1M de caracteres, com o primeiro 1M grátis por mês. Neural2 custa US$ 16/1M e Studio US$ 160/1M. — [AurionX (secundária)](https://aurionx.ai/ai/text-to-speech/google-cloud-tts/). Não consegui confirmar na página oficial de preços (lacuna).
- As vozes Chirp 3 HD seguem o padrão `<locale>-Chirp3-HD-<Nome>` (ex.: Charon, Fenrir, Orus, Puck, Algenib… masculinas). O catálogo oficial lista os locales com essas vozes. — [Google voice list](https://docs.cloud.google.com/text-to-speech/docs/list-voices-and-types)
- O Chirp 3 HD tem uma seção de "SSML support" na documentação, e SSML não funciona em requisições de streaming. Um usuário relatou que as vozes Chirp3 HD não aceitam SSML na síntese longa e que os recursos de "markup" (pausas) só existem no Chirp 3 HD. — [Google Chirp 3 HD docs](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd); [Google Developer forum](https://discuss.google.dev/t/chirp3-hd-voices-dont-support-markup-field-in-long-audio-synthesis/185977)

**OpenAI TTS**
- gpt-4o-mini-tts: US$ 0,60 por 1M de tokens de texto na entrada e US$ 12 por 1M de tokens de áudio na saída, o que dá cerca de US$ 0,015 por minuto de fala gerada. — [AIHubMix (secundária)](https://aihubmix.com/model/gpt-4o-mini-tts); [TheRouter (secundária)](https://therouter.ai/models/openai--gpt-4o-mini-tts/); página oficial: [OpenAI pricing](https://developers.openai.com/api/docs/pricing)
- O modelo aceita `instructions` para controlar o estilo (ex.: "Speak in a cheerful and positive tone"). — [OpenAI TTS guide](https://developers.openai.com/api/docs/guides/text-to-speech)
- Os Service Terms exigem "Customer must clearly disclose that generated speech is AI-generated" e proíbem remover os indicadores de origem IA. — [OpenAI Service Terms](https://openai.com/policies/service-terms/)

**Amazon Polly**
- Vozes pt-BR: Thiago (Neural, masculina), Camila (Neural/Generative/Standard), Vitória (Neural/Standard), Ricardo (Standard, masculina). — [AWS Polly Features](https://aws.amazon.com/polly/features/); [AWS Neural voices](https://docs.aws.amazon.com/polly/latest/dg/neural-voices.html)
- Neural custa US$ 16 por 1M de caracteres, incluindo os pedidos de Speech Marks. — [AWS Polly Pricing](https://aws.amazon.com/polly/pricing/)
- Tier grátis: 1M de caracteres por mês para Neural (5M para Standard). Pelo blog da AWS, vale nos 12 primeiros meses. — [AWS ML Blog](https://aws.amazon.com/blogs/machine-learning/upgrade-your-amazon-polly-voices-to-neural-with-one-line-of-code/)
- Speech Marks do tipo `word` vêm em JSON, por exemplo `{"time":373,"type":"word","start":5,"end":8,"value":"had"}`, com o tempo em ms e o offset no texto. É uma requisição separada da que gera o áudio. — [AWS Speech mark output](https://docs.aws.amazon.com/polly/latest/dg/output.html); um usuário relata dessincronização ao fazer as duas requisições separadas: [AWS re:Post](https://repost.aws/questions/QUzbBJ3EE-SpGfstBE3GjjHw/how-to-sync-amazon-polly-speech-and-time-stamps)

### Inferences
- Para um volume de ~30 vídeos/mês (~25k caracteres), o Azure F0 resolve sem custo e com timestamps nativos. O ElevenLabs Starter também cabe (30k créditos no Multilingual, cerca de 1.000 caracteres por vídeo), mas fica no limite. Com Flash/Turbo dá cerca de 150k caracteres.
- O ElevenLabs continua sendo a referência de naturalidade/prosódia (isso é consenso de mercado, não medi nesta pesquisa). O Azure Antonio/Francisca soa mais "locutor de sistema", mas é estável e previsível para automação.
- O OpenAI fica na faixa de US$ 0,01 a US$ 0,015 por vídeo, mas exige alinhamento à parte. O Google Chirp 3 HD também, até prova em contrário.
- Os timestamps por caractere do ElevenLabs se convertem facilmente em palavra: agrupar os caracteres entre espaços e pegar o início do primeiro e o fim do último.

### Gaps
- Não confirmei na documentação oficial a lista atual de vozes pt-BR do Azure (pt-BR-AntonioNeural, FranciscaNeural, ThalitaNeural, vozes multilíngues/HD).
- Não confirmei se o Google Chirp 3 HD devolve `timepoints`. Normalmente isso depende de `<mark>` em SSML, e as fontes sugerem que o suporte a SSML no Chirp 3 HD é limitado.
- Não encontrei avaliação independente e com fonte da qualidade pt-BR do gpt-4o-mini-tts (há relatos de sotaque "estrangeiro" em vozes OpenAI fora do inglês, mas sem fonte confiável).
- Os preços em BRL não aparecem nas fontes. O ElevenLabs cobra em USD e pode haver IOF no cartão.

## TTS local/gratuito open-source em pt-BR: qualidade, licença comercial e execução em CPU/AMD no Windows

### Takeaway
Para uso comercial local, as opções seguras são Kokoro (Apache 2.0, 3 vozes pt-BR, leve, roda em CPU), Chatterbox Multilingual (MIT, tem pack pt-BR dedicado, mais pesado) e Piper pt_BR-faber (dataset CC0, mas o modelo base é em inglês, ver ressalva). XTTS-v2 e os pesos oficiais do F5-TTS são não comerciais. O edge-tts não tem licença comercial clara da Microsoft.

### Cited Findings
- **Kokoro (hexgrad)**: modelo de 82M parâmetros com "Apache-licensed weights" que "can be deployed anywhere from production environments to personal projects". Tem `lang_code='p'` para "Brazilian Portuguese pt-br" e usa espeak-ng como fallback. — [hexgrad/kokoro GitHub](https://github.com/hexgrad/kokoro)
- Vozes pt-BR do Kokoro: `pf_dora` (feminina), `pm_alex` e `pm_santa` (masculinas). — [kokoroweb.app](https://kokoroweb.app/voices); [deAPI (3 vozes BR)](https://deapi.ai/lp/en/kokoro-tts)
- Um guia de licenças diz que o Kokoro empata com o NVIDIA Magpie e fica um ponto à frente das vozes generativas do Amazon Polly num ranking (score 1064). — [Cartesia (secundária, concorrente)](https://www.cartesia.ai/learn/open-source-tts). O ranking é geral e provavelmente centrado em inglês.
- **Chatterbox (Resemble AI)**: Multilingual cobre 23 idiomas, incluindo português, "Licensed under MIT". Há "Single Language Pack" `ResembleAI/Chatterbox-Multilingual-pt-br`. — [HF ResembleAI/chatterbox](https://huggingface.co/ResembleAI/chatterbox); [GitHub](https://github.com/resemble-ai/chatterbox)
- O Chatterbox Multilingual v3 informa CER de 0,35% no pt-BR e embute marca d'água no áudio (watermarking). — [Resemble AI blog](https://www.resemble.ai/resources/chatterbox-multilingual-v3-tts-with-embedded-watermarking-for-25-languages)
- **Piper pt_BR-faber-medium**: o repositório piper-voices tem licença MIT. O MODEL_CARD do faber diz dataset com "License: CC0" (OHF-Voice/voice-datasets) e "Finetuned from the U.S. English hifi_tts_92 base model". Foi retreinado há cerca de 2 semanas e exige Piper ≥ 1.5. — [faber MODEL_CARD](https://huggingface.co/rhasspy/piper-voices/blob/main/pt/pt_BR/faber/medium/MODEL_CARD); [piper-voices](https://huggingface.co/rhasspy/piper-voices/tree/main/pt/pt_BR/faber)
- A licença de cada voz Piper está no MODEL_CARD, não há flag central. O faber-medium é a voz pt-BR que funcionou num teste de terceiro. A `pt_BR-edresson-low` deu erro. — [Quick TTS (secundária)](https://quick-tts.com/blog/piper-voices-ranked.html)
- **Coqui XTTS-v2**: a licença CPML permite uso pessoal, de pesquisa e hobby, mas proíbe uso comercial (inclusive "ad-supported content"). A Coqui fechou em jan/2024, então ninguém vende licença comercial hoje. — [PromptQuorum (secundária)](https://www.promptquorum.com/power-local-llm/local-tts-voice-cloning-piper-coqui-xtts); discussão: [coqui-ai/TTS #3490](https://github.com/coqui-ai/TTS/issues/3490); [HF XTTS-v2 discussion #120](https://huggingface.co/coqui/XTTS-v2/discussions/120)
- **F5-TTS**: código MIT, pesos oficiais CC BY-NC 4.0. Para produto comercial só serve um modelo retreinado do zero. — [micdrop.dev](https://micdrop.dev/blog/open-source-voice-cloning); [Cartesia](https://www.cartesia.ai/learn/open-source-tts). O fine-tune comunitário `firstpixel/F5-TTS-pt-br` foi treinado com 330+ h de pt-BR e tem pasta própria de licença. — [HF firstpixel/F5-TTS-pt-br](https://huggingface.co/firstpixel/F5-TTS-pt-br); [PromptLayer](https://www.promptlayer.com/models/f5-tts-pt-br/)
- **Kokoro pt-BR minúsculo**: `Haple/tiny-voca-ptbr-kokoro` tem 4,5M parâmetros, 2 vozes (M/F) e é um único ONNX de 21 MB. — [HF Haple](https://huggingface.co/Haple/tiny-voca-ptbr-kokoro)
- **edge-tts**: a equipe Microsoft no Q&A redireciona perguntas de uso comercial para o Azure AI Speech pago. — [Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/6073502/commercial-licensing-clarification-edge-read-aloud). Um site de terceiros (edge-tts.com) diz que os arquivos são "yours to use freely… commercial", mas não é da Microsoft. — [edge-tts.com/terms](https://edge-tts.com/terms/)

### Inferences
- **Kokoro** é o melhor custo-benefício local e comercial. Roda bem em CPU (82M parâmetros, existe ONNX) e não precisa de CUDA. A qualidade pt-BR deve ser inferior a ElevenLabs/Azure, porque a fonética depende do misaki/espeak para português. Vale testar `pm_alex`.
- **Chatterbox pt-br** deve ter mais naturalidade e clonagem, mas é PyTorch pesado. No Windows com AMD sem CUDA vai rodar em CPU, lento mas viável para 50 s de áudio em lote. DirectML/ROCm no Windows para esse modelo não foi verificado. Tem marca d'água embutida.
- **Piper faber** é muito rápido (ONNX, CPU), mas é uma voz só e soa "robótica". Ressalva de licença: o modelo base hifi_tts_92 vem do dataset Hi-Fi TTS, que em geral é CC BY 4.0 (não verifiquei nesta pesquisa). Pode exigir atribuição.
- XTTS-v2, F5-TTS (pesos oficiais) e Fish Speech/OpenAudio (não verificado) devem ser tratados como não comerciais até prova em contrário. Os vídeos são monetizados, então ficam fora.
- edge-tts: risco jurídico. Usa endpoint não documentado do Edge Read Aloud, sem licença comercial explícita. Melhor evitar num canal monetizado e usar o Azure F0 oficial, que tem as mesmas vozes neurais.

### Gaps
- Não pesquisei a licença atual do Fish Speech/OpenAudio S1 (historicamente CC BY-NC-SA nos pesos).
- Não li o arquivo de licença do `firstpixel/F5-TTS-pt-br`. Como é fine-tune dos pesos CC BY-NC, provavelmente herda a restrição NC.
- Não há benchmark com fonte de MOS pt-BR comparando Kokoro, Chatterbox, Piper e serviços de nuvem.
- Não há dados com fonte sobre aceleração AMD no Windows (DirectML/ROCm) para Kokoro ou Chatterbox.

## Regras legais e de plataforma: rótulos de IA e atribuição

### Takeaway
Uma narração TTS genérica, que não imita pessoa real, em conteúdo educativo não exige o rótulo de "conteúdo sintético realista" no YouTube. Já Meta e TikTok pedem rótulo para áudio/voz IA realista. O maior risco de monetização é a política de "inauthentic content" do YouTube (conteúdo em massa por template), não a voz IA em si.

### Cited Findings
- YouTube: a divulgação é exigida para conteúdo realista que "a viewer could easily mistake for a real person, place, scene, or event". Entre os exemplos está "synthetically generating a person's voice to narrate a video" (sobre a imagem/voz de pessoa real). Não exige para animação claramente irreal nem para uso de IA "for productivity, like generating scripts… or automatic captions". — [YouTube Blog](https://blog.youtube/news-and-events/disclosing-ai-generated-content/)
- O YouTube pode rotular automaticamente conteúdo detectado como IA ou com metadados C2PA. Rótulos de C2PA ou de revisão manual não podem ser removidos. — [YouTube Help](https://support.google.com/youtube/answer/14328491)
- Uma fonte secundária afirma que "AI voiceover that doesn't mimic a specific real person" fica fora da regra no YouTube. — [Sideshift (secundária)](https://sideshift.app/blog/ai-labels)
- Política de monetização do YouTube (atualizada em 15/07/2025, "inauthentic content"): viola quem faz "AI-generated content made with generic or unoriginal templates giving the impression of mass production without adding the creator's original, authentic insights". — [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392)
- Uma fonte secundária classifica como alto risco "Hundreds of AI-voiced slideshows built from one template" e diz que conteúdo IA não é desmonetizado por padrão. — [Exemplary.ai](https://exemplary.ai/blog/youtube-inauthentic-content-policy)
- Instagram/Meta: rótulo "AI info" para vídeo, áudio e imagem quando há indicadores de IA ou quando o criador declara. — [Meta Newsroom](https://about.fb.com/news/2024/04/metas-approach-to-labeling-ai-generated-content-and-manipulated-media/). O Instagram exige rótulo em "realistic-sounding audio" criado ou alterado com IA, e a tabela de uma fonte secundária lista "Reels with realistic AI voiceovers: Yes". — [Hootsuite (secundária, cita help.instagram.com)](https://blog.hootsuite.com/ai-disclosure-policy-for-instagram/)
- TikTok: pede divulgação proativa de conteúdo gerado ou significativamente editado com IA, sobretudo "synthetic faces, voices" realistas, por texto na tela/legenda ou pelo toggle "AI-generated content". Também rotula automaticamente por metadados, e esse rótulo não pode ser removido. — [Sideshift (secundária, cita TikTok seller university)](https://sideshift.app/blog/ai-labels)
- Um estudo no Journal of Consumer Research associou rótulos AIGC no TikTok a 7 a 8% menos engajamento. — [Sideshift citando JCR](https://sideshift.app/blog/ai-labels)
- O requisito de divulgação do EU AI Act (art. 50) entrou em vigor em 02/08/2026. — [Sideshift](https://sideshift.app/blog/ai-labels)
- ElevenLabs Free: sem uso comercial e com atribuição "elevenlabs.io"/"11.ai" no título. — fontes na seção 1
- O OpenAI exige divulgação clara de que a fala é IA. — [OpenAI Service Terms](https://openai.com/policies/service-terms/)
- O Chatterbox v3 embute marca d'água no áudio. — [Resemble AI](https://www.resemble.ai/resources/chatterbox-multilingual-v3-tts-with-embedded-watermarking-for-25-languages)

### Inferences
- A configuração atual (ElevenLabs Free) é incompatível com monetização, mesmo com atribuição, porque o Free proíbe qualquer uso comercial.
- Prática segura: ativar o rótulo de IA no Instagram/TikTok quando a voz for realista, e no YouTube declarar "No" para narração genérica de mascote/animação (ou "Yes" por precaução). Mencionar "narração gerada por IA" na descrição atende também à exigência do OpenAI, caso use OpenAI.
- Para evitar "inauthentic content": variar formato, roteiro e visual, e ter valor educativo/perspectiva própria. A voz TTS não é o problema, o template repetido é.

### Gaps
- Não li direto as páginas oficiais de ajuda do TikTok e do Instagram (os trechos vêm de fontes secundárias que as citam).
- Não verifiquei se há regra específica no Brasil (ex.: TSE, só eleitoral, ou PL 2338/2023 de IA) aplicável a conteúdo educativo.

## Alinhamento palavra a palavra (karaokê) sem CUDA no Windows

### Takeaway
Como o texto exato já é conhecido, o melhor caminho local é o **alinhamento forçado** com `stable-ts` (`model.align(audio, texto, language='pt')`, sobre Whisper/faster-whisper em CPU). A alternativa é WhisperX em CPU (`--device cpu --compute_type int8`, alinhamento wav2vec2 para português). whisper.cpp com Vulkan roda na RX 6600, mas só transcreve, não força o texto. O MFA é o mais preciso no nível fonético, porém mais complexo de instalar. Melhor ainda é usar um TTS que já devolva os tempos (Azure WordBoundary, ElevenLabs with-timestamps, Polly speech marks) e dispensar o alinhador.

### Cited Findings
- **stable-ts**: "modifies OpenAI's Whisper to produce more reliable timestamps" e permite reagrupar palavras em segmentos. — [PyPI stable-ts](https://pypi.org/project/stable-ts/2.5.0/)
- Exemplo do mantenedor com texto conhecido: `model.align('story.mp3', text, language='en')` e depois `result.to_srt_vtt(..., segment_level=False, word_level=True)`, com funções de regroup (`split_by_gap`, `merge_by_gap(max_words=...)`, `split_by_punctuation`). — [stable-ts Discussion #162](https://github.com/jianfch/stable-ts/discussions/162). Também aceita modelos HF/distil-whisper. — [stable-ts #378](https://github.com/jianfch/stable-ts/issues/378)
- **faster-whisper**: há relato de que a precisão dos timestamps por palavra é menor que no whisper-timestamped, porque os métodos são diferentes. — [faster-whisper #759](https://github.com/SYSTRAN/faster-whisper/issues/759)
- **WhisperX**: roda em CPU com `whisperx audio.wav --compute_type int8 --device cpu`. Faz o alinhamento com `whisperx.load_align_model(language_code=...)` (wav2vec2 por idioma) e `whisperx.align(...)`. — [m-bain/whisperX](https://github.com/m-bain/whisperx). O alinhamento usa um segundo modelo para "align text transcribed by Whisper to the original audio". — [whisperX #910](https://github.com/m-bain/whisperX/issues/910)
- Modelo wav2vec2 português disponível no HF: `jonatasgrosman/wav2vec2-xls-r-1b-portuguese` (áudio a 16 kHz). — [HF](https://huggingface.co/jonatasgrosman/wav2vec2-xls-r-1b-portuguese)
- **whisper.cpp + Vulkan**: o lemonade-sdk publica builds para Windows com Vulkan ("Any GPU with a Vulkan 1.3-capable driver — AMD, NVIDIA, Intel"), além de ROCm/CPU. — [lemonade-sdk/whisper.cpp-amd](https://github.com/lemonade-sdk/whisper.cpp-amd). Há relato de uso no Windows 11 com AMD via Vulkan. — [SubtitleEdit #10200](https://github.com/SubtitleEdit/subtitleedit/issues/10200). Num benchmark de terceiro, uma Vega 56 via Vulkan transcreveu um arquivo em ~3m22s. — [whisper-windows-mcp](https://mcpservers.org/servers/eviscerations/whisper-windows-mcp)
- **Montreal Forced Aligner**: `mfa align CORPUS DICTIONARY ACOUSTIC_MODEL OUTPUT` usa modelo acústico pré-treinado. — [MFA docs](https://montreal-forced-aligner.readthedocs.io/en/latest/user_guide/workflows/alignment.html). O MFA 3.0 treina modelos com vários dialetos (ex.: português brasileiro e europeu juntos) e tem `mfa adapt` para adaptar ao corpus. — [arXiv 2606.18466](https://arxiv.org/html/2606.18466v1). Coleção de modelos e dicionários: [mfa-models](https://github.com/MontrealCorpusTools/mfa-models)
- Whisper large-v2 tem WER de 14,5% num dataset pt-BR de ~17 h. — [arXiv 2409.15350](https://arxiv.org/pdf/2409.15350). Isso importa para a transcrição, não para o alinhamento forçado com texto conhecido.
- **Timestamps nativos de TTS**: Azure WordBoundary (offset em ticks por palavra), ElevenLabs with-timestamps (por caractere), Polly speech marks `word` (ms). — fontes na seção 1

### Inferences
- **Recomendação A (mais simples e precisa)**: usar um TTS com timestamps nativos (Azure F0 com WordBoundary, ou ElevenLabs Starter com /with-timestamps) e gerar o .ass direto em Python. Não há erro de reconhecimento, a sincronia é exata e não depende da GPU.
- **Recomendação B (TTS local sem timestamps, ex.: Kokoro/Chatterbox/OpenAI)**: `stable-ts` com `model.align(wav, roteiro, language='pt')`, modelo `small` ou `medium` em CPU. Com 50 s de áudio deve levar poucos segundos a dezenas de segundos em CPU (estimativa). O alinhamento forçado com texto conhecido evita os erros de transcrição (WER) e mantém a grafia exata do roteiro na legenda. Saída word-level em SRT/VTT/ASS ou JSON, depois converter para ASS com `\k` ou um evento por palavra e queimar no FFmpeg (`subtitles=`/`ass=`).
- WhisperX em CPU funciona, mas o ganho dele é a transcrição em lote rápida com CUDA. Sem CUDA e com texto conhecido, o stable-ts.align é mais direto. Kokoro também gera `ps` (fonemas) e tokens por chunk, o que talvez permita tempos aproximados, mas não verifiquei.
- whisper.cpp com Vulkan acelera a transcrição na RX 6600, mas não força o roteiro. Faz sentido só se precisar transcrever áudio sem texto.
- MFA, aeneas e Gentle: o MFA é preciso, mas exige conda, dicionário pt-BR e passos extras. O Gentle é só inglês (conhecimento geral, sem fonte aqui). O aeneas trabalha mais no nível de frase/fragmento. Para karaokê de uma palavra por vez, stable-ts ou timestamps nativos bastam.

### Gaps
- Não encontrei benchmark com fonte de precisão de alinhamento por palavra em pt-BR comparando stable-ts, WhisperX e MFA.
- Não verifiquei se aeneas e Gentle ainda são mantidos e se instalam no Windows em 2026.
- Não confirmei o modelo de alinhamento padrão do WhisperX para "pt" (pode ser um wav2vec2 VoxPopuli/torchaudio ou do jonatasgrosman).
- Os tempos de execução em CPU do stable-ts no hardware do usuário são estimativas. Precisam de teste local.
