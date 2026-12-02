"""Desenho dos personagens do estilo "2D criativo" (Pillow).

A geometria aqui é a MESMA do editor (editor.html): se mudar uma, mude a outra.
Coordenadas locais em "unidades" com a origem no centro da cabeça (y para baixo);
a cabeça tem raio 100 e o pé fica em y ~= 340. `escala` converte unidade -> pixel.

Código do personagem: "NP2D1:" + base64(JSON), gerado pelo editor.
"""
import base64
import json
import math

from PIL import ImageDraw

TIPOS = ["homem", "mulher", "menino", "menina", "idoso", "idosa", "gato", "cachorro"]
EXPRESSOES = ["normal", "feliz", "piscando", "malandro", "choque", "bravo", "pensativo"]
CABELOS = ["careca", "curto", "degrade", "risco", "topete", "arrepiado", "longo", "coque", "rabo", "cacheado"]
ROUPAS = ["camiseta", "terno", "vestido", "moletom", "jaleco", "macacao"]
GRAVATAS = ["nenhuma", "normal", "borboleta"]
CHAPEUS = ["nenhum", "chapeu", "bone", "capacete"]

PADRAO = dict(nome="Personagem", tipo="homem", corpo="medio", expressao="normal", cabelo="curto",
              pele="#E0A46E", cor_cabelo="#2B1B12", roupa="camiseta", cor_roupa="#2F6FDE",
              cor_camisa="#FFFFFF", gravata="nenhuma", cor_gravata="#D7263D", oculos=False,
              bigode=False, chapeu="nenhum", cor_chapeu="#333333", espelhado=False)


def ler_codigo(codigo):
    """Aceita 'NP2D1:<base64>' ou JSON puro. Devolve {"estilo":..., "personagens":[...]}."""
    c = codigo.strip()
    if c.startswith("NP2D1:"):
        c = base64.b64decode(c[6:] + "=" * (-len(c[6:]) % 4)).decode("utf-8")
    d = json.loads(c)
    d["personagens"] = [{**PADRAO, **p} for p in d.get("personagens", [])]
    return d


def _escurece(cor, f=0.82):
    cor = cor.lstrip("#")
    r, g, b = (int(cor[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


class Pena:
    """Pincel que converte unidades -> pixels e aplica o contorno do tema."""

    def __init__(self, draw, cx, cy, s, contorno, cor_contorno, esp=False):
        self.d, self.cx, self.cy, self.s, self.lw, self.cc, self.esp = draw, cx, cy, s, contorno, cor_contorno, esp

    def p(self, x, y):
        return (self.cx + (-x if self.esp else x) * self.s, self.cy + y * self.s)

    def caixa(self, x0, y0, x1, y1):
        a, b = self.p(x0, y0), self.p(x1, y1)
        return [min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])]

    def w(self, k=1.0):
        return max(1, int(round(self.lw * k * self.s))) if self.lw else 0

    def elipse(self, x0, y0, x1, y1, cor, borda=True):
        self.d.ellipse(self.caixa(x0, y0, x1, y1), fill=cor, outline=self.cc if borda and self.lw else None,
                       width=self.w())

    def circulo(self, x, y, r, cor, borda=True):
        self.elipse(x - r, y - r, x + r, y + r, cor, borda)

    def ret(self, x0, y0, x1, y1, cor, raio=0, borda=True):
        self.d.rounded_rectangle(self.caixa(x0, y0, x1, y1), radius=raio * self.s, fill=cor,
                                 outline=self.cc if borda and self.lw else None, width=self.w())

    def poli(self, pts, cor, borda=True):
        self.d.polygon([self.p(*q) for q in pts], fill=cor, outline=self.cc if borda and self.lw else None,
                       width=self.w())

    def linha(self, pts, cor, larg):
        self.d.line([self.p(*q) for q in pts], fill=cor, width=max(1, int(larg * self.s)), joint="curve")
        for q in (pts[0], pts[-1]):
            x, y = self.p(*q)
            r = larg * self.s / 2
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=cor)

    def membro(self, pts, cor, larg):
        """Braço/perna com contorno: linha grossa escura por baixo e cor por cima."""
        if self.lw:
            self.linha(pts, self.cc, larg + 2 * self.lw)
        self.linha(pts, cor, larg)

    def arco(self, x0, y0, x1, y1, a0, a1, larg, cor=None):
        self.d.arc(self.caixa(x0, y0, x1, y1), a0, a1, fill=cor or self.cc, width=max(1, int(larg * self.s)))


