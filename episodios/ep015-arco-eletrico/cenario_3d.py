"""EP015 Arco elétrico: cenários habitados (sala, corredor, garagem-oficina, bairro à noite).

Unidades em metros, Z para cima, Blender 5.2 + EEVEE, tudo procedural.
Uso dentro de um script do Blender:
    import sys; sys.path.insert(0, r"<projeto>/episodios/ep015-arco-eletrico")
    import cenario_3d as cn
    sala = cn.construir_sala()          # origem (0,0,0); parede da tomada em y=2.0; tomada em (0.6,2.0,0.30)
    cn.ambiente("tarde")                # céu/luz do mundo ("tarde" ou "noite")
    garagem = cn.construir_garagem()    # origem (8,0,0); bancada (topo z=0.9) centrada em (8.5,1.0)
    corredor = cn.construir_corredor()  # origem (-10,0,0); quadro de luz na parede do fundo (y=2.2)
    bairro = cn.construir_bairro()      # centrado em (0,0,0), árvore em (6,-4,0), chuva, postes

Estados (todos aceitam frame=): gato_acordar, ventilador_angulo, ventilador_roda, quadro_abrir,
chuva_animar, varal_balancar. Cada construir_* devolve o empty raiz (props: pontos úteis).
Rodar sozinho gera os PNGs de teste:
    blender -b --factory-startup -P cenario_3d.py -- <pasta_saida> [sala,garagem,bairro,corredor]
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

try:
    _AQUI = os.path.dirname(os.path.abspath(__file__))
except NameError:
    _AQUI = os.getcwd()
_FERR = os.path.normpath(os.path.join(_AQUI, "..", "..", "ferramentas"))
if _FERR not in sys.path:
    sys.path.insert(0, _FERR)
import casa_brasileira as cb  # noqa: E402

TOMADA = (0.6, 2.0, 0.30)          # contrato: centro da tomada, face para -Y
BANCADA_TOPO = (8.5, 1.0, 0.9)     # contrato: centro do tampo da bancada da garagem
ARVORE_BAIRRO = (6.0, -4.0, 0.0)   # contrato: árvore do raio
PI = math.pi


# ======================================================================= base
class W:
    """Construtor: coleção + raiz + materiais em cache + gerador aleatório fixo."""

    def __init__(s, nome, origem=(0, 0, 0), semente=15):
        s.nome, s.rng, s.cache = nome, random.Random(semente), {}
        s.col = bpy.data.collections.new(nome)
        bpy.context.scene.collection.children.link(s.col)
        s.raiz = bpy.data.objects.new(nome, None)
        s.col.objects.link(s.raiz)
        s.raiz.location = origem

    def vazio(s, nome, loc=(0, 0, 0), pai=None, rot=(0, 0, 0)):
        e = bpy.data.objects.new(nome, None)
        s.col.objects.link(e)
        e.parent = pai or s.raiz
        e.location, e.rotation_euler = loc, rot
        return e

    def obj(s, nome, dados, loc, mat, pai, rot=(0, 0, 0), esc=(1, 1, 1), suave=False):
        o = bpy.data.objects.new(nome, dados)
        s.col.objects.link(o)
        o.parent = pai or s.raiz
        o.location, o.rotation_euler, o.scale = loc, rot, esc
        if mat is not None:
            dados.materials.append(mat)
        if suave and hasattr(dados, "polygons"):
            for p in dados.polygons:
                p.use_smooth = True
        return o

    def m(s, nome, cor, rug=0.6, metal=0.0, ruido=0.0, verniz=0.0, sheen=0.0):
        k = ("s", nome)
        if k not in s.cache:
            s.cache[k] = cb.mat_simples("EP15 " + nome, cor, rug=rug, metal=metal, ruido=ruido,
                                        verniz=verniz, sheen=sheen)
        return s.cache[k]

    def emis(s, nome, cor, forca=2.0):
        k = ("e", nome)
        if k not in s.cache:
            mt = bpy.data.materials.new("EP15 " + nome)
            mt.use_nodes = True
            b = mt.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*cor, 1)
            b.inputs["Roughness"].default_value = 0.5
            b.inputs["Emission Color"].default_value = (*cor, 1)
            b.inputs["Emission Strength"].default_value = forca
            s.cache[k] = mt
        return s.cache[k]

    def f(s, chave, fabrica):
        if chave not in s.cache:
            s.cache[chave] = fabrica()
        return s.cache[chave]


def caixa(w, nome, c, d, mat, b=0.008, pai=None, rot=(0, 0, 0)):
    x, y, z = (v / 2 for v in d)
    verts = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    me.update()
    o = w.obj(nome, me, c, mat, pai, rot, suave=bool(b))
    if b:
        bv = o.modifiers.new("b", "BEVEL")
        bv.width = min(b, min(d) * 0.45)
        bv.segments = 2
        o.modifiers.new("n", "WEIGHTED_NORMAL")
    return o


def cil(w, nome, a, b, r, mat, r2=None, n=14, pai=None, tapa=True):
    a, b = Vector(a), Vector(b)
    v = b - a
    L = max(v.length, 1e-4)
    r2 = r if r2 is None else r2
    verts, faces = [], []
    for i in range(n):
        t = 2 * PI * i / n
        verts.append((r * math.cos(t), r * math.sin(t), 0))
    for i in range(n):
        t = 2 * PI * i / n
        verts.append((r2 * math.cos(t), r2 * math.sin(t), L))
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    if tapa:
        k = len(verts)
        verts += verts[:n] + verts[n:2 * n]
        faces.append(tuple(reversed(range(k, k + n))))
        faces.append(tuple(range(k + n, k + 2 * n)))
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    me.update()
    rot = v.to_track_quat("Z", "Y").to_euler() if v.length > 1e-6 else (0, 0, 0)
    return w.obj(nome, me, a, mat, pai, rot, suave=True)


def esfera(w, nome, c, esc, mat, pai=None, rot=(0, 0, 0), seg=12):
    rings = max(seg // 2, 3)
    verts = [(0, 0, 1)]
    for i in range(1, rings):
        ph = PI * i / rings
        for j in range(seg):
            th = 2 * PI * j / seg
            verts.append((math.sin(ph) * math.cos(th), math.sin(ph) * math.sin(th), math.cos(ph)))
    verts.append((0, 0, -1))
    faces = [(0, 1 + (j + 1) % seg, 1 + j) for j in range(seg)]
    for i in range(rings - 2):
        for j in range(seg):
            a = 1 + i * seg + j
            b = 1 + i * seg + (j + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    last = len(verts) - 1
    base = 1 + (rings - 2) * seg
    faces += [(last, base + j, base + (j + 1) % seg) for j in range(seg)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    me.update()
    if not isinstance(esc, (tuple, list)):
        esc = (esc, esc, esc)
    return w.obj(nome, me, c, mat, pai, rot, esc, suave=True)


def toro(w, nome, c, R, r, mat, rot=(0, 0, 0), pai=None, seg=28, seg2=6):
    verts, faces = [], []
    for i in range(seg):
        a = 2 * PI * i / seg
        for j in range(seg2):
            b = 2 * PI * j / seg2
            rr = R + r * math.cos(b)
            verts.append((rr * math.cos(a), rr * math.sin(a), r * math.sin(b)))
    for i in range(seg):
        for j in range(seg2):
            a = i * seg2 + j
            b = i * seg2 + (j + 1) % seg2
            c2 = ((i + 1) % seg) * seg2 + (j + 1) % seg2
            d = ((i + 1) % seg) * seg2 + j
            faces.append((a, d, c2, b))
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    me.update()
    return w.obj(nome, me, c, mat, pai, rot, suave=True)


def prisma(w, nome, c, larg, prof, h, mat, pai=None, rot=(0, 0, 0)):
    """Telhado de duas águas, cumeeira ao longo de X local."""
    a, b = larg / 2, prof / 2
    verts = [(-a, -b, 0), (a, -b, 0), (a, b, 0), (-a, b, 0), (-a, 0, h), (a, 0, h)]
    faces = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (3, 2, 1, 0)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(verts, [], faces)
    me.update()
    return w.obj(nome, me, c, mat, pai, rot)


def cabo(w, nome, pts, r, mat, pai=None, n=6):
    for i in range(len(pts) - 1):
        cil(w, nome, pts[i], pts[i + 1], r, mat, n=n, pai=pai, tapa=False)


def catenaria(a, b, queda, n=9):
    a, b = Vector(a), Vector(b)
    return [tuple(a.lerp(b, i / (n - 1)) - Vector((0, 0, queda * 4 * (i / (n - 1)) * (1 - i / (n - 1)))))
            for i in range(n)]


def texto(w, nome, corpo, loc, rot, tam, mat, pai=None, ext=0.002):
    cu = bpy.data.curves.new(nome, "FONT")
    cu.body, cu.size, cu.extrude = corpo, tam, ext
    cu.align_x = cu.align_y = "CENTER"
    cu.materials.append(mat)
    o = bpy.data.objects.new(nome, cu)
    w.col.objects.link(o)
    o.parent = pai or w.raiz
    o.location, o.rotation_euler = loc, rot
    return o


def luz(w, nome, tipo, loc, energia, cor=(1, 0.95, 0.85), tam=1.0, rot=(0, 0, 0), dist=None, tam_y=None, pai=None):
    ld = bpy.data.lights.new(nome, tipo)
    ld.energy, ld.color = energia, cor
    if tipo == "AREA":
        ld.shape = "RECTANGLE" if tam_y else "SQUARE"
        ld.size = tam
        if tam_y:
            ld.size_y = tam_y
    elif tipo == "POINT":
        ld.shadow_soft_size = tam
    if dist and tipo != "SUN":
        ld.use_custom_distance = True
        ld.cutoff_distance = dist
    o = bpy.data.objects.new(nome, ld)
    w.col.objects.link(o)
    o.parent = pai or w.raiz
    o.location, o.rotation_euler = loc, rot
    return o


def _set(o, caminho, valor, frame=None, idx=None):
    if idx is None:
        setattr(o, caminho, valor)
    else:
        v = list(getattr(o, caminho))
        v[idx] = valor
        setattr(o, caminho, v)
    if frame is not None:
        o.keyframe_insert(caminho, index=-1 if idx is None else idx, frame=frame)


def peca(raiz, nome):
    """Peça animável pelo nome curto, ex.: peca(sala, 'gato.cabeca')."""
    return bpy.data.objects.get(f"{raiz.name}.{nome}")


def _nomeado(w, nome, loc, pai=None, rot=(0, 0, 0)):
    return w.vazio(f"{w.nome}.{nome}", loc, pai, rot)


def _paleta_livros(w):
    cores = [(0.55, 0.12, 0.10), (0.12, 0.28, 0.45), (0.80, 0.62, 0.18), (0.18, 0.40, 0.25),
             (0.85, 0.82, 0.72), (0.30, 0.12, 0.35), (0.70, 0.30, 0.12), (0.08, 0.10, 0.14),
             (0.35, 0.50, 0.55), (0.62, 0.40, 0.30)]
    return [w.m(f"livro{i}", c, rug=.7, ruido=.25) for i, c in enumerate(cores)]


def livros(w, pai, x0, x1, y, z, hmax=.3, prof=.22, rot_z=0.0, eixo="x"):
    """Fileira de livros de x0 a x1 sobre a prateleira em z (topo). Alguns inclinados, com vãos."""
    mats = _paleta_livros(w)
    x = x0
    while x < x1 - .05:
        if w.rng.random() < .07:
            x += w.rng.uniform(.04, .1)
            continue
        lw = w.rng.uniform(.028, .06)
        h = w.rng.uniform(.17, hmax)
        c = w.rng.choice(mats)
        if w.rng.random() < .07 and x + .2 < x1:
            caixa(w, "Livro inclinado", (x + h * .35, y, z + h * .46), (lw, prof, h), c, .004, pai, rot=(0, .28, 0))
            x += h * .7 + .02
            continue
        caixa(w, "Livro", (x + lw / 2, y, z + h / 2), (lw, prof - w.rng.uniform(0, .02), h), c, .004, pai)
        x += lw + .002
    return x


def planta(w, nome, c, escala=1.0, pai=None, tipo="folha", folhas=16, cor_vaso=(0.58, 0.24, 0.12)):
    g = w.vazio(nome, c, pai)
    vaso = w.m("vaso " + nome, cor_vaso, rug=.8, ruido=.5)
    terra = w.m("terra vaso", (0.07, 0.045, 0.03), rug=.95)
    h = .28 * escala
    cil(w, nome + " vaso", (0, 0, 0), (0, 0, h), .13 * escala, vaso, r2=.17 * escala, pai=g)
    cil(w, nome + " borda", (0, 0, h - .03 * escala), (0, 0, h + .01 * escala), .18 * escala, vaso, pai=g)
    cil(w, nome + " terra", (0, 0, h), (0, 0, h + .002), .16 * escala, terra, pai=g)
    verde = [w.f(f"verde{i}", lambda i=i: cb.mat_folhas(
        f"EP15 folha {i}", *(((0.05, 0.22, 0.08), (0.12, 0.36, 0.13)) if i == 0 else ((0.10, 0.30, 0.12), (0.30, 0.45, 0.14)))))
        for i in range(2)]
    for i in range(folhas):
        a = w.rng.uniform(0, 2 * PI)
        incl = w.rng.uniform(.25, .9) if tipo == "folha" else w.rng.uniform(.05, .3)
        comp = w.rng.uniform(.45, .9) * escala if tipo != "espada" else w.rng.uniform(.6, 1.1) * escala
        d = Vector((math.sin(incl) * math.cos(a), math.sin(incl) * math.sin(a), math.cos(incl)))
        base = Vector((0, 0, h))
        ponta = base + d * comp
        m = verde[i % 2]
        if tipo == "espada":
            esfera(w, nome + " folha", base.lerp(ponta, .5), (.035 * escala, .01 * escala, comp * .5), m, g,
                   rot=d.to_track_quat("Z", "Y").to_euler(), seg=6)
        elif tipo == "samambaia":
            cil(w, nome + " haste", base, ponta, .006 * escala, m, n=5, pai=g)
            for k in range(1, 8):
                p = base.lerp(ponta, k / 8)
                for s_ in (-1, 1):
                    lado = Vector((-d.y, d.x, 0)).normalized() * s_
                    esfera(w, nome + " foliolo", p + lado * .05 * escala,
                           (.075 * escala * (1 - k / 11), .013 * escala, .006), m, g, rot=(0, 0, a + s_ * 1.2), seg=6)
        else:
            cil(w, nome + " pecíolo", base, ponta, .007 * escala, m, n=5, pai=g)
            esfera(w, nome + " folha", ponta + d * .05 * escala, (.08 * escala, .13 * escala, .008), m, g,
                   rot=d.to_track_quat("Y", "Z").to_euler(), seg=8)
    return g


# ======================================================================= ambiente (mundo)
def ambiente(modo="tarde", cena=None):
    """Mundo: 'tarde' (céu de Nishita, sol baixo) ou 'noite' (azul-marinho com brilho de cidade)."""
    cena = cena or bpy.context.scene
    wd = bpy.data.worlds.new("EP15 " + modo)
    wd.use_nodes = True
    nt = wd.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")
    if modo == "tarde":
        sky = nt.nodes.new("ShaderNodeTexSky")
        try:
            sky.sky_type = "MULTIPLE_SCATTERING"
        except Exception:
            pass
        sky.sun_disc = False
        sky.sun_elevation = math.radians(32)
        sky.sun_rotation = math.radians(180)
        sky.air_density = 2.0
        nt.links.new(sky.outputs[0], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 0.35
    else:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        rp = nt.nodes.new("ShaderNodeValToRGB")
        mp = nt.nodes.new("ShaderNodeMapRange")
        nt.links.new(tc.outputs["Generated"], sep.inputs[0])
        nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
        mp.inputs["From Min"].default_value, mp.inputs["From Max"].default_value = 0.35, 0.75
        nt.links.new(mp.outputs[0], rp.inputs["Fac"])
        rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = 0.0, 1.0
        rp.color_ramp.elements[0].color = (0.030, 0.026, 0.050, 1)   # brilho roxo-laranja da cidade no horizonte
        rp.color_ramp.elements[1].color = (0.006, 0.010, 0.032, 1)   # zênite azul-marinho
        nt.links.new(rp.outputs[0], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = 1.0
    nt.links.new(bg.outputs[0], out.inputs[0])
    cena.world = wd
    cena.view_settings.exposure = -1.1 if modo == "tarde" else 0.6
    return wd


def configurar(cena=None, rascunho=True):
    cena = cena or bpy.context.scene
    cb.configurar_render(cena, rascunho=rascunho)
    cena.view_settings.exposure = -1.1   # (ambiente() reajusta por modo) cenários internos são claros; as câmeras podem reajustar
    return cena


# ======================================================================= SALA
def _gato(w, pai, loc):
    pel = w.f("pelo gato", lambda: cb.mat_tecido("EP15 pelo gato", (0.36, 0.34, 0.33), (0.20, 0.19, 0.19), sheen=.8, trama=90, bump=.5))
    claro = w.m("peito gato", (0.80, 0.78, 0.72), rug=.9, sheen=.5)
    rosa = w.m("nariz gato", (0.70, 0.35, 0.35))
    verde = w.emis("olho gato", (0.35, 0.65, 0.15), .5)
    preto = w.m("preto olho", (0.01, 0.01, 0.01), rug=.3)
    g = _nomeado(w, "gato", loc, pai)
    esfera(w, "Gato corpo", (0, 0, .09), (.25, .15, .10), pel, g)
    esfera(w, "Gato quadril", (.12, -.03, .08), (.14, .13, .09), pel, g)
    esfera(w, "Gato peito", (-.14, -.07, .06), (.09, .07, .06), claro, g)
    esfera(w, "Gato pata", (-.18, -.14, .04), (.07, .035, .035), claro, g)
    cab = _nomeado(w, "gato.cabeca", (-.19, -.10, .10), g, rot=(0, .15, 0))
    esfera(w, "Gato crânio", (0, 0, 0), (.095, .085, .08), pel, cab)
    esfera(w, "Gato focinho", (-.02, -.075, -.025), (.045, .035, .03), claro, cab)
    esfera(w, "Gato nariz", (-.02, -.105, -.015), (.012, .008, .008), rosa, cab)
    for lado in (-1, 1):
        cil(w, "Gato orelha", (lado * .06, 0, .05), (lado * .075, -.01, .125), .035, pel, r2=.004, n=4, pai=cab)
        esfera(w, "Gato olho fechado", (lado * .038 - .02, -.075, .02), (.022, .004, .004), preto, cab, seg=6)
        o = esfera(w, "Gato olho aberto", (lado * .038 - .02, -.078, .022), (.020, .008, .020), verde, cab, seg=8)
        o.name = f"{w.nome}.gato.olho{'D' if lado > 0 else 'E'}"
        o.scale = (.020, .008, .0001)
    cal = _nomeado(w, "gato.cauda", (.20, -.02, .05), g, rot=(0, 0, 0))
    for i in range(6):
        a = i * .55
        esfera(w, "Gato cauda", (.05 + i * .03, -.03 - .035 * i, .0 + .0), (.055, .035, .035), pel, cal)
    return g


def _ventilador(w, pai, loc):
    metal = w.m("cromo", (0.65, 0.66, 0.68), rug=.25, metal=1.0, ruido=.2)
    plast = w.m("plastico ventilador", (0.85, 0.84, 0.78), rug=.5, ruido=.4)
    escuro = w.m("base ventilador", (0.07, 0.07, 0.08), rug=.5)
    paz = w.m("pas ventilador", (0.45, 0.60, 0.72), rug=.4, ruido=.2)
    g = _nomeado(w, "ventilador", loc, pai)
    cil(w, "Ventilador base", (0, 0, 0), (0, 0, .045), .24, escuro, r2=.2, pai=g)
    cil(w, "Ventilador haste", (0, 0, .04), (0, 0, 1.0), .017, metal, pai=g, n=10)
    cil(w, "Ventilador regulagem", (0, 0, .62), (0, 0, .70), .028, plast, pai=g, n=10)
    cil(w, "Ventilador pescoço", (0, 0, .98), (0, -.04, 1.1), .02, metal, pai=g, n=8)
    esfera(w, "Ventilador motor", (0, 0, 1.12), (.095, .12, .095), plast, g)
    esfera(w, "Ventilador cabo do motor", (0, .1, 1.12), (.05, .06, .05), plast, g)
    pas = _nomeado(w, "ventilador.pas", (0, -.14, 1.12), g)
    cil(w, "Ventilador cubo", (0, .02, 0), (0, -.045, 0), .04, plast, pai=pas, n=14)
    for i in range(3):
        t = i * 2 * PI / 3
        esfera(w, "Ventilador pá", (math.sin(t) * .115, 0, math.cos(t) * .115), (.05, .006, .11), paz, pas,
               rot=(.18 * math.cos(t), t, 0), seg=10)
    # grade (não gira)
    for r_, y in ((.04, -.28), (.09, -.29), (.15, -.285), (.215, -.27)):
        toro(w, "Ventilador grade", (0, y, 1.12), r_, .0035, metal, rot=(PI / 2, 0, 0), pai=g, seg=36, seg2=4)
    toro(w, "Ventilador aro traseiro", (0, -.05, 1.12), .225, .0045, metal, rot=(PI / 2, 0, 0), pai=g, seg=36, seg2=4)
    for i in range(16):
        t = i * 2 * PI / 16
        cil(w, "Ventilador raio da grade", (0, -.285, 1.12), (math.sin(t) * .225, -.265, 1.12 + math.cos(t) * .225),
            .0025, metal, n=4, pai=g, tapa=False)
        if i % 2 == 0:
            cil(w, "Ventilador arco", (math.sin(t) * .225, -.265, 1.12 + math.cos(t) * .225),
                (math.sin(t) * .225, -.05, 1.12 + math.cos(t) * .225), .0025, metal, n=4, pai=g, tapa=False)
    esfera(w, "Ventilador botão", (.07, .12, 1.15), (.02, .02, .02), escuro, g, seg=8)
    ponta = w.vazio(f"{w.nome}.ventilador.saida_cabo", (0.05, .22, .03), g)  # onde o cabo do ventilador sai
    return g


def construir_sala(origem=(0.0, 0.0, 0.0), luzes=True, rua=True, semente=15):
    """Sala de tarde habitada. Parede da tomada em y=2.0 (tomada hero livre em (0.6,2.0,0.30)). Sem teto; frente aberta (-Y)."""
    w = W("EP15 Sala", origem, semente)
    R = w.raiz
    pint = w.f("parede", lambda: cb.mat_pintura("EP15 parede sala", (0.52, 0.63, 0.55), z_base=-1.4, sujo=.3))
    branco = w.f("branco", lambda: cb.mat_pintura("EP15 branco", (0.82, 0.80, 0.75), z_base=0, sujo=.2))
    piso = w.f("piso", lambda: cb.mat_piso("EP15 piso sala", (0.55, 0.44, 0.33), (0.50, 0.40, 0.30), (0.28, 0.24, 0.2), 0.8, sujo=.25))
    carv = w.f("carvalho", lambda: cb.mat_madeira("EP15 carvalho", (0.45, 0.27, 0.12), (0.34, 0.19, 0.08), verniz=.3))
    noz = w.f("nogueira", lambda: cb.mat_madeira("EP15 nogueira", (0.18, 0.09, 0.045), (0.11, 0.05, 0.025), verniz=.25))
    mostarda = w.f("mostarda", lambda: cb.mat_tecido("EP15 mostarda", (0.74, 0.46, 0.10), (0.66, 0.38, 0.07), sheen=.12))
    terrac = w.f("terracota tecido", lambda: cb.mat_tecido("EP15 terracota", (0.62, 0.24, 0.13), (0.5, 0.18, 0.1), sheen=.12))
    creme = w.f("creme", lambda: cb.mat_tecido("EP15 creme", (0.80, 0.72, 0.58), (0.7, 0.62, 0.48), sheen=.12))
    verdet = w.f("verde tecido", lambda: cb.mat_tecido("EP15 verde tecido", (0.14, 0.32, 0.28), (0.1, 0.25, 0.22)))
    preto = w.m("preto", (0.015, 0.016, 0.02), rug=.35)
    cinza = w.m("cinza", (0.18, 0.19, 0.2), rug=.5, ruido=.2)
    cromo = w.m("cromo", (0.65, 0.66, 0.68), rug=.25, metal=1.0, ruido=.2)
    cer = w.m("ceramica", (0.88, 0.86, 0.80), rug=.2, verniz=.5)
    sala_rng = w.rng

    # ------------------------------------------------ casca
    caixa(w, "Base do piso", (0, -.8, -.06), (8.2, 6.0, .1), piso, 0)
    tab = [w.f(f"tabua{i}", lambda i=i: cb.mat_madeira(f"EP15 tábua {i}", (0.50 - .05 * i, 0.30 - .04 * i, 0.15 - .02 * i),
                                                       (0.38 - .04 * i, 0.22 - .03 * i, 0.10 - .01 * i), verniz=.35, esc=10 + 3 * i)) for i in range(3)]
    for i in range(41):
        caixa(w, "Tábua do piso", (-4.0 + .2 * i + .1, -.8, -.004), (.196, 5.95, .01), w.rng.choice(tab), .0015)
    caixa(w, "Teto", (0, -.8, 2.86), (8.2, 6.0, .12), w.m("teto", (0.82, 0.8, 0.75), rug=.9, ruido=.15), 0)
    cil(w, "Plafon", (0, 0, 2.8), (0, 0, 2.82), .28, w.emis("plafon", (1, .95, .85), 3.0), n=24)
    # parede do fundo (y=2.0) com janela x[-3.0,-1.3] z[.95,2.25]
    caixa(w, "Parede fundo E", (-3.5, 2.075, 1.4), (1.0, .15, 2.8), pint, 0)
    caixa(w, "Parede fundo D", (1.3, 2.075, 1.4), (5.2, .15, 2.8), pint, 0)
    caixa(w, "Parede fundo baixo", (-2.15, 2.075, .475), (1.7, .15, .95), pint, 0)
    caixa(w, "Parede fundo alto", (-2.15, 2.075, 2.525), (1.7, .15, .55), pint, 0)
    caixa(w, "Parede esquerda", (-4.0, -.8, 1.4), (.15, 5.99, 2.8), pint, 0)
    caixa(w, "Parede direita", (4.0, -.8, 1.4), (.15, 5.99, 2.8), pint, 0)
    for nome_, c_, d_ in (("fundo E", (-3.5, 1.97, .07), (1.0, .04, .14)), ("fundo D", (1.3, 1.97, .07), (5.2, .04, .14)),
                          ("esq", (-3.92, -.8, .07), (.04, 5.9, .14)), ("dir", (3.92, -.8, .07), (.04, 5.9, .14))):
        caixa(w, "Rodapé " + nome_, c_, d_, branco, .004)
    # sanca / faixa no alto
    caixa(w, "Sanca fundo", (0, 1.96, 2.74), (7.9, .06, .08), branco, .004)
    caixa(w, "Sanca esq", (-3.94, -.8, 2.74), (.06, 5.9, .08), branco, .004)
    caixa(w, "Sanca dir", (3.94, -.8, 2.74), (.06, 5.9, .08), branco, .004)

    # ------------------------------------------------ janela com cortina, rua e céu
    for n_, c_, d_ in (("topo", (-2.15, 1.96, 2.22), (1.76, .08, .07)), ("base", (-2.15, 1.96, .98), (1.76, .08, .07)),
                       ("E", (-3.0, 1.96, 1.6), (.07, .08, 1.3)), ("D", (-1.3, 1.96, 1.6), (.07, .08, 1.3)),
                       ("meio", (-2.15, 1.96, 1.6), (.05, .06, 1.25))):
        caixa(w, "Janela " + n_, c_, d_, branco, .006)
    caixa(w, "Peitoril", (-2.15, 1.86, .94), (1.9, .3, .045), branco, .01)
    caixa(w, "Barra cortina", (-2.15, 1.80, 2.42), (2.9, .02, .02), cromo, .004)
    for i in range(10):
        for lado, x0 in ((-1, -3.25), (1, -1.05)):
            x = x0 + lado * (-.045 * i) * (1 if lado < 0 else 1)
            x = (-3.32 + .05 * i) if lado < 0 else (-1.0 - .05 * i)
            caixa(w, "Cortina dobra", (x, 1.84 - (.02 if i % 2 else 0), 1.4), (.058, .05, 2.04), creme, .01)
    if rua:
        _lado_de_fora_sala(w, R)

    # ------------------------------------------------ sofá mostarda sob a janela, gato, almofadas, manta
    xs = -2.15
    for dx in (-1.05, 1.05):
        for dy in (1.2, 1.8):
            cil(w, "Pé do sofá", (xs + dx, dy, 0), (xs + dx, dy, .12), .028, noz, r2=.02, n=8)
    caixa(w, "Sofá base", (xs, 1.5, .27), (2.3, .9, .26), mostarda, .05)
    caixa(w, "Sofá encosto", (xs, 1.88, .62), (2.3, .22, .72), mostarda, .07, rot=(-.06, 0, 0))
    for dx in (-1.1, 1.1):
        caixa(w, "Sofá braço", (xs + dx, 1.52, .43), (.2, .9, .56), mostarda, .07)
    for i, dx in enumerate((-.7, 0, .7)):
        caixa(w, "Sofá assento", (xs + dx, 1.38, .50), (.69, .66, .15), mostarda, .055)
        caixa(w, "Sofá almofada de costas", (xs + dx, 1.74, .70), (.67, .2, .42), mostarda, .06, rot=(-.17, 0, 0))
    for (px, rz, m_) in ((xs - .92, .35, terrac), (xs + .92, -.4, verdet)):
        caixa(w, "Almofada", (px, 1.62, .72), (.4, .13, .4), m_, .05, rot=(-.25, 0, rz))
    # manta listrada dobrada no braço
    for i in range(7):
        caixa(w, "Manta", (xs + 1.1, 1.3 + .04 * i, .73), (.24, .04, .03), creme if i % 2 == 0 else terrac, .008)
    _gato(w, R, (xs + .75, 1.38, .575))

    # ------------------------------------------------ tapete, mesa de centro, objetos
    tap = w.f("tapete", lambda: cb.mat_tecido("EP15 tapete", (0.50, 0.12, 0.07), (0.38, 0.08, 0.05), sheen=.05, trama=120, bump=.6))
    caixa(w, "Tapete", (-.5, .05, .012), (3.0, 2.1, .024), tap, .01)
    caixa(w, "Tapete faixa 1", (-.5, .85, .026), (2.7, .06, .004), creme, 0)
    caixa(w, "Tapete faixa 2", (-.5, -.75, .026), (2.7, .06, .004), creme, 0)
    caixa(w, "Tapete faixa 3", (.85, .05, .026), (.06, 1.8, .004), creme, 0)
    caixa(w, "Tapete faixa 4", (-1.85, .05, .026), (.06, 1.8, .004), creme, 0)
    caixa(w, "Tapete losango", (-.5, .05, .027), (.9, .9, .004), creme, 0, rot=(0, 0, PI / 4))
    for i in range(58):
        for yy in (-1.07, 1.17):
            caixa(w, "Franja", (-1.98 + i * .052, yy, .01), (.012, .1, .006), creme, 0)
    # mesa de centro
    for dx in (-.4, .4):
        for dy in (-.2, .2):
            cil(w, "Pé da mesinha", (-.5 + dx, .1 + dy, 0), (-.5 + dx, .1 + dy, .38), .025, noz, r2=.02, n=8)
    caixa(w, "Tampo da mesinha", (-.5, .1, .40), (1.0, .6, .05), carv, .02)
    caixa(w, "Prateleira da mesinha", (-.5, .1, .16), (.9, .5, .02), noz, .008)
    cil(w, "Caneca", (-.25, .0, .425), (-.25, .0, .52), .042, w.m("caneca", (0.15, 0.35, 0.55), rug=.25, verniz=.5), r2=.047, n=16)
    cil(w, "Café da caneca", (-.25, .0, .515), (-.25, .0, .517), .038, noz, n=16)
    toro(w, "Alça da caneca", (-.21, .0, .475), .026, .007, w.m("caneca", (0.15, 0.35, 0.55)), rot=(PI / 2, 0, 0), pai=None, seg=14, seg2=5)
    caixa(w, "Livro da mesinha 1", (-.78, .2, .446), (.26, .2, .038), w.m("livro mesa a", (0.12, 0.28, 0.45), rug=.6), .006, rot=(0, 0, .2))
    caixa(w, "Livro da mesinha 2", (-.78, .2, .482), (.23, .17, .03), w.m("livro mesa b", (0.8, 0.62, 0.18), rug=.6), .006, rot=(0, 0, -.1))
    caixa(w, "Controle remoto", (-.45, -.12, .431), (.05, .17, .018), preto, .005, rot=(0, 0, .4))
    caixa(w, "Revista", (-.35, .26, .428), (.21, .28, .012), w.m("revista", (0.75, 0.2, 0.25), rug=.4), .002, rot=(0, 0, .5))
    planta(w, "Plantinha da mesa", (-.9, .0, .425), .35, None, "folha", 7, (0.72, 0.68, 0.6))
    cil(w, "Porta-copo", (-.25, .0, .425), (-.25, .0, .4285), .06, cinza, n=16)

    # ------------------------------------------------ poltrona terracota (canto esquerdo)
    pg = w.vazio("Poltrona", (-3.0, -.9, 0), R, rot=(0, 0, 1.95))
    for dx in (-.35, .35):
        for dy in (-.3, .3):
            cil(w, "Pé da poltrona", (dx, dy, 0), (dx + dx * .15, dy, .18), .025, noz, r2=.018, n=8, pai=pg)
    caixa(w, "Poltrona base", (0, 0, .3), (.8, .78, .22), terrac, .05, pg)
    caixa(w, "Poltrona assento", (0, -.04, .43), (.62, .6, .12), terrac, .05, pg)
    caixa(w, "Poltrona encosto", (0, .36, .62), (.78, .15, .6), terrac, .06, pg, rot=(-.16, 0, 0))
    for dx in (-.42, .42):
        caixa(w, "Poltrona braço", (dx, 0, .46), (.14, .74, .34), terrac, .05, pg)
    caixa(w, "Poltrona almofada", (.02, .26, .62), (.34, .1, .3), creme, .045, pg, rot=(-.3, 0, .15))

    # ------------------------------------------------ estante na parede do fundo (x 2.1..3.6)
    ex, ey = 2.85, 1.8
    for dx in (-.72, .72):
        caixa(w, "Estante lateral", (ex + dx, ey, 1.05), (.045, .36, 2.1), noz, .006)
    caixa(w, "Estante fundo", (ex, 1.97, 1.05), (1.4, .02, 2.1), noz, 0)
    zs = (.06, .5, .93, 1.36, 1.79, 2.1)
    for z in zs:
        caixa(w, "Prateleira", (ex, ey, z), (1.44, .36, .035), noz, .005)
    for z, (h1, ex1) in zip(zs[:-1], ((.3, 1), (.3, 1), (.3, 0), (.3, 1), (.25, 0))):
        if z == .06:
            # prateleira de baixo: caixas e jogos
            for i in range(4):
                caixa(w, "Caixa de jogo", (ex - .52 + i * .3, ey, z + .09), (.26, .3, .16), w.m(f"jogo{i}", (0.7 - .15 * i, 0.3 + .1 * i, 0.15 + .15 * i), rug=.5), .006, rot=(0, 0, w.rng.uniform(-.05, .05)))
            continue
        livros(w, R, ex - .67, ex + .67 - (.2 if z in (.93, 1.36) else 0), ey, z + .018, hmax=.33)
    # objetos nas prateleiras
    esfera(w, "Globo", (ex + .52, ey, .93 + .15), .1, w.m("globo", (0.15, 0.4, 0.6), rug=.3, verniz=.4), R)
    cil(w, "Globo pé", (ex + .52, ey, .93 + .018), (ex + .52, ey, .93 + .07), .04, cinza, r2=.02, n=10)
    for i, (px, ph) in enumerate(((.46, .13), (.58, .18))):
        caixa(w, "Porta-retrato", (ex + .44 + i * .17, ey, 1.36 + .018 + ph / 2), (.12, .02, ph), w.m("moldura", (0.1, 0.07, 0.05), rug=.4), .004, rot=(0, 0, .15 - i * .3))
        caixa(w, "Foto", (ex + .44 + i * .17, ey - .012, 1.36 + .018 + ph / 2), (.09, .004, ph - .04), w.m(f"foto{i}", (0.55 - .2 * i, 0.5, 0.4 + .2 * i), rug=.4), 0, rot=(0, 0, .15 - i * .3))
    cil(w, "Vaso de vidro", (ex - .45, ey, 1.79 + .018), (ex - .45, ey, 1.79 + .22), .06, w.m("vidro verde", (0.2, 0.5, 0.4), rug=.1), r2=.08, n=14)
    for k in range(5):
        cil(w, "Haste seca", (ex - .45, ey, 1.79 + .2), (ex - .45 + w.rng.uniform(-.1, .1), ey, 1.79 + .45), .004, w.m("haste seca", (0.5, 0.4, 0.2)), n=4)
    planta(w, "Planta pendente do topo", (ex + .3, ey, 2.118), .8, None, "samambaia", 11)
    cil(w, "Relógio de mesa", (ex + .45, ey, 1.79 + .018), (ex + .45, ey, 1.79 + .12), .06, cinza, n=18)
    # ------------------------------------------------ TV na parede direita (aparelho, rack, roteador, régua)
    rg = w.vazio("Rack da TV", (3.62, -.2, 0), R)
    caixa(w, "Rack corpo", (0, 0, .25), (.42, 1.9, .42), noz, .01, rg)
    for i in range(3):
        caixa(w, "Rack porta", (-.215, -.62 + i * .62, .25), (.01, .56, .34), carv, .006, rg)
    for i in range(4):
        cil(w, "Rack pé", (0, 0, 0), (0, 0, .04), .02, preto, pai=rg, n=8)
    tvm = w.f("tela tv", lambda: cb.mat_simples("EP15 tela tv", (0.01, 0.012, 0.02), rug=.08, spec=.9))
    caixa(w, "TV painel", (-.04, 0, 1.03), (.04, 1.35, .78), preto, .01, rg)
    caixa(w, "TV tela", (-.063, 0, 1.03), (.004, 1.3, .73), tvm, 0, rg)
    cil(w, "TV pé", (-.01, 0, .46), (-.01, 0, .75), .04, preto, pai=rg, n=8)
    caixa(w, "TV base", (0, 0, .47), (.2, .5, .02), preto, .005, rg)
    caixa(w, "Soundbar", (-.05, 0, .52), (.1, 1.0, .07), cinza, .012, rg)
    caixa(w, "Roteador", (.02, .72, .5), (.12, .2, .035), preto, .01, rg)
    for i in range(3):
        cil(w, "Antena do roteador", (.02, .66 + i * .06, .52), (.02 + (i - 1) * .02, .66 + i * .06, .7), .006, preto, n=6, pai=rg)
    for i in range(3):
        caixa(w, "LED roteador", (-.04, .66 + i * .04, .52), (.003, .01, .005), w.emis("led verde", (0.1, 1.0, 0.2), 6), 0, rg)
    caixa(w, "Console", (-.01, -.7, .52), (.26, .3, .06), w.m("console", (0.9, 0.9, 0.92), rug=.4), .01, rg)
    planta(w, "Planta do rack", (.0, -.72, .46 + .04), .5, rg, "folha", 9, (0.15, 0.15, 0.17))
    caixa(w, "Quadro acima da TV", (3.93, -.2, 1.78), (.03, .9, .55), w.m("quadro", (0.9, 0.82, 0.62), rug=.5), .006)
    caixa(w, "Quadro tinta", (3.91, -.2, 1.78), (.01, .78, .43), w.m("arte", (0.2, 0.45, 0.5), rug=.6, ruido=.9), 0)
    caixa(w, "Quadro sol", (3.9, -.1, 1.82), (.005, .2, .2), w.m("sol arte", (0.85, 0.5, 0.15), rug=.5), 0, rot=(0, 0, 0))
    reg = w.vazio("Régua de energia", (3.76, .98, .02), R)
    caixa(w, "Régua", (0, 0, .018), (.07, .4, .035), w.m("regua", (0.88, 0.88, 0.85), rug=.4), .008, reg)
    caixa(w, "Régua LED", (-.0, .15, .037), (.01, .02, .004), w.emis("led regua", (1, .15, .05), 5), 0, reg)
    caixa(w, "Placa tomada TV", (3.945, 1.5, .3), (.01, .08, .08), branco, .006)
    caixa(w, "Placa tomada TV furo", (3.938, 1.5, .3), (.004, .05, .03), preto, 0)
    cc = (0, 0, 0)
    cabo(w, "Cabo da régua", catenaria((3.94, 1.5, .3), (3.78, 1.12, .035), .0, 5), .007, preto)
    cabo(w, "Cabo TV", catenaria((3.58, .0, .85), (3.76, .85, .035), .3, 10), .006, preto)
    cabo(w, "Cabo roteador", catenaria((3.62, .8, .5), (3.76, 1.0, .04), .12, 8), .004, preto)
    cabo(w, "Cabo console", catenaria((3.6, -.9, .5), (3.76, .9, .04), .2, 12), .004, w.m("cabo branco", (0.8, 0.8, 0.8)))

    # ------------------------------------------------ abajur na mesinha de apoio (fio ligado à parede)
    mx, my = -.55, 1.7
    for k in range(3):
        a = k * 2 * PI / 3
        cil(w, "Pé da mesa lateral", (mx + .17 * math.cos(a), my + .17 * math.sin(a), 0), (mx + .1 * math.cos(a), my + .1 * math.sin(a), .52), .018, noz, n=6)
    cil(w, "Tampo mesa lateral", (mx, my, .52), (mx, my, .56), .25, carv, n=24)
    cil(w, "Base do abajur", (mx, my, .56), (mx, my, .70), .065, cer, r2=.04, n=18)
    cil(w, "Haste do abajur", (mx, my, .70), (mx, my, .83), .014, cer, n=10)
    sh = w.emis("cúpula do abajur", (1.0, 0.78, 0.45), 1.4)
    cil(w, "Cúpula do abajur", (mx, my, .78), (mx, my, 1.03), .15, sh, r2=.095, n=24, tapa=False)
    if luzes:
        luz(w, "Luz abajur", "POINT", (mx, my, .92), 35, (1.0, .72, .42), tam=.1, dist=3.5)
    caixa(w, "Livro na mesa lateral", (mx + .12, my - .08, .583), (.2, .15, .03), w.m("livro lateral", (0.5, 0.15, 0.12), rug=.6), .005, rot=(0, 0, .4))
    caixa(w, "Placa tomada abajur", (-.95, 1.995, .3), (.08, .012, .08), branco, .006)
    caixa(w, "Placa tomada abajur furo", (-.95, 1.989, .3), (.05, .004, .03), preto, 0)
    cabo(w, "Cabo do abajur", [(mx, my - .03, .60), (mx, my - .04, .55)] + catenaria((mx, my - .04, .52), (-.95, 1.98, .3), .05, 3) + [(-.95, 1.98, .3)], .005, w.m("cabo bege", (0.7, 0.62, 0.45)))
    cabo(w, "Cabo do abajur 2", catenaria((mx, my - .04, .52), (mx - .3, my + .02, .02), .0, 4) + [(-.95, 1.97, .05), (-.95, 1.98, .3)], .005, w.m("cabo bege", (0.7, 0.62, 0.45)))

    # ------------------------------------------------ ventilador de pé ao lado da tomada hero
    _ventilador(w, R, (1.5, 1.2, 0))

    # ------------------------------------------------ plantas, sapatos, cesto, outras tomadas e interruptor
    planta(w, "Samambaia do canto", (-3.65, 1.65, 0), 1.7, None, "samambaia", 15, (0.50, 0.20, 0.10))
    planta(w, "Espada de são jorge", (3.55, 1.75, 0), 1.2, None, "espada", 12, (0.2, 0.2, 0.22))  # perto da estante? fica na frente
    planta(w, "Plantinha do peitoril 1", (-2.9, 1.86, .965), .38, None, "folha", 6, (0.72, .68, .6))
    planta(w, "Plantinha do peitoril 2", (-2.45, 1.88, .965), .3, None, "samambaia", 6, (0.6, .3, .2))
    planta(w, "Plantinha do peitoril 3", (-1.7, 1.86, .965), .34, None, "espada", 6, (0.72, .68, .6))
    # chinelos e sapato perto da poltrona
    for i, dx in enumerate((-.13, .13)):
        esfera(w, "Chinelo", (-2.2 + dx, -2.0, .02), (.05, .11, .02), w.m("chinelo", (0.15, 0.3, 0.6), rug=.6), R, rot=(0, 0, .2))
    esfera(w, "Tênis", (-1.2, -2.15, .05), (.07, .15, .05), w.m("tenis", (0.9, 0.9, 0.9), rug=.7, ruido=.5), R, rot=(0, 0, .6))
    esfera(w, "Tênis", (-1.05, -2.0, .05), (.07, .15, .05), w.m("tenis", (0.9, 0.9, 0.9), rug=.7, ruido=.5), R, rot=(0, 0, -.3))
    # cesto de roupa
    cil(w, "Cesto de roupa", (-3.5, -2.5, 0), (-3.5, -2.5, .5), .25, w.m("cesto", (0.55, 0.42, 0.25), rug=.9, ruido=.6), r2=.3, n=16)
    esfera(w, "Roupa no cesto", (-3.5, -2.5, .5), (.27, .27, .1), terrac, R)
    caixa(w, "Meia fora do cesto", (-3.15, -2.3, .01), (.08, .2, .015), creme, .004, rot=(0, 0, .6))
    # porta fechada na parede esquerda
    caixa(w, "Batente porta", (-3.93, -2.35, 1.05), (.06, 1.0, 2.1), branco, .006)
    caixa(w, "Folha da porta", (-3.9, -2.35, 1.03), (.04, .86, 2.0), carv, .01)
    esfera(w, "Maçaneta", (-3.85, -2.0, 1.0), .035, cromo, R)
    # interruptor e tomada baixa na parede esquerda
    caixa(w, "Interruptor", (-3.95, -1.5, 1.2), (.01, .08, .12), branco, .006)
    caixa(w, "Tecla do interruptor", (-3.94, -1.5, 1.21), (.006, .035, .055), w.m("tecla", (0.9, 0.9, 0.88)), .003)
    # quadros na parede esquerda
    for i, (yy, zz, ww, hh, col) in enumerate(((-1.0, 1.6, .5, .4, (0.8, 0.45, 0.3)), (-.3, 1.75, .35, .5, (0.3, 0.45, 0.6)), (.35, 1.55, .6, .35, (0.5, 0.6, 0.35)))):
        caixa(w, "Quadro", (-3.94, yy, zz), (.025, ww, hh), w.m("moldura", (0.1, 0.07, 0.05), rug=.4), .006)
        caixa(w, "Quadro arte", (-3.925, yy, zz), (.008, ww - .08, hh - .08), w.m(f"arte{i}", col, rug=.6, ruido=.8), 0)
    # relógio e quadro na parede do fundo
    cil(w, "Relógio de parede", (.0, 1.99, 2.15), (.0, 1.94, 2.15), .17, w.m("relogio", (0.9, 0.88, 0.8), rug=.3), n=28)
    toro(w, "Aro do relógio", (.0, 1.945, 2.15), .17, .012, preto, rot=(PI / 2, 0, 0), seg=28, seg2=5)
    caixa(w, "Ponteiro h", (.03, 1.94, 2.17), (.1, .008, .012), preto, 0, rot=(0, 0, 0))
    caixa(w, "Ponteiro m", (.0, 1.94, 2.2), (.012, .008, .13), preto, 0)
    caixa(w, "Calendário", (1.55, 1.985, 1.45), (.28, .01, .38), w.m("calendario", (0.9, 0.9, 0.85), rug=.6), .003)
    caixa(w, "Calendário topo", (1.55, 1.98, 1.6), (.28, .012, .08), w.m("calendario topo", (0.7, 0.18, 0.15)), .003)
    # luz de teto virtual / sol
    if luzes:
        sv = Vector((0.28, 0.72, 0.62)).normalized()
        sol = luz(w, "Sol da tarde", "SUN", (0, 10, 10), 4.5, (1.0, .84, .62))
        sol.data.angle = math.radians(2.5)
        sol.rotation_euler = sv.to_track_quat("Z", "Y").to_euler()
        luz(w, "Preenchimento sala", "AREA", (0, -.2, 2.7), 120, (1.0, .9, .76), tam=5.5, tam_y=4.5, dist=8)
        luz(w, "Preenchimento frente", "AREA", (0, -3.7, 1.6), 70, (1.0, .93, .85), tam=5, tam_y=3, rot=(PI / 2 * .93, 0, 0), dist=9)
        luz(w, "Luz da estante", "POINT", (2.8, 1.5, 1.6), 25, (1.0, .85, .6), tam=.2, dist=3)
    R["tomada"] = TOMADA
    R["janela_centro"] = (-2.15, 2.0, 1.6)
    return R


def _lado_de_fora_sala(w, R):
    """Rua e casas vistas pela janela (tarde). Chão externo em z=-0.3."""
    conc = w.f("calcada", lambda: cb.mat_concreto("EP15 calçada", (0.55, 0.53, 0.5)))
    asf = w.f("asfalto", lambda: cb.mat_asfalto())
    grama = w.f("grama", lambda: cb.mat_grama())
    caixa(w, "Terreno fora", (-2, 12, -.35), (60, 22, .1), grama, 0)
    caixa(w, "Quintal", (-2, 2.9, -.29), (14, 1.5, .02), grama, 0)
    caixa(w, "Calçada", (-2, 4.4, -.3), (60, 1.5, .08), conc, 0)
    caixa(w, "Rua", (-2, 8.2, -.32), (60, 6, .05), asf, 0)
    caixa(w, "Calçada oposta", (-2, 12, -.3), (60, 2, .08), conc, 0)
    for i in range(10):
        caixa(w, "Faixa da rua", (-14 + i * 3.2, 8.2, -.29), (1.4, .15, .005), w.m("faixa", (0.8, 0.7, 0.2), rug=.8), 0)
    # muro baixo com grade
    tj = w.f("tijolo", lambda: cb.mat_tijolo())
    caixa(w, "Muro", (-2, 3.6, .15), (14, .22, .9), w.f("reboco muro", lambda: cb.mat_pintura("EP15 muro", (0.75, 0.68, 0.5), z_base=-.45, sujo=.7)), .01)
    for i in range(32):
        cil(w, "Grade", (-8.5 + i * .35, 3.6, .6), (-8.5 + i * .35, 3.6, 1.15), .012, w.m("grade", (0.05, 0.1, 0.07), rug=.4, metal=.7), n=6)
    caixa(w, "Grade topo", (-2, 3.6, 1.15), (11.2, .03, .03), w.m("grade", (0.05, 0.1, 0.07)), .004)
    # casas do outro lado
    cores = [(0.8, 0.72, 0.55), (0.55, 0.65, 0.72), (0.85, 0.55, 0.45), (0.65, 0.7, 0.5), (0.9, 0.85, 0.7), (0.5, 0.45, 0.55)]
    tel = w.f("telha", lambda: cb.mat_telha())
    for i in range(6):
        x = -14 + i * 5.6
        h = w.rng.uniform(3.0, 4.2)
        c = cores[i % len(cores)]
        caixa(w, "Casa em frente", (x, 15, h / 2 - .3), (4.6, 5, h), w.f(f"casa{i}", lambda c=c: cb.mat_pintura(f"EP15 casa fora {i}", c, z_base=-h / 2, sujo=.5)), 0)
        prisma(w, "Telhado em frente", (x, 15, h - .3), 5.2, 5.6, 1.3, tel, rot=(0, 0, 0))
        for k in range(2):
            caixa(w, "Janela em frente", (x - 1.1 + k * 2.2, 12.46, 1.2), (.9, .05, 1.0), w.m("janela fora", (0.12, 0.16, 0.22), rug=.1), 0)
        caixa(w, "Porta em frente", (x + .1, 12.46, .75), (.8, .06, 2.0), w.m("porta fora", (0.3, 0.15, 0.08), rug=.5), 0) if i % 2 else None
        caixa(w, "Portão em frente", (x + 1.7, 12.5, .1), (1.3, .08, 1.2), w.m("portao fora", (0.1, 0.18, 0.12), rug=.5), 0)
    # árvore e poste
    w2 = w
    cil(w, "Tronco fora", (-5, 5.3, -.3), (-5, 5.3, 2.4), .13, w.m("tronco", (0.16, 0.09, 0.05), rug=.9, ruido=.7), r2=.09, n=10)
    fol = w.f("folha fora", lambda: cb.mat_folhas("EP15 folha fora", (0.06, 0.25, 0.08), (0.2, 0.42, 0.12)))
    for i in range(18):
        a = w.rng.uniform(0, 2 * PI)
        r_ = w.rng.uniform(0, .9)
        esfera(w, "Copa", (-5 + r_ * math.cos(a), 5.3 + r_ * math.sin(a), 3.0 + w.rng.uniform(-.4, 1.0)), w.rng.uniform(.55, .95), fol, R, seg=8)
    cil(w, "Poste de luz fora", (1.5, 5.5, -.3), (1.5, 5.5, 6.5), .09, w.m("concreto poste", (0.5, 0.5, 0.48), rug=.9, ruido=.5), r2=.06, n=8)
    caixa(w, "Braço do poste", (1.5, 5.5, 6.3), (1.2, .06, .08), w.m("poste ferro", (0.1, 0.1, 0.1)), .004)
    # carro estacionado
    _carro(w, R, (1.0, 6.0, -.28), 0, (0.7, 0.12, 0.1))
    _carro(w, R, (-9.5, 6.1, -.28), PI, (0.1, 0.3, 0.45))
    # cachorro? gato do vizinho no muro
    esfera(w, "Gato do muro", (-4.6, 3.6, 1.12), (.14, .07, .08), w.m("gato laranja", (0.75, 0.38, 0.1), rug=.9, sheen=.5), R)
    esfera(w, "Cabeça gato do muro", (-4.45, 3.62, 1.14), (.07, .06, .06), w.m("gato laranja", (0.75, 0.38, 0.1), rug=.9), R)
    # fios elétricos
    for i, z in enumerate((6.35, 6.2)):
        for a_, b_ in (((-20, 5.5, z), (1.5, 5.5, z)), ((1.5, 5.5, z), (24, 5.5, z))):
            cabo(w, "Fio da rua", catenaria(a_, b_, .7, 12), .008, w.m("fio rua", (0.02, 0.02, 0.02)), n=4)
    # fundo: parede de nuvens? (céu vem do mundo)


def _carro(w, pai, loc, rz, cor):
    g = w.vazio("Carro", loc, pai, rot=(0, 0, rz))
    tinta = w.m("tinta carro " + str(cor), cor, rug=.25, metal=.5, verniz=.7)
    vidro = w.m("vidro carro", (0.05, 0.08, 0.1), rug=.05)
    pneu = w.m("pneu", (0.015, 0.015, 0.017), rug=.9)
    cromo = w.m("cromo", (0.65, 0.66, 0.68), rug=.25, metal=1.0)
    caixa(w, "Carro corpo", (0, 0, .5), (4.1, 1.75, .55), tinta, .12, g)
    caixa(w, "Carro cabine", (-.1, 0, .98), (2.3, 1.55, .5), tinta, .16, g)
    caixa(w, "Carro vidro", (-.1, 0, 1.0), (2.2, 1.57, .38), vidro, .12, g)
    for sx in (-1.3, 1.3):
        for sy in (-.85, .85):
            cil(w, "Roda", (sx, sy - .09 * (1 if sy > 0 else -1), .33), (sx, sy + .09 * (1 if sy > 0 else -1), .33), .33, pneu, n=16, pai=g)
            cil(w, "Calota", (sx, sy, .33), (sx, sy + .1 * (1 if sy > 0 else -1), .33), .19, cromo, n=12, pai=g)
    for sy in (-.6, .6):
        caixa(w, "Farol", (2.04, sy, .55), (.05, .3, .12), w.emis("farol carro", (1, .95, .8), .3), .01, g)
        caixa(w, "Lanterna", (-2.04, sy, .58), (.05, .3, .1), w.m("lanterna", (0.6, 0.02, 0.02), rug=.3), .01, g)
    return g


# ---------------------------------------------------------------- estados da sala
def gato_acordar(raiz, v, frame=None):
    """v 0..1: gato dormindo (olhos fechados, cabeça baixa) -> acordado (cabeça erguida, olhos abertos)."""
    pref = raiz.name
    cab = bpy.data.objects.get(f"{pref}.gato.cabeca")
    cal = bpy.data.objects.get(f"{pref}.gato.cauda")
    if cab:
        _set(cab, "rotation_euler", .15 - .55 * v, frame, 0)
        _set(cab, "location", .10 + .06 * v, frame, 2)
    for lado in "DE":
        o = bpy.data.objects.get(f"{pref}.gato.olho{lado}")
        if o:
            _set(o, "scale", 0.0001 + .02 * v, frame, 2)
    if cal:
        _set(cal, "rotation_euler", .5 * v, frame, 2)


def ventilador_angulo(raiz, ang, frame=None):
    pas = bpy.data.objects.get(f"{raiz.name}.ventilador.pas")
    if pas:
        _set(pas, "rotation_euler", ang, frame, 1)


def ventilador_roda(raiz, f0, f1, voltas, freando=False):
    """Gira as pás de f0 a f1 (voltas totais). freando=True: começa rápido e vai parando (ease-out)."""
    pas = bpy.data.objects.get(f"{raiz.name}.ventilador.pas")
    if not pas:
        return
    n = max(int(f1 - f0) // 2, 2)
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    try:
        for i in range(n + 1):
            t = i / n
            u = (1 - (1 - t) ** 2.2) if freando else t
            _set(pas, "rotation_euler", -2 * PI * voltas * u, f0 + (f1 - f0) * t, 1)
    finally:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = ant


# ======================================================================= CORREDOR COM QUADRO DE LUZ
def construir_corredor(origem=(-10.0, 0.0, 0.0), luzes=True, semente=21):
    """Corredor 1,4 m x 5,2 m (y de -3.0 a 2.2), quadro de luz embutido na parede do fundo (centro (0,2.2,1.45))."""
    w = W("EP15 Corredor", origem, semente)
    R = w.raiz
    pint = w.f("parede cor", lambda: cb.mat_pintura("EP15 parede corredor", (0.80, 0.70, 0.46), z_base=-1.3, sujo=.55))
    branco = w.f("branco c", lambda: cb.mat_pintura("EP15 branco corredor", (0.84, 0.82, 0.76), z_base=0, sujo=.1))
    piso = w.f("piso c", lambda: cb.mat_piso("EP15 piso corredor", (0.45, 0.40, 0.36), (0.40, 0.36, 0.32), (0.22, 0.2, 0.18), 0.45, sujo=.35))
    noz = w.f("nogueira", lambda: cb.mat_madeira("EP15 nogueira", (0.18, 0.09, 0.045), (0.11, 0.05, 0.025), verniz=.25))
    carv = w.f("carvalho", lambda: cb.mat_madeira("EP15 carvalho", (0.45, 0.27, 0.12), (0.34, 0.19, 0.08), verniz=.3))
    cromo = w.m("cromo", (0.65, 0.66, 0.68), rug=.25, metal=1.0, ruido=.2)
    preto = w.m("preto", (0.015, 0.016, 0.02), rug=.35)
    caixa(w, "Piso", (0, -.4, -.05), (1.4, 5.2, .1), piso, 0)
    caixa(w, "Parede E", (-.75, -.4, 1.3), (.1, 5.2, 2.6), pint, 0)
    caixa(w, "Parede D", (.75, -.4, 1.3), (.1, 5.2, 2.6), pint, 0)
    caixa(w, "Parede fundo", (0, 2.25, 1.3), (1.6, .1, 2.6), pint, 0)
    caixa(w, "Teto", (0, -.4, 2.65), (1.6, 5.2, .1), w.m("teto", (0.82, 0.8, 0.75), rug=.9, ruido=.15), 0)
    for lado in (-1, 1):
        caixa(w, "Rodapé", (lado * .695, -.4, .07), (.02, 5.2, .14), branco, .004)
    caixa(w, "Rodapé fundo", (0, 2.195, .07), (1.4, .02, .14), branco, .004)
    # --- quadro de luz embutido
    cinza = w.f("quadro metal", lambda: cb.mat_metal("EP15 quadro metal", (0.62, 0.64, 0.62), rug=.5, metal=.6, gasto=.35))
    amarelo = w.m("amarelo aviso", (0.95, 0.72, 0.02), rug=.5)
    vermelho = w.m("vermelho aviso", (0.75, 0.04, 0.03), rug=.5)
    qg = w.vazio("Quadro de luz", (0, 2.2, 1.45), R)
    caixa(w, "Quadro caixa fundo", (0, .04, 0), (.50, .06, .72), w.m("fundo quadro", (0.08, 0.08, 0.09), rug=.5), .004, qg)
    for n_, c_, d_ in (("E", (-.255, -.01, 0), (.03, .1, .74)), ("D", (.255, -.01, 0), (.03, .1, .74)),
                       ("topo", (0, -.01, .365), (.54, .1, .03)), ("base", (0, -.01, -.365), (.54, .1, .03))):
        caixa(w, "Quadro moldura " + n_, c_, d_, cinza, .004, qg)
    # trilho DIN, disjuntores, barramentos e fios
    for linha, z in enumerate((.12, -.13)):
        caixa(w, "Trilho DIN", (0, .01, z), (.44, .006, .03), cromo, 0, qg)
        n = 9
        for i in range(n):
            x = -.20 + i * .0495
            cor_t = (0.9, 0.9, 0.88)
            caixa(w, "Disjuntor", (x, -.005, z), (.044, .036, .09), w.m("disjuntor", (0.85, 0.85, 0.82), rug=.4), .004, qg)
            lig = w.rng.random() < .8
            caixa(w, "Disjuntor alavanca", (x, -.026, z + (.015 if lig else -.015)), (.016, .014, .028), preto, .002, qg)
            caixa(w, "Disjuntor etiqueta", (x, -.0242, z - .032), (.032, .002, .014), w.m("etiqueta", (0.9, 0.88, 0.75), rug=.7), 0, qg)
            for dz in (.052, -.052):
                cil(w, "Parafuso do borne", (x, -.012, z + dz), (x, -.018, z + dz), .006, cromo, n=6, pai=qg)
        # fios coloridos (por cima)
        cores = ((0.7, 0.05, 0.04), (0.04, 0.1, 0.6), (0.02, 0.4, 0.1), (0.02, 0.02, 0.02))
        for i in range(n):
            x = -.20 + i * .0495
            m_ = w.m(f"fio {i % 4}", cores[i % 4], rug=.5)
            zs = z + .052 + (0 if linha == 0 else -.104)
            alvo = .33 if linha == 0 else -.33
            cil(w, "Fio", (x, -.014, zs), (x + w.rng.uniform(-.03, .03), -.016, alvo), .0035, m_, n=5, pai=qg)
    caixa(w, "Disjuntor geral", (.25 - .015, -.005, .27), (.06, .04, .1), w.m("geral", (0.2, 0.2, 0.22), rug=.4), .006, qg)
    caixa(w, "Geral alavanca", (.235, -.03, .27), (.03, .02, .04), w.m("alavanca vermelha", (0.8, 0.07, 0.05), rug=.4), .003, qg)
    caixa(w, "Barra neutro", (-.12, -.012, -.005), (.18, .012, .018), w.m("cobre", (0.7, 0.35, 0.15), rug=.3, metal=1.0), .002, qg)
    caixa(w, "Barra terra", (.12, -.012, -.005), (.18, .012, .018), w.m("latao", (0.75, 0.55, 0.2), rug=.3, metal=1.0), .002, qg)
    for i in range(6):
        cil(w, "Parafuso barra", (-.19 + i * .036, -.018, -.005), (-.19 + i * .036, -.024, -.005), .005, cromo, n=6, pai=qg)
    # porta com dobradiça à esquerda
    dob = w.vazio(f"{w.nome}.quadro.porta", (-.265, -.065, 0), qg)
    caixa(w, "Porta do quadro", (.265, 0, 0), (.53, .014, .74), cinza, .006, dob)
    caixa(w, "Dobradiça", (-.004, 0, .25), (.014, .02, .06), cromo, .002, dob)
    caixa(w, "Dobradiça", (-.004, 0, -.25), (.014, .02, .06), cromo, .002, dob)
    cil(w, "Fecho da porta", (.48, -.007, 0), (.48, -.03, 0), .016, w.m("fecho", (0.1, 0.1, 0.1), rug=.3), n=10, pai=dob)
    caixa(w, "Fecho alavanca", (.48, -.032, 0), (.04, .008, .014), w.m("fecho", (0.1, 0.1, 0.1), rug=.3), .002, dob)
    caixa(w, "Placa amarela PERIGO", (.265, -.0105, .13), (.3, .003, .15), amarelo, .003, dob)
    caixa(w, "Borda placa", (.265, -.0098, .13), (.31, .0015, .16), preto, 0, dob)
    texto(w, "Texto PERIGO", "PERIGO", (.265, -.0145, .19), (PI / 2, 0, 0), .06, preto, dob, ext=.0008)
    for sgn in (-1, 1):
        caixa(w, "X vermelho", (.265, -.0145, .095), (.1, .002, .016), vermelho, 0, dob, rot=(0, sgn * .75, 0))
    texto(w, "Texto ALTA TENSÃO", "RISCO DE CHOQUE", (.265, -.0105, .245 - .012 - .03), (PI / 2, 0, 0), .017, preto, dob, ext=.0005)
    caixa(w, "Etiqueta de circuitos", (.265, -.009, -.17), (.26, .002, .22), w.m("papel", (0.9, 0.88, 0.8), rug=.8), 0, dob)
    for i in range(6):
        caixa(w, "Linha da etiqueta", (.265, -.0105, -.09 - i * .033), (.22, .001, .004), preto, 0, dob)
    # --- mobília e vida no corredor
    # aparador à direita com espelho, chaves, vaso e correspondência
    caixa(w, "Aparador", (.5, .55, .42), (.35, 1.2, .04), noz, .01)
    for dy in (-.5, .5):
        for dx in (-.12, .12):
            cil(w, "Pé aparador", (.5 + dx, .55 + dy, 0), (.5 + dx, .55 + dy, .4), .02, noz, n=6)
    caixa(w, "Espelho", (.72, .55, 1.4), (.02, .7, .9), w.m("espelho", (0.7, 0.75, 0.78), rug=.02, metal=1.0), .01)
    caixa(w, "Moldura espelho", (.725, .55, 1.4), (.012, .76, .96), noz, .01)
    cil(w, "Vaso do aparador", (.5, .2, .44), (.5, .2, .66), .06, w.m("vaso azul", (0.1, 0.25, 0.5), rug=.15, verniz=.6), r2=.04, n=14)
    for i in range(4):
        cil(w, "Flor seca", (.5, .2, .64), (.5 + w.rng.uniform(-.1, .1), .2 + w.rng.uniform(-.08, .08), .95), .004, w.m("flor seca", (0.6, 0.4, 0.2)), n=4)
    caixa(w, "Chaveiro tigela", (.5, .75, .46), (.15, .15, .04), w.m("tigela", (0.8, 0.5, 0.2), rug=.3), .015)
    caixa(w, "Cartas", (.5, 1.0, .445), (.12, .2, .012), w.m("cartas", (0.9, 0.9, 0.85), rug=.6), .002, rot=(0, 0, .4))
    # banco com sapatos e guarda-chuva
    for i, (yy, cor) in enumerate(((-1.5, (0.7, 0.2, 0.15)), (-1.25, (0.12, 0.12, 0.14)), (-1.0, (0.85, 0.85, 0.85)))):
        esfera(w, "Sapato", (-.5, yy, .05), (.09, .2, .05), w.m("sapato" + str(i), cor, rug=.45, ruido=.3), R, rot=(0, 0, .1 * i))
    caixa(w, "Sapateira", (-.55, -1.25, .02), (.3, 1.0, .03), carv, .005)
    cil(w, "Porta guarda-chuva", (.55, -2.3, 0), (.55, -2.3, .5), .13, w.m("porta gc", (0.1, 0.15, 0.2), rug=.4), n=14)
    cil(w, "Guarda-chuva", (.55, -2.3, .1), (.52, -2.28, .75), .012, preto, n=6)
    cil(w, "Guarda-chuva cúpula", (.52, -2.28, .65), (.52, -2.28, .8), .1, w.m("guarda chuva", (0.55, 0.1, 0.12), rug=.5), r2=.03, n=10)
    # cabideiro com casaco e bolsa
    caixa(w, "Cabideiro", (-.71, -2.0, 1.7), (.02, .5, .06), noz, .006)
    for i in range(3):
        cil(w, "Gancho", (-.7, -2.2 + i * .2, 1.7), (-.62, -2.2 + i * .2, 1.7), .008, cromo, n=6)
    caixa(w, "Casaco", (-.6, -2.0, 1.4), (.1, .26, .6), w.m("casaco", (0.1, 0.2, 0.35), rug=.9, sheen=.6), .04)
    caixa(w, "Bolsa", (-.6, -2.2, 1.45), (.07, .2, .26), w.m("bolsa", (0.5, 0.25, 0.12), rug=.6), .03)
    # quadros, relógio e hall
    for i, (yy, zz) in enumerate(((.8, 1.65), (-.4, 1.5), (-1.3, 1.7))):
        caixa(w, "Quadro", (-.695, yy, zz), (.02, .35, .45), w.m("moldura", (0.1, 0.07, 0.05), rug=.4), .005)
        caixa(w, "Quadro arte", (-.685, yy, zz), (.008, .28, .38), w.m(f"arte c{i}", (0.7 - .2 * i, 0.5, 0.3 + .2 * i), rug=.6, ruido=.8), 0)
    caixa(w, "Tapete corredor", (0, -.2, .008), (.8, 3.4, .015), w.f("tapete c", lambda: cb.mat_tecido("EP15 tapete corredor", (0.40, 0.08, 0.06), (0.30, 0.06, 0.05), sheen=.05, trama=120)), .004)
    for i in range(5):
        caixa(w, "Faixa do tapete", (0, -1.7 + i * .8, .017), (.7, .04, .003), w.m("faixa tapete", (0.85, 0.8, 0.6)), 0)
    cil(w, "Plafon do corredor", (0, 0, 2.6), (0, 0, 2.62), .2, w.emis("plafon c", (1, .9, .7), 3), n=20)
    cil(w, "Plafon do corredor 2", (0, -2, 2.6), (0, -2, 2.62), .2, w.emis("plafon c", (1, .9, .7), 3), n=20)
    planta(w, "Planta do corredor", (.52, 1.75, 0), 1.0, None, "folha", 9, (0.15, 0.15, 0.17))
    # portas laterais
    for lado, yy in ((-1, 1.0), (1, -1.6)):
        caixa(w, "Batente", (lado * .69, yy, 1.02), (.03, .94, 2.05), branco, .004)
        caixa(w, "Porta", (lado * .685, yy, 1.0), (.04, .8, 2.0), carv, .01)
        esfera(w, "Maçaneta", (lado * .64, yy + lado * .33, 1.0), .03, cromo, R)
    # interruptor e tomada baixa perto do quadro (parede direita)
    caixa(w, "Interruptor", (.69, 1.7, 1.2), (.01, .08, .12), branco, .005)
    caixa(w, "Tomada de parede", (.69, 1.45, .3), (.01, .08, .08), branco, .005)
    # mop/vassoura encostada
    cil(w, "Vassoura", (.6, 2.1, 0), (.55, 2.05, 1.3), .013, w.m("cabo vassoura", (0.5, 0.35, 0.15)), n=6)
    caixa(w, "Cerdas", (.595, 2.1, .06), (.28, .06, .12), w.m("cerdas", (0.8, 0.7, 0.2), rug=.9), .01, rot=(0, .08, 0))
    if luzes:
        luz(w, "Luz do corredor", "AREA", (0, -.4, 2.5), 110, (1.0, .88, .65), tam=1.0, tam_y=3.2, dist=7)
        luz(w, "Luz do quadro", "POINT", (0, 1.4, 1.8), 40, (1, .9, .75), tam=.2, dist=3)
        luz(w, "Luz frontal corredor", "AREA", (0, -3.4, 1.4), 60, (1, .92, .8), tam=1.3, tam_y=2.0, rot=(PI / 2, 0, 0), dist=7)
    R["quadro_centro"] = (origem[0], origem[1] + 2.2, 1.45)
    return R


def quadro_abrir(raiz, v, frame=None):
    """v 0..1: porta do quadro de luz fechada -> aberta (110 graus, abre para o corredor)."""
    p = bpy.data.objects.get(f"{raiz.name}.quadro.porta")
    if p:
        _set(p, "rotation_euler", -math.radians(110) * v, frame, 2)


# ======================================================================= GARAGEM-OFICINA
def _moto(w, pai, loc, rz):
    g = w.vazio("Moto", loc, pai, rot=(0, 0, rz))
    tinta = w.m("moto tinta", (0.6, 0.05, 0.04), rug=.25, metal=.4, verniz=.8)
    preto = w.m("moto preto", (0.02, 0.02, 0.022), rug=.45)
    pneu = w.m("pneu", (0.015, 0.015, 0.017), rug=.9)
    cromo = w.m("cromo", (0.65, 0.66, 0.68), rug=.25, metal=1.0, ruido=.2)
    motor = w.m("motor alum", (0.45, 0.46, 0.48), rug=.5, metal=1.0, ruido=.5)
    for x in (-.66, .66):
        toro(w, "Pneu", (x, 0, .3), .24, .065, pneu, rot=(PI / 2, 0, 0), pai=g, seg=28, seg2=8)
        cil(w, "Aro", (x, -.03, .3), (x, .03, .3), .2, cromo, n=24, pai=g)
        cil(w, "Cubo", (x, -.08, .3), (x, .08, .3), .035, cromo, n=10, pai=g)
        for k in range(10):
            a = k * PI / 5
            cil(w, "Raio", (x, 0, .3), (x + .19 * math.cos(a), 0, .3 + .19 * math.sin(a)), .003, cromo, n=4, pai=g, tapa=False)
    esfera(w, "Tanque", (.12, 0, .82), (.30, .14, .13), tinta, g)
    caixa(w, "Banco", (-.32, 0, .78), (.58, .2, .07), preto, .03, g, rot=(0, .05, 0))
    caixa(w, "Motor", (0, 0, .4), (.34, .22, .3), motor, .03, g)
    for i in range(4):
        caixa(w, "Aleta do motor", (.03, 0, .56 + i * .0), (.3 - i * .0, .27, .012), motor, 0, g)
    cil(w, "Escapamento", (.1, -.14, .24), (-.95, -.14, .35), .04, cromo, r2=.055, n=14, pai=g)
    cil(w, "Garfo E", (.66, -.1, .3), (.45, -.1, .98), .02, cromo, n=10, pai=g)
    cil(w, "Garfo D", (.66, .1, .3), (.45, .1, .98), .02, cromo, n=10, pai=g)
    cil(w, "Guidão", (.45, -.32, 1.02), (.45, .32, 1.02), .014, preto, n=8, pai=g)
    for sy in (-1, 1):
        cil(w, "Manopla", (.45, sy * .26, 1.02), (.45, sy * .35, 1.02), .02, preto, n=8, pai=g)
        cil(w, "Retrovisor haste", (.45, sy * .28, 1.02), (.4, sy * .33, 1.22), .006, preto, n=5, pai=g)
        esfera(w, "Retrovisor", (.4, sy * .33, 1.24), (.015, .05, .035), preto, g, seg=8)
    esfera(w, "Farol", (.63, 0, .93), (.09, .1, .09), w.m("farol vidro", (0.8, 0.85, 0.9), rug=.05, metal=.5), g)
    caixa(w, "Paralama dianteiro", (.7, 0, .56), (.34, .12, .03), tinta, .01, g, rot=(0, -.1, 0))
    caixa(w, "Paralama traseiro", (-.86, 0, .6), (.4, .14, .03), tinta, .01, g, rot=(0, .1, 0))
    cil(w, "Amortecedor", (-.5, .1, .35), (-.38, .1, .72), .015, cromo, n=8, pai=g)
    cil(w, "Corrente", (-.66, .13, .3), (0, .13, .3), .006, preto, n=5, pai=g)
    caixa(w, "Pedal", (-.05, .15, .22), (.09, .06, .02), preto, .004, g)
    cil(w, "Cavalete", (-.1, .1, .3), (-.28, .3, .01), .012, cromo, n=6, pai=g)
    return g


def _cachorro(w, pai, loc, rz):
    g = w.vazio("Cachorro", loc, pai, rot=(0, 0, rz))
    pel = w.f("pelo cachorro", lambda: cb.mat_tecido("EP15 pelo cachorro", (0.62, 0.38, 0.16), (0.5, 0.28, 0.1), sheen=.7, trama=80, bump=.5))
    pel2 = w.m("orelha cachorro", (0.30, 0.15, 0.07), rug=.9, sheen=.5)
    claro = w.m("peito cachorro", (0.85, 0.72, 0.5), rug=.9, sheen=.5)
    preto = w.m("nariz cachorro", (0.01, 0.01, 0.01), rug=.2)
    esfera(w, "Cachorro corpo", (0, 0, .36), (.33, .15, .16), pel, g)
    esfera(w, "Cachorro peito", (.19, 0, .34), (.14, .13, .17), claro, g)
    esfera(w, "Cachorro quadril", (-.2, 0, .32), (.17, .15, .15), pel, g)
    cab = w.vazio("Cachorro cabeça", (.35, 0, .52), g, rot=(0, .1, 0))
    esfera(w, "Cachorro crânio", (0, 0, 0), (.11, .095, .1), pel, cab)
    esfera(w, "Cachorro focinho", (.11, 0, -.03), (.09, .055, .05), claro, cab)
    esfera(w, "Cachorro nariz", (.19, 0, -.02), (.02, .03, .02), preto, cab, seg=8)
    for sy in (-1, 1):
        esfera(w, "Cachorro orelha", (-.02, sy * .09, .0), (.04, .02, .09), pel2, cab, rot=(sy * .4, 0, 0))
        esfera(w, "Cachorro olho", (.075, sy * .045, .04), .016, preto, cab, seg=8)
        esfera(w, "Cachorro sobrancelha", (.075, sy * .045, .068), (.014, .01, .008), claro, cab, seg=6)
    for dx in (.25, -.22):
        for sy in (-1, 1):
            cil(w, "Cachorro pata", (dx, sy * .09, .3), (dx, sy * .09, .02), .035, pel, r2=.028, n=8, pai=g)
            esfera(w, "Cachorro pé", (dx + .02, sy * .09, .02), (.05, .035, .02), claro, g, seg=8)
    cil(w, "Cachorro rabo", (-.32, 0, .38), (-.46, 0, .55), .03, pel, r2=.015, n=8, pai=g)
    return g


def construir_garagem(origem=(8.0, 0.0, 0.0), luzes=True, telhado=True, semente=33):
    """Garagem-oficina do vizinho (frente aberta para -Y em y=-4). Bancada: topo z=0.9 centrado em local (0.5,1.0)
    = mundo (8.5,1.0,0.9), tampo central x 8.0..9.0 livre. Rádio na prateleira (local 2.7,1.62,1.45)."""
    w = W("EP15 Garagem", origem, semente)
    R = w.raiz
    conc = w.f("concreto", lambda: cb.mat_concreto("EP15 concreto garagem", (0.45, 0.44, 0.42), manchas=.8))
    pint = w.f("parede gar", lambda: cb.mat_pintura("EP15 parede garagem", (0.58, 0.64, 0.62), z_base=-1.6, sujo=.55, barra=(0.30, 0.36, 0.36), barra_h=1.1))
    tij = w.f("tijolo", lambda: cb.mat_tijolo())
    madeira = w.f("madeira bruta", lambda: cb.mat_madeira("EP15 madeira bruta", (0.5, 0.33, 0.17), (0.38, 0.23, 0.1), rug=.8))
    zinco = w.f("zinco", lambda: cb.mat_metal("EP15 zinco", (0.6, 0.62, 0.62), rug=.55, metal=.9, gasto=.3, ferrugem=.15))
    ferro = w.f("ferro", lambda: cb.mat_metal("EP15 ferro velho", (0.18, 0.18, 0.19), rug=.5, metal=.9, ferrugem=.8, z_base=-.5, gasto=.5))
    aco = w.f("aco", lambda: cb.mat_metal("EP15 aco", (0.45, 0.47, 0.5), rug=.38, metal=1.0, gasto=.4))
    vermelho = w.m("vermelho ferr", (0.65, 0.05, 0.04), rug=.35, metal=.3, ruido=.4, verniz=.4)
    preto = w.m("preto", (0.015, 0.016, 0.02), rug=.4)
    cromo = w.m("cromo", (0.65, 0.66, 0.68), rug=.25, metal=1.0, ruido=.2)
    papelao = w.m("papelao", (0.5, 0.36, 0.2), rug=.9, ruido=.5)
    # --- casca
    caixa(w, "Piso", (.5, -1.3, -.05), (8.2, 6.1, .1), conc, 0)
    caixa(w, "Piso da entrada", (.5, -6.4, -.07), (8.2, 4.4, .1), conc, 0)
    for i in range(3):
        caixa(w, "Junta do piso", (-1.8 + i * 2.8, -6.4, -.015), (.02, 4.4, .005), preto, 0)
    caixa(w, "Calçada", (.5, -9.0, -.1), (30, 1.8, .12), w.f("calcada", lambda: cb.mat_concreto("EP15 calçada g", (0.5, 0.48, 0.45))), 0)
    caixa(w, "Rua g", (.5, -13, -.13), (30, 6.4, .12), w.f("asfalto", lambda: cb.mat_asfalto()), 0)
    caixa(w, "Parede fundo", (.5, 1.85, 1.6), (8.4, .2, 3.2), pint, 0)
    caixa(w, "Parede esq", (-3.7, -1.1, 1.6), (.2, 5.8, 3.2), pint, 0)
    caixa(w, "Parede dir", (4.7, -1.1, 1.6), (.2, 5.8, 3.2), pint, 0)
    caixa(w, "Viga da frente", (.5, -4.0, 3.0), (8.6, .3, .6), pint, .01)
    cil(w, "Rolo do portão", (-3.5, -3.8, 2.8), (4.5, -3.8, 2.8), .2, zinco, n=20)
    caixa(w, "Guia portão E", (-3.5, -3.95, 1.5), (.08, .1, 3.0), zinco, .004)
    caixa(w, "Guia portão D", (4.5, -3.95, 1.5), (.08, .1, 3.0), zinco, .004)
    # estrutura do telhado
    if telhado:
        for i in range(15):
            caixa(w, "Caibro", (-3.4 + i * .6, -1.1, 3.36), (.06, 6.4, .08), madeira, .004)
        for y in (-3.6, -1.5, .6, 1.7):
            caixa(w, "Ripa", (.5, y, 3.42), (8.8, .08, .06), madeira, .004)
        caixa(w, "Telhado de zinco", (.5, -1.1, 3.5), (8.9, 6.6, .05), zinco, 0, rot=(.02, 0, 0))
    # --- bancada de trabalho (tampo em z=0.9, centro local (0.5,1.0))
    for dx in (-1.1, 1.1):
        for dy in (-.28, .28):
            caixa(w, "Perna da bancada", (.5 + dx, 1.0 + dy, .42), (.06, .06, .84), aco, .004)
    caixa(w, "Tampo da bancada", (.5, 1.0, .87), (2.4, .7, .06), madeira, .008)
    caixa(w, "Chapa da bancada", (.5, 1.0, .905), (1.2, .6, .006), aco, 0)
    caixa(w, "Travessa", (.5, .72, .3), (2.2, .05, .05), aco, .004)
    caixa(w, "Prateleira da bancada", (.5, 1.0, .25), (2.3, .66, .03), madeira, .004)
    # sob a bancada
    caixa(w, "Caixa sob a bancada 1", (-.3, 1.0, .35), (.5, .4, .2), papelao, .01)
    caixa(w, "Caixa sob a bancada 2", (.2, 1.0, .35), (.3, .35, .16), vermelho, .01)
    cil(w, "Galão sob a bancada", (1.3, 1.0, .03), (1.3, 1.0, .33), .11, w.m("galao azul", (0.1, 0.2, 0.5), rug=.3), n=14)
    esfera(w, "Pneu velho", (1.0, 1.1, .12), (.28, .28, .1), preto, R, seg=12)
    # morsa e itens nas pontas
    caixa(w, "Morsa base", (-.6, .88, .98), (.12, .2, .16), w.m("morsa", (0.1, 0.25, 0.4), rug=.4, metal=.5), .01)
    caixa(w, "Morsa mordente", (-.6, .76, 1.03), (.14, .05, .1), w.m("morsa", (0.1, 0.25, 0.4), rug=.4, metal=.5), .006)
    cil(w, "Morsa fuso", (-.6, .76, 1.03), (-.6, .55, 1.03), .012, cromo, n=8)
    cil(w, "Morsa cabo", (-.7, .55, 1.03), (-.5, .55, 1.03), .007, cromo, n=6)
    cil(w, "Pote de parafusos", (-.8, 1.15, .93), (-.8, 1.15, 1.06), .06, w.m("vidro pote", (0.6, 0.7, 0.7), rug=.1), n=14)
    for i in range(12):
        caixa(w, "Parafuso solto", (-.8 + w.rng.uniform(-.04, .04), 1.15 + w.rng.uniform(-.04, .04), .95 + w.rng.uniform(0, .08)), (.008, .008, .02), cromo, 0, rot=(w.rng.random(), w.rng.random(), 0))
    caixa(w, "Pano sujo", (-.95, .95, .915), (.2, .2, .02), w.m("pano", (0.55, 0.5, 0.4), rug=.95, ruido=.8), .006, rot=(0, 0, .5))
    caixa(w, "Luva de couro", (1.7, 1.0, .92), (.1, .22, .04), w.m("luva", (0.55, 0.38, 0.15), rug=.8, ruido=.6), .02, rot=(0, 0, -.3))
    caixa(w, "Luva de couro 2", (1.6, .82, .92), (.1, .22, .04), w.m("luva", (0.55, 0.38, 0.15), rug=.8, ruido=.6), .02, rot=(0, 0, .5))
    for i in range(3):
        caixa(w, "Latinha de graxa", (1.55 + i * .0, 1.18, .92), (.1, .1, .04), w.m("graxa", (0.7, 0.55, 0.1), rug=.4), .01)
        break
    # --- painel de ferramentas (pegboard) e ferramentas
    caixa(w, "Painel perfurado", (.5, 1.74, 1.75), (2.7, .025, 1.1), w.m("pegboard", (0.62, 0.5, 0.33), rug=.8, ruido=.7), .004)
    for i in range(24):
        for j in range(9):
            if w.rng.random() < .5:
                caixa(w, "Furo", (-.8 + i * .11, 1.725, 1.3 + j * .11), (.008, .004, .008), preto, 0)
    py = 1.71
    # martelo
    cil(w, "Martelo cabo", (-.55, py, 1.45), (-.55, py, 1.95), .017, madeira, r2=.012, n=8)
    caixa(w, "Martelo cabeça", (-.55, py, 1.97), (.11, .04, .035), aco, .006)
    # chaves de boca
    for k, (x, comp) in enumerate(((-.3, .35), (-.2, .32), (-.1, .28))):
        caixa(w, "Chave de boca", (x, py, 1.8), (.022, .008, comp), aco, .004)
        toro(w, "Chave de boca ponta", (x, py, 1.8 + comp / 2), .014, .005, aco, rot=(PI / 2, 0, 0), seg=10, seg2=4)
        toro(w, "Chave de boca ponta", (x, py, 1.8 - comp / 2), .014, .005, aco, rot=(PI / 2, 0, 0), seg=10, seg2=4)
    # alicates
    for k, x in enumerate((.1, .24)):
        cil(w, "Alicate cabo", (x - .015, py, 1.65), (x - .02, py, 1.9), .01, vermelho, n=6)
        cil(w, "Alicate cabo", (x + .015, py, 1.65), (x + .02, py, 1.9), .01, vermelho, n=6)
        caixa(w, "Alicate mandíbula", (x, py, 1.95), (.04, .01, .06), aco, .004)
    # serrote
    caixa(w, "Serrote lâmina", (.5, py, 1.75), (.06, .005, .45), aco, 0, rot=(0, .1, 0))
    caixa(w, "Serrote cabo", (.52, py, 1.5), (.04, .02, .12), w.m("cabo serrote", (0.6, 0.2, 0.1), rug=.5), .01, rot=(0, .1, 0))
    # chaves de fenda
    for k in range(4):
        x = .75 + k * .06
        cil(w, "Chave de fenda cabo", (x, py, 1.45), (x, py, 1.55), .012, w.m(f"cabo cf{k}", [(0.8, 0.1, 0.1), (0.9, 0.7, 0.1), (0.1, 0.3, 0.7), (0.1, 0.5, 0.2)][k], rug=.4), n=8)
        cil(w, "Chave de fenda haste", (x, py, 1.55), (x, py, 1.75), .004, aco, n=5)
    # trena e nível
    cil(w, "Trena", (1.15, py - .02, 1.55), (1.15, py + .01, 1.55), .05, w.m("trena", (0.95, 0.75, 0.05), rug=.4), n=16, pai=None)
    caixa(w, "Nível", (1.55, py, 1.9), (.55, .025, .04), w.m("nivel", (0.95, 0.7, 0.08), rug=.4), .006, rot=(0, 0, .04))
    esfera(w, "Bolha do nível", (1.55, py - .014, 1.9), (.02, .004, .012), w.m("bolha", (0.6, 0.9, 0.3), rug=.1), R, seg=6)
    # braçadeira C e cabos
    toro(w, "Grampo C", (1.15, py, 2.05), .05, .01, aco, rot=(PI / 2, 0, 0), seg=16, seg2=5)
    toro(w, "Rolo de cabo", (-.85, py, 1.55), .09, .02, w.m("cabo amarelo", (0.85, 0.65, 0.05), rug=.5), rot=(PI / 2, 0, 0), seg=20, seg2=6)
    # --- armário de ferramentas vermelho (rodízio) com rádio em prateleira acima
    ax, ay = 2.75, 1.25
    caixa(w, "Armário vermelho", (ax, ay, .5), (.7, .5, .95), vermelho, .015)
    for i in range(5):
        caixa(w, "Gaveta", (ax, ay - .256, .2 + i * .17), (.64, .01, .15), w.m("gaveta", (0.55, 0.04, 0.03), rug=.4, metal=.3), .006)
        caixa(w, "Puxador de gaveta", (ax, ay - .27, .2 + i * .17 + .04), (.3, .02, .018), cromo, .004)
    caixa(w, "Tampo do armário", (ax, ay, 1.0), (.74, .54, .03), preto, .005)
    for dx in (-.28, .28):
        cil(w, "Rodízio", (ax + dx, ay, .0), (ax + dx, ay, .04), .04, preto, n=10)
    caixa(w, "Caixa de ferramentas", (ax - .15, ay, 1.07), (.3, .17, .12), w.m("caixa fer", (0.1, 0.3, 0.6), rug=.4, metal=.3), .01)
    caixa(w, "Lata de óleo", (ax + .2, ay, 1.06), (.1, .1, .1), w.m("oleo", (0.8, 0.6, 0.05), rug=.3), .006)
    # rádio antigo na prateleira
    caixa(w, "Prateleira do rádio", (ax, 1.64, 1.38), (.6, .22, .03), madeira, .005)
    for dx in (-.25, .25):
        caixa(w, "Mão-francesa", (ax + dx, 1.7, 1.31), (.02, .1, .1), ferro, .003, rot=(0, 0, 0))
    rd = w.vazio("Rádio", (ax, 1.63, 1.395), R)
    caixa(w, "Rádio corpo", (0, 0, .1), (.38, .16, .2), w.m("radio madeira", (0.35, 0.18, 0.08), rug=.4, verniz=.5), .02, rd)
    caixa(w, "Rádio grade", (-.07, -.082, .09), (.2, .006, .15), w.m("grade radio", (0.06, 0.05, 0.04), rug=.6), .002, rd)
    for i in range(6):
        caixa(w, "Rádio ripa da grade", (-.07, -.087, .035 + i * .024), (.2, .004, .006), w.m("ripa radio", (0.75, 0.6, 0.35), rug=.4), 0, rd)
    caixa(w, "Rádio painel", (.12, -.083, .12), (.1, .004, .07), w.emis("mostrador radio", (1.0, 0.7, 0.3), 1.2), 0, rd)
    for k in range(2):
        cil(w, "Rádio botão", (.1 + k * .06, -.082, .04), (.1 + k * .06, -.1, .04), .015, w.m("botao radio", (0.85, 0.8, 0.65), rug=.3, metal=.5), n=10, pai=rd)
    cil(w, "Rádio antena", (.16, .06, .2), (.02, .1, .55), .004, cromo, n=5, pai=rd)
    esfera(w, "Rádio ponta da antena", (.02, .1, .56), .008, cromo, rd, seg=6)
    # --- estante metálica
    sx, sy = -2.95, 1.5
    for dx in (-.45, .45):
        for dy in (-.18, .18):
            caixa(w, "Poste da estante", (sx + dx, sy + dy, 1.0), (.04, .04, 2.0), w.m("estante azul", (0.1, 0.25, 0.5), rug=.45, metal=.3), .004)
    for z in (.05, .55, 1.05, 1.55, 1.98):
        caixa(w, "Prateleira da estante", (sx, sy, z), (.94, .4, .025), w.m("estante azul", (0.1, 0.25, 0.5), rug=.45, metal=.3), .004)
    tintas = [(0.8, 0.1, 0.1), (0.9, 0.85, 0.7), (0.15, 0.4, 0.7), (0.9, 0.7, 0.1), (0.2, 0.55, 0.3)]
    for i in range(5):
        x = sx - .35 + i * .16
        cil(w, "Lata de tinta", (x, sy, .0625), (x, sy, .24), .06, w.m(f"tinta{i}", tintas[i], rug=.4, metal=.4, ruido=.5), n=14)
        cil(w, "Tampa da lata", (x, sy, .24), (x, sy, .247), .062, aco, n=14)
    for i in range(3):
        caixa(w, "Caixa na estante", (sx - .25 + i * .3, sy, .65 + .08), (.26, .3, .16 + .02 * i), papelao, .01, rot=(0, 0, w.rng.uniform(-.05, .05)))
    for i in range(4):
        cil(w, "Garrafa de óleo", (sx - .3 + i * .12, sy, 1.063), (sx - .3 + i * .12, sy, 1.2), .035, w.m("oleo garrafa", (0.8, 0.55, 0.05), rug=.2), r2=.025, n=10)
    caixa(w, "Galão vermelho", (sx + .3, sy, 1.62), (.24, .13, .3), vermelho, .02)
    cil(w, "Galão bico", (sx + .35, sy, 1.77), (sx + .35, sy, 1.85), .02, vermelho, n=8)
    toro(w, "Mangueira enrolada", (sx - .2, sy, 1.575), .12, .015, w.m("mangueira", (0.1, 0.4, 0.15), rug=.5), seg=20, seg2=6)
    for i in range(4):
        caixa(w, "Caixa de parafuso", (sx - .35 + i * .22, sy, 2.04), (.18, .22, .09), w.m(f"caixinha{i}", (0.2 + .15 * i, 0.4, 0.5 - .1 * i), rug=.5), .006)
    # --- portão de ferro e peças de portão
    gx = 3.85
    gate = w.vazio("Portão de ferro encostado", (gx, 1.55, 0), R, rot=(0, -.1, 0))
    for n_, c_, d_ in (("topo", (0, 0, 1.62), (1.2, .04, .05)), ("base", (0, 0, .1), (1.2, .04, .05)),
                       ("E", (-.6, 0, .86), (.05, .04, 1.55)), ("D", (.6, 0, .86), (.05, .04, 1.55)), ("meio", (0, 0, .85), (1.2, .03, .04))):
        caixa(w, "Portão " + n_, c_, d_, ferro, .004, gate)
    for i in range(10):
        caixa(w, "Portão barra", (-.5 + i * .11, 0, .86), (.02, .02, 1.5), ferro, .002, gate)
        cil(w, "Portão lança", (-.5 + i * .11, 0, 1.62), (-.5 + i * .11, 0, 1.72), .014, ferro, r2=.001, n=4, pai=gate)
    toro(w, "Portão volta", (-.25, 0, 1.3), .09, .01, ferro, rot=(PI / 2, 0, 0), pai=gate, seg=16, seg2=4)
    toro(w, "Portão volta", (.25, 0, 1.3), .09, .01, ferro, rot=(PI / 2, 0, 0), pai=gate, seg=16, seg2=4)
    for i in range(5):
        cil(w, "Cano de ferro", (3.2, -.2, .03 + i * .05), (2.2 + w.rng.uniform(0, .2), -.2 + .1 * i, .03 + i * .05), .025, ferro, n=8)
    caixa(w, "Chapa de aço no chão", (3.3, -1.2, .015), (.6, .4, .03), aco, .004, rot=(0, 0, .3))
    caixa(w, "Cavalete tampo", (2.3, -1.3, .75), (1.0, .08, .05), madeira, .005, rot=(0, 0, .2))
    for dx in (-.45, .45):
        for s in (-1, 1):
            cil(w, "Cavalete perna", (2.3 + dx * .96 - .06 * math.sin(.2), -1.3 - dx * .2 + s * .1, 0), (2.3 + dx, -1.3 - dx * .2, .73), .025, madeira, n=6)
    # --- moto, oleo no chão, extintor, bicicleta, pneus, baldes, vassoura, cachorro
    _moto(w, R, (-1.75, -1.35, 0), .42)
    caixa(w, "Mancha de óleo", (-1.5, -1.5, .0012), (.55, .38, .002), w.m("oleo chao", (0.01, 0.01, 0.012), rug=.08), 0, rot=(0, 0, .5))
    cil(w, "Extintor", (4.58, .6, .55), (4.58, .6, 1.0), .075, vermelho, n=16)
    cil(w, "Extintor pescoço", (4.58, .6, 1.0), (4.58, .6, 1.07), .03, preto, n=10)
    caixa(w, "Extintor alça", (4.55, .6, 1.1), (.04, .05, .02), preto, .004)
    caixa(w, "Extintor suporte", (4.63, .6, .8), (.02, .14, .06), preto, .004)
    # bicicleta pendurada na parede esquerda
    bg = w.vazio("Bicicleta", (-3.55, -.4, 1.2), R, rot=(0, 0, PI / 2))
    for dx in (-.55, .55):
        toro(w, "Roda de bicicleta", (dx, 0, 0), .33, .02, preto, rot=(PI / 2, 0, 0), pai=bg, seg=28, seg2=5)
        for k in range(8):
            a = k * PI / 4
            cil(w, "Raio de bicicleta", (dx, 0, 0), (dx + .33 * math.cos(a), 0, .33 * math.sin(a)), .002, cromo, n=3, pai=bg, tapa=False)
    for a_, b_ in (((-.55, 0, 0), (-.1, 0, .05)), ((-.1, 0, .05), (.4, 0, .25)), ((.4, 0, .25), (.55, 0, 0)), ((-.1, 0, .05), (.1, 0, -.1)), ((.4, 0, .25), (.48, 0, .38))):
        cil(w, "Quadro de bicicleta", a_, b_, .014, w.m("bike", (0.1, 0.4, 0.2), rug=.3, metal=.4), n=8, pai=bg)
    cil(w, "Guidão bike", (.48, -.22, .4), (.48, .22, .4), .01, preto, n=6, pai=bg)
    caixa(w, "Selim", (-.15, 0, .2), (.16, .08, .03), preto, .01, bg)
    for z in (1.4, 1.1):
        cil(w, "Gancho da bike", (-3.58, -.4, z), (-3.4, -.4, z), .008, cromo, n=6)
    for i, z in enumerate((.1, .3, .5)):
        toro(w, "Pneu empilhado", (-3.05 + .0, -2.7 + (i % 2) * .03, z), .2, .1, pneu_ := w.m("pneu", (0.015, 0.015, 0.017), rug=.9), seg=20, seg2=8)
    cil(w, "Balde", (-2.4, -2.9, 0), (-2.4, -2.9, .32), .16, w.m("balde azul", (0.1, 0.35, 0.7), rug=.4), r2=.2, n=16)
    cil(w, "Esfregão cabo", (-2.4, -2.9, .1), (-2.35, -2.8, 1.2), .012, madeira, n=6)
    esfera(w, "Esfregão cabeça", (-2.4, -2.9, .34), (.14, .14, .1), w.m("esfregao", (0.85, 0.85, 0.8), rug=.9, sheen=.5), R, seg=8)
    cil(w, "Vassoura", (-3.45, 1.4, 0), (-3.3, 1.55, 1.7), .012, madeira, n=6)
    caixa(w, "Vassoura cerdas", (-3.4, 1.38, .1), (.04, .3, .18), w.m("cerdas", (0.8, 0.7, 0.2), rug=.9), .01, rot=(0, .06, 0))
    cil(w, "Lixeira", (-3.1, -.5, 0), (-3.1, -.5, .6), .22, w.m("lixeira", (0.1, 0.1, 0.12), rug=.5), r2=.26, n=16)
    cil(w, "Carretel de extensão", (1.0, -.5, .02), (1.0, -.5, .28), .18, w.m("carretel", (0.9, 0.5, 0.05), rug=.5), n=16)
    toro(w, "Extensão enrolada", (1.0, -.5, .15), .22, .018, w.m("fio extensao", (0.9, 0.4, 0.05), rug=.5), seg=22, seg2=6)
    cabo(w, "Cabo de extensão", catenaria((1.0, -.5, .05), (.4, .75, .0), .0, 5) + [(0.4, 1.7, .55)], .008, w.m("fio extensao", (0.9, 0.4, 0.05), rug=.5))
    # cachorro na entrada, tigela, osso
    _cachorro(w, R, (1.3, -3.2, 0), 2.7)
    cil(w, "Tigela do cachorro", (2.1, -3.2, 0), (2.1, -3.2, .06), .09, w.m("tigela cao", (0.15, 0.4, 0.8), rug=.3), r2=.12, n=14)
    caixa(w, "Osso", (.6, -3.4, .02), (.12, .03, .03), w.m("osso", (0.9, 0.85, 0.7), rug=.7), .01, rot=(0, 0, .5))
    # calendário, relógio e lâmpadas
    caixa(w, "Calendário de borracharia", (3.6, 1.74, 2.3), (.4, .01, .55), w.m("calendario g", (0.85, 0.78, 0.55), rug=.6), .003)
    caixa(w, "Foto do calendário", (3.6, 1.735, 2.48), (.34, .004, .22), w.m("foto cal", (0.2, 0.35, 0.55), rug=.5, ruido=.7), 0)
    for i in range(3):
        for j in range(4):
            caixa(w, "Dia", (3.46 + j * .09, 1.735, 2.24 - i * .06), (.07, .003, .04), w.m("dia cal", (0.95, 0.95, 0.9)), 0)
    cil(w, "Cabo da lâmpada", (1.5, .4, 3.3), (1.5, .4, 2.65), .004, preto, n=4)
    esfera(w, "Lâmpada pendurada", (1.5, .4, 2.58), (.06, .06, .08), w.emis("lampada pend", (1, .9, .65), 25), R)
    for x in (-1.5, 2.2):
        caixa(w, "Fluorescente", (x, -.5, 3.2), (.1, 1.3, .06), w.emis("fluorescente", (.9, .95, 1.0), 6), .006)
    if luzes:
        luz(w, "Luz da lâmpada", "POINT", (1.5, .4, 2.58), 300, (1.0, .8, .52), tam=.15, dist=7)
        luz(w, "Fluorescente luz 1", "AREA", (-1.5, -.5, 3.1), 220, (.85, .92, 1.0), tam=.1, tam_y=1.3, rot=(PI, 0, 0), dist=8)
        luz(w, "Fluorescente luz 2", "AREA", (2.2, -.5, 3.1), 220, (.85, .92, 1.0), tam=.1, tam_y=1.3, rot=(PI, 0, 0), dist=8)
        luz(w, "Luz do dia da rua", "AREA", (.5, -4.6, 1.5), 300, (1.0, .95, .85), tam=7, tam_y=2.8, rot=(PI / 2, 0, 0), dist=12)
        luz(w, "Luz do painel", "AREA", (.5, -1.5, 2.4), 100, (1.0, .9, .75), tam=2, tam_y=1.5, rot=(PI * .75, 0, 0), dist=6)
    R["bancada_topo"] = (origem[0] + .5, origem[1] + 1.0, .9)
    return R


# ======================================================================= BAIRRO À NOITE COM CHUVA
def _arvore_grande(w, pai, loc, altura=9.0, semente=3):
    rng = random.Random(semente)
    g = w.vazio("Árvore", loc, pai)
    casca = w.m("casca", (0.12, 0.07, 0.04), rug=.95, ruido=.8)
    fol = [w.f(f"folha noite{i}", lambda i=i: cb.mat_folhas(f"EP15 folha noite {i}", (0.03, 0.14, 0.05), (0.08, 0.26, 0.09))) for i in range(2)]
    cil(w, "Tronco", (0, 0, 0), (0, 0, altura * .55), .24, casca, r2=.13, n=12, pai=g)
    for i in range(7):
        a = i * 2 * PI / 7 + rng.uniform(-.3, .3)
        z0 = altura * rng.uniform(.38, .55)
        ponta = Vector((math.cos(a) * rng.uniform(1.4, 2.4), math.sin(a) * rng.uniform(1.4, 2.4), altura * rng.uniform(.72, .95)))
        cil(w, "Galho", (0, 0, z0), ponta, .09, casca, r2=.03, n=8, pai=g)
        for k in range(5):
            p = ponta + Vector((rng.uniform(-1.1, 1.1), rng.uniform(-1.1, 1.1), rng.uniform(-.7, .9)))
            esfera(w, "Copa", p, (rng.uniform(.9, 1.5), rng.uniform(.9, 1.5), rng.uniform(.7, 1.1)), fol[k % 2], g, seg=8)
    for k in range(10):
        esfera(w, "Copa central", Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), altura * rng.uniform(.7, 1.0))), rng.uniform(1.0, 1.6), fol[k % 2], g, seg=8)
    g["altura"] = altura
    return g


def _arvore_pequena(w, pai, loc, altura=4.5, semente=1):
    rng = random.Random(semente)
    g = w.vazio("Árvore de rua", loc, pai)
    cil(w, "Tronco", (0, 0, 0), (0, 0, altura * .6), .1, w.m("casca", (0.12, 0.07, 0.04), rug=.95), r2=.06, n=8, pai=g)
    fol = w.f("folha noite0", lambda: cb.mat_folhas("EP15 folha noite 0", (0.03, 0.14, 0.05), (0.08, 0.26, 0.09)))
    for k in range(7):
        esfera(w, "Copa", (rng.uniform(-.6, .6), rng.uniform(-.6, .6), altura * rng.uniform(.65, 1.0)), rng.uniform(.7, 1.1), fol, g, seg=8)
    return g


def _casa_bairro(w, pai, x, y, larg, prof, h, cor, frente, janelas_acesas, indice, rng, vao=None):
    """Casa com frente voltada para a rua. frente=-1: fachada em y (menor) olhando -Y (lote norte); +1: olhando +Y (lote sul)."""
    g = w.vazio(f"Casa {indice}", (x, y, 0), pai, rot=(0, 0, 0 if frente < 0 else PI))
    reb = w.f(f"reb{indice}", lambda: cb.mat_pintura(f"EP15 casa {indice}", cor, z_base=0, sujo=.35))
    tel = w.f("telha", lambda: cb.mat_telha())
    fy = -prof / 2  # fachada em -Y local
    if vao is None:
        caixa(w, "Corpo", (0, 0, h / 2), (larg, prof, h), reb, 0, g)
    else:
        e, z0, z1, wv = .2, .95, 2.15, .65
        xe0, xe1 = -larg / 2, vao - wv
        xd0, xd1 = vao + wv, larg / 2
        caixa(w, "Fachada E", ((xe0 + xe1) / 2, fy + e / 2, h / 2), (xe1 - xe0, e, h), reb, 0, g)
        caixa(w, "Fachada D", ((xd0 + xd1) / 2, fy + e / 2, h / 2), (xd1 - xd0, e, h), reb, 0, g)
        caixa(w, "Fachada baixo", (vao, fy + e / 2, z0 / 2), (2 * wv, e, z0), reb, 0, g)
        caixa(w, "Fachada alto", (vao, fy + e / 2, (z1 + h) / 2), (2 * wv, e, h - z1), reb, 0, g)
        caixa(w, "Fundo da casa", (0, -fy - e / 2, h / 2), (larg, e, h), reb, 0, g)
        for sx in (-1, 1):
            caixa(w, "Lateral da casa", (sx * (larg / 2 - e / 2), 0, h / 2), (e, prof, h), reb, 0, g)
        caixa(w, "Laje da casa", (0, 0, h - .05), (larg, prof, .1), reb, 0, g)
        caixa(w, "Piso do quarto", (0, 0, .05), (larg, prof, .1), w.m("piso quarto", (0.45, 0.3, 0.18), rug=.45, verniz=.3), 0, g)
        quarto = w.f("parede quarto", lambda: cb.mat_pintura("EP15 parede quarto", (0.88, 0.7, 0.5), z_base=0, sujo=.2))
        caixa(w, "Parede interna fundo", (0, -fy - e - .01, h / 2), (larg - .4, .02, h - .2), quarto, 0, g)
        for sx in (-1, 1):
            caixa(w, "Parede interna lateral", (sx * (larg / 2 - e - .01), 0, h / 2), (.02, prof - .4, h - .2), quarto, 0, g)
        # moldura do vão e peitoril
        mj = w.m("moldura jb", (0.85, 0.82, 0.74), rug=.5)
        for n_, c_, d_ in (("E", (vao - wv, fy - .02, (z0 + z1) / 2), (.07, .1, z1 - z0)), ("D", (vao + wv, fy - .02, (z0 + z1) / 2), (.07, .1, z1 - z0)),
                           ("topo", (vao, fy - .02, z1), (2 * wv + .07, .1, .07)), ("base", (vao, fy - .05, z0), (2 * wv + .14, .2, .06))):
            caixa(w, "Moldura do vão " + n_, c_, d_, mj, .004, g)
        # interior: cortina, abajur, estante, quadro, cama
        caixa(w, "Cortina do vão E", (vao - wv - .12, fy + .35, 1.6), (.42, .05, 1.7), w.m("cortina b", (0.8, 0.6, 0.45), rug=.9, sheen=.6), .02, g)
        caixa(w, "Cortina do vão D", (vao + wv + .12, fy + .35, 1.6), (.42, .05, 1.7), w.m("cortina b", (0.8, 0.6, 0.45), rug=.9, sheen=.6), .02, g)
        caixa(w, "Cama do quarto", (-larg / 2 + 1.1, 0.6, .35), (1.8, 2.0, .5), w.m("cama", (0.2, 0.35, 0.55), rug=.9, sheen=.6), .05, g)
        caixa(w, "Cabeceira", (-larg / 2 + .3, 0.6, .8), (.1, 2.0, 1.0), w.m("cabeceira", (0.3, 0.17, 0.08), rug=.5), .02, g)
        caixa(w, "Estante do quarto", (larg / 2 - .5, 1.5, 1.0), (.3, 1.4, 2.0), w.m("estante q", (0.35, 0.2, 0.1), rug=.5), .01, g)
        caixa(w, "Quadro do quarto", (0, -fy - e - .03, 1.7), (1.0, .03, .7), w.m("arte q", (0.2, 0.5, 0.55), rug=.6, ruido=.7), .005, g)
        cil(w, "Abajur do quarto", (larg / 2 - 1.0, 2.2, .5), (larg / 2 - 1.0, 2.2, 1.0), .03, w.m("abajur b", (0.8, 0.7, 0.5)), n=8, pai=g)
        cil(w, "Cúpula do quarto", (larg / 2 - 1.0, 2.2, .95), (larg / 2 - 1.0, 2.2, 1.2), .14, w.emis("cupula q", (1, .75, .45), 3), r2=.09, n=16, pai=g, tapa=False)
        luz(w, "Luz do quarto", "POINT", (0, 0, h - .6), 900, (1.0, .72, .42), tam=.4, dist=7, pai=g)
        g["janela_boneco_local"] = (vao, fy + .9, .1)
    prisma(w, "Telhado", (0, 0, h), larg + .9, prof + .9, 1.3 + .2 * (indice % 3), tel, g)
    caixa(w, "Platibanda frente", (0, fy - .02, h - .1), (larg + .02, .06, .14), w.m("platibanda", (0.75, 0.72, 0.65), rug=.8), 0, g)
    acesa = w.emis("janela acesa", (1.0, 0.72, 0.38), 4.5)
    acesa2 = w.emis("janela acesa fria", (0.75, 0.88, 1.0), 3.5)
    apagada = w.m("janela apagada", (0.04, 0.06, 0.09), rug=.05, metal=.4)
    moldura = w.m("moldura jan", (0.7, 0.7, 0.66), rug=.5)
    # porta e janelas
    caixa(w, "Porta", (larg * .28, fy - .02, 1.05), (.95, .07, 2.1), w.m(f"porta b{indice % 4}", [(0.4, 0.2, 0.1), (0.1, 0.3, 0.25), (0.5, 0.1, 0.1), (0.15, 0.2, 0.4)][indice % 4], rug=.5), .008, g)
    luz_p = w.emis("luz varanda", (1, .85, .55), 12)
    esfera(w, "Luz da varanda", (larg * .28 + .65, fy - .1, 2.2), .08, luz_p, g, seg=8)
    for k, jx in enumerate(() if vao is not None else (-larg * .25, -larg * .05)):
        m_ = acesa if (indice + k) in janelas_acesas else apagada
        if (indice + k) % 5 == 4:
            m_ = acesa2
        caixa(w, "Moldura da janela", (jx, fy - .025, 1.6), (1.1, .06, 1.1), moldura, .006, g)
        caixa(w, "Vidro da janela", (jx, fy - .06, 1.6), (.94, .02, .94), m_, 0, g)
        caixa(w, "Grade da janela", (jx, fy - .075, 1.6), (.94, .01, .02), preto_ := w.m("grade escura", (0.02, 0.02, 0.03)), 0, g)
        caixa(w, "Grade da janela", (jx, fy - .075, 1.6), (.02, .01, .94), preto_, 0, g)
    # muro com portão na frente (lote)
    mu = w.f("muro b", lambda: cb.mat_pintura("EP15 muro bairro", (0.7, 0.66, 0.55), z_base=0, sujo=.8))
    caixa(w, "Muro frente", (0, fy - 2.0, .55), (larg + 1.0, .2, 1.1), mu, 0, g)
    caixa(w, "Portão", (-larg * .1, fy - 2.0, .6), (1.6, .06, 1.1), w.m("portao b", (0.08, 0.12, 0.1), rug=.5, metal=.5), .005, g)
    for k in range(8):
        cil(w, "Portão barra", (-larg * .1 - .7 + k * .2, fy - 2.0, 1.1), (-larg * .1 - .7 + k * .2, fy - 2.0, 1.25), .01, w.m("grade escura", (0.02, 0.02, 0.03)), r2=.001, n=4, pai=g)
    caixa(w, "Calçada da casa", (0, fy - 1.0, .01), (larg + 1.0, 1.7, .02), w.f("conc quintal", lambda: cb.mat_concreto("EP15 quintal", (0.38, 0.37, 0.35))), 0, g)
    # caixa d'água
    if indice % 3 == 0:
        cil(w, "Caixa d'água", (larg * .2, prof * .1, h + .6), (larg * .2, prof * .1, h + 1.6), .55, w.m("caixa dagua", (0.1, 0.35, 0.65), rug=.4), n=18, pai=g)
        cil(w, "Tampa caixa d'água", (larg * .2, prof * .1, h + 1.6), (larg * .2, prof * .1, h + 1.7), .45, w.m("caixa dagua", (0.1, 0.35, 0.65), rug=.4), n=18, pai=g)
        for ang in (0, 1.2, 2.4):
            cil(w, "Perna", (larg * .2 + .4 * math.cos(ang), prof * .1 + .4 * math.sin(ang), h + .5), (larg * .2 + .4 * math.cos(ang), prof * .1 + .4 * math.sin(ang), h + .1), .03, w.m("estr", (0.3, 0.3, 0.3)), n=6, pai=g)
    # antena
    if indice % 2 == 1:
        cil(w, "Antena", (-larg * .3, 0, h + .5), (-larg * .3, 0, h + 3.2), .02, w.m("antena", (0.4, 0.4, 0.42), metal=1.0), n=6, pai=g)
        for k in range(4):
            caixa(w, "Antena braço", (-larg * .3, 0, h + 1.8 + k * .3), (.9 - k * .15, .02, .02), w.m("antena", (0.4, 0.4, 0.42), metal=1.0), 0, g)
    return g


def _poste(w, pai, x, y, com_trafo=False, lampada=True, luzes=True):
    g = w.vazio("Poste", (x, y, 0), pai)
    conc = w.m("concreto poste", (0.35, 0.35, 0.34), rug=.9, ruido=.6)
    ferro = w.m("poste ferro", (0.08, 0.08, 0.09), rug=.5, metal=.6)
    cil(w, "Poste", (0, 0, 0), (0, 0, 8.2), .16, conc, r2=.1, n=10, pai=g)
    caixa(w, "Cruzeta", (0, 0, 7.7), (2.2, .1, .1), ferro, .004, g)
    caixa(w, "Cruzeta 2", (0, 0, 7.3), (1.8, .1, .1), ferro, .004, g)
    for dx in (-.9, -.45, .45, .9):
        cil(w, "Isolador", (dx, 0, 7.75), (dx, 0, 7.92), .035, w.m("isolador", (0.55, 0.62, 0.6), rug=.2, verniz=.5), n=8, pai=g)
    if com_trafo:
        cil(w, "Transformador", (.35, .0, 6.2), (.35, .0, 6.95), .22, w.m("trafo", (0.35, 0.4, 0.38), rug=.5, metal=.4, ruido=.4), n=16, pai=g)
        cil(w, "Transformador tampa", (.35, 0, 6.95), (.35, 0, 7.0), .24, w.m("trafo", (0.3, 0.33, 0.32), metal=.6), n=16, pai=g)
    if lampada:
        bz = 7.05
        cil(w, "Braço da luminária", (0, 0, bz), (0, -1.6 if y > 0 else 1.6, bz + .35), .03, ferro, n=6, pai=g)
        sg = -1 if y > 0 else 1
        esfera(w, "Cabeça da luminária", (0, 1.6 * sg, bz + .35), (.3, .16, .08), ferro, g, seg=8)
        esfera(w, "Lâmpada da rua", (0, 1.6 * sg, bz + .26), (.2, .1, .035), w.emis("lampada poste", (1, .78, .45), 60), g, seg=8)
        if luzes:
            luz(w, "Luz do poste", "POINT", (x, y + 1.6 * sg, bz), 1500, (1.0, .72, .42), tam=.3, dist=22)
    return g


def _varal(w, pai, loc):
    g = w.vazio(f"{w.nome}.varal", loc, pai)
    ferro = w.m("varal ferro", (0.25, 0.25, 0.27), rug=.5, metal=.8, ruido=.4)
    for dx in (-2.2, 2.2):
        cil(w, "Poste do varal", (dx, 0, 0), (dx, 0, 2.3), .04, ferro, n=8, pai=g)
        caixa(w, "Braço do varal", (dx, 0, 2.28), (.04, .5, .04), ferro, 0, g)
    for dy in (-.2, 0, .2):
        cabo(w, "Corda do varal", catenaria((-2.2, dy, 2.25), (2.2, dy, 2.25), .12, 9), .004, w.m("corda", (0.6, 0.55, 0.4)), g, n=4)
    cores = [(0.8, 0.12, 0.1), (0.1, 0.3, 0.7), (0.95, 0.85, 0.2), (0.9, 0.9, 0.9), (0.1, 0.6, 0.3), (0.85, 0.4, 0.1), (0.5, 0.2, 0.6), (0.9, 0.5, 0.6)]
    for i in range(8):
        x = -1.9 + i * .52
        sag = .12 * 4 * ((x + 2.2) / 4.4) * (1 - (x + 2.2) / 4.4)
        pivo = w.vazio(f"{w.nome}.varal.roupa{i}", (x, (-.2, 0, .2)[i % 3], 2.25 - sag), g)
        m_ = w.m(f"roupa{i}", cores[i], rug=.9, sheen=.5, ruido=.3)
        caixa(w, "Camiseta", (0, 0, -.28), (.46, .015, .52), m_, .01, pivo)
        if i % 2 == 0:
            for s in (-1, 1):
                caixa(w, "Manga", (s * .27, 0, -.1), (.16, .015, .16), m_, .01, pivo, rot=(0, s * .5, 0))
        else:
            caixa(w, "Bermuda perna", (-.1, 0, -.6), (.15, .015, .3), m_, .01, pivo)
            caixa(w, "Bermuda perna", (.1, 0, -.6), (.15, .015, .3), m_, .01, pivo)
        cil(w, "Pregador", (-.12, 0, .0), (-.12, 0, -.05), .008, w.m("pregador", (0.9, 0.7, 0.2)), n=4, pai=pivo)
    return g


def varal_balancar(raiz, f0, f1, amp=.12, passo=6):
    """Roupas do varal balançando ao vento (rotação em Y por peça) entre os quadros f0 e f1."""
    for i in range(8):
        o = bpy.data.objects.get(f"{raiz.name}.varal.roupa{i}")
        if not o:
            continue
        f = f0
        k = 0
        while f <= f1:
            _set(o, "rotation_euler", amp * math.sin(k * 1.3 + i) * (1 if k % 2 else -1), f, 1)
            _set(o, "rotation_euler", amp * .4 * math.sin(k * .9 + i), f, 0)
            f += passo
            k += 1


def _chuva(w, pai, area=70.0, altura=26.0, periodo=3.0, n_por_camada=420, semente=2):
    """Malha única de riscos de chuva; padrão se repete a cada 'periodo' metros em Z (animação em laço sem emenda)."""
    rng = random.Random(semente)
    verts, faces = [], []
    camadas = int(altura / periodo) + 1
    base = []
    for _ in range(n_por_camada):
        base.append((rng.uniform(-area / 2, area / 2), rng.uniform(-area / 2, area / 2), rng.uniform(0, periodo), rng.uniform(.6, 1.0)))
    inc = .12  # inclinação do vento em x
    for c in range(camadas):
        for (x, y, z, comp) in base:
            zz = z + c * periodo
            a = Vector((x, y, zz))
            b = Vector((x + inc * comp * 0.8, y, zz + comp * 0.8))
            e = .006
            i0 = len(verts)
            verts += [(a.x - e, a.y, a.z), (a.x + e, a.y, a.z), (b.x + e, b.y, b.z), (b.x - e, b.y, b.z)]
            faces.append((i0, i0 + 1, i0 + 2, i0 + 3))
    me = bpy.data.meshes.new("Chuva")
    me.from_pydata(verts, [], faces)
    me.update()
    mat = w.emis("chuva", (0.55, 0.7, 0.95), 0.9)
    o = w.obj("Chuva", me, (0, 0, 0), mat, pai)
    o["periodo"] = periodo
    return o


def chuva_animar(raiz, f0, f1, vel=1.0):
    """Faz a chuva cair: desloca em Z por um período inteiro a cada 3 quadros (laço perfeito), linear, de f0 a f1."""
    o = bpy.data.objects.get(f"{raiz.name}.chuva")
    if not o:
        return
    per = o["periodo"]
    passo = max(2, int(round(3 / vel)))
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    try:
        n = int((f1 - f0) // passo)
        for i in range(n + 1):
            o.location.z = -per * i
            o.keyframe_insert("location", index=2, frame=f0 + i * passo)
    finally:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = ant


def _nuvem(w, pai, z=36.0, semente=8):
    rng = random.Random(semente)
    g = w.vazio("Nuvem de tempestade", (0, 0, z), pai)
    m = w.m("nuvem", (0.07, 0.075, 0.1), rug=1.0, ruido=.6)
    for i in range(110):
        r = rng.uniform(0, 42)
        a = rng.uniform(0, 2 * PI)
        esfera(w, "Nuvem", (r * math.cos(a), r * math.sin(a), rng.uniform(-3, 4)),
               (rng.uniform(6, 11), rng.uniform(6, 11), rng.uniform(2.5, 4.5)), m, g, seg=8).visible_shadow = False
    return g


def construir_bairro(origem=(0.0, 0.0, 0.0), luzes=True, chuva=True, nuvem=True, semente=7):
    """Bairro noturno visto de cima: rua em X (y -2.5..2.5), 6 casas ao norte e 6 ao sul, postes, carros, varal, chuva.
    Árvore do raio em (6,-4,0), altura 9 m. Casa da janela do boneco: R['janela_boneco'] (pés do boneco, olhando -Y)."""
    w = W("EP15 Bairro", origem, semente)
    R = w.raiz
    rng = w.rng
    asf = w.m("asfalto molhado", (0.045, 0.047, 0.055), rug=.14, ruido=.5)
    poca = w.m("poca", (0.02, 0.025, 0.04), rug=.02)
    calc = w.f("calcada n", lambda: cb.mat_concreto("EP15 calçada noite", (0.4, 0.4, 0.38)))
    gram = w.m("grama noite", (0.02, 0.05, 0.025), rug=.95, ruido=.6)
    caixa(w, "Terreno", (0, 0, -.2), (200, 200, .4), gram, 0)
    caixa(w, "Rua", (0, 0, .005), (140, 5.0, .02), asf, 0)
    caixa(w, "Calçada norte", (0, 3.2, .06), (140, 1.4, .12), calc, 0)
    caixa(w, "Calçada sul", (0, -3.2, .06), (140, 1.4, .12), calc, 0)
    for i in range(35):
        caixa(w, "Faixa central", (-68 + i * 4, 0, .02), (2.0, .12, .004), w.m("faixa", (0.9, 0.75, 0.2), rug=.6), 0)
    for i in range(7):
        esfera(w, "Poça", (rng.uniform(-22, 22), rng.uniform(-1.8, 1.8), .02), (rng.uniform(.8, 2.2), rng.uniform(.5, 1.0), .004), poca, R, seg=10)
    # quintais gramados e casas (norte: y 6.5..12.5 ; sul: y -12.5..-6.5)
    cores = [(0.65, 0.55, 0.38), (0.45, 0.58, 0.62), (0.7, 0.42, 0.35), (0.55, 0.62, 0.42), (0.8, 0.76, 0.62), (0.48, 0.42, 0.55)]
    xs = (-20.0, -12.0, -4.0, 4.0, 12.0, 20.0)
    acesas = {0, 2, 3, 5, 6, 9, 10}
    for i, x in enumerate(xs):
        _casa_bairro(w, R, x, 9.5, 6.4 + (i % 2), 6.0, 3.4 + .4 * (i % 3), cores[i], -1, acesas, i, rng, vao=(-1.1 if i == 2 else None))
        _casa_bairro(w, R, x + (2.0 if i == 3 else 0), -9.5, 6.4 + ((i + 1) % 2), 6.0, 3.3 + .4 * ((i + 2) % 3), cores[(i + 2) % 6], 1, acesas, i + 6, rng)
    # casa do boneco: casa 2 (x=-4) tem vão aberto em x local -1.1 -> mundo x=-5.1, fachada em y=6.5
    R["janela_boneco"] = (origem[0] - 5.1, origem[1] + 7.3, .11)
    # postes (calçada norte e sul alternando)
    for i, (px, py_, tr) in enumerate(((-24, 3.0, False), (-8, -3.0, False), (8, 3.0, True), (24, -3.0, False), (-40, 3.0, False), (40, -3.0, False))):
        _poste(w, R, px, py_, tr, True, luzes and abs(px) < 30)
    # fios entre postes
    for z, dy in ((7.9, -.9), (7.9, -.45), (7.9, .45), (7.9, .9)):
        pass
    pontos = [(-24, 3.0), (-8, -3.0), (8, 3.0), (24, -3.0)]
    fio = w.m("fio rua", (0.02, 0.02, 0.02), rug=.4)
    for (ax, ay), (bx, by) in zip(pontos[:-1], pontos[1:]):
        for dx, dz in ((-.9, 7.92), (-.45, 7.92), (.45, 7.92), (.9, 7.92), (-.7, 7.52), (.7, 7.52)):
            cabo(w, "Fio", catenaria((ax + dx, ay, dz), (bx + dx, by, dz), .9, 10), .012, fio, n=4)
    # ligações aos postes com a casa (ramais)
    for hx in (-4.0, 4.0, 12.0):
        cabo(w, "Ramal", catenaria((hx, 3.0, 7.0), (hx, 6.5, 3.8), .3, 6), .008, fio, n=4)
    # carros
    for (cx, cy, rz, cor) in ((-14, -1.35, 0, (0.7, 0.1, 0.08)), (-3, -1.4, 0, (0.15, 0.2, 0.45)), (13, -1.35, 0, (0.8, 0.8, 0.82)),
                              (-18, 1.4, PI, (0.1, 0.1, 0.12)), (3, 1.35, PI, (0.75, 0.55, 0.1)), (20, 1.4, PI, (0.1, 0.4, 0.25))):
        _carro(w, R, (cx, cy, 0.0), rz, cor)
    # árvore do raio + árvores de rua + arbustos
    _arvore_grande(w, R, ARVORE_BAIRRO, 9.0, 3)
    for tx, ty in ((-16, -4.1), (-1, -4.1), (16, -4.1), (-10, 4.2), (2, 4.2), (18, 4.3), (-24, 4.2)):
        _arvore_pequena(w, R, (tx, ty, 0), 4.0 + rng.uniform(0, 1.5), int(tx * 3 + 11))
    # varal no quintal da casa sul 7 (x=-12 -> ajustamos): perto de (-12,-5.2)
    _varal(w, R, (-9.5, -5.2, 0.0))
    # cercas vivas
    fol = w.f("folha noite0", lambda: cb.mat_folhas("EP15 folha noite 0", (0.03, 0.14, 0.05), (0.08, 0.26, 0.09)))
    for x in (-18.0, -6.0, 8.0, 17.0):
        for k in range(5):
            esfera(w, "Arbusto", (x + k * .55, -5.0 - (k % 2) * .2, .45), (.4, .4, .45), fol, R, seg=8)
    if chuva:
        _chuva(w, R, 70.0, 26.0, 3.0, 300)
    if nuvem:
        _nuvem(w, R, 38.0)
    if luzes:
        sol = luz(w, "Lua (luz de fundo azul)", "SUN", (0, 0, 30), 0.3, (0.45, 0.58, 1.0))
        sol.rotation_euler = (math.radians(25), math.radians(15), math.radians(35))
    R["arvore"] = ARVORE_BAIRRO
    return R


# ======================================================================= tudo junto + teste
def construir_tudo():
    """Sala + corredor + garagem (mesma cena, posições do contrato). O bairro (origem (0,0,0)) sobrepõe a sala:
    construa-o em cena própria com construir_bairro()."""
    return {"sala": construir_sala(), "corredor": construir_corredor(), "garagem": construir_garagem()}


def _camera(loc, alvo, lente=22.0):
    cam = bpy.data.cameras.new("cam")
    cam.lens = lente
    cam.clip_end = 400
    o = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    return o


def _teste(saida, quais):
    for q in quais:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        configurar(rascunho=True)
        if q.startswith("sala"):
            ambiente("tarde")
            sala = construir_sala()
            if q == "sala":
                _camera((0.4, -3.9, 1.35), (0.4, 2.0, 1.05), 22)
            elif q == "sala_perto":
                gato_acordar(sala, 1.0)
                _camera((.2, -.9, 1.15), (.5, 2.0, .75), 32)
            else:
                _camera((-1.6, -3.0, 1.1), (-2.0, 1.8, .6), 34)
        elif q == "corredor":
            ambiente("tarde")
            c = construir_corredor()
            _camera((-10.0, -2.6, 1.5), (-10.0, 2.2, 1.35), 26)
        elif q == "quadro":
            ambiente("tarde")
            c = construir_corredor()
            quadro_abrir(c, 1.0)
            _camera((-10.0, -.4, 1.5), (-10.0, 2.2, 1.45), 30)
        elif q.startswith("garagem"):
            ambiente("tarde")
            construir_garagem()
            if q == "garagem":
                _camera((8.5, -3.7, 1.45), (8.5, 1.5, 1.0), 18)
            else:
                _camera((11.2, -2.4, 1.3), (11.0, 1.5, .9), 26)
        elif q == "bairro":
            ambiente("noite")
            construir_bairro()
            _camera((-6.0, -22.0, 30.0), (3.0, 0.0, 0.0), 26)
        elif q == "bairro_janela":
            ambiente("noite")
            construir_bairro()
            _camera((-5.1, -4.0, 1.9), (-5.1, 8.0, 1.5), 28)
        bpy.context.scene.render.filepath = os.path.join(saida, f"cenario_{q}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    _pasta = args[0] if args else os.path.join(_AQUI, "build", "teste_base")
    _quais = args[1].split(",") if len(args) > 1 else ["sala", "garagem", "bairro"]
    os.makedirs(_pasta, exist_ok=True)
    _teste(_pasta, _quais)
