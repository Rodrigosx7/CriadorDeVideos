"""Efeitos sonoros e trilha de fundo dos episódios (tudo sintético, sem arquivos de terceiros).

Uso:
  python ferramentas/audio_extra.py biblioteca            # gera recursos/sfx/*.wav e recursos/musica/*.wav
  python ferramentas/audio_extra.py episodio episodios/epNNN-slug   # gera audio/sfx.wav automático

Biblioteca (recursos/sfx): whoosh, pop, ding, buzz, tick, impacto, clique.
Trilhas (recursos/musica, loop sem emenda): curiosidade, tensao, epico.
Qualquer .wav/.mp3 que você colocar nessas pastas também vale (registre a licença em
recursos/registro-de-recursos.md): o nome do arquivo é o nome usado no episodio.json.

Eventos automáticos de `episodio gerar` (lidos do episodio.json + tempos do áudio):
  - whoosh no começo de cada segmento (menos o 1º);
  - pop quando entra uma etiqueta ou "textos_tela" do segmento;
  - estilo 2d-criativo: pop/tick/ding/buzz conforme o tipo do gráfico, na palavra que o dispara;
  - "sfx": [{"tipo": "impacto", "t": 1.2, "db": -14}] por segmento = efeitos manuais (t em segundos
    dentro do segmento), vale para qualquer estilo.
Na montagem, "musica": {"faixa": "curiosidade", "db": -24} no episodio.json põe a trilha com ducking
(abaixa quando há fala).
"""
import json
import sys
import wave
from pathlib import Path

import numpy as np

SR = 48000
RAIZ = Path(__file__).resolve().parent.parent
SFX_DIR = RAIZ / "recursos" / "sfx"
MUS_DIR = RAIZ / "recursos" / "musica"
sys.path.insert(0, str(Path(__file__).parent))


def salvar(caminho, x, pico_db=-3.0):
    """pico_db=None mantém os níveis como estão (só limita em 0 dBFS)."""
    x = np.asarray(x, dtype=np.float64)
    if pico_db is not None:
        x = x / (np.abs(x).max() + 1e-9) * 10 ** (pico_db / 20)
    x = np.clip(x, -1, 1)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def ler(caminho):
    with wave.open(str(caminho), "rb") as w:
        assert w.getframerate() == SR and w.getsampwidth() == 2, f"{caminho}: use wav 48 kHz 16 bits"
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32768
        return x.reshape(-1, w.getnchannels()).mean(axis=1)


def _t(d):
    return np.arange(int(SR * d)) / SR


def _passa_baixa(x, fc):
    a = 1 - np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += a * (v - acc)
        y[i] = acc
    return y


# ---------------- efeitos ----------------
def fx_whoosh(rng):
    t = _t(0.55)
    ruido = rng.normal(0, 1, t.size)
    fc = 300 + 5200 * np.sin(np.pi * np.minimum(t / 0.55, 1)) ** 2
    a = 1 - np.exp(-2 * np.pi * fc / SR)
    y = np.empty_like(ruido)
    acc = 0.0
    for i, v in enumerate(ruido):
        acc += a[i] * (v - acc)
        y[i] = acc
    return y * np.sin(np.pi * t / 0.55) ** 1.5


def fx_pop(rng):
    t = _t(0.16)
    f = 220 + 520 * np.exp(-t * 28)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 26)


def fx_ding(rng):
    t = _t(0.9)
    y = np.sin(2 * np.pi * 1318.5 * t) + 0.5 * np.sin(2 * np.pi * 1976 * t) + 0.25 * np.sin(2 * np.pi * 2637 * t)
    return y * np.exp(-t * 5.5) * np.minimum(t / 0.004, 1)


def fx_buzz(rng):
    t = _t(0.42)
    y = np.sign(np.sin(2 * np.pi * 98 * t)) + 0.8 * np.sign(np.sin(2 * np.pi * 104 * t))
    y = _passa_baixa(y, 900)
    return y * np.minimum(t / 0.01, 1) * np.minimum((0.42 - t) / 0.06, 1)


def fx_tick(rng):
    t = _t(0.05)
    r = rng.normal(0, 1, t.size) * np.exp(-t * 420)
    return r * 0.6 + np.sin(2 * np.pi * 1900 * t) * np.exp(-t * 160)