def proporcoes(p):
    tipo = p["tipo"]
    crianca = tipo in ("menino", "menina")
    idoso = tipo in ("idoso", "idosa")
    larg = {"magro": 0.8, "medio": 1.0, "largo": 1.3}.get(p["corpo"], 1.0)
    return dict(crianca=crianca, idoso=idoso, larg=larg,
                corpo_y0=105, corpo_y1=215 if crianca else 250,
                pe_y=290 if crianca else 335,
                curva=8 if idoso else 0)


def desenhar(draw, p, cx, cy_pe, altura_px, tema, boca=0.0, olho_fechado=False, pose="parado", t=0.0,
             expressao=None):
    """Desenha o personagem com os pés em (cx, cy_pe) e altura total ~altura_px.

    boca: 0..1 abertura (fala). pose: parado | aponta | comemora | pensa | choque | acena.
    """
    expr = expressao or p["expressao"]
    pr = proporcoes(p)
    altura_un = pr["pe_y"] + 100 + 10
    s = altura_px / altura_un
    resp = 1 + 0.012 * math.sin(t * 2.4)                     # respiração
    cy = cy_pe - pr["pe_y"] * s
    if pose == "comemora":
        cy -= abs(math.sin(t * 9)) * 18 * s                   # pulinhos
    if pose == "choque":
        cy -= 10 * s
    if tema.get("palito"):
        return _palito(draw, p, cx, cy, s, tema, boca, olho_fechado, pose, t, expr, pr)
    pn = Pena(draw, cx, cy, s, tema["contorno"], tema["cor_contorno"], p.get("espelhado"))
    if p["tipo"] in ("gato", "cachorro"):
        return _bicho(pn, p, tema, boca, olho_fechado, expr, pose, t)

    L = 70 * pr["larg"]
    y0, y1, pe = pr["corpo_y0"], pr["corpo_y1"], pr["pe_y"]
    pele = p["pele"]
    roupa, camisa = p["cor_roupa"], p["cor_camisa"]
    calca = "#3A3F55" if p["roupa"] not in ("macacao",) else roupa

    # cabelo longo/rabo atrás da cabeça
    _cabelo_tras(pn, p)
    # pernas
    if p["roupa"] == "vestido":
        pn.membro([(-25, y1 + 20), (-25, pe - 12)], pele, 22)
        pn.membro([(25, y1 + 20), (25, pe - 12)], pele, 22)
    else:
        pn.membro([(-28, y1 - 10), (-28 - pr["curva"], pe - 12)], calca, 34)
        pn.membro([(28, y1 - 10), (28 + pr["curva"], pe - 12)], calca, 34)
    for sx in (-1, 1):
        pn.elipse(sx * 28 - 26 + sx * 8, pe - 26, sx * 28 + 26 + sx * 8, pe + 4, "#2A2A2A")
    # braços (antes do tronco para ficarem atrás no ombro)
    ombro = y0 + 25
    bracos = {
        "parado": [(-L - 10, ombro + 105), (L + 10, ombro + 105)],
        "aponta": [(-L - 10, ombro + 105), (L + 95, ombro - 35)],
        "comemora": [(-L - 40, ombro - 120), (L + 40, ombro - 120)],
        "pensa": [(-L - 10, ombro + 105), (28, 62)],
        "choque": [(-L - 55, ombro - 70), (L + 55, ombro - 70)],
        "acena": [(-L - 10, ombro + 105), (L + 60 + 15 * math.sin(t * 10), ombro - 110)],
    }.get(pose, [(-L - 10, ombro + 105), (L + 10, ombro + 105)])
    manga = camisa if p["roupa"] == "jaleco" else roupa
    if p["roupa"] == "jaleco":
        manga = "#F4F6F8"
    for sx, mao in zip((-1, 1), bracos):
        cotovelo = ((sx * (L + 4) + mao[0]) / 2 + sx * 6, (ombro + mao[1]) / 2 + 6)
        pn.membro([(sx * (L - 8), ombro), cotovelo, mao], manga, 28)
        pn.circulo(mao[0], mao[1], 17, pele)
    # tronco
    if p["roupa"] == "vestido":
        pn.poli([(-L + 6, y0), (L - 6, y0), (L + 30, y1 + 40), (-L - 30, y1 + 40)], roupa)
    elif p["roupa"] == "jaleco":
        pn.ret(-L, y0, L, y1 + 10, camisa, raio=30)
        pn.poli([(-L, y0 + 10), (-12, y0), (-18, y1 + 45), (-L - 8, y1 + 45)], "#F4F6F8")
        pn.poli([(L, y0 + 10), (12, y0), (18, y1 + 45), (L + 8, y1 + 45)], "#F4F6F8")
    else:
        pn.ret(-L, y0, L, y1, roupa, raio=30)
    if p["roupa"] == "terno":
        pn.poli([(-26, y0), (26, y0), (0, y0 + 85)], camisa, borda=False)
        pn.poli([(-26, y0), (-6, y0 + 85), (-40, y0 + 40)], _escurece(roupa), borda=True)
        pn.poli([(26, y0), (6, y0 + 85), (40, y0 + 40)], _escurece(roupa), borda=True)
        for yb in (y0 + 100, y0 + 125):
            pn.circulo(0, yb, 5, _escurece(roupa, 0.6), borda=False)
    if p["roupa"] == "moletom":
        pn.ret(-30, y0 + 70, 30, y0 + 100, _escurece(roupa), raio=8)
        pn.arco(-45, y0 - 15, 45, y0 + 35, 20, 160, 7)
    if p["roupa"] == "macacao":
        pn.ret(-40, y0 + 25, 40, y1, _escurece(roupa, 0.9), raio=10)
        for sx in (-1, 1):
            pn.circulo(sx * 30, y0 + 32, 6, "#E8C547")
    if p["gravata"] == "normal":
        pn.poli([(-10, y0 + 2), (10, y0 + 2), (6, y0 + 16), (14, y0 + 80), (0, y0 + 95), (-14, y0 + 80),
                 (-6, y0 + 16)], p["cor_gravata"])
    elif p["gravata"] == "borboleta":
        pn.poli([(0, y0 + 10), (-30, y0 - 4), (-30, y0 + 24)], p["cor_gravata"])
        pn.poli([(0, y0 + 10), (30, y0 - 4), (30, y0 + 24)], p["cor_gravata"])
        pn.circulo(0, y0 + 10, 7, _escurece(p["cor_gravata"]))
    # pescoço + cabeça
    pn.ret(-20, 80, 20, y0 + 8, pele, raio=6, borda=False)
    pn.circulo(-98, 12, 20, pele)
    pn.circulo(98, 12, 20, pele)
    pn.d.ellipse(pn.caixa(-100, -100 * resp, 100, 100), fill=pele, outline=pn.cc if pn.lw else None, width=pn.w())
    if tema.get("bochecha"):
        for sx in (-1, 1):
            pn.elipse(sx * 58 - 16, 28, sx * 58 + 16, 44, "#F59AA8", borda=False)
    _cabelo_frente(pn, p)
    _rosto(pn, p, expr, boca, olho_fechado, tema)
    if p["oculos"]:
        for sx in (-1, 1):
            pn.d.ellipse(pn.caixa(sx * 38 - 28, -30, sx * 38 + 28, 22), outline="#1E1E1E", width=max(1, int(6 * s)))
        pn.linha([(-10, -6), (10, -6)], "#1E1E1E", 5)
    if p["bigode"]:
        pn.poli([(0, 30), (-38, 40), (-30, 48), (0, 40), (30, 48), (38, 40)], p["cor_cabelo"], borda=False)
    _chapeu(pn, p)


