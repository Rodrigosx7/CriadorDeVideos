"""Importa uma narração contínua (ex.: ElevenLabs) para o pipeline: alinha as palavras com o texto do
episodio.json, corta nos limites entre segmentos (no meio da pausa) e grava audio/kokoro/sN.wav +
sN.palavras.json, com "duracao" de cada segmento = tamanho do corte (a voz fica contínua).

Uso: ferramentas/.venv-voz/Scripts/python.exe ferramentas/importar_voz.py episodios/epNNN-slug audio/elevenlabs/narracao.mp3
A voz-guia anterior (audio/kokoro) é guardada em audio/kokoro_guia/ antes de ser substituída.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf


def _limpa(p):
    return re.sub(r"[^\w]", "", p, flags=re.UNICODE).casefold()


def main():
    ep = Path(sys.argv[1])
    origem = ep / sys.argv[2] if not Path(sys.argv[2]).is_absolute() else Path(sys.argv[2])
    dados = json.loads((ep / "episodio.json").read_text(encoding="utf-8"))
    segs = dados["segmentos"]
    kok = ep / "audio" / "kokoro"
    guia = ep / "audio" / "kokoro_guia"
    if kok.exists() and not guia.exists():
        shutil.copytree(kok, guia)
    kok.mkdir(parents=True, exist_ok=True)

    wav_full = ep / "build" / "voz_importada.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(origem), "-ac", "1", "-ar", "24000", str(wav_full)], check=True)
    audio, sr = sf.read(str(wav_full))
    texto = " ".join(s["texto"] for s in segs)

    import stable_whisper
    m = stable_whisper.load_model("small", device="cpu")
    res = m.align(str(wav_full), texto, language="pt")
    pal = [(w.word.strip(), float(w.start), float(w.end)) for sg in res.segments for w in sg.words if w.word.strip()]

    # índice da primeira palavra de cada segmento
    contagem = [len(s["texto"].split()) for s in segs]
    assert sum(contagem) == len(pal), f"palavras: texto {sum(contagem)} x alinhadas {len(pal)}"
    ini_idx = np.cumsum([0] + contagem[:-1])
    cortes = [0.0]
    for k in ini_idx[1:]:
        fim_ant, ini_prox = pal[k - 1][2], pal[k][1]
        cortes.append((fim_ant + ini_prox) / 2)
    cortes.append(len(audio) / sr)

    for i, s in enumerate(segs):
        a, b = cortes[i], cortes[i + 1]
        trecho = audio[int(a * sr):int(b * sr)]
        sf.write(str(kok / f"{s['id']}.wav"), (np.clip(trecho, -1, 1) * 32767).astype(np.int16), sr, subtype="PCM_16")
        k0 = ini_idx[i]
        ws = [{"palavra": w, "inicio": round(t0 - a, 3), "fim": round(t1 - a, 3)}
              for (w, t0, t1) in pal[k0:k0 + contagem[i]]]
        (kok / f"{s['id']}.palavras.json").write_text(json.dumps(ws, ensure_ascii=False, indent=1), encoding="utf-8")
        s["duracao"] = round(b - a, 3)
        print(f"{s['id']}: {a:6.2f}-{b:6.2f}s ({b - a:.2f}s)  '{ws[0]['palavra']} ... {ws[-1]['palavra']}'")
    dados["voz"] = f"importada:{origem.name}"
    (ep / "episodio.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"total {cortes[-1]:.2f}s")


if __name__ == "__main__":
    main()
