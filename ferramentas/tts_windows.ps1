# Narração PROVISÓRIA com a voz offline do Windows (sem custo, sem internet).
# Uso: powershell -NoProfile -File tts_windows.ps1 -ArquivoTexto in.txt -Saida out.wav [-Voz "Microsoft Maria Desktop"] [-Velocidade 1]
param(
  [Parameter(Mandatory = $true)][string]$ArquivoTexto,
  [Parameter(Mandatory = $true)][string]$Saida,
  [string]$Voz = "Microsoft Maria Desktop",
  [int]$Velocidade = 1
)
Add-Type -AssemblyName System.Speech
$texto = Get-Content -Raw -Encoding UTF8 $ArquivoTexto
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice($Voz)
$s.Rate = $Velocidade
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(48000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$s.SetOutputToWaveFile($Saida, $fmt)
$s.Speak($texto)
$s.Dispose()