def _cabelo_tras(pn, p):
    c, cor = p["cabelo"], p["cor_cabelo"]
    if c == "longo":
        pn.ret(-112, -60, 112, 120, cor, raio=50)
    elif c == "rabo":
        pn.elipse(70, -40, 150, 110, cor)
    elif c == "cacheado":
        for i in range(10):
            a = math.pi + i * math.pi / 9
            pn.circulo(108 * math.cos(a), -10 + 95 * math.sin(a) * 0.95, 36, cor)


def _cabelo_frente(pn, p):
    c, cor = p["cabelo"], p["cor_cabelo"]
    if p["tipo"] in ("idoso", "idosa") and cor == PADRAO["cor_cabelo"]:
        cor = "#D9D9D9"
    if c == "careca":
        return
    if c in ("curto", "degrade", "risco", "topete", "longo", "rabo", "coque", "cacheado"):
        pn.d.chord(pn.caixa(-106, -110, 106, 60), 180, 360, fill=cor, outline=pn.cc if pn.lw else None, width=pn.w())
        if c in ("longo", "rabo", "coque"):
            pn.poli([(-104, -30), (-40, -95), (-10, -30)], cor, borda=False)
    if c == "degrade":
        pn.arco(-100, -90, 100, 40, 200, 340, 5, _escurece(cor, 0.6))
    if c == "risco":
        pn.linha([(-55, -85), (-30, -45)], "#F2D7C0", 6)
    if c == "topete":
        pn.poli([(-70, -80), (-40, -150), (40, -160), (70, -120), (40, -85)], cor)
    if c == "arrepiado":
        pts = [(-100, -20)]
        for i in range(9):
            a = math.pi + (i + 0.5) * math.pi / 9
            r = 150 if i % 2 == 0 else 100
            pts.append((r * math.cos(a), -10 + r * math.sin(a)))
        pts.append((100, -20))
        pn.poli(pts, cor)
    if c == "coque":
        pn.circulo(0, -125, 38, cor)
    if c == "cacheado":
        for i in range(7):
            pn.circulo(-75 + i * 25, -85 + (i % 2) * 10, 26, cor)


