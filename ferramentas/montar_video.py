#!/usr/bin/env python
"""Montagem do video final de um episodio "Na Pratica" (vertical 1080x1920).

Uso:
    python ferramentas\\montar_video.py <pasta_ep> [--saida arquivo.mp4] [--rascunho]
                                         [--minusculas] [--frames PASTA]

Entradas (dentro de <pasta_ep>):
    episodio.json
    audio/kokoro/sN.wav + sN.palavras.json
    build/frames/sN/0001.png...   (sequencia PNG por segmento, vinda do Blender; opcional)

Se build/frames/sN nao existir, o segmento usa um quadro provisorio (gradiente animado
com o nome da cena).

Saidas em <pasta_ep>/build/: narracao.wav, legendas.ass, ov_*.png, montagem.log
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
FONTES = RAIZ / "recursos" / "fontes"

LARANJA = (255, 90, 10)
AZUL = (11, 26, 51)
BRANCO = (255, 255, 255)
VERMELHO = (214, 40, 40)

# Zona segura conservadora 1080x1920
SEG_TOPO, SEG_BASE, SEG_ESQ, SEG_DIR = 288, 672, 65, 192
X_MIN, X_MAX = SEG_ESQ, 1080 - SEG_DIR          # 65 .. 888
Y_MAX = 1920 - SEG_BASE                          # 1248
TITULO_Y = 190

PALAVRA_MIN = 0.12
LUFS_ALVO, TP_ALVO = -14.0, -1.5


# ---------------------------------------------------------------- utilidades
RAIZ_PROJ = Path(__file__).resolve().parent.parent

def fonte_fredoka(tam, peso="Bold"):
    f = ImageFont.truetype(str(FONTES / "Fredoka-Variable.ttf"), tam)
    try:
        f.set_variation_by_name(peso)
    except Exception:
        f.set_variation_by_name(peso.encode())
    return f


def limpar_palavra(p):
    return re.sub(r"^[^\w]+|[^\w]+$", "", p, flags=re.UNICODE)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def ass_tempo(t):
    t = max(0.0, t)
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


# ---------------------------------------------------------------- audio
def montar_audio(ep, dados, build):
    kok = ep / "audio" / "kokoro"
    pausa = float(dados.get("pausa_entre_segmentos", 0.22))
    cauda = float(dados.get("cauda_final", 1.2))
    segs, partes, params = [], [], None
    t = 0.0
    for i, seg in enumerate(dados["segmentos"]):
        w = kok / f"{seg['id']}.wav"
        with wave.open(str(w), "rb") as wf:
            p = (wf.getnchannels(), wf.getsampwidth(), wf.getframerate())
            if params is None:
                params = p
            elif p != params:
                sys.exit(f"Formato de audio diferente em {w.name}: {p} vs {params}")
            frames = wf.readframes(wf.getnframes())
            dur = wf.getnframes() / wf.getframerate()
        ult = i == len(dados["segmentos"]) - 1
        gap = cauda if ult else pausa
        if "duracao" in seg:   # cena com duração fixa (fala + silêncio)
            gap = max(float(seg["duracao"]) - dur, 0.0)
        pal = json.loads((kok / f"{seg['id']}.palavras.json").read_text(encoding="utf-8"))
        segs.append({"seg": seg, "inicio": t, "dur_fala": dur, "fim": t + dur + gap, "palavras": pal})
        partes.append(frames)
        partes.append(b"\x00" * (int(round(gap * params[2])) * params[0] * params[1]))
        t += dur + gap
    out = build / "narracao.wav"
    with wave.open(str(out), "wb") as wo:
        wo.setnchannels(params[0]); wo.setsampwidth(params[1]); wo.setframerate(params[2])
        wo.writeframes(b"".join(partes))
    return segs, t


def medir_loudnorm(wav):
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af",
             f"loudnorm=I={LUFS_ALVO}:TP={TP_ALVO}:LRA=11:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
    if not m:
        sys.exit("Falha na 1a passagem do loudnorm:\n" + r.stderr[-1500:])
    return json.loads(m.group(0))


# ---------------------------------------------------------------- legendas ASS
def tempos_palavras(palavras, offset):
    """Devolve [(texto, ini, fim)] globais, com duracao minima e sem sobreposicao."""
    itens = [(limpar_palavra(p["palavra"]), float(p["inicio"]), float(p["fim"])) for p in palavras]
    itens = [x for x in itens if x[0]]
    starts = []
    for i, (_, ini, fim) in enumerate(itens):
        s = ini
        if starts:
            s = max(s, starts[-1] + PALAVRA_MIN)   # cada palavra fica >= 0,12 s; atrasa a seguinte em vez de cortar a anterior
        starts.append(s)
    saida = []
    for i, (txt, ini, fim) in enumerate(itens):
        s = starts[i]
        prox = starts[i + 1] if i + 1 < len(itens) else None
        if prox is not None and prox - fim <= 0.35:
            e = prox                       # segura ate a proxima palavra (sem piscar)
        else:
            e = fim + 0.2 if prox is None else min(fim + 0.2, prox)
        e = max(e, s + PALAVRA_MIN)
        saida.append((txt, s + offset, e + offset))
    return saida


def gerar_ass(segs, caminho, maiusculas=True):
    larg_max = 690                          # largura maxima da palavra (zona segura, centrada em 540)
    fs_base, bord = 118, 11
    ft = ImageFont.truetype(str(FONTES / "Montserrat-ExtraBold.ttf"), 100)
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Legenda,Montserrat ExtraBold,{fs_base},&H00FFFFFF,&H00FFFFFF,&H00331A0B,&H00000000,0,0,0,0,100,100,0,0,1,{bord},0,5,60,60,0,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    linhas = []
    for s in segs:
        y = int(s["seg"].get("legenda_y", 1190))
        destaques = {p.casefold() for p in s["seg"].get("legenda_destaques", [])}
        for txt, a, b in tempos_palavras(s["palavras"], s["inicio"]):
            exib = txt.upper() if maiusculas else txt
            # tamanho: em ASS o \fs e a altura de linha (~1.22 x em); mede com Pillow
            larg_em100 = ft.getlength(exib)               # largura a 100 px de em
            fs = fs_base
            em = fs / 1.22
            larg = larg_em100 * em / 100 * 1.10 + 2 * bord
            if larg > larg_max:
                fs = int(fs * larg_max / larg)
            x = 540
            for de, ate, posicao in s["seg"].get("legenda_x_tempos", []):
                if de <= a - s["inicio"] < ate:
                    largura = min(larg, larg_max)
                    x = round(max(X_MIN + largura / 2, min(posicao, X_MAX - largura / 2)))
                    break
            pop = r"{\an5\pos(%d,%d)\fs%d\fscx60\fscy60\t(0,90,\fscx110\fscy110)\t(90,150,\fscx100\fscy100)}" % (x, y, fs)
            palavra = re.sub(r"^[^\w]+|[^\w]+$", "", txt).casefold()
            if palavra in destaques:
                pop += r"{\c&H000A5AFF&}"
            linhas.append(f"Dialogue: 0,{ass_tempo(a)},{ass_tempo(b)},Legenda,,0,0,0,,{pop}{exib}")
    caminho.write_text(cab + "\n".join(linhas) + "\n", encoding="utf-8")
    return len(linhas)


def _duas_linhas(palavras, max_linha):
    """Quebra em 1 linha se couber; senão em 2 linhas o mais equilibradas possível."""
    txt = " ".join(palavras)
    if len(txt) <= max_linha or len(palavras) == 1:
        return [txt]
    melhor = None
    for k in range(1, len(palavras)):
        a, b = " ".join(palavras[:k]), " ".join(palavras[k:])
        custo = max(len(a), len(b)) + (0 if a[-1] in ",.:;?!" else 2)
        if melhor is None or custo < melhor[0]:
            melhor = (custo, a, b)
    return [melhor[1], melhor[2]]


def _frases_em_blocos(pal, max_linha):
    """Agrupa palavras (txt, ini, fim) em blocos de até 2 linhas, cortando na pontuação e sem deixar
    palavra sozinha: oração longa é dividida ao meio; pedaço curto ("né?") junta com o vizinho."""
    lim = 2 * max_linha + 8
    oracoes, atual = [], []
    for w in pal:
        atual.append(w)
        if w[0][-1] in ".?!:;,":
            oracoes.append(atual)
            atual = []
    if atual:
        oracoes.append(atual)

    def tam(ws):
        return len(" ".join(x[0] for x in ws))

    partes = []
    for o in oracoes:                      # divide oração longa em pedaços equilibrados
        n = max(1, -(-tam(o) // lim))
        alvo = tam(o) / n
        pedaco = []
        for w in o:
            pedaco.append(w)
            if len(partes) >= 0 and tam(pedaco) >= alvo and len(o) - o.index(w) - 1 >= 2 and n > 1:
                partes.append(pedaco)
                pedaco = []
                n -= 1
        if pedaco:
            partes.append(pedaco)
    blocos = []
    for pz in partes:                      # junta pedaços curtos quando cabem
        if blocos and (tam(pz) < 12 or tam(blocos[-1]) < 12) and tam(blocos[-1]) + 1 + tam(pz) <= lim:
            blocos[-1] = blocos[-1] + pz
        else:
            blocos.append(pz)
    return blocos


def gerar_ass_frases(segs, caminho, y_padrao=1130, max_linha=22):
    """Legenda em frases curtas de 1-2 linhas (sem caixa alta), presa a fala. y por segmento: seg["legenda_y"]."""
    fs, bord = 66, 7
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Frase,Montserrat ExtraBold,{fs},&H00FFFFFF,&H00FFFFFF,&H00331A0B,&H64000000,0,0,0,0,100,100,0,0,1,{bord},2,5,80,80,0,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    eventos = []
    for s in segs:
        y = int(s["seg"].get("legenda_y", y_padrao))
        pal = [(p["palavra"].strip(), float(p["inicio"]) + s["inicio"], float(p["fim"]) + s["inicio"])
               for p in s["palavras"] if p["palavra"].strip()]
        blocos = _frases_em_blocos(pal, max_linha)
        for b in blocos:
            linhas = _duas_linhas([x[0] for x in b], max_linha)
            yb = y
            for t_rel, y_rel in s["seg"].get("legenda_y_tempos", []):   # [[t_rel_s, y], ...]
                if b[0][1] - s["inicio"] >= t_rel:
                    yb = int(y_rel)
            eventos.append([b[0][1], b[-1][2] + 0.25, "\\N".join(linhas), yb])
    for i in range(len(eventos) - 1):            # sem sobreposicao; segura ate a proxima frase se o vao for curto
        a, b = eventos[i], eventos[i + 1]
        a[1] = b[0] if b[0] - a[1] < 0.5 else min(a[1], b[0])
    linhas = [f"Dialogue: 0,{ass_tempo(a)},{ass_tempo(b)},Frase,,0,0,0,,"
              + "{\\an5\\pos(476,%d)\\fad(80,80)}" % y + txt for a, b, txt, y in eventos]
    caminho.write_text(cab + "\n".join(linhas) + "\n", encoding="utf-8")
    return len(linhas)


# ---------------------------------------------------------------- overlays PNG
def sombra(img, desloc=(0, 8), raio=10, alpha=90):
    w, h = img.size
    base = Image.new("RGBA", (w + 60, h + 60), (0, 0, 0, 0))
    mask = Image.new("L", base.size, 0)
    d = ImageDraw.Draw(mask)
    mask.paste(img.split()[3].point(lambda v: alpha if v > 0 else 0), (30 + desloc[0], 30 + desloc[1]))
    mask = mask.filter(ImageFilter.GaussianBlur(raio))
    base.paste((0, 0, 0, 255), (0, 0), mask)
    base.alpha_composite(img, (30, 30))
    return base, 30


def png_titulo(titulo, destaque, caminho, tam_ini=82):
    inner_max = 740
    pad_x, pad_y, raio = 38, 30, 44
    pad_d = 14                                # folga da caixa laranja em volta da palavra
    tam = tam_ini
    dest = limpar_palavra(destaque).casefold()
    palavras = titulo.split()
    while True:
        f = fonte_fredoka(tam)
        esp = f.getlength(" ")
        linhas, atual, larg = [], [], 0
        for p in palavras:
            wp = f.getlength(p) + (2 * pad_d if limpar_palavra(p).casefold() == dest else 0)
            nova = larg + (esp if atual else 0) + wp
            if atual and nova > inner_max:
                linhas.append(atual); atual, larg = [p], wp
            else:
                atual.append(p); larg = nova
        linhas.append(atual)
        wl = [sum(f.getlength(p) + (2 * pad_d if limpar_palavra(p).casefold() == dest else 0) for p in l)
              + esp * (len(l) - 1) for l in linhas]
        if max(wl) <= inner_max or tam <= 50:
            break
        tam -= 4
    asc, desc = f.getmetrics()
    alt_l = int((asc + desc) * 1.12)
    W = int(max(wl) + 2 * pad_x)
    H = int(alt_l * len(linhas) + 2 * pad_y)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=raio, fill=BRANCO + (255,))
    for i, l in enumerate(linhas):
        x = (W - wl[i]) / 2
        y = pad_y + i * alt_l
        for p in l:
            eh = limpar_palavra(p).casefold() == dest
            wp = f.getlength(p)
            if eh:
                d.rounded_rectangle((x, y + 2, x + wp + 2 * pad_d, y + alt_l - 2), radius=22, fill=LARANJA + (255,))
                d.text((x + pad_d, y + (alt_l - (asc + desc)) / 2), p, font=f, fill=BRANCO)
                x += wp + 2 * pad_d + esp
            else:
                d.text((x, y + (alt_l - (asc + desc)) / 2), p, font=f, fill=AZUL)
                x += wp + esp
    img, m = sombra(img)
    x0 = max(X_MIN - m, min(540 - img.width / 2, X_MAX + m - img.width))
    img.save(caminho)
    return int(round(x0)), TITULO_Y - m, img.size


def desenha_pill(texto, cor, larg_max, tam_ini=56, simbolo=None):
    tam = tam_ini
    while True:
        f = fonte_fredoka(tam)
        asc, desc = f.getmetrics()
        icone = int(tam * 0.5) if simbolo else 0
        gap = int(tam * 0.35) if simbolo else 0
        tw = f.getlength(texto)
        pad_x, pad_y = int(tam * 0.6), int(tam * 0.32)
        W = int(tw + icone + gap + 2 * pad_x)
        if W <= larg_max or tam <= 28:
            break
        tam -= 2
    H = int(asc + desc + 2 * pad_y)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=H // 2, fill=cor + (255,))
    x = pad_x
    cy = H // 2
    if simbolo == "dot":
        d.ellipse((x, cy - icone // 2, x + icone, cy + icone // 2), fill=BRANCO)
    elif simbolo == "x":
        e = int(tam * 0.09)
        d.line((x, cy - icone // 2, x + icone, cy + icone // 2), fill=BRANCO, width=max(6, e * 2))
        d.line((x, cy + icone // 2, x + icone, cy - icone // 2), fill=BRANCO, width=max(6, e * 2))
    elif simbolo == "check":
        d.line([(x, cy), (x + icone // 3, cy + icone // 3),
                (x + icone, cy - icone // 3)], fill=BRANCO, width=max(4, int(tam * 0.15)), joint="curve")
    x += icone + gap
    d.text((x, pad_y), texto, font=f, fill=BRANCO)
    return img


def png_etiqueta(etq, caminho, y_topo=625):
    simbolo, cor = None, LARANJA
    texto = etq.strip()
    if texto.startswith("●"):
        simbolo, texto = "dot", texto[1:].strip()
    elif texto.startswith("✕") or texto.startswith("✖"):
        simbolo, texto, cor = "x", texto[1:].strip(), VERMELHO
    img = desenha_pill(texto, cor, X_MAX - X_MIN - 60, simbolo=simbolo)
    img, m = sombra(img, raio=8, alpha=110)
    x0 = max(X_MIN - m, min(540 - img.width / 2, X_MAX + m - img.width))
    y0 = y_topo - m   # etiqueta logo abaixo do titulo (padrao 625)
    img.save(caminho)
    return int(round(x0)), y0, img.size


def png_cta(texto, caminho, y_topo=900, tam=58):
    inner = X_MAX - X_MIN - 100
    while True:
        f = fonte_fredoka(tam)
        linhas, atual = [], ""
        for p in texto.split():
            t = (atual + " " + p).strip()
            if atual and f.getlength(t) > inner:
                linhas.append(atual); atual = p
            else:
                atual = t
        linhas.append(atual)
        if max(f.getlength(l) for l in linhas) <= inner:
            break
        tam -= 2
    asc, desc = f.getmetrics()
    alt = int((asc + desc) * 1.1)
    W = int(max(f.getlength(l) for l in linhas) + 2 * 44)
    H = int(alt * len(linhas) + 2 * 28)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=40, fill=AZUL + (255,), outline=LARANJA + (255,), width=7)
    for i, l in enumerate(linhas):
        d.text(((W - f.getlength(l)) / 2, 28 + i * alt + (alt - asc - desc) / 2), l, font=f, fill=BRANCO)
    img, m = sombra(img, raio=8, alpha=110)
    x0 = max(X_MIN - m, min(540 - img.width / 2, X_MAX + m - img.width))
    y0 = y_topo - m
    img.save(caminho)
    return int(round(x0)), y0, img.size


def png_placeholder(cena, idx, caminho):
    img = Image.new("RGBA", (1000, 190), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, 999, 189), radius=40, fill=(0, 0, 0, 110))
    f = fonte_fredoka(64)
    t = f"QUADRO PROVISORIO"
    d.text(((1000 - f.getlength(t)) / 2, 22), t, font=f, fill=BRANCO)
    f2 = fonte_fredoka(54, "Medium")
    t2 = f"{idx}. {cena}"
    d.text(((1000 - f2.getlength(t2)) / 2, 106), t2, font=f2, fill=(255, 200, 150))
    img.save(caminho)
    return 40, 1400


# ---------------------------------------------------------------- principal
PALETAS = [("0x0B1A33", "0x1F5FA8", "0x0E8C9A"), ("0x2B1055", "0x7B3FA0", "0xFF5A0A"),
           ("0x0B3A2E", "0x1E8A5A", "0x9BD04C"), ("0x3A0B1A", "0xA8203F", "0xFF8A0A")]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pasta_ep")
    ap.add_argument("--saida")
    ap.add_argument("--rascunho", action="store_true", help="render rapido (preset ultrafast, CRF 28, 1 passagem de audio)")
    ap.add_argument("--minusculas", action="store_true", help="legenda sem caixa alta")
    ap.add_argument("--frames", help="pasta com sN/0001.png (padrao: <ep>/build/frames)")
    a = ap.parse_args()

    ep = Path(a.pasta_ep).resolve()
    dados = json.loads((ep / "episodio.json").read_text(encoding="utf-8"))
    fps = int(dados.get("fps", 30))
    W, H = int(dados.get("largura", 1080)), int(dados.get("altura", 1920))
    if (W, H) != (1080, 1920):
        sys.exit("Este pipeline assume 1080x1920.")
    build = ep / "build"
    build.mkdir(exist_ok=True)
    saida = Path(a.saida) if a.saida else build / f"{ep.name}.mp4"
    saida = saida.resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)
    frames_dir = Path(a.frames).resolve() if a.frames else build / "frames"

    # fontes para o libass (caminho relativo ao build, evita problema de "C:" no filtro)
    fb = build / "fonts"
    fb.mkdir(exist_ok=True)
    shutil.copy2(FONTES / "Montserrat-ExtraBold.ttf", fb / "Montserrat-ExtraBold.ttf")

    segs, total = montar_audio(ep, dados, build)
    nquadros = int(round(total * fps))
    print(f"Audio: {total:.2f}s, {len(segs)} segmentos")
    if dados.get("legenda_estilo") == "frases":
        n_pal = gerar_ass_frases(segs, build / "legendas.ass", y_padrao=int(dados.get("legenda_y", 1130)))
    else:
        n_pal = gerar_ass(segs, build / "legendas.ass", maiusculas=not a.minusculas)
    print(f"Legendas: {n_pal} palavras -> build/legendas.ass")

    # ---- overlays
    tx, ty, tsz = png_titulo(dados["titulo"], dados.get("titulo_destaque", ""), build / "ov_titulo.png",
                             tam_ini=int(dados.get("titulo_tamanho", 82)))
    # com "titulo_tamanho" no episodio.json, a etiqueta sobe junto com o titulo (sem isso: y 625, como antes)
    y_etq = ty + tsz[1] - 30 + 24 if "titulo_tamanho" in dados else 625
    overlays = []   # (arquivo, x, y, t_ini, t_fim)
    for s in segs:
        etq = s["seg"].get("etiqueta", "").strip()
        if etq:
            x, y, _ = png_etiqueta(etq, build / f"ov_etq_{s['seg']['id']}.png", y_topo=y_etq)
            overlays.append((f"ov_etq_{s['seg']['id']}.png", x, y, s["inicio"], s["fim"], "slide"))
    ultimo = segs[-1]
    cta = ultimo["seg"].get("cta_tela")
    if cta:
        x, y, _ = png_cta(cta, build / "ov_cta.png",
                          y_topo=int(ultimo["seg"].get("cta_y", 900)),
                          tam=int(ultimo["seg"].get("cta_tamanho", 58)))
        t0 = ultimo["inicio"] + max(0.0, ultimo["dur_fala"] - 3.2)
        overlays.append(("ov_cta.png", x, y, t0, total, "slide"))

    # textos soltos por segmento (opcional): "textos_tela": [{"texto", "caixa": [x0,y0,x1,y1], "cor": "laranja"|"azul"}]
    for s in segs:
        for k, tt in enumerate(s["seg"].get("textos_tela", [])):
            cores_texto = {
                "azul": (30, 110, 220),
                "laranja": LARANJA,
                "navy": AZUL,
                "vermelho": (181, 35, 29),
                "verde": (18, 116, 66),
            }
            cor = cores_texto.get(tt.get("cor", "laranja"), LARANJA)
            x0, y0, x1, y1 = tt["caixa"]
            texto = tt["texto"]
            simbolo = {"✕": "x", "✖": "x", "✓": "check", "●": "dot"}.get(texto[:1])
            if simbolo:
                texto = texto[1:].strip()
            img = desenha_pill(texto, cor, x1 - x0, tam_ini=int(tt.get("tam", 56)), simbolo=simbolo)
            img, m = sombra(img, raio=8, alpha=110)
            arq = f"ov_txt_{s['seg']['id']}_{k}.png"
            img.save(build / arq)
            x = int((x0 + x1) / 2 - img.width / 2)
            y = int((y0 + y1) / 2 - img.height / 2)
            t_ini = s["inicio"] + float(tt.get("de", 0.0))
            t_fim = s["inicio"] + float(tt["ate"]) if "ate" in tt else s["fim"]
            overlays.append((arq, x, y, t_ini, t_fim, "slide"))
    # marca no canto nos segundos finais (opcional): "marca_canto": {"texto", "segundos_finais"}
    mc = dados.get("marca_canto")
    if mc:
        img = desenha_pill(mc["texto"], AZUL, 360, tam_ini=40)
        img, m = sombra(img, raio=6, alpha=100)
        img.save(build / "ov_marca.png")
        x = X_MAX + m - img.width
        y = int(mc.get("y", ty + tsz[1] - 30 + 20)) - m
        overlays.append(("ov_marca.png", x, y, total - float(mc.get("segundos_finais", 3.0)), total, "slide"))

    # ---- entradas do ffmpeg
    entradas = []   # listas de argumentos
    filtros = []
    idx_audio = 0
    entradas += ["-i", "narracao.wav"]
    nin = 1
    rotulos_seg = []
    usou_placeholder = []
    for i, s in enumerate(segs):
        sid = s["seg"]["id"]
        n0 = int(round(s["inicio"] * fps))
        n1 = nquadros if i == len(segs) - 1 else int(round(s["fim"] * fps))
        nf = max(1, n1 - n0)
        dur = nf / fps
        pasta = frames_dir / sid
        imagens = sorted(pasta.glob("*.png")) if pasta.is_dir() else []
        if not imagens and pasta.is_dir():
            imagens = sorted(pasta.glob("*.jpg"))
        if imagens:
            m = re.match(r"^(\D*)(\d+)(\.png|\.jpg)$", imagens[0].name)
            padrao = f"{m.group(1)}%0{len(m.group(2))}d{m.group(3)}"
            rel = Path(pasta).relative_to(build) if str(pasta).startswith(str(build)) else pasta
            entradas += ["-framerate", str(fps), "-start_number", str(int(m.group(2))),
                         "-i", str(rel / padrao).replace("\\", "/")]
            filtros.append(
                f"[{nin}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={fps},"
                f"tpad=stop_mode=clone:stop_duration=10,trim=end_frame={nf},setpts=PTS-STARTPTS,format=yuv420p[sv{i}]")
            nin += 1
            usou_placeholder.append(False)
        else:
            c0, c1, c2 = PALETAS[i % len(PALETAS)]
            entradas += ["-f", "lavfi", "-i",
                         f"gradients=s={W}x{H}:r={fps}:c0={c0}:c1={c1}:c2={c2}:n=3:speed=0.02:seed={i + 3}:d={dur + 0.2:.3f}"]
            px, py = png_placeholder(s["seg"].get("cena", sid), i + 1, build / f"ov_ph_{sid}.png")
            entradas += ["-loop", "1", "-framerate", str(fps), "-t", f"{dur + 0.2:.3f}", "-i", f"ov_ph_{sid}.png"]
            filtros.append(
                f"[{nin}:v]setsar=1,format=yuv420p[g{i}];[{nin + 1}:v]format=rgba[p{i}];"
                f"[g{i}][p{i}]overlay={px}:{py}:format=auto,trim=end_frame={nf},setpts=PTS-STARTPTS[sv{i}]")
            nin += 2
            usou_placeholder.append(True)
        rotulos_seg.append(f"[sv{i}]")
    filtros.append("".join(rotulos_seg) + f"concat=n={len(segs)}:v=1:a=0[base]")

    # titulo fixo
    if dados.get("sem_titulo"):
        filtros.append("[base]null[v0]")
    else:
        entradas += ["-loop", "1", "-framerate", str(fps), "-t", f"{total:.3f}", "-i", "ov_titulo.png"]
        filtros.append(f"[{nin}:v]format=rgba[tit]")
        limite = dados.get("titulo_segundos")
        janela = f":enable='lt(t,{float(limite):.3f})'" if limite is not None else ""
        filtros.append(f"[base][tit]overlay={tx}:{ty}:format=auto{janela}[v0]")
        nin += 1
    atual = "v0"
    for k, (arq, x, y, t0, t1, modo) in enumerate(overlays):
        d = t1 - t0
        entradas += ["-loop", "1", "-framerate", str(fps), "-t", f"{d:.3f}", "-i", arq]
        filtros.append(
            f"[{nin}:v]format=rgba,fade=t=in:st=0:d=0.25:alpha=1,fade=t=out:st={max(0.0, d - 0.2):.3f}:d=0.2:alpha=1,"
            f"setpts=PTS+{t0:.3f}/TB[o{k}]")
        filtros.append(
            f"[{atual}][o{k}]overlay=x={x}:y='{y}+44*max(0,1-(t-{t0:.3f})/0.25)':"
            f"enable='between(t,{t0:.3f},{t1:.3f})':format=auto:eof_action=pass[v{k + 1}]")
        atual = f"v{k + 1}"
        nin += 1
    filtros.append(f"[{atual}]ass=legendas.ass:fontsdir=fonts,"
                   f"scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[vout]")

    # ---- audio: loudnorm 2 passagens
    if a.rascunho:
        af = f"loudnorm=I={LUFS_ALVO}:TP={TP_ALVO}:LRA=11,aresample=48000"
        print("Audio: loudnorm 1 passagem (rascunho)")
    else:
        mz = medir_loudnorm(build / "narracao.wav")
        print("loudnorm 1a passagem:", {k: mz[k] for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")})
        af = (f"loudnorm=I={LUFS_ALVO}:TP={TP_ALVO}:LRA=11:measured_I={mz['input_i']}:measured_TP={mz['input_tp']}:"
              f"measured_LRA={mz['input_lra']}:measured_thresh={mz['input_thresh']}:offset={mz['target_offset']}:linear=true,"
              f"aresample=48000,apad")
    sfx = ep / "audio" / "sfx.wav"
    mus = dados.get("musica")                      # {"faixa": "curiosidade", "db": -24}
    mus_arq = None
    if mus:
        for ext in (".wav", ".mp3"):
            c = RAIZ_PROJ / "recursos" / "musica" / f"{mus['faixa']}{ext}"
            if c.exists():
                mus_arq = c
                break
        if mus_arq is None:
            sys.exit(f"trilha '{mus['faixa']}' nao existe em recursos/musica (python ferramentas/audio_extra.py biblioteca)")
    if not sfx.exists() and mus_arq is None:
        filtros.append(f"[0:a]{af}[aout]")
    else:
        filtros.append(f"[0:a]{af}[voz0]")
        partes = []
        if mus_arq is not None:
            filtros.append("[voz0]asplit=2[voz][vozsc]")
            entradas += ["-stream_loop", "-1", "-i", str(mus_arq).replace("\\", "/")]
            db = float(mus.get("db", -24))
            filtros.append(f"[{nin}:a]aresample=48000,volume={db}dB,afade=t=in:d=1.5[m0]")
            filtros.append("[m0][vozsc]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=450:makeup=1[mduck]")
            partes.append("[mduck]")
            nin += 1
            print(f"Audio: trilha '{mus['faixa']}' ({db} dB) com ducking")
        else:
            filtros.append("[voz0]anull[voz]")
        if sfx.exists():
            entradas += ["-i", str(sfx).replace("\\", "/")]
            filtros.append(f"[{nin}:a]aresample=48000,apad[fx]")
            partes.append("[fx]")
            nin += 1
            print("Audio: efeitos sonoros mixados de audio/sfx.wav")
        filtros.append("[voz]" + "".join(partes) +
                       f"amix=inputs={1 + len(partes)}:duration=first:normalize=0,loudnorm=I=-14:TP=-2:LRA=11,aresample=48000[aout]")

    if a.rascunho:
        venc = ["-preset", "ultrafast", "-crf", "28"]
    else:
        venc = ["-preset", "medium", "-crf", "18"]
    cmd = (["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-stats"] + entradas +
           ["-filter_complex", ";".join(filtros), "-map", "[vout]", "-map", "[aout]",
            "-t", f"{nquadros / fps:.3f}",
            "-r", str(fps), "-c:v", "libx264", "-profile:v", "high"] + venc +
           ["-pix_fmt", "yuv420p", "-g", "15", "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-color_range", "tv",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", str(saida)])
    (build / "ffmpeg_cmd.txt").write_text("\n".join(cmd), encoding="utf-8")
    print("Renderizando...", "(com quadros provisorios)" if any(usou_placeholder) else "")
    r = subprocess.run(cmd, cwd=build)
    if r.returncode != 0:
        sys.exit(f"ffmpeg falhou (codigo {r.returncode}); comando em build/ffmpeg_cmd.txt")
    print(f"OK: {saida}")


if __name__ == "__main__":
    main()


