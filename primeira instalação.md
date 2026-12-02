# Primeira instalação do Na Prática

Abra no Codex a pasta extraída do Google Drive, a mesma que contém este arquivo e o `AGENTS.md`. Envie **“Leia o arquivo primeira instalação.”**

## Instruções para o Codex

Ao receber esse pedido, leia `AGENTS.md` e `.claude/skills/criar-video/SKILL.md`. Configure o ambiente no computador atual e execute os testes abaixo. Comece pelo inventário, aproveite o que já funciona e peça autorização antes de instalar ou baixar qualquer coisa, inclusive os modelos de voz. Agrupe os itens faltantes num único pedido. O setup pode ser feito sem compras, conexão de contas ou publicação. O usuário faz pessoalmente qualquer login.

O roteiro abaixo é para **Windows 11 x64 e PowerShell**. Em outro sistema ou arquitetura, confira primeiro a compatibilidade das ferramentas e adapte os comandos. Use a raiz da cópia local como diretório de trabalho. Se a pasta ainda estiver num ZIP ou com arquivos disponíveis apenas on-line, trabalhe com os arquivos extraídos e disponíveis localmente.

## O que deve vir na cópia do Drive

- Leve `AGENTS.md`, este arquivo, `.claude/skills/criar-video/` com `references/` e `assets/`, `.agents/skills/` com `criar-video/` e `agendar-post/`, `ferramentas/`, `ideias/` e os recursos autorizados. Confira se as pastas ocultas chegaram junto.
- Abra o Codex na raiz dessa cópia. As duas skills ficam disponíveis pelo próprio projeto, sem instalar skills na conta ou no computador. Para iniciar a criação depois dos testes, diga **“Faz um vídeo sobre…”** ou selecione `$criar-video` quando o seletor de skills estiver disponível.
- Leve as fontes com suas licenças, os efeitos e as trilhas usados na montagem, além de `recursos/registro-de-recursos.md`. Se `episodios/` ou `exportacoes/` não vierem porque estavam vazias, crie as duas na raiz.
- Deixe fora da cópia `.env`, arquivos de conta, chaves, tokens, configurações locais com credenciais, `.git/`, ambientes virtuais, `node_modules/`, caches e saídas temporárias. Recrie o ambiente Python no PC de destino. O fluxo de produção funciona sem Git, GitHub e Node.js.
- O acervo `recursos/formato-cartum-3d/` contém um painel de licença pessoal. Deixe essa pasta fora do pacote de terceiros, salvo se houver autorização de redistribuição dos conteúdos enviados. O fluxo padrão no Blender continua disponível, assim como as orientações escritas em `.claude/skills/criar-video/references/cartum-3d.md`. Os links desse documento para os exemplos locais dependem do acervo.

## 1. Inventário do computador

Confira a arquitetura, o espaço livre e quais executáveis existem. Localize o Blender no PATH, no diretório de instalação do Blender Foundation ou em `%LOCALAPPDATA%\Programs\blender-*\blender.exe`. O caminho do PC original, citado em `AGENTS.md` e no guia do estilo `bonecos`, é apenas uma referência. Use o caminho encontrado neste PC.

```powershell
[System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture
Get-Command py, python, blender, ffmpeg, ffprobe, winget -ErrorAction SilentlyContinue
py -3.12 --version
ffmpeg -version
ffprobe -version
```

Se um comando estiver ausente, continue o inventário. Confirme `ferramentas/importar_voz.py`, `ferramentas/audio_extra.py`, `ferramentas/montar_video.py` e `ferramentas/qc_video.py`. Confira também as fontes em `recursos/fontes/` e as bibliotecas em `recursos/musica/` e `recursos/sfx/`.

## 2. Instale as ferramentas que faltam

1. **Python 3.12 x64.** É a versão usada pelo ambiente de voz do projeto. Confirme `py -3.12 --version` depois da instalação. Se o launcher `py` não existir, use o caminho do `python.exe` 3.12 para criar o ambiente.
2. **Blender.** A máquina original usa a série 5.2. Procure essa série em uma distribuição oficial. Se instalar outra versão, valide um render EEVEE e os scripts antes de liberar a produção. Use o Python integrado ao Blender para scripts que importam `bpy`.
3. **FFmpeg e FFprobe.** Instale uma compilação para Windows que forneça `libx264`, AAC e os filtros `subtitles` (libass), `sidechaincompress`, `amix`, `loudnorm` e `ebur128`. Garanta que a pasta dos executáveis esteja no PATH da sessão. Se o instalador atualizar o PATH do usuário, abra um terminal novo e confira os dois executáveis.

