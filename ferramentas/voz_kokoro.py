"""Narração local com Kokoro (pt-BR) + tempos por palavra com stable-ts.

Uso:
  ferramentas/.venv-voz/Scripts/python.exe ferramentas/voz_kokoro.py "texto" saida.wav [--voz pm_alex] [--vel 1.0]

Gera saida.wav (24 kHz) e saida.palavras.json com [{"palavra", "inicio", "fim"}].
Vozes pt-BR do Kokoro: pm_alex, pm_santa (masculinas), pf_dora (feminina).
"""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf


def sintetizar(texto, saida, voz, vel):
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="p")  # p = português brasileiro
    partes = [audio for _, _, audio in pipe(texto, voice=voz, speed=vel)]
    audio = np.concatenate([np.asarray(a) for a in partes])
    sf.write(saida, audio, 24000)
    return len(audio) / 24000


def alinhar(wav, texto, modelo="small"):
    import stable_whisper
    m = stable_whisper.load_model(modelo, device="cpu")
    res = m.align(str(wav), texto, language="pt")
    return [{"palavra": w.word.strip(), "inicio": round(w.start, 3), "fim": round(w.end, 3)}
            for seg in res.segments for w in seg.words]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("texto")
    ap.add_argument("saida")
    ap.add_argument("--voz", default="pm_alex")
    ap.add_argument("--vel", type=float, default=1.0)
    ap.add_argument("--modelo", default="small")
    a = ap.parse_args()
    saida = Path(a.saida)
    dur = sintetizar(a.texto, saida, a.voz, a.vel)
    palavras = alinhar(saida, a.texto, a.modelo)
    saida.with_suffix(".palavras.json").write_text(
        json.dumps(palavras, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{saida} {dur:.2f}s, {len(palavras)} palavras")


if __name__ == "__main__":
    main()