def fx_impacto(rng):
    t = _t(1.3)
    grave = np.sin(2 * np.pi * np.cumsum(48 + 70 * np.exp(-t * 9)) / SR) * np.exp(-t * 3.2)
    r = _passa_baixa(rng.normal(0, 1, t.size), 1400) * np.exp(-t * 6) * 0.6
    return grave + r


def fx_clique(rng):
    t = _t(0.06)
    return (rng.normal(0, 1, t.size) * np.exp(-t * 700) + 0.7 * np.sin(2 * np.pi * 3100 * t) * np.exp(-t * 220))


EFEITOS = {"whoosh": fx_whoosh, "pop": fx_pop, "ding": fx_ding, "buzz": fx_buzz, "tick": fx_tick,
           "impacto": fx_impacto, "clique": fx_clique}


# ---------------- trilhas (loop sem emenda) ----------------
def _nota(f):
    return 440 * 2 ** ((f - 69) / 12)


def _pad(freqs, d, bpm_swell=None):
    t = _t(d)
    y = np.zeros(t.size)
    for f in freqs:
        for det in (-0.4, 0.4):
            for h, g in ((1, 1.0), (2, 0.4), (3, 0.18)):
                y += g * np.sin(2 * np.pi * _nota(f + det * 0.05) * h * t)
    env = np.minimum(t / (d * 0.35), 1) * np.minimum((d - t) / (d * 0.35), 1)
    return y * env ** 1.2


def _pluck(f, d=0.5):
    t = _t(d)
    return (np.sin(2 * np.pi * _nota(f) * t) + 0.3 * np.sin(2 * np.pi * _nota(f) * 2 * t)) * np.exp(-t * 7)


def _faixa(acordes, bpm, arp, pulso, grave, rng):
    comp = 60 / bpm * 4                       # um compasso por acorde
    total = comp * len(acordes)
    n = int(SR * total)
    out = np.zeros(n + SR * 3)
    for k, ac in enumerate(acordes):
        i0 = int(SR * comp * k)
        pad = _pad(ac, comp * 1.6) * 0.5
        out[i0:i0 + pad.size] += pad
        if grave:
            b = _pad([ac[0] - 12], comp * 1.5) * 0.9
            out[i0:i0 + b.size] += b
        if arp:
            passo = 60 / bpm / 2
            for j in range(8):
                nota = ac[j % len(ac)] + (12 if j % 4 == 3 else 0)
                p = _pluck(nota, 0.45) * 0.6
                i1 = i0 + int(SR * passo * j)
                out[i1:i1 + p.size] += p
        if pulso:
            for j in range(4):
                t = _t(0.25)
                kick = np.sin(2 * np.pi * np.cumsum(50 + 90 * np.exp(-t * 25)) / SR) * np.exp(-t * 14) * 1.2
                i1 = i0 + int(SR * 60 / bpm * j)
                out[i1:i1 + kick.size] += kick
    corpo, cauda = out[:n].copy(), out[n:]
    corpo[:cauda.size] += cauda               # a cauda volta ao começo: loop sem emenda
    return corpo


def gerar_trilhas():
    rng = np.random.default_rng(7)
    faixas = {
        "curiosidade": _faixa([[57, 60, 64], [53, 57, 60], [60, 64, 67], [55, 59, 62]], 96, True, False, True, rng),
        "tensao": _faixa([[50, 53, 57], [50, 53, 56], [48, 51, 55], [49, 53, 56]], 84, False, True, True, rng),
        "epico": _faixa([[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]], 88, True, True, True, rng),
    }
    for nome, x in faixas.items():
        salvar(MUS_DIR / f"{nome}.wav", x, pico_db=-3)
        print(f"musica/{nome}.wav  {len(x) / SR:.1f}s")


def gerar_biblioteca():
    rng = np.random.default_rng(11)
    for nome, fn in EFEITOS.items():
        salvar(SFX_DIR / f"{nome}.wav", fn(rng), pico_db=-1)
        print(f"sfx/{nome}.wav")
    gerar_trilhas()


