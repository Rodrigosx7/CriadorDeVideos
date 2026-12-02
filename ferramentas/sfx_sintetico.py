"""sfx_sintetico.py - sons 100% sinteticos (numpy, sem scipy, sem arquivos de terceiros).

    gerar_trilha(eventos, duracao, saida_wav, sr=48000)

eventos = [{"tipo": ..., "inicio": s, "fim": s, "nivel": dB, ...}]   (nivel = pico alvo em dBFS do evento,
tipico -24 a -14; a trilha final e normalizada para pico <= -12 dBFS e nunca clipa).

Tipos
  "banho"            chuveiro em banheiro com leve reverberacao. Extra: "vazao" (0..2, padrao 1) ou lista
                     [(t_rel_0_1, vazao), ...] variando no tempo: mais vazao = mais cheio (mais grave, mais
                     nivel, mais "chiado" forte).
  "banho_corte"      o banho cessa por um instante (queda curta em 30 ms e retorno lento); use sobre o banho.
  "cano"             agua abafada na tubulacao (ruido passa-baixa, ressonancias de tubo, pulsacao lenta).
  "clique"           clique seco de contato eletrico (transiente curtissimo + estalo ressonante).
  "jato_enfraquece"  jato que perde forca: ruido com fade e filtro que escurece (timbre fecha).
  "pingo"            pingo unico na pele/rosto, ressonancia curta (senoide descendente + toque de ruido).
  "ambiente_externo" brisa (ruido rosa lento modulado) + passarinho distante sutil (chirps FM).

Todos sao gerados com gerador de numeros aleatorios de semente fixa (reproduziveis).
Sintese: ruido branco/rosa filtrado por filtros IIR de 1 e 2 polos (biquad) feitos a mao, reverberacao
por feedback comb + allpass (Schroeder) com mistura estereo decorrelacionada.
"""
import wave
import numpy as np

SR_PADRAO = 48000


# ------------------------------------------------------------------ filtros (sem scipy)
def _biquad(x, tipo, f, q, sr):
    w0 = 2 * np.pi * f / sr
    al = np.sin(w0) / (2 * q)
    c = np.cos(w0)
    if tipo == "lp":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
    elif tipo == "hp":
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
    elif tipo == "bp":
        b = [al, 0.0, -al]
    else:
        raise ValueError(tipo)
    a0 = 1 + al
    a = [1.0, -2 * c / a0, (1 - al) / a0]
    b = [v / a0 for v in b]
    return _iir(x, b, a)


def _iir(x, b, a):
    """Filtro direto II transposto. Em blocos com numpy via lfilter-like loop vetorizado por estado."""
    x = np.asarray(x, dtype=np.float64)
    y = np.empty_like(x)
    z1 = z2 = 0.0
    b0, b1, b2 = b
    a1, a2 = a[1], a[2]
    # loop python em amostras e lento; processa em chunks usando recorrencia por lista
    xs = x.tolist()
    out = [0.0] * len(xs)
    for i, v in enumerate(xs):
        o = b0 * v + z1
        z1 = b1 * v - a1 * o + z2
        z2 = b2 * v - a2 * o
        out[i] = o
    y[:] = out
    return y


def _lp1(x, f, sr):
    a = np.exp(-2 * np.pi * f / sr)
    xs = x.tolist()
    out = [0.0] * len(xs)
    y = 0.0
    for i, v in enumerate(xs):
        y = (1 - a) * v + a * y
        out[i] = y
    return np.array(out)


def _rosa(n, rng):
    """Ruido rosa (Voss-McCartney simplificado por soma de ruidos suavizados em oitavas)."""
    w = rng.standard_normal(n)
    acc = np.zeros(n)
    for k in range(8):
        passo = 2 ** k
        m = n // passo + 2
        r = rng.standard_normal(m)
        acc += np.interp(np.arange(n) / passo, np.arange(m), r)
    acc /= np.std(acc) + 1e-12
    return acc


def _db(x):
    return 10 ** (x / 20.0)


