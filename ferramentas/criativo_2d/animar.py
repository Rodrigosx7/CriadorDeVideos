"""Animador do estilo "2D criativo": personagem montado no editor + roteiro + áudio -> quadros PNG.

Uso:
  python ferramentas/criativo_2d/animar.py episodios/epNNN-slug [s1,s2] [--rascunho] [--storyboard]

- Lê episodio.json (bloco "criativo": {"codigo": "NP2D1:...", "tema": "fofo"}) e o áudio de cada
  segmento (audio/kokoro/sN.wav + sN.palavras.json), então rode a narração (ou importar_voz.py) antes.
- Grava build/frames/sN/0001.png... (ou build/rascunho/sN com --rascunho: 1 a cada 12, meia resolução),
  no contrato de references/quadros.md; a montagem (montar_video.py) põe legenda, título e áudio.
- --storyboard: só 1 quadro por segmento numa folha build/storyboard.png (para aprovar antes).

Campos por segmento (todos opcionais):
  "personagem": nome (padrão: o 1º), "pose": parado|aponta|comemora|pensa|choque|acena,
  "expressao": normal|feliz|piscando|malandro|choque|bravo|pensativo,
  "cenario": estudio|sala|escritorio|rua|palco|cozinha|nada,
  "ouvinte": nome de 2º personagem que aparece reagindo,
  "graficos": [{"tipo": "card|contador|certo|errado|lista|barra", "texto": "...", "valor": 66,
                "itens": [...], "palavra": "gatilho"}]
"""
import argparse
import json
import math
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent))
import personagem as P  # noqa: E402
from tempos_episodio import carregar_tempos, quadro_da_palavra  # noqa: E402

FONTE_FORTE = RAIZ / "recursos" / "fontes" / "Montserrat-ExtraBold.ttf"
FONTE_FOFA = RAIZ / "recursos" / "fontes" / "Fredoka-Variable.ttf"

TEMAS = {
    "fofo": dict(ceu=("#FFE3EC", "#FFF6E9"), chao="#F7C9D4", acento="#FF7AA2", contorno=7, cor_contorno="#3B2A35",
                 bochecha=True, fonte=FONTE_FOFA, texto="#3B2A35", padrao="bolinhas"),
    "dia": dict(ceu=("#7EC8F7", "#D7F0FF"), chao="#7BC96F", acento="#FF8A00", contorno=7, cor_contorno="#1E1E1E",
                fonte=FONTE_FORTE, texto="#1E1E1E", padrao="nuvens"),
    "noturno": dict(ceu=("#0B1533", "#25305E"), chao="#1B2347", acento="#FFC83D", contorno=7, cor_contorno="#0A0A12",
                    fonte=FONTE_FORTE, texto="#FFFFFF", padrao="estrelas"),
    "caderno": dict(ceu=("#FBF8EF", "#FBF8EF"), chao="#EDE6D3", acento="#E2483D", contorno=5, cor_contorno="#3A3A46",
                    fonte=FONTE_FOFA, texto="#2B3A67", padrao="pautas"),
    "gibi": dict(ceu=("#FFE14D", "#FFB627"), chao="#F28C28", acento="#E3242B", contorno=11, cor_contorno="#000000",
                 fonte=FONTE_FORTE, texto="#000000", padrao="retícula"),
    "minimalista": dict(ceu=("#EEF0F3", "#EEF0F3"), chao="#DADDE3", acento="#2F6FDE", contorno=0, cor_contorno="#000",
                        fonte=FONTE_FORTE, texto="#1E1E1E", padrao=None),
    "palito": dict(ceu=("#FFFFFF", "#FFFFFF"), chao="#FFFFFF", acento="#E2483D", contorno=0, cor_contorno="#111111",
                   fonte=FONTE_FOFA, texto="#111111", padrao=None, palito=True),
}