# ---------------- por episódio ----------------
NIVEL = {"whoosh": -24, "pop": -22, "ding": -22, "buzz": -22, "tick": -26, "impacto": -14, "clique": -24,
         "zumbido": -30, "faisca": -18, "agua": -28, "agua_cano": -28, "vento": -30, "motor": -30, "vapor": -24,
         "rebobinar": -18, "rebobinar2": -20, "slowmo": -16, "raiox": -20, "suspense": -20, "sucesso": -20}
DO_GRAFICO = {"card": "pop", "contador": "tick", "certo": "ding", "errado": "buzz", "lista": "pop", "barra": "pop"}


def _carregar(nome):
    for ext in (".wav",):
        p = SFX_DIR / f"{nome}{ext}"
        if p.exists():
            return ler(p)
    raise SystemExit(f"efeito '{nome}' não existe em {SFX_DIR} (rode: python ferramentas/audio_extra.py biblioteca)")


def eventos_episodio(ep):
    from tempos_episodio import carregar_tempos, quadro_da_palavra
    dados = json.loads((ep / "episodio.json").read_text(encoding="utf-8"))
    T = carregar_tempos(ep)
    ev = []
    for i, seg in enumerate(dados["segmentos"]):
        t0, fps = T[seg["id"]]["inicio"], T[seg["id"]]["fps"]
        if i > 0 and seg.get("whoosh", True):
            ev.append(("whoosh", max(0.0, t0 - 0.08), NIVEL["whoosh"]))
        if seg.get("etiqueta", "").strip():
            ev.append(("pop", t0 + 0.25, NIVEL["pop"]))
        for k, _ in enumerate(seg.get("textos_tela", [])):
            ev.append(("pop", t0 + 0.4 + 0.5 * k, NIVEL["pop"]))
        for g in seg.get("graficos", []):
            q = quadro_da_palavra(T, seg["id"], g["palavra"], padrao=int(0.3 * fps)) if g.get("palavra") else int(0.3 * fps)
            nome = DO_GRAFICO.get(g.get("tipo", "card"), "pop")
            ev.append((nome, t0 + q / fps, NIVEL[nome]))
            if g.get("tipo") == "contador":
                for j in range(1, 8):
                    ev.append(("tick", t0 + q / fps + j * 0.11, NIVEL["tick"] - j * 0.4))
        for m in seg.get("sfx", []):
            offset = float(m.get("t", 0))
            if palavra := m.get("palavra"):
                quadro = quadro_da_palavra(T, seg["id"], palavra,
                                          ocorrencia=int(m.get("ocorrencia", 0)), padrao=None)
                if quadro is None:
                    raise ValueError(f"{seg['id']}: palavra do efeito {m['tipo']} não alinhada: {palavra!r}")
                offset += quadro / fps
            ev.append((m["tipo"], max(0.0, t0 + offset), float(m.get("db", NIVEL.get(m["tipo"], -22))),
                       m.get("dur")))
    total = sum(v["dur"] for v in T.values()) + 2
    return ev, total


def gerar_sfx_episodio(ep):
    ev, total = eventos_episodio(ep)
    mix = np.zeros(int(SR * (total + 2)))
    cache = {}
    for nome, t, db, *resto in ev:
        x = cache.setdefault(nome, _carregar(nome))
        x = x / (np.abs(x).max() + 1e-9) * 10 ** (db / 20)
        dur = resto[0] if resto else None
        if dur:  # ambientes longos: corta em "dur" segundos com fade de entrada/saída
            x = x[:int(SR * float(dur))].copy()
            f = min(int(SR * 0.3), x.size // 2)
            if f > 0:
                x[:f] *= np.linspace(0, 1, f)
                x[-f:] *= np.linspace(1, 0, f)
        i0 = int(SR * t)
        mix[i0:i0 + x.size] += x[:max(0, mix.size - i0)]
    saida = ep / "audio" / "sfx.wav"
    salvar(saida, mix, pico_db=None)
    print(f"{saida}  ({len(ev)} efeitos)")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "biblioteca":
        gerar_biblioteca()
    elif len(sys.argv) >= 3 and sys.argv[1] == "episodio":
        gerar_sfx_episodio(Path(sys.argv[2]))
    else:
        print(__doc__)