def _rosto(pn, p, expr, boca, olho_fechado, tema):
    preto = "#1E1E1E"
    fechado = olho_fechado or expr == "piscando"
    for sx in (-1, 1):
        x = sx * 38
        if fechado or (expr == "feliz" and boca < 0.15):
            pn.arco(x - 20, -18, x + 20, 12, 200, 340, 6, preto)
            continue
        if expr == "choque":
            pn.elipse(x - 24, -30, x + 24, 22, "#FFFFFF")
            pn.circulo(x, -4, 6, preto, borda=False)
            continue
        if expr == "malandro":
            pn.elipse(x - 18, -22, x + 18, 14, "#FFFFFF")
            pn.circulo(x + 4, 0, 9, preto, borda=False)
            pn.d.chord(pn.caixa(x - 20, -24, x + 20, 16), 180, 360, fill=p["pele"])
            pn.linha([(x - 20, -4), (x + 20, -4)], preto, 5)
            continue
        pn.elipse(x - 17, -24, x + 17, 16, "#FFFFFF")
        pn.circulo(x + 3, -2, 9, preto, borda=False)
        pn.circulo(x + 6, -6, 3, "#FFFFFF", borda=False)
    # sobrancelhas
    if expr == "bravo":
        pn.linha([(-58, -42), (-20, -28)], preto, 8)
        pn.linha([(58, -42), (20, -28)], preto, 8)
    elif expr == "malandro":
        pn.linha([(-58, -36), (-20, -36)], preto, 7)
        pn.linha([(20, -52), (58, -44)], preto, 7)
    elif expr == "choque":
        pn.linha([(-58, -52), (-20, -58)], preto, 7)
        pn.linha([(20, -58), (58, -52)], preto, 7)
    elif expr == "pensativo":
        pn.linha([(20, -46), (58, -40)], preto, 7)
    # boca
    if boca > 0.08 or expr == "choque":
        a = max(boca, 0.7 if expr == "choque" else 0)
        h = 6 + 30 * a
        larg = 18 if expr == "choque" else 26
        pn.elipse(-larg, 50 - h / 2, larg, 50 + h / 2, "#5A1A1A")
        if h > 18:
            pn.elipse(-12, 50 + h / 2 - 12, 12, 50 + h / 2 - 2, "#E86A7A", borda=False)
    elif expr == "bravo":
        pn.arco(-24, 48, 24, 78, 200, 340, 6, preto)
    elif expr == "pensativo":
        pn.linha([(-14, 52), (18, 46)], preto, 6)
    elif expr == "malandro":
        pn.arco(-30, 20, 26, 60, 10, 120, 6, preto)
    else:
        pn.arco(-28, 18, 28, 62, 20, 160, 6, preto)


