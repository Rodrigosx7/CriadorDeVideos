"""Tempos e numero de quadros por segmento de um episodio (sem dependencias externas).

Mesma conta do montar_video.py: duracao do audio Kokoro de cada segmento + pausa entre
segmentos (+ cauda no ultimo), arredondado a 30 fps. Serve para qualquer estilo
(Blender, Pillow...), para que as cenas tenham exatamente os quadros que a montagem espera.

Uso em script:
    import sys; sys.path.insert(0, r"<projeto>/ferramentas")
    from tempos_episodio import carregar_tempos
    T = carregar_tempos(pasta_ep)        # {"s1": {"n": 97, "dur": 3.0, "pal": [...], "inicio": 0.0}, ...}
    T["s2"]["n"]                         # quadros da cena s2
    quadro_da_palavra(T, "s2", "diafragma")  # quadro (relativo a cena) em que a palavra comeca

Linha de comando (confere os tempos):
    python ferramentas/tempos_episodio.py episodios/epNNN-slug
"""
import json
import re
import sys
import wave
from pathlib import Path


def carregar_tempos(pasta_ep):
    pasta = Path(pasta_ep)
    dados = json.loads((pasta / "episodio.json").read_text(encoding="utf-8"))
    fps = dados.get("fps", 30)
    pausa, cauda = dados.get("pausa_entre_segmentos", 0.22), dados.get("cauda_final", 1.2)
    segs = dados["segmentos"]
    durs = []
    for s in segs:
        with wave.open(str(pasta / "audio" / "kokoro" / f"{s['id']}.wav"), "rb") as w:
            durs.append(w.getnframes() / w.getframerate())
    # "duracao" opcional por segmento: a cena dura isso (fala + silêncio), se couber a fala
    gaps = [max(float(s["duracao"]) - durs[i], 0.0) if "duracao" in s else
            (cauda if i == len(segs) - 1 else pausa) for i, s in enumerate(segs)]
    total = sum(durs) + sum(gaps)
    nq_total = int(round(total * fps))
    info, t = {}, 0.0
    for i, s in enumerate(segs):
        ult = i == len(segs) - 1
        fim = t + durs[i] + gaps[i]
        n0 = int(round(t * fps))
        n1 = nq_total if ult else int(round(fim * fps))
        pal_arq = pasta / "audio" / "kokoro" / f"{s['id']}.palavras.json"
        pal = json.loads(pal_arq.read_text(encoding="utf-8")) if pal_arq.exists() else []
        info[s["id"]] = dict(n=max(1, n1 - n0), dur=durs[i], inicio=t, pal=pal, fps=fps)
        t = fim
    return info


def _limpar(p):
    return re.sub(r"^[^\w]+|[^\w]+$", "", p, flags=re.UNICODE).casefold()


def quadro_da_palavra(tempos, sid, palavra, ocorrencia=0, padrao=0):
    """Quadro (contado a partir do inicio da cena) em que `palavra` comeca a ser dita."""
    alvo, k = _limpar(palavra), 0
    seg = tempos[sid]
    for p in seg["pal"]:
        if _limpar(p["palavra"]) == alvo:
            if k == ocorrencia:
                return int(round(p["inicio"] * seg["fps"]))
            k += 1
    return padrao


if __name__ == "__main__":
    T = carregar_tempos(sys.argv[1])
    tot = 0
    for sid, v in T.items():
        tot += v["n"]
        print(f"{sid}: {v['dur']:.2f}s de fala, {v['n']} quadros")
    print(f"total: {tot} quadros = {tot / 30:.1f}s")