def ease_back(x):
    x = min(max(x, 0.0), 1.0)
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def fonte(tema, tam):
    f = ImageFont.truetype(str(tema["fonte"]), int(tam))
    try:
        f.set_variation_by_axes([700])
    except Exception:
        pass
    return f


# ---------------- áudio -> boca ----------------
def envelope(wav_path, fps, n):
    try:
        with wave.open(str(wav_path), "rb") as w:
            sr, raw = w.getframerate(), w.readframes(w.getnframes())
            larg = w.getsampwidth()
        a = np.frombuffer(raw, dtype=np.int16 if larg == 2 else np.int32).astype(np.float32)
        a /= (np.abs(a).max() + 1e-6)
    except Exception:
        return np.zeros(n)
    jan = sr // fps
    env = np.array([np.sqrt(np.mean(a[i * jan:(i + 1) * jan] ** 2)) if i * jan < len(a) else 0 for i in range(n)])
    env = env / (np.percentile(env[env > 0], 95) if (env > 0).any() else 1)
    return np.clip(env, 0, 1)


# ---------------- fundo ----------------
def fundo(W, H, tema, cenario, t, chao_y):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    c0, c1 = (np.array(Image.new("RGB", (1, 1), c).getpixel((0, 0))) for c in tema["ceu"])
    for y in range(0, H, 4):
        k = y / H
        d.rectangle([0, y, W, y + 4], fill=tuple(int(v) for v in c0 * (1 - k) + c1 * k))
    pad, ac = tema.get("padrao"), tema["acento"]
    s = W / 1080
    if pad == "bolinhas":
        for i in range(0, 14):
            for j in range(0, 26):
                x, y = i * 90 * s + (j % 2) * 45 * s, j * 80 * s
                d.ellipse([x - 7 * s, y - 7 * s, x + 7 * s, y + 7 * s], fill="#FFD0DD")
    elif pad == "estrelas":
        rng = np.random.default_rng(3)
        for _ in range(90):
            x, y = rng.uniform(0, W), rng.uniform(0, chao_y * 0.8)
            r = (1.5 + 2.5 * (0.5 + 0.5 * math.sin(t * 3 + x))) * s
            d.ellipse([x - r, y - r, x + r, y + r], fill="#FFF7D6")
        d.ellipse([W * 0.72, H * 0.12, W * 0.72 + 120 * s, H * 0.12 + 120 * s], fill="#FFF1B8")
    elif pad == "nuvens":
        for k, (x0, y0) in enumerate([(120, 330), (690, 250), (400, 520)]):
            x = (x0 + t * 12 * (1 + k * 0.3)) % (W / s + 300) - 150
            for dx, dy, r in ((0, 0, 60), (55, -25, 70), (115, 0, 55)):
                cx, cy = (x + dx) * s, (y0 + dy) * s
                d.ellipse([cx - r * s, cy - r * s, cx + r * s, cy + r * s], fill="#FFFFFF")
    elif pad == "pautas":
        for y in range(int(160 * s), H, int(58 * s)):
            d.line([0, y, W, y], fill="#BFD3EE", width=max(1, int(3 * s)))
        d.line([110 * s, 0, 110 * s, H], fill="#F0A1A1", width=max(1, int(4 * s)))
    elif pad == "retícula":
        for i in range(0, 40):
            for j in range(0, 70):
                x, y = i * 30 * s + (j % 2) * 15 * s, j * 28 * s
                d.ellipse([x - 4 * s, y - 4 * s, x + 4 * s, y + 4 * s], fill="#FFCB3D")
    _cenario(d, W, H, tema, cenario, chao_y, s)
    if not tema.get("palito"):
        d.rectangle([0, chao_y, W, H], fill=tema["chao"])
        d.line([0, chao_y, W, chao_y], fill=tema["cor_contorno"], width=max(1, int(max(tema["contorno"], 4) * s)))
    else:
        d.line([0, chao_y, W, chao_y], fill="#111111", width=max(1, int(6 * s)))
    return img


