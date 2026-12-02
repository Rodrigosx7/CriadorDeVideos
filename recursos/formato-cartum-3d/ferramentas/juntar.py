# Junta a imagem renderizada com o som, normaliza em -14 LUFS (em duas passadas) e faz a versão leve pro celular.
#
#   sem voz: python -I ferramentas/juntar.py <video.mp4> <pasta/trilha.wav> <saida.mp4>
#   com voz: python -I ferramentas/juntar.py <video.mp4> <pasta/trilha.wav> <saida.mp4> <voz.wav>
#
# Com voz, ele usa musica.wav e efeitos.wav da mesma pasta da trilha. Cada faixa é medida e levada a um nível fixo; a
# música abaixa bastante quando a voz fala (sidechain) e os efeitos abaixam só um pouco.
import json, os, re, shutil, subprocess, sys

ent, trilha, saida = sys.argv[1:4]
voz = sys.argv[4] if len(sys.argv) > 4 else None
FF = shutil.which('ffmpeg') or r'C:\Users\Garapa\Desktop\VIDEOS VIRAIS 3D\maquina-preguica-3d\node_modules\ffmpeg-static\ffmpeg.exe'
VOZ_LUFS, MUSICA_LUFS, EFEITOS_LUFS = -16.0, -25.0, -23.0   # antes do sidechain: música ~9 LU abaixo da voz
NORMA = 'I=-14:TP=-1.5:LRA=11'

def lufs(arq):
    r = subprocess.run([FF, '-hide_banner', '-i', arq, '-af', 'ebur128=framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True, encoding='utf-8', errors='replace')
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)[-1])

if voz:
    pasta = os.path.dirname(trilha)
    mus, ef = os.path.join(pasta, 'musica.wav'), os.path.join(pasta, 'efeitos.wav')
    lv, lm, le = lufs(voz), lufs(mus), lufs(ef)
    gv, gm, ge = VOZ_LUFS - lv, MUSICA_LUFS - lm, EFEITOS_LUFS - le
    print(f'medido: voz {lv:.1f}, música {lm:.1f}, efeitos {le:.1f} LUFS; ganhos {gv:+.1f} / {gm:+.1f} / {ge:+.1f} dB')
    entradas = ['-i', ent, '-i', voz, '-i', mus, '-i', ef]
    base = (f'[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={gv:.2f}dB,asplit=3[v][sc1][sc2];'
            f'[2:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={gm:.2f}dB[m];'
            f'[3:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={ge:.2f}dB[e];'
            '[m][sc1]sidechaincompress=threshold=0.04:ratio=4:attack=20:release=380[md];'
            '[e][sc2]sidechaincompress=threshold=0.08:ratio=1.8:attack=15:release=250[ed];'
            '[v][md][ed]amix=inputs=3:normalize=0')
else:
    entradas = ['-i', ent, '-i', trilha]
    base = '[1:a]aformat=sample_rates=48000:channel_layouts=stereo'

# primeira passada: mede o som já mixado
r = subprocess.run([FF, '-hide_banner', *entradas, '-filter_complex', f'{base},loudnorm={NORMA}:print_format=json[a]', '-map', '[a]', '-f', 'null', '-'],
                   capture_output=True, text=True, encoding='utf-8', errors='replace', check=True)
m = json.loads(re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr).group(0))
ln = (f"loudnorm={NORMA}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
      f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
# segunda passada: aplica; a imagem não é recomprimida
subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error', *entradas, '-filter_complex', f'{base},{ln},aresample=48000[a]', '-map', '0:v', '-map', '[a]',
                '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', '-movflags', '+faststart', saida], check=True)
print('pronto:', saida)

# versão do celular: 720p, cabe nos 30 MB do envio
info = subprocess.run([FF, '-hide_banner', '-i', saida], capture_output=True, text=True, encoding='utf-8', errors='replace').stderr
h, mi, se = info.split('Duration: ')[1].split(',')[0].split(':')
dur = int(h) * 3600 + int(mi) * 60 + float(se)
kbps = int((26.5 * 8 * 1024) / dur - 128)
cel = os.path.splitext(saida)[0] + '-celular.mp4'
subprocess.run([FF, '-y', '-hide_banner', '-loglevel', 'error', '-i', saida, '-vf', 'scale=720:1280', '-c:v', 'libx264', '-preset', 'medium',
                '-b:v', f'{kbps}k', '-maxrate', f'{int(kbps * 1.4)}k', '-bufsize', f'{kbps * 2}k', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', cel], check=True)
print('celular:', cel, os.path.getsize(cel) // 1024, 'KB')
