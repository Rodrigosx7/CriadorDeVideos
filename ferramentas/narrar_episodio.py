"""Gera a narração de todos os segmentos de um episódio com Kokoro + tempos por palavra.

Uso: ferramentas/.venv-voz/Scripts/python.exe ferramentas/narrar_episodio.py episodios/ep002-chuveiro [--vel 1.0]
Lê episodio.json (campo "voz": "kokoro:<voz>") e grava audio/kokoro/sN.wav + sN.palavras.json.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from voz_kokoro import alinhar  # noqa: E402

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta")
    ap.add_argument("--vel", type=float, default=1.0)
    a = ap.parse_args()
    pasta = Path(a.pasta)
    ep = json.loads((pasta / "episodio.json").read_text(encoding="utf-8"))
    voz = ep.get("voz", "kokoro:pm_alex").split(":", 1)[1]
    saida = pasta / "audio" / "kokoro"
    saida.mkdir(parents=True, exist_ok=True)

    from kokoro import KPipeline
    pipe = KPipeline(lang_code="p")
    total = 0.0
    for seg in ep["segmentos"]:
        partes = [np.asarray(au) for _, _, au in pipe(seg["texto"], voice=voz, speed=float(seg.get("vel", a.vel)))]
        audio = np.concatenate(partes)
        wav = saida / f"{seg['id']}.wav"
        sf.write(wav, audio, 24000)
        dur = len(audio) / 24000
        total += dur
        pal = alinhar(wav, seg["texto"])
        (saida / f"{seg['id']}.palavras.json").write_text(
            json.dumps(pal, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"{seg['id']}: {dur:5.2f}s  {len(seg['texto'].split())} palavras")
    pausas = ep.get("pausa_entre_segmentos", 0.22) * (len(ep["segmentos"]) - 1) + ep.get("cauda_final", 1.2)
    print(f"TOTAL fala {total:.1f}s + pausas {pausas:.1f}s = {total + pausas:.1f}s")


if __name__ == "__main__":
    main()