def _env(n, sr, atk=0.0, rel=0.0):
    e = np.ones(n)
    a = int(atk * sr)
    r = int(rel * sr)
    if a > 0:
        e[:a] = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if r > 0:
        e[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return e


def _pico_alvo(x, nivel_db):
    p = np.max(np.abs(x)) + 1e-12
    return x * (_db(nivel_db) / p)


# ------------------------------------------------------------------ reverberacao (Schroeder)
def _reverb(x, sr, tempo=0.45, mix=0.22, rng=None):
    """Banheiro: azulejo, RT60 curto (~0,45 s). x mono -> estereo (2, n)."""
    rng = rng or np.random.default_rng(1)
    n = len(x)
    out = np.zeros((2, n))
    for canal in range(2):
        atrasos = [int(sr * t) for t in ([0.0297, 0.0371, 0.0411, 0.0437] if canal == 0 else [0.0313, 0.0383, 0.0429, 0.0449])]
        acc = np.zeros(n)
        for d in atrasos:
            g = 10 ** (-3 * d / (tempo * sr))
            y = x.copy()
            # comb: y[n] = x[n] + g*y[n-d] vetorizado em blocos de tamanho d
            for s0 in range(d, n, d):
                s1 = min(s0 + d, n)
                y[s0:s1] += g * y[s0 - d:s1 - d]
            acc += y / len(atrasos)
        # all-pass simples
        for d, g in ((int(sr * 0.005), 0.7), (int(sr * 0.0017), 0.7)):
            y = acc.copy()
            for s0 in range(d, n, d):
                s1 = min(s0 + d, n)
                y[s0:s1] = -g * acc[s0:s1] + acc[s0 - d:s1 - d] + g * y[s0 - d:s1 - d]
            acc = y
        out[canal] = acc
    out = _biquad_estereo(out, sr)
    return np.stack([x, x]) * (1 - mix) + out * mix * 1.4


def _biquad_estereo(o, sr):
    return np.stack([_biquad(o[0], "lp", 5500, 0.7, sr), _biquad(o[1], "lp", 5500, 0.7, sr)])


# ------------------------------------------------------------------ geradores (retornam (2,n))
def _banho(dur, sr, nivel, vazao=1.0, seed=3):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    t = np.linspace(0, 1, n)
    if np.isscalar(vazao):
        vz = np.full(n, float(vazao))
    else:
        ks = sorted(vazao)
        vz = np.interp(t, [k[0] for k in ks], [k[1] for k in ks])
    vzm = float(np.mean(vz))
    # base: ruido rosa (corpo) + ruido branco passa-banda 2-7 kHz (impacto de gotas) + granulado (gotas discretas)
    rosa = _rosa(n, rng)
    corpo = _biquad(rosa, "lp", 1400, 0.7, sr)
    branco = rng.standard_normal(n)
    chiado = _biquad(_biquad(branco, "hp", 2200, 0.7, sr), "lp", 8000, 0.7, sr)
    # vazao cheia: mais corpo grave; chiado fica mais forte e a modulacao mais densa
    cut = _biquad(rosa, "lp", 600, 0.7, sr)
    # granulos: impulsos aleatorios filtrados (gotas atingindo o piso), densidade ~ vazao
    dens = (900 + 1600 * np.clip(vz, 0, 2)) / sr
    imp = (rng.random(n) < dens) * rng.standard_normal(n) * 3.0
    gran = _biquad(imp, "bp", 3200, 1.2, sr)
    mod = 1.0 + 0.12 * _lp1(rng.standard_normal(n), 6.0, sr) * 8
    mod = np.clip(mod, 0.6, 1.5)
    k = np.clip(vz, 0, 2)
    x = (0.55 * corpo * (0.6 + 0.5 * k) + 0.35 * cut * k ** 1.3 + 0.45 * chiado * (0.5 + 0.6 * k)
         + 0.28 * gran * (0.4 + 0.6 * k)) * mod
    # envelope de vazao no nivel
    x *= (0.45 + 0.55 * np.clip(vz, 0, 1.6) / 1.6 * 1.6 / max(vzm, 0.2) * 0.0 + 0.55 * np.clip(vz / max(vzm, 1e-3), 0.3, 1.6))
    x *= _env(n, sr, 0.25, 0.4)
    st = _reverb(x, sr, 0.45, 0.22, rng)
    return _pico_alvo(st, nivel)


def _banho_corte(dur, sr, nivel):
    # Retorna uma "mascara de ganho" (2,n) -> usado multiplicativamente no banho. Ganho 1 -> 0.03 -> 1.
    n = int(dur * sr)
    g = np.ones(n)
    a = int(0.03 * sr)
    b = int(0.9 * n)
    g[a:b] = 0.03
    g[:a] = np.cos(np.linspace(0, np.pi / 2, a)) ** 2 * 0.97 + 0.03
    r = n - b
    if r > 0:
        g[b:] = 0.03 + 0.97 * np.sin(np.linspace(0, np.pi / 2, r)) ** 2
    return np.stack([g, g])


def _cano(dur, sr, nivel, seed=5):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    rosa = _rosa(n, rng)
    x = _biquad(rosa, "lp", 420, 0.8, sr)
    # ressonancias de tubo (modos ~ 96, 190, 310 Hz) e fluxo turbulento lento
    res = (_biquad(x, "bp", 96, 8, sr) * 1.6 + _biquad(x, "bp", 190, 9, sr) * 1.0 + _biquad(x, "bp", 310, 10, sr) * 0.6)
    pulso = 0.75 + 0.25 * np.sin(2 * np.pi * (1.3 * np.arange(n) / sr) + 1.0) + 0.15 * _lp1(rng.standard_normal(n), 3.0, sr) * 6
    x = (x * 0.8 + res * 0.9) * np.clip(pulso, 0.3, 1.4)
    x *= _env(n, sr, 0.35, 0.5)
    x = _biquad(x, "lp", 700, 0.7, sr)
    x = _reverb(x, sr, 0.3, 0.12, rng)
    return _pico_alvo(x, nivel)


def _clique(sr, nivel, dur=0.12, seed=9):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    t = np.arange(n) / sr
    imp = np.zeros(n)
    imp[0] = 1.0
    ruido = rng.standard_normal(n) * np.exp(-t / 0.0008)
    estalo = (np.sin(2 * np.pi * 2900 * t) * 0.8 + np.sin(2 * np.pi * 5100 * t) * 0.4) * np.exp(-t / 0.0022)
    corpo = np.sin(2 * np.pi * 480 * t) * np.exp(-t / 0.007) * 0.35
    x = ruido * 0.7 + estalo + corpo
    # segundo microcontato (bounce) 4 ms depois
    d = int(0.004 * sr)
    x[d:] += 0.35 * (estalo[:-d] * 0.7)
    x = _biquad(x, "hp", 250, 0.7, sr)
    st = np.stack([x, x * 0.97])
    st = _reverb(st[0], sr, 0.3, 0.1, rng)
    return _pico_alvo(st, nivel)


def _jato_enfraquece(dur, sr, nivel, seed=11):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    t = np.linspace(0, 1, n)
    rosa = _rosa(n, rng)
    branco = rng.standard_normal(n)
    # timbre fecha: usa a mistura de duas versoes (clara e escura) variando
    claro = _biquad(_biquad(branco, "hp", 2200, 0.7, sr), "lp", 8000, 0.7, sr)
    escuro = _biquad(rosa, "lp", 900, 0.7, sr)
    w = t ** 0.8
    dens = ((1 - t) ** 2 * 2200 + 40) / sr
    gran = _biquad((rng.random(n) < dens) * rng.standard_normal(n) * 3.0, "bp", 3000, 1.2, sr)
    x = claro * (1 - w) ** 1.6 * 0.5 + escuro * (1 - w) ** 0.8 * 0.55 + gran * (1 - w) ** 1.0 * 0.4
    x *= (1 - t) ** 1.6
    x *= _env(n, sr, 0.01, 0.05)
    # alguns pingos finais
    st = _reverb(x, sr, 0.45, 0.22, rng)
    return _pico_alvo(st, nivel)


def _pingo(sr, nivel, dur=0.45, seed=13):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    t = np.arange(n) / sr
    f = 520 + 380 * np.exp(-t / 0.018)           # "ploc": frequencia cai
    fase = 2 * np.pi * np.cumsum(f) / sr
    tom = np.sin(fase) * np.exp(-t / 0.045)
    tom2 = np.sin(2 * fase * 0.5 + 0.7) * np.exp(-t / 0.08) * 0.35     # ressonancia grave leve (pele/rosto)
    toque = _biquad(rng.standard_normal(n), "bp", 3800, 1.0, sr) * np.exp(-t / 0.004) * 0.9   # impacto
    x = tom + tom2 + toque
    x *= np.minimum(t / 0.0008, 1.0)
    st = _reverb(x, sr, 0.4, 0.2, rng)
    return _pico_alvo(st, nivel)


def _ambiente_externo(dur, sr, nivel, seed=17):
    rng = np.random.default_rng(seed)
    n = int(dur * sr)
    t = np.arange(n) / sr
    rosa = _rosa(n, rng)
    brisa = _biquad(rosa, "lp", 900, 0.7, sr)
    brisa *= 0.55 + 0.45 * np.sin(2 * np.pi * 0.17 * t + 0.4) * np.sin(2 * np.pi * 0.071 * t + 1.7)
    ar = _biquad(_biquad(rng.standard_normal(n), "hp", 3000, 0.7, sr), "lp", 7000, 0.7, sr) * 0.04 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * t))
    x = brisa + ar
    # passarinho distante: 2 a 4 chirps FM curtos em momentos fixos
    for k, t0 in enumerate([0.18 * dur + 0.3, 0.55 * dur, 0.78 * dur + 0.1]):
        if t0 + 0.4 >= dur:
            continue
        for c in range(3):
            tc = t0 + c * 0.11
            i0 = int(tc * sr)
            m = int(0.07 * sr)
            if i0 + m >= n:
                break
            tt = np.arange(m) / sr
            fi = 3600 + 900 * k + 1500 * (tt / 0.07) ** 1.2 * (1 if c % 2 == 0 else -1)
            ch = np.sin(2 * np.pi * np.cumsum(fi) / sr) * np.sin(np.pi * tt / 0.07) ** 2
            x[i0:i0 + m] += ch * 0.07
    x *= _env(n, sr, 0.5, 0.6)
    st = np.stack([x, np.roll(x, 37)])
    return _pico_alvo(st, nivel)