def _cenario(d, W, H, tema, cen, chao_y, s):
    lw = max(1, int(max(tema["contorno"], 3) * s))
    cc = tema["cor_contorno"]
    if tema.get("palito") or cen in (None, "nada", "estudio"):
        return
    if cen == "sala":
        d.rounded_rectangle([90 * s, chao_y - 760 * s, 380 * s, chao_y - 440 * s], 14 * s, fill="#BFE3FF", outline=cc, width=lw)
        d.line([235 * s, chao_y - 760 * s, 235 * s, chao_y - 440 * s], fill=cc, width=lw)
        d.rounded_rectangle([700 * s, chao_y - 720 * s, 960 * s, chao_y - 520 * s], 8 * s, fill="#FFD27A", outline=cc, width=lw)
        d.rounded_rectangle([640 * s, chao_y - 230 * s, 1060 * s, chao_y - 10 * s], 40 * s, fill="#8C6FD1", outline=cc, width=lw)
        d.rounded_rectangle([40 * s, chao_y - 180 * s, 130 * s, chao_y], 10 * s, fill="#C8794A", outline=cc, width=lw)
        for dx in (-50, 0, 50):
            d.ellipse([(85 + dx - 40) * s, chao_y - 300 * s, (85 + dx + 40) * s, chao_y - 170 * s], fill="#4FAF5A", outline=cc, width=lw)
    elif cen == "escritorio":
        d.rounded_rectangle([600 * s, chao_y - 300 * s, 1050 * s, chao_y - 260 * s], 8 * s, fill="#B07A4A", outline=cc, width=lw)
        d.rectangle([630 * s, chao_y - 260 * s, 660 * s, chao_y], fill="#8A5C36", outline=cc, width=lw)
        d.rectangle([990 * s, chao_y - 260 * s, 1020 * s, chao_y], fill="#8A5C36", outline=cc, width=lw)
        d.rounded_rectangle([700 * s, chao_y - 520 * s, 960 * s, chao_y - 330 * s], 12 * s, fill="#2B2F3A", outline=cc, width=lw)
        d.rectangle([720 * s, chao_y - 500 * s, 940 * s, chao_y - 350 * s], fill="#59C3FF")
        d.rectangle([815 * s, chao_y - 330 * s, 845 * s, chao_y - 300 * s], fill="#555", outline=cc, width=lw)
        d.rounded_rectangle([80 * s, chao_y - 800 * s, 420 * s, chao_y - 560 * s], 10 * s, fill="#FFFFFF", outline=cc, width=lw)
        for k, h in enumerate((80, 140, 110, 190)):
            d.rectangle([(120 + k * 70) * s, chao_y - 580 * s - h * s, (160 + k * 70) * s, chao_y - 580 * s], fill=tema["acento"])
    elif cen == "rua":
        for k, (x, w, h, cor) in enumerate([(0, 240, 900, "#9AA9C8"), (250, 200, 700, "#C9A6D8"), (820, 260, 1000, "#8FC1B5")]):
            d.rectangle([x * s, chao_y - h * s, (x + w) * s, chao_y], fill=cor, outline=cc, width=lw)
            for i in range(3):
                for j in range(int(h / 160)):
                    wx, wy = (x + 30 + i * (w - 60) / 3) * s, chao_y - h * s + (40 + j * 150) * s
                    d.rectangle([wx, wy, wx + 40 * s, wy + 70 * s], fill="#FFF2A8", outline=cc, width=max(1, lw // 2))
        d.rectangle([0, chao_y - 20 * s, W, chao_y], fill="#BDBDBD")
    elif cen == "palco":
        d.rectangle([0, 0, 170 * s, chao_y], fill="#B3242E", outline=cc, width=lw)
        d.rectangle([W - 170 * s, 0, W, chao_y], fill="#B3242E", outline=cc, width=lw)
        d.polygon([(380 * s, 0), (700 * s, 0), (900 * s, chao_y), (180 * s, chao_y)], fill="#FFF4C2")
    elif cen == "cozinha":
        d.rectangle([0, chao_y - 900 * s, W, chao_y - 640 * s], fill="#E9EEF2", outline=cc, width=lw)
        for i in range(4):
            d.rectangle([(30 + i * 260) * s, chao_y - 880 * s, (260 + i * 260) * s, chao_y - 660 * s], fill="#7FB8D9", outline=cc, width=lw)
        d.rectangle([0, chao_y - 330 * s, W, chao_y], fill="#D9B48A", outline=cc, width=lw)
        d.rectangle([0, chao_y - 360 * s, W, chao_y - 330 * s], fill="#F4F4F4", outline=cc, width=lw)


# ---------------- gráficos ----------------
def caixa_texto(d, xy, texto, tema, tam, cor_fundo="#FFFFFF", cor_texto=None, larg_max=560, s=1.0):
    f = fonte(tema, tam * s)
    palavras, linhas, atual = texto.split(), [], ""
    for p in palavras:
        teste = (atual + " " + p).strip()
        if f.getlength(teste) > larg_max * s and atual:
            linhas.append(atual)
            atual = p
        else:
            atual = teste
    linhas.append(atual)
    lh = tam * s * 1.15
    w = max(f.getlength(l) for l in linhas) + 60 * s
    h = lh * len(linhas) + 44 * s
    x, y = xy[0] - w / 2, xy[1] - h / 2
    cc = tema["cor_contorno"]
    d.rounded_rectangle([x + 8 * s, y + 10 * s, x + w + 8 * s, y + h + 10 * s], 28 * s, fill=(0, 0, 0, 60))
    d.rounded_rectangle([x, y, x + w, y + h], 28 * s, fill=cor_fundo, outline=cc, width=max(1, int(6 * s)))
    for i, l in enumerate(linhas):
        d.text((xy[0], y + 22 * s + i * lh + lh / 2), l, font=f, fill=cor_texto or "#1E1E1E", anchor="mm")
    return w, h


def icone(d, cx, cy, r, tipo, s):
    cor = "#2DB84D" if tipo == "certo" else "#E3242B"
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=cor, outline="#FFFFFF", width=int(8 * s))
    w = int(r * 0.22)
    if tipo == "certo":
        d.line([(cx - r * .45, cy), (cx - r * .1, cy + r * .38), (cx + r * .5, cy - r * .35)], fill="#FFFFFF", width=w, joint="curve")
    else:
        d.line([(cx - r * .4, cy - r * .4), (cx + r * .4, cy + r * .4)], fill="#FFFFFF", width=w)
        d.line([(cx - r * .4, cy + r * .4), (cx + r * .4, cy - r * .4)], fill="#FFFFFF", width=w)


def desenhar_grafico(base, g, prog, idade_s, tema, centro, s):
    """prog = 0..1 da entrada (com overshoot). Desenha numa camada e cola escalada."""
    W, H = base.size
    cam = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(cam)
    cx, cy = centro
    tipo = g.get("tipo", "card")
    if tipo == "card":
        caixa_texto(d, (cx, cy), g["texto"], tema, 62, s=s)
    elif tipo in ("certo", "errado"):
        r = 95 * s
        icone(d, cx, cy - 90 * s, r, tipo, s)
        if g.get("texto"):
            caixa_texto(d, (cx, cy + 80 * s), g["texto"], tema, 52, s=s)
    elif tipo == "contador":
        val = float(g.get("valor", 0))
        k = min(1.0, idade_s / 0.9)
        k = 1 - (1 - k) ** 3
        atual = val * k
        txt = (f"{atual:,.0f}" if val >= 100 or float(val).is_integer() else f"{atual:.1f}").replace(",", ".")
        txt = g.get("prefixo", "") + txt + g.get("sufixo", "")
        f = fonte(tema, 150 * s)
        w = f.getlength(txt) + 80 * s
        d.rounded_rectangle([cx - w / 2, cy - 130 * s, cx + w / 2, cy + 50 * s], 40 * s, fill="#FFFFFF",
                            outline=tema["cor_contorno"], width=int(7 * s))
        d.text((cx, cy - 40 * s), txt, font=f, fill=tema["acento"], anchor="mm")
        if g.get("texto"):
            caixa_texto(d, (cx, cy + 120 * s), g["texto"], tema, 44, cor_fundo=tema["acento"], cor_texto="#FFFFFF", s=s)
    elif tipo == "lista":
        itens = g.get("itens", [])
        n_vis = min(len(itens), int(idade_s / 0.45) + 1)
        y = cy - (len(itens) - 1) * 70 * s
        for i, it in enumerate(itens[:n_vis]):
            caixa_texto(d, (cx, y + i * 140 * s), f"{i + 1}. {it}", tema, 46, s=s, larg_max=520)
    elif tipo == "barra":
        itens = g.get("itens", [])     # [["Kling", 66], ["Veo", 3]]
        mx = max(v for _, v in itens) or 1
        k = min(1.0, idade_s / 0.8)
        f = fonte(tema, 40 * s)
        for i, (nome, v) in enumerate(itens):
            y = cy - (len(itens) - 1) * 65 * s + i * 130 * s
            larg = 420 * s * (v / mx) * k
            d.text((cx - 260 * s, y), nome, font=f, fill=tema["texto"], anchor="rm")
            d.rounded_rectangle([cx - 240 * s, y - 32 * s, cx - 240 * s + max(larg, 10), y + 32 * s], 16 * s,
                                fill=tema["acento"], outline=tema["cor_contorno"], width=int(5 * s))
            d.text((cx - 225 * s + larg, y), str(v), font=f, fill=tema["texto"], anchor="lm")
    esc = max(0.01, prog)
    if abs(esc - 1) > 1e-3:
        cam = cam.resize((max(1, int(W * esc)), max(1, int(H * esc))), Image.BICUBIC)
        off = (int(cx - cx * esc), int(cy - cy * esc))
        base.alpha_composite(cam, off)
    else:
        base.alpha_composite(cam)


# ---------------- quadro ----------------
def quadro(seg, i, n, T, tema, pers, env, W, H, ant_mesmo):
    s = W / 1080
    fps = T[seg["id"]]["fps"]
    t = i / fps
    chao_y = int(1520 * s)
    img = fundo(W, H, tema, seg.get("cenario", "estudio"), t, chao_y).convert("RGBA")
    d = ImageDraw.Draw(img)
    graficos = seg.get("graficos", [])
    p = pers.get(seg.get("personagem")) or next(iter(pers.values()))
    ouvinte = pers.get(seg.get("ouvinte")) if seg.get("ouvinte") else None
    tem_g = bool(graficos)
    x_p = (300 if tem_g else (360 if ouvinte else 540)) * s
    entra = 1.0 if ant_mesmo else ease_back(i / 9)
    alt = 820 * s * entra if entra > 0 else 1
    # sombra
    d.ellipse([x_p - 150 * s, chao_y - 18 * s, x_p + 150 * s, chao_y + 22 * s], fill=(0, 0, 0, 50))
    boca = float(env[i]) if i < len(env) else 0.0
    boca = 0 if boca < 0.12 else min(1, boca * 1.2)
    piscar = (t % 3.3) < 0.12
    pose = seg.get("pose", "parado")
    if pose == "auto":
        pose = "aponta" if tem_g else "parado"
    P.desenhar(d, p, x_p, chao_y, alt, tema, boca=boca, olho_fechado=piscar, pose=pose, t=t,
               expressao=seg.get("expressao"))
    if ouvinte:
        q = dict(ouvinte, espelhado=True)
        d.ellipse([780 * s - 120 * s, chao_y - 14 * s, 780 * s + 120 * s, chao_y + 18 * s], fill=(0, 0, 0, 50))
        P.desenhar(d, q, 780 * s, chao_y, 700 * s, tema, boca=0, olho_fechado=((t + 1.1) % 3.7) < 0.12,
                   pose=seg.get("pose_ouvinte", "parado"), t=t + 0.7, expressao=seg.get("expressao_ouvinte", "normal"))
    # gráficos: o último já disparado fica em cena
    ativo, ini = None, 0
    for k, g in enumerate(graficos):
        q0 = quadro_da_palavra(T, seg["id"], g["palavra"], padrao=-1) if g.get("palavra") else int(0.3 * fps) + k * 2 * fps
        if q0 < 0:
            q0 = int(0.3 * fps)
        if i >= q0:
            ativo, ini = g, q0
    if ativo:
        idade = (i - ini) / fps
        desenhar_grafico(img, ativo, ease_back(idade / 0.35), idade, tema, (760 * s, 820 * s), s)
    # câmera: zoom lento + pulso no gráfico
    z = 1 + 0.05 * (i / max(1, n - 1))
    if ativo:
        idade = (i - ini) / fps
        z += 0.035 * math.exp(-idade * 6) * (idade < 1)
    if z > 1.001:
        cw, ch = W / z, H / z
        x0, y0 = (W - cw) / 2, (H - ch) * 0.55
        img = img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BICUBIC)
    return img.convert("RGB")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta")
    ap.add_argument("segs", nargs="?")
    ap.add_argument("--rascunho", action="store_true")
    ap.add_argument("--storyboard", action="store_true")
    a = ap.parse_args()
    ep = Path(a.pasta)
    dados = json.loads((ep / "episodio.json").read_text(encoding="utf-8"))
    cri = dados.get("criativo", {})
    cod = P.ler_codigo(cri["codigo"])
    tema = TEMAS[cri.get("tema") or cod.get("estilo", "fofo")]
    pers = {p["nome"]: p for p in cod["personagens"]}
    T = carregar_tempos(ep)
    W, H = int(dados.get("largura", 1080)), int(dados.get("altura", 1920))
    filtro = set(a.segs.split(",")) if a.segs else None
    segs = dados["segmentos"]
    if a.storyboard:
        w, h = W // 4, H // 4
        cols = min(4, len(segs))
        folha = Image.new("RGB", (cols * w, math.ceil(len(segs) / cols) * h), "#222")
        for k, seg in enumerate(segs):
            n = T[seg["id"]]["n"]
            env = envelope(ep / "audio" / "kokoro" / f"{seg['id']}.wav", T[seg["id"]]["fps"], n)
            im = quadro(seg, int(n * 0.6), n, T, tema, pers, env, w, h, True)
            folha.paste(im, ((k % cols) * w, (k // cols) * h))
        saida = ep / "build" / "storyboard.png"
        saida.parent.mkdir(parents=True, exist_ok=True)
        folha.save(saida)
        print(saida)
        return
    passo = 12 if a.rascunho else 1
    if a.rascunho:
        W, H = W // 2, H // 2
    destino = ep / "build" / ("rascunho" if a.rascunho else "frames")
    ant = None
    for seg in segs:
        nome_p = seg.get("personagem") or next(iter(pers))
        mesmo = ant == nome_p
        ant = nome_p
        if filtro and seg["id"] not in filtro:
            continue
        n = T[seg["id"]]["n"]
        env = envelope(ep / "audio" / "kokoro" / f"{seg['id']}.wav", T[seg["id"]]["fps"], n)
        env = np.convolve(env, np.ones(3) / 3, mode="same")
        pasta = destino / seg["id"]
        pasta.mkdir(parents=True, exist_ok=True)
        for i in range(0, n, passo):
            quadro(seg, i, n, T, tema, pers, env, W, H, mesmo).save(pasta / f"{i + 1:04d}.png")
        print(f"{seg['id']}: {len(range(0, n, passo))} quadros")


if __name__ == "__main__":
    main()
