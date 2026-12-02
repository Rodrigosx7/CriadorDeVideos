"""Apara o silêncio das pontas de cada audio/kokoro/sN.wav e ajusta sN.palavras.json.

Uso: python ferramentas/aparar_narracao.py episodios/epNNN-slug [--ini 0.06] [--fim 0.10] [--pausa 0.30] [--cauda 0.6]

Mantém `--ini` s antes da primeira fala e `--fim` s depois da última; desloca os tempos das palavras.
Com --pausa, regrava "duracao" de cada segmento no episodio.json = fala aparada + pausa
(o último segmento usa --cauda), para a locução ficar contínua.
O original de cada wav é guardado uma vez em audio/kokoro/original/.
"""
import argparse
import json
import shutil
import wave
from pathlib import Path

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta")
    ap.add_argument("--ini", type=float, default=0.06)
    ap.add_argument("--fim", type=float, default=0.10)
    ap.add_argument("--pausa", type=float, default=None)
    ap.add_argument("--cauda", type=float, default=0.6)
    a = ap.parse_args()
    ep = Path(a.pasta)
    kok = ep / "audio" / "kokoro"
    orig = kok / "original"
    orig.mkdir(exist_ok=True)
    dados = json.loads((ep / "episodio.json").read_text(encoding="utf-8"))
    for i, seg in enumerate(dados["segmentos"]):
        sid = seg["id"]
        wav, palj = kok / f"{sid}.wav", kok / f"{sid}.palavras.json"
        if not (orig / wav.name).exists() or (orig / wav.name).stat().st_mtime < wav.stat().st_mtime:
            shutil.copy2(wav, orig / wav.name)
            shutil.copy2(palj, orig / palj.name)
        with wave.open(str(orig / wav.name), "rb") as w:
            par = w.getparams()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
        sr = par.framerate
        idx = np.nonzero(np.abs(x.astype(float)) > 0.02 * 32768)[0]
        c0 = max(0, idx[0] - int(a.ini * sr))
        c1 = min(len(x), idx[-1] + int(a.fim * sr))
        with wave.open(str(wav), "wb") as w:
            w.setparams(par)
            w.writeframes(x[c0:c1].tobytes())
        off = c0 / sr
        pal = json.loads((orig / palj.name).read_text(encoding="utf-8"))
        for p in pal:
            p["inicio"] = round(max(0.0, p["inicio"] - off), 3)
            p["fim"] = round(max(0.0, p["fim"] - off), 3)
        palj.write_text(json.dumps(pal, ensure_ascii=False, indent=1), encoding="utf-8")
        dur = (c1 - c0) / sr
        if a.pausa is not None:
            ult = i == len(dados["segmentos"]) - 1
            seg["duracao"] = round(dur + (a.cauda if ult else a.pausa), 3)
        print(f"{sid}: {len(x) / sr:.2f}s -> {dur:.2f}s" + (f"  duracao {seg['duracao']}" if a.pausa is not None else ""))
    if a.pausa is not None:
        (ep / "episodio.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