Se usar WinGet, consulte `winget search` e `winget show --id <ID> --exact` para confirmar fornecedor, versão e arquitetura antes de instalar. Use as fontes oficiais se o pacote apropriado não aparecer. [Python para Windows](https://www.python.org/downloads/windows/) · [Blender para Windows](https://docs.blender.org/manual/en/latest/getting_started/installing/windows.html) · [FFmpeg para Windows](https://ffmpeg.org/download.html#build-windows) · [WinGet](https://learn.microsoft.com/windows/package-manager/winget/install)

## 3. Configure o Python do projeto

Se já houver um ambiente local funcional, reutilize-o e instale só as dependências ausentes. Se a cópia trouxe um ambiente de outro computador, peça autorização para movê-lo antes de criar o novo. Na raiz, com as instalações autorizadas, rode:

```powershell
py -3.12 -m venv 'ferramentas/.venv-voz'
$vozPython = (Resolve-Path -LiteralPath 'ferramentas/.venv-voz/Scripts/python.exe').Path
& $vozPython -m pip install --index-url https://download.pytorch.org/whl/cpu torch torchaudio
& $vozPython -m pip install numpy Pillow soundfile 'stable-ts==2.19.1' 'kokoro==0.9.4' phonemizer-fork espeakng-loader
& $vozPython -m pip check
& $vozPython -B -c 'import PIL, numpy, soundfile, torch, torchaudio, stable_whisper; from kokoro import KPipeline; print("Imports OK")'
```

Pare se algum comando falhar. Resolva incompatibilidades usando versões de PyTorch e TorchAudio compatíveis da mesma distribuição e repita os testes. O ambiente usa CPU para voz. A GPU do Blender é configurada à parte. Se a fonetização em português falhar, confira o carregamento do eSpeak NG e instale a versão oficial para Windows, se necessário e autorizado. [Python venv](https://docs.python.org/3.12/library/venv.html) · [PyTorch](https://pytorch.org/get-started/locally/) · [stable-ts](https://pypi.org/project/stable-ts/2.19.1/) · [Kokoro](https://pypi.org/project/kokoro/0.9.4/) · [eSpeak NG](https://github.com/espeak-ng/espeak-ng/releases)

Para rodar os comandos da skill que começam com `python ferramentas/...`, use `& $vozPython ferramentas/...` ou coloque a pasta `Scripts` do ambiente na frente do PATH dessa sessão. Assim, áudio, montagem e QC usam o mesmo Python que recebeu as dependências. Repita em terminais novos.

## 4. Teste antes de iniciar um episódio

1. **FFmpeg.** Use `ffmpeg -hide_banner -encoders` e `ffmpeg -hide_banner -filters` para conferir os codecs e filtros acima. Gere um clipe vertical sintético curto com áudio e legenda de teste. Abra com `ffprobe` e confirme MP4/H.264, áudio AAC e resolução de 1080×1920.
2. **Blender.** Rode `--version` com o executável encontrado e faça um render EEVEE simples em segundo plano, com `--factory-startup`. Confirme que o quadro pode ser aberto e ajuste o número de processos de render à GPU do computador.
3. **Voz.** Teste a guia Kokoro em português e gere um WAV com JSON de palavras. A primeira execução pode baixar os pesos da voz e o modelo Whisper `small`; obtenha autorização antes. Use o script abaixo e confira que o WAV tem áudio e que os tempos de palavras estão preenchidos.
4. **Montagem e QC.** Use um episódio descartável com uma fala curta, um quadro de Blender, uma trilha e um efeito da biblioteca. Rode `tempos_episodio.py`, `audio_extra.py episodio`, `montar_video.py` e `qc_video.py` conforme a skill. Grave os resultados num `build/` de teste, fora das exportações reais. Duração curta é esperada nessa prova; confira o relatório por qualquer falha real de áudio, vídeo ou legenda.

```powershell
$teste = Join-Path 'episodios' ('_teste-instalacao-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
$build = Join-Path $teste 'build'
New-Item -ItemType Directory -Path $build -Force | Out-Null
$wav = Join-Path $build 'voz-guia.wav'
& $vozPython -B 'ferramentas/voz_kokoro.py' 'Este é um teste de instalação.' $wav --voz pm_alex --modelo small
```

A produção usa a voz ElevenLabs definida na skill. A voz guia local permite testar a instalação sem conta nem créditos. Quando houver um MP3 do próprio usuário, `ferramentas/importar_voz.py` importa o áudio. Agendamento e publicação são etapas separadas e seguem `.agents/skills/agendar-post/SKILL.md` quando solicitadas.

Ao terminar, informe o que foi instalado, o caminho do Blender, qual Python usar, os testes que passaram e o que ficou pendente. Se um teste depender de download ou acesso ainda não autorizado, sinalize essa etapa como pendente. A instalação não inicia um episódio nem publica conteúdo.