def _chapeu(pn, p):
    c, cor = p["chapeu"], p["cor_chapeu"]
    if c == "chapeu":
        pn.ret(-135, -95, 135, -72, cor, raio=10)
        pn.ret(-75, -175, 75, -85, cor, raio=12)
        pn.ret(-75, -110, 75, -92, "#C9A227", borda=False)
    elif c == "bone":
        pn.d.chord(pn.caixa(-106, -125, 106, 30), 180, 360, fill=cor, outline=pn.cc if pn.lw else None, width=pn.w())
        pn.ret(0, -62, 150, -44, _escurece(cor), raio=9)
    elif c == "capacete":
        pn.d.chord(pn.caixa(-112, -135, 112, 25), 180, 360, fill="#F2C230", outline=pn.cc if pn.lw else None,
                   width=pn.w())
        pn.ret(-125, -62, 125, -46, "#F2C230", raio=8)


def _bicho(pn, p, tema, boca, olho_fechado, expr, pose, t):
    cor = p["cor_cabelo"] if p["cor_cabelo"] != PADRAO["cor_cabelo"] else ("#F0A04B" if p["tipo"] == "gato" else "#B5835A")
    pe = 335
    # rabo
    ab = math.sin(t * 6) * 15
    pn.membro([(70, 260), (140, 220), (150 + ab, 150)], cor, 22)
    pn.elipse(-85, 80, 85, 310, cor)
    pn.elipse(-50, 120, 50, 290, "#FFF3E2", borda=False)
    for sx in (-1, 1):
        pn.elipse(sx * 45 - 28, pe - 45, sx * 45 + 28, pe, cor)
    if p["tipo"] == "gato":
        for sx in (-1, 1):
            pn.poli([(sx * 95, -30), (sx * 85, -130), (sx * 30, -88)], cor)
    else:
        for sx in (-1, 1):
            pn.elipse(sx * 85 - 30, -60, sx * 85 + 30, 70, _escurece(cor, 0.75))
    pn.circulo(0, 0, 100, cor)
    pn.elipse(-55, 10, 55, 85, "#FFF3E2", borda=False)
    pn.elipse(-14, 18, 14, 36, "#3A2A2A", borda=False)
    q = dict(p, pele=cor)
    _rosto(pn, q, expr, boca, olho_fechado, tema)
    if p["tipo"] == "gato":
        for sx in (-1, 1):
            for dy in (0, 14):
                pn.linha([(sx * 40, 34 + dy), (sx * 105, 26 + dy * 1.6)], "#3A2A2A", 3)
    _chapeu(pn, p)


def _palito(draw, p, cx, cy, s, tema, boca, olho_fechado, pose, t, expr, pr):
    pn = Pena(draw, cx, cy, s, 0, "#000", p.get("espelhado"))
    preto = tema.get("cor_contorno", "#1E1E1E")
    lw = 9
    pn.d.ellipse(pn.caixa(-90, -90, 90, 90), fill="#FFFFFF", outline=preto, width=int(lw * s))
    pn.linha([(0, 90), (0, 230)], preto, lw)
    pn.linha([(0, 230), (-50, 335)], preto, lw)
    pn.linha([(0, 230), (50, 335)], preto, lw)
    maos = {"aponta": [(-70, 230), (150, 60)], "comemora": [(-90, 0), (90, 0)], "choque": [(-110, 40), (110, 40)],
            "pensa": [(-70, 230), (20, 70)], "acena": [(-70, 230), (100 + 15 * math.sin(t * 10), 10)]}.get(
        pose, [(-70, 230), (70, 230)])
    for m in maos:
        pn.linha([(0, 130), m], preto, lw)
    q = dict(p, pele="#FFFFFF")
    pn.cc = preto
    _rosto(pn, q, expr, boca, olho_fechado, tema)
