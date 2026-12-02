#!/usr/bin/env python
"""QC automatico do video final.

Uso: python ferramentas\\qc_video.py <video.mp4> [--folha saida.png] [--n 9]

Checa: ffprobe (1080x1920, 30 fps, h264, yuv420p, aac 48 kHz, duracao de ate 180 s),
blackdetect, freezedetect, silencedetect, ebur128 (LUFS integrado e true peak) e gera uma
folha de contato PNG ao lado do video (<nome>_folha.png).
Codigo de saida 1 se alguma checagem for FALHA (AVISO nao reprova).
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ALVO_LUFS, TOL_LUFS, TP_MAX = -14.0, 1.0, -1.0


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--folha")
    ap.add_argument("--n", type=int, default=9)
    a = ap.parse_args()
    v = Path(a.video).resolve()
    if not v.exists():
        sys.exit(f"Nao achei {v}")

    res = []   # (status, texto)

    def ok(c, txt, aviso=False):
        res.append(("OK" if c else ("AVISO" if aviso else "FALHA"), txt))

    # ---- ffprobe
    p = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(v)]).stdout)
    vs = next((s for s in p["streams"] if s["codec_type"] == "video"), {})
    au = next((s for s in p["streams"] if s["codec_type"] == "audio"), {})
    num, den = (vs.get("avg_frame_rate", "0/1").split("/") + ["1"])[:2]
    fps = float(num) / float(den) if float(den) else 0
    dur = float(p["format"].get("duration", 0))
    ok(vs.get("width") == 1080 and vs.get("height") == 1920, f"Resolucao {vs.get('width')}x{vs.get('height')} (esperado 1080x1920)")
    ok(abs(fps - 30) < 0.01, f"Taxa de quadros {fps:.2f} fps (esperado 30)")
    ok(vs.get("codec_name") == "h264", f"Codec de video {vs.get('codec_name')} (esperado h264)")
    ok(vs.get("pix_fmt") == "yuv420p", f"Formato de pixel {vs.get('pix_fmt')} (esperado yuv420p)")
    ok(vs.get("profile") == "High", f"Perfil H.264 {vs.get('profile')} (esperado High)", aviso=True)
    ok(vs.get("color_space") == "bt709", f"Matriz de cor {vs.get('color_space')} (esperado bt709)", aviso=True)
    ok(au.get("codec_name") == "aac" and au.get("sample_rate") == "48000",
       f"Audio {au.get('codec_name')} {au.get('sample_rate')} Hz (esperado aac 48000)")
    ok(0 < dur <= 180.05, f"Duracao {dur:.2f} s (esperado ate 180 s)", aviso=True)
    if abs(float(vs.get("duration", dur)) - float(au.get("duration", dur))) > 0.3:
        ok(False, f"Video ({vs.get('duration')} s) e audio ({au.get('duration')} s) com duracoes diferentes")

    # ---- uma passada: black, freeze, silence, ebur128
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(v),
             "-vf", "blackdetect=d=0.5:pix_th=0.10,freezedetect=n=-60dB:d=2",
             "-af", "silencedetect=n=-50dB:d=1.5,ebur128=peak=true",
             "-f", "null", "-"])
    log = r.stderr
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)
    ok(not blacks, "Sem quadros pretos (>=0,5 s)" if not blacks else
       "Quadros pretos: " + ", ".join(f"{a_}-{b_}s" for a_, b_ in blacks))
    fs = re.findall(r"freeze_start: ([\d.]+)", log)
    fd = re.findall(r"freeze_duration: ([\d.]+)", log)
    ok(not fs, "Sem imagem congelada (>=2 s)" if not fs else
       "Imagem congelada: " + ", ".join(f"{s_}s por {d_}s" for s_, d_ in zip(fs, fd)))
    ss = re.findall(r"silence_start: (-?[\d.]+)", log)
    se = re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", log)
    sil = [f"{float(s_):.2f}s" for s_ in ss]
    ok(not ss, "Sem silencio longo (>=1,5 s)" if not ss else
       f"Silencio >=1,5 s em: {', '.join(sil)} (cauda final de ~1,2 s e normal ate certo ponto)", aviso=True)
    m = re.search(r"Summary:.*?I:\s+(-?[\d.]+) LUFS.*?LRA:\s+([\d.]+) LU.*?Peak:\s+(-?[\d.]+) dBFS", log, re.S)
    if m:
        lufs, lra, tp = float(m.group(1)), float(m.group(2)), float(m.group(3))
        ok(abs(lufs - ALVO_LUFS) <= TOL_LUFS, f"Loudness integrado {lufs:.1f} LUFS (alvo -14 +-1); LRA {lra:.1f} LU")
        ok(tp <= TP_MAX, f"True peak {tp:.1f} dBTP (limite {TP_MAX} dBTP; alvo -1,5)")
    else:
        ok(False, "Nao consegui ler o ebur128")

    # ---- folha de contato
    n = max(6, min(9, a.n))
    folha = Path(a.folha) if a.folha else v.with_name(v.stem + "_folha.png")
    cols = 3 if n > 6 else 3
    rows = (n + cols - 1) // cols
    tw, th = 360, 640
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * (th + 26) + (rows + 1) * 8), (24, 24, 28))
    folha.parent.mkdir(parents=True, exist_ok=True)
    tmp = folha.parent / "_qc_tmp"
    tmp.mkdir(exist_ok=True)
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 18)
    except Exception:
        f = ImageFont.load_default()
    for i in range(n):
        t = dur * (i + 0.5) / n
        fp = tmp / f"q{i}.png"
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(v),
             "-frames:v", "1", "-vf", f"scale={tw}:{th}", str(fp)])
        if fp.exists():
            im = Image.open(fp).convert("RGB")
            x = 8 + (i % cols) * (tw + 8)
            y = 8 + (i // cols) * (th + 26 + 8)
            sheet.paste(im, (x, y + 22))
            d.text((x + 2, y), f"t = {t:.1f} s", font=f, fill=(230, 230, 230))
            fp.unlink()
    try:
        tmp.rmdir()
    except OSError:
        pass
    sheet.save(folha)

    print(f"QC: {v.name}")
    for st, tx in res:
        print(f"[{st:5}] {tx}")
    print(f"Folha de contato: {folha}")
    nf = sum(1 for st, _ in res if st == "FALHA")
    na = sum(1 for st, _ in res if st == "AVISO")
    print(f"Resultado: {len(res) - nf - na} OK, {na} AVISO, {nf} FALHA")
    sys.exit(1 if nf else 0)


if __name__ == "__main__":
    main()