# ------------------------------------------------------------------ trilha
def gerar_trilha(eventos, duracao, saida_wav, sr=SR_PADRAO, pico_max_db=-12.0):
    n = int(duracao * sr)
    mix = np.zeros((2, n))
    cortes = []
    for ev in eventos:
        tipo = ev["tipo"]
        i0 = int(ev.get("inicio", 0.0) * sr)
        fim = ev.get("fim")
        dur = (fim - ev.get("inicio", 0.0)) if fim is not None else 0.5
        nivel = ev.get("nivel", -18.0)
        if tipo == "banho":
            s = _banho(dur, sr, nivel, ev.get("vazao", 1.0), ev.get("seed", 3))
        elif tipo == "banho_corte":
            cortes.append((i0, _banho_corte(dur, sr, nivel)))
            continue
        elif tipo == "cano":
            s = _cano(dur, sr, nivel, ev.get("seed", 5))
        elif tipo == "clique":
            s = _clique(sr, nivel)
        elif tipo == "jato_enfraquece":
            s = _jato_enfraquece(dur, sr, nivel, ev.get("seed", 11))
        elif tipo == "pingo":
            s = _pingo(sr, nivel)
        elif tipo == "ambiente_externo":
            s = _ambiente_externo(dur, sr, nivel, ev.get("seed", 17))
        else:
            raise ValueError(f"tipo desconhecido: {tipo}")
        m = min(s.shape[1], n - i0)
        if m > 0:
            mix[:, i0:i0 + m] += s[:, :m]
    # banho_corte: ganho multiplicativo aplicado ao que ja foi misturado ate ali (banho e cano)
    for i0, g in cortes:
        m = min(g.shape[1], n - i0)
        mix[:, i0:i0 + m] *= g[:, :m]
    pico = np.max(np.abs(mix)) + 1e-12
    alvo = _db(pico_max_db)
    if pico > alvo:
        mix *= alvo / pico
    mix = np.nan_to_num(mix)
    pcm = np.clip(np.round(mix.T * 32767), -32768, 32767).astype("<i2")
    with wave.open(saida_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return saida_wav


def analisar(caminho):
    with wave.open(caminho, "rb") as w:
        sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
        d = np.frombuffer(w.readframes(n), dtype="<i2").reshape(-1, ch).astype(np.float64) / 32768
    return dict(sr=sr, canais=ch, dur=n / sr, pico_dbfs=20 * np.log10(np.abs(d).max() + 1e-12),
                rms_dbfs=20 * np.log10(np.sqrt((d ** 2).mean()) + 1e-12), nan=bool(np.isnan(d).any()), dados=d)


if __name__ == "__main__":
    import os, sys
    saida = sys.argv[1] if len(sys.argv) > 1 else "demo_sfx.wav"
    ev = [
        {"tipo": "banho", "inicio": 0.0, "fim": 4.0, "nivel": -20, "vazao": 1.0},
        {"tipo": "banho_corte", "inicio": 3.0, "fim": 3.9, "nivel": 0},
        {"tipo": "cano", "inicio": 4.2, "fim": 7.2, "nivel": -20},
        {"tipo": "clique", "inicio": 7.5, "fim": 7.62, "nivel": -16},
        {"tipo": "banho", "inicio": 8.2, "fim": 12.2, "nivel": -20, "vazao": [(0, 0.6), (0.5, 0.6), (1.0, 1.7)]},
        {"tipo": "jato_enfraquece", "inicio": 12.6, "fim": 15.6, "nivel": -20},
        {"tipo": "pingo", "inicio": 16.0, "fim": 16.4, "nivel": -18},
        {"tipo": "ambiente_externo", "inicio": 17.0, "fim": 22.0, "nivel": -26},
    ]
    gerar_trilha(ev, 22.5, saida)
    r = analisar(saida)
    print({k: v for k, v in r.items() if k != "dados"})
