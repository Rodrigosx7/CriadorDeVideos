"""Casa brasileira térrea para o EP004 do Na Prática (Blender 5.x, bpy, só código).

Uso dentro de um script do Blender:
    import sys; sys.path.insert(0, r"<projeto>/ferramentas")
    import casa_brasileira as cb
    c = cb.construir_casa()                 # empty raiz "Casa" (+ céu, sol, grama, rua)
    cb.configurar_render(bpy.context.scene, rascunho=True)
    cb.explodir_telhado(c, 1.0, frame=48)   # telhado + madeiramento sobem unidos
    cb.afastar_parede_lateral(c, 1.0, frame=48)
    cb.separar_revestimento(c, 1.0, frame=48)
    cb.abrir_forro_frente(c, 1.0, frame=48) # extra: forro da sala/cozinha sobe (revela os cômodos)
    cb.explodir_tudo(c, 1.0, frame=48)      # as quatro de uma vez

Medidas e eixos seguem build/contrato_mundo.md (metros, z para cima, fachada olha para -y,
+x é a direita de quem olha a fachada). Todas as peças são objetos "Casa.<nome>" com a
propriedade personalizada "peca"; use cb.peca(c, "telhado").
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

PRE = "Casa"

# ---------------------------------------------------------------- medidas (contrato)
X0, X1, Y0, Y1 = -5.0, 5.0, -4.0, 6.0
EXT, INT = 0.15, 0.12
Z_FORRO, Z_LAJE = 2.70, 2.80
Z_SOLO = -0.30                  # chão externo (quintal, calçada, jardim)
Z_BASE_CAIXA = 3.10             # topo da base elevada da caixa
ZC, KT, Y_CUM, BEIRAL = 5.62, 0.53, 1.0, 0.50   # plano das telhas: z = ZC - KT*|y - Y_CUM|
TH = math.atan(KT)
CT, ST = math.cos(TH), math.sin(TH)
ALT_TELHADO = 3.5               # quanto o telhado sobe na vista explodida
AFASTA_PAREDE = 2.5
AFASTA_FAIXA = 0.8
ALT_FORRO_FRENTE = 2.2
SOL_AZ, SOL_EL = -28.0, 36.0    # graus: sol vem de +x, um pouco de -y (ilumina fachada e lateral direita)

M = {}                          # materiais criados


def _rot(x=0.0, y=0.0, z=0.0):
    return Euler((x, y, z)).to_matrix().to_4x4()


def _mul(c, k):
    return tuple(min(1.0, v * k) for v in c)


# ---------------------------------------------------------------- nós de material
class G:
    """Atalhos para montar árvores de nós: cada método devolve um socket de saída."""

    def __init__(self, nt):
        self.nt = nt

    def _v(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
            return
        dv = sock.default_value
        if hasattr(dv, "__len__"):
            v = tuple(v) if hasattr(v, "__len__") else (v,) * len(dv)
            n = len(dv)
            v = (v + (1.0,) * n)[:n]
        sock.default_value = v

    def nodo(self, tipo, ins=None, **props):
        n = self.nt.nodes.new(tipo)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (ins or {}).items():
            self._v(n.inputs[k], v)
        return n

    def coord(self, nome="Object"):
        return self.nodo("ShaderNodeTexCoord").outputs[nome]

    def uv(self, nome="UVMap"):
        return self.nodo("ShaderNodeUVMap", uv_map=nome).outputs["UV"]

    def sep(self, vec):
        n = self.nodo("ShaderNodeSeparateXYZ", {"Vector": vec})
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def comb(self, x, y, z):
        return self.nodo("ShaderNodeCombineXYZ", {"X": x, "Y": y, "Z": z}).outputs[0]

    def noise(self, vec, esc, det=3.0, rug=0.5, dist=0.0):
        return self.nodo("ShaderNodeTexNoise", {"Vector": vec, "Scale": esc, "Detail": det, "Roughness": rug,
                                                 "Distortion": dist}, noise_dimensions="3D").outputs["Fac"]

    def voro(self, vec, esc, rand=1.0, saida="Distance", **kw):
        return self.nodo("ShaderNodeTexVoronoi", {"Vector": vec, "Scale": esc, "Randomness": rand},
                         **kw).outputs[saida]

    def branco(self, vec):
        return self.nodo("ShaderNodeTexWhiteNoise", {"Vector": vec}, noise_dimensions="3D").outputs["Value"]

    def math(self, op, a, b=None, clamp=False):
        n = self.nodo("ShaderNodeMath", operation=op, use_clamp=clamp)
        self._v(n.inputs[0], a)
        if b is not None:
            self._v(n.inputs[1], b)
        return n.outputs[0]

    def mapr(self, v, a0, a1, b0=0.0, b1=1.0, clamp=True):
        n = self.nodo("ShaderNodeMapRange", {"Value": v, "From Min": a0, "From Max": a1, "To Min": b0,
                                              "To Max": b1}, clamp=clamp)
        return n.outputs[0]

    def mix(self, fac, a, b):
        n = self.nodo("ShaderNodeMix", data_type="RGBA")
        self._v(n.inputs[0], fac)
        self._v(n.inputs[6], a)
        self._v(n.inputs[7], b)
        return n.outputs[2]

    def mult(self, a, b):
        n = self.nodo("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        n.inputs[0].default_value = 1.0
        self._v(n.inputs[6], a)
        self._v(n.inputs[7], b)
        return n.outputs[2]

    def rampa(self, fac, paradas):
        n = self.nodo("ShaderNodeValToRGB", {"Fac": fac})
        el = n.color_ramp.elements
        while len(el) < len(paradas):
            el.new(0.5)
        for e, (p, c) in zip(el, paradas):
            e.position = p
            e.color = (*c[:3], 1.0)
        return n.outputs["Color"]

    def bump(self, h, forca=0.3, dist=0.01):
        return self.nodo("ShaderNodeBump", {"Height": h, "Strength": forca, "Distance": dist}).outputs["Normal"]

    def tijolo(self, vec, c1, c2, rejunte, larg, alt, fr=0.012, off=0.5, suave=0.1):
        n = self.nodo("ShaderNodeTexBrick", {"Vector": vec, "Color1": c1, "Color2": c2, "Mortar": rejunte,
                                              "Scale": 1.0, "Mortar Size": fr, "Mortar Smooth": suave,
                                              "Bias": 0.0, "Brick Width": larg, "Row Height": alt},
                      offset=off, offset_frequency=2, squash=1.0, squash_frequency=2)
        return n.outputs["Color"], n.outputs["Fac"]


def _nm(nome):
    m = bpy.data.materials.new(f"{PRE}.{nome}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    return m, G(m.node_tree), b


def _p(g, b, **kw):
    mapa = {"cor": "Base Color", "rug": "Roughness", "metal": "Metallic", "normal": "Normal",
            "spec": "Specular IOR Level", "verniz": "Coat Weight", "verniz_rug": "Coat Roughness",
            "sheen": "Sheen Weight", "sheen_rug": "Sheen Roughness", "transm": "Transmission Weight",
            "alfa": "Alpha", "emis": "Emission Color", "emis_f": "Emission Strength", "ior": "IOR",
            "sss": "Subsurface Weight", "sss_raio": "Subsurface Radius", "aniso": "Anisotropic",
            "fino": "Thin Wall"}
    for k, v in kw.items():
        g._v(b.inputs[mapa[k]], v)


# ---------------------------------------------------------------- materiais procedurais
def mat_pintura(nome, cor, z_base=0.0, barra=None, barra_h=0.9, sujo=0.6, esc=1.0):
    """Reboco pintado: manchas, escorridos, sujeira e lascas junto ao rodapé (z relativo a z_base)."""
    m, g, b = _nm(nome)
    pos = g.coord("Object")
    x, y, z = g.sep(pos)
    n_big = g.noise(pos, 0.9 * esc, 4, 0.6)
    n_mid = g.noise(pos, 5.0, 4, 0.55)
    n_fin = g.noise(pos, 220.0, 2, 0.7)
    fio = g.noise(g.comb(g.math("MULTIPLY", x, 4.0), g.math("MULTIPLY", y, 4.0), g.math("MULTIPLY", z, 0.45)),
                  3.0, 3, 0.6)
    c = g.mix(g.mapr(n_big, 0.3, 0.7, 0.0, 1.0), cor, _mul(cor, 0.84))
    c = g.mix(g.mapr(n_mid, 0.42, 0.66, 0.0, 0.3), c, _mul(cor, 0.7))
    c = g.mix(g.mapr(fio, 0.55, 0.78, 0.0, 0.22), c, (0.33, 0.30, 0.25))
    zr = g.math("SUBTRACT", z, z_base)
    zj = g.math("ADD", zr, g.math("MULTIPLY", g.math("SUBTRACT", n_mid, 0.5), 0.3))
    if barra:
        mb = g.math("LESS_THAN", g.math("ADD", zr, g.math("MULTIPLY", g.math("SUBTRACT", n_fin, 0.5), 0.02)),
                    barra_h)
        c = g.mix(mb, c, barra)
    mask = g.mapr(zj, 0.04, 0.62, 1.0, 0.0)
    c = g.mix(g.math("MULTIPLY", mask, sujo), c, (0.27, 0.22, 0.17))
    lasca = g.math("MULTIPLY", g.mapr(g.noise(pos, 34.0, 3, 0.62), 0.56, 0.61, 0.0, 1.0),
                   g.mapr(zj, 0.03, 0.42, 1.0, 0.0))
    c = g.mix(lasca, c, (0.55, 0.52, 0.47))
    h = g.math("SUBTRACT", n_fin, g.math("MULTIPLY", lasca, 0.7))
    _p(g, b, cor=c, rug=g.mapr(n_mid, 0.3, 0.7, 0.78, 0.95), normal=g.bump(h, 0.35, 0.02), spec=0.35)
    return m


def mat_reboco_corte():
    m, g, b = _nm("RebocoCorte")
    pos = g.coord("Object")
    n = g.noise(pos, 60.0, 4, 0.6)
    _p(g, b, cor=g.mix(g.mapr(n, 0.3, 0.7), (0.60, 0.57, 0.52), (0.46, 0.43, 0.39)), rug=0.95,
       normal=g.bump(n, 0.6, 0.01), spec=0.2)
    return m


def mat_tijolo():
    """Tijolo cerâmico visto nas faces de corte, projeção triplanar pelo normal de objeto."""
    m, g, b = _nm("Tijolo")
    pos = g.coord("Object")
    nor = g.coord("Normal")
    x, y, z = g.sep(pos)
    nx, ny, nz = g.sep(nor)
    t_c1, t_c2, rej = (0.58, 0.22, 0.12, 1), (0.44, 0.15, 0.085, 1), (0.60, 0.58, 0.54, 1)
    cyz, fyz = g.tijolo(g.comb(y, z, 0.0), t_c1, t_c2, rej, 0.19, 0.095)
    cxz, fxz = g.tijolo(g.comb(x, z, 0.0), t_c1, t_c2, rej, 0.19, 0.095)
    cxy, fxy = g.tijolo(g.comb(x, y, 0.0), t_c1, t_c2, rej, 0.19, 0.095)
    wx = g.math("POWER", g.math("ABSOLUTE", nx), 6.0)
    wy = g.math("POWER", g.math("ABSOLUTE", ny), 6.0)
    wz = g.math("POWER", g.math("ABSOLUTE", nz), 6.0)
    s1 = g.math("ADD", wx, g.math("ADD", wy, 1e-4))
    f1 = g.math("DIVIDE", wy, s1)
    c1 = g.mix(f1, cyz, cxz)
    f2 = g.math("DIVIDE", wz, g.math("ADD", s1, wz))
    c = g.mix(f2, c1, cxy)
    fmort = g.mix(f1, fyz, fxz)  # só para o relevo
    n = g.noise(pos, 90.0, 3, 0.6)
    c = g.mix(g.mapr(n, 0.35, 0.65, 0.0, 0.35), c, (0.30, 0.10, 0.06))
    _p(g, b, cor=c, rug=0.92, normal=g.bump(g.math("ADD", n, 0.0), 0.5, 0.01), spec=0.25)
    return m


def mat_telha():
    """Telha cerâmica colonial: cor variada por telha (UV), poeira, líquen e brilho irregular."""
    m, g, b = _nm("Telha")
    uv = g.uv("UVMap")
    u, s, _ = g.sep(uv)
    pos = g.coord("Object")
    iu = g.math("FLOOR", g.math("DIVIDE", u, 0.1897))
    P = (5.5 / CT) / 19.0
    ir = g.math("FLOOR", g.math("DIVIDE", s, P))
    r1 = g.branco(g.comb(iu, ir, 0.0))
    r2 = g.branco(g.comb(g.math("ADD", iu, 17.0), g.math("ADD", ir, 3.0), 1.0))
    c = g.mix(r1, (0.50, 0.15, 0.07), (0.74, 0.29, 0.13))
    c = g.mix(g.mapr(r2, 0.5, 1.0, 0.0, 0.5), c, (0.33, 0.12, 0.07))
    n1 = g.noise(pos, 2.2, 5, 0.6)
    c = g.mix(g.mapr(n1, 0.5, 0.72, 0.0, 0.55), c, (0.46, 0.33, 0.25))
    n2 = g.noise(pos, 8.0, 4, 0.6)
    c = g.mix(g.mapr(n2, 0.60, 0.74, 0.0, 0.7), c, (0.20, 0.23, 0.13))
    t = g.math("FRACT", g.math("DIVIDE", s, P))
    c = g.mult(c, g.mapr(t, 0.0, 0.12, 0.55, 1.0))
    fin = g.noise(pos, 140.0, 3, 0.65)
    _p(g, b, cor=c, rug=g.mapr(g.noise(pos, 6.0, 3, 0.5), 0.3, 0.7, 0.5, 0.82), spec=0.45,
       normal=g.bump(fin, 0.4, 0.01))
    return m


def mat_madeira(nome, cor, cor2, rug=0.6, verniz=0.0, esc=14.0):
    m, g, b = _nm(nome)
    pos = g.coord("Object")
    x, y, z = g.sep(pos)
    gr = g.nodo("ShaderNodeTexWave", {"Vector": pos, "Scale": esc, "Distortion": 6.0, "Detail": 3.0,
                                       "Detail Scale": 2.0, "Detail Roughness": 0.6},
                wave_type="BANDS", bands_direction="X", wave_profile="SIN").outputs["Fac"]
    fib = g.noise(g.comb(g.math("MULTIPLY", x, 30.0), g.math("MULTIPLY", y, 30.0), g.math("MULTIPLY", z, 1.5)),
                  8.0, 4, 0.6)
    c = g.mix(g.mapr(gr, 0.2, 0.8), cor, cor2)
    c = g.mix(g.mapr(fib, 0.4, 0.7, 0.0, 0.25), c, _mul(cor2, 0.6))
    _p(g, b, cor=c, rug=rug, verniz=verniz, verniz_rug=0.25, spec=0.4,
       normal=g.bump(g.math("ADD", gr, fib), 0.15, 0.01))
    return m


def mat_piso(nome, c1, c2, rejunte, lado, rug=0.3, rodar=0.0, sujo=0.15):
    m, g, b = _nm(nome)
    pos = g.coord("Object")
    x, y, z = g.sep(pos)
    cor, fac = g.tijolo(g.comb(x, y, 0.0), (*c1, 1), (*c2, 1), (*rejunte, 1), lado, lado, fr=0.022,
                        off=0.0, suave=0.05)
    n = g.noise(pos, 3.0, 4, 0.6)
    cor = g.mix(g.mapr(n, 0.4, 0.7, 0.0, sujo), cor, (0.3, 0.26, 0.2))
    fin = g.noise(pos, 120.0, 2, 0.6)
    _p(g, b, cor=cor, rug=g.mapr(fac, 0.0, 1.0, 0.95, rug), spec=0.5, normal=g.bump(g.math("ADD", fac, fin), 0.25, 0.01))
    return m


def mat_concreto(nome="Concreto", cor=(0.42, 0.41, 0.39), manchas=0.5, esc=1.5):
    m, g, b = _nm(nome)
    pos = g.coord("Object")
    n = g.noise(pos, esc, 5, 0.6)
    n2 = g.noise(pos, 40.0, 4, 0.65)
    c = g.mix(g.mapr(n, 0.35, 0.65), cor, _mul(cor, 0.72))
    c = g.mix(g.mapr(g.noise(pos, 0.7, 3, 0.5), 0.5, 0.8, 0.0, manchas), c, (0.2, 0.2, 0.18))
    _p(g, b, cor=c, rug=0.93, normal=g.bump(n2, 0.15, 0.01), spec=0.2)
    return m


def mat_grama():
    m, g, b = _nm("Grama")
    pos = g.coord("Object")
    x, y, z = g.sep(pos)
    n = g.noise(pos, 0.5, 4, 0.6)
    n2 = g.noise(pos, 6.0, 4, 0.6)
    c = g.mix(g.mapr(n, 0.35, 0.65), (0.10, 0.27, 0.05), (0.26, 0.34, 0.07))
    c = g.mix(g.mapr(g.noise(pos, 0.25, 3, 0.5), 0.58, 0.75, 0.0, 0.8), c, (0.28, 0.19, 0.10))
    c = g.mix(g.mapr(n2, 0.4, 0.7, 0.0, 0.3), c, (0.05, 0.14, 0.03))
    _p(g, b, cor=c, rug=0.95, normal=g.bump(g.noise(pos, 90.0, 3, 0.7), 0.6, 0.02), spec=0.15)
    return m


def mat_folhas(nome, c1, c2):
    """Folhas/grama modeladas: escurece perto da base (z local do objeto) e varia por posição."""
    m, g, b = _nm(nome)
    pos = g.coord("Object")
    n = g.noise(pos, 3.0, 3, 0.5)
    c = g.mix(g.mapr(n, 0.3, 0.7), c1, c2)
    _p(g, b, cor=c, rug=0.7, sss=0.15, spec=0.3)
    return m


def mat_metal(nome, cor, rug=0.45, metal=1.0, ferrugem=0.0, z_base=0.0, aniso=0.0, gasto=0.0):
    m, g, b = _nm(nome)
    pos = g.coord("Object")
    x, y, z = g.sep(pos)
    n = g.noise(pos, 8.0, 4, 0.6)
    n2 = g.noise(pos, 110.0, 3, 0.7)
    c = g.mix(g.mapr(n, 0.35, 0.65, 0.0, 0.25), cor, _mul(cor, 0.7))
    if ferrugem:
        zj = g.math("ADD", g.math("SUBTRACT", z, z_base), g.math("MULTIPLY", g.math("SUBTRACT", n, 0.5), 0.3))
        mk = g.math("MULTIPLY", g.mapr(zj, 0.0, 0.5, 1.0, 0.0), g.mapr(g.noise(pos, 14.0, 4, 0.6), 0.45, 0.65))
        c = g.mix(g.math("MULTIPLY", mk, ferrugem), c, (0.30, 0.13, 0.05))
    if gasto:
        c = g.mix(g.mapr(g.noise(pos, 22.0, 3, 0.6), 0.6, 0.75, 0.0, gasto), c, (0.55, 0.55, 0.55))
    _p(g, b, cor=c, rug=g.mapr(n2, 0.3, 0.7, rug * 0.8, rug * 1.4), metal=metal, spec=0.5, aniso=aniso,
       normal=g.bump(n2, 0.12, 0.005))
    return m


def mat_vidro(nome="Vidro", fosco=0.0, tom=(0.85, 0.95, 0.92)):
    m, g, b = _nm(nome)
    _p(g, b, cor=tom, rug=0.02 + fosco, transm=1.0, ior=1.45, fino=True, spec=0.6)
    try:
        m.use_transparent_shadow = True
    except Exception:
        pass
    return m


def mat_tecido(nome, cor, cor2=None, sheen=0.5, trama=260.0, bump=0.35):
    m, g, b = _nm(nome)
    pos = g.coord("Object")
    n = g.noise(pos, 6.0, 4, 0.55)
    c = g.mix(g.mapr(n, 0.3, 0.7), cor, cor2 or _mul(cor, 0.82))
    w1 = g.nodo("ShaderNodeTexWave", {"Vector": pos, "Scale": trama, "Distortion": 0.8},
                wave_type="BANDS", bands_direction="X").outputs["Fac"]
    w2 = g.nodo("ShaderNodeTexWave", {"Vector": pos, "Scale": trama, "Distortion": 0.8},
                wave_type="BANDS", bands_direction="Y").outputs["Fac"]
    w3 = g.nodo("ShaderNodeTexWave", {"Vector": pos, "Scale": trama, "Distortion": 0.8},
                wave_type="BANDS", bands_direction="Z").outputs["Fac"]
    h = g.math("ADD", w1, g.math("ADD", w2, w3))
    _p(g, b, cor=c, rug=0.9, sheen=sheen, sheen_rug=0.5, normal=g.bump(h, bump, 0.003), spec=0.2)
    return m


def mat_xadrez(nome, c1, c2, esc=14.0):
    """Pano de prato xadrez (coordenadas locais x,z do objeto)."""
    m, g, b = _nm(nome)
    pos = g.coord("Object")
    x, y, z = g.sep(pos)
    ch = g.nodo("ShaderNodeTexChecker", {"Vector": g.comb(x, z, 0.0), "Color1": (*c1, 1), "Color2": (*c2, 1),
                                           "Scale": esc}).outputs["Color"]
    n = g.noise(pos, 300.0, 2, 0.7)
    _p(g, b, cor=g.mult(ch, g.mix(0.6, (1, 1, 1), (0.92, 0.9, 0.9))), rug=0.95, sheen=0.4, normal=g.bump(n, 0.3, 0.002))
    return m


def mat_granito():
    m, g, b = _nm("Granito")
    pos = g.coord("Object")
    v = g.voro(pos, 160.0, 1.0)
    n = g.noise(pos, 5.0, 3, 0.5)
    c = g.mix(g.mapr(v, 0.0, 0.25), (0.62, 0.60, 0.58), (0.09, 0.09, 0.10))
    c = g.mix(g.mapr(g.voro(pos, 50.0, 1.0), 0.0, 0.18, 1.0, 0.0), c, (0.35, 0.32, 0.30))
    c = g.mult(c, g.mix(g.mapr(n, 0.3, 0.7), (1, 1, 1), (0.8, 0.8, 0.8)))
    _p(g, b, cor=c, rug=0.18, verniz=0.5, verniz_rug=0.1, spec=0.6)
    return m


def mat_asfalto():
    m, g, b = _nm("Asfalto")
    pos = g.coord("Object")
    n = g.noise(pos, 1.5, 4, 0.6)
    f = g.noise(pos, 260.0, 2, 0.7)
    v = g.voro(pos, 0.7, 1.0, "Distance", feature="DISTANCE_TO_EDGE")
    c = g.mix(g.mapr(n, 0.3, 0.7), (0.07, 0.07, 0.075), (0.15, 0.15, 0.15))
    c = g.mix(g.mapr(f, 0.5, 0.8, 0.0, 0.35), c, (0.3, 0.3, 0.3))
    _p(g, b, cor=c, rug=0.9, normal=g.bump(f, 0.8, 0.01), spec=0.3)
    return m


def mat_simples(nome, cor, rug=0.6, metal=0.0, spec=0.5, verniz=0.0, sheen=0.0, ruido=0.0):
    m, g, b = _nm(nome)
    if ruido:
        pos = g.coord("Object")
        n = g.noise(pos, 5.0, 4, 0.55)
        cor = g.mix(g.mapr(n, 0.3, 0.7, 0.0, ruido), cor, _mul(cor, 0.72))
    _p(g, b, cor=cor, rug=rug, metal=metal, spec=spec, verniz=verniz, sheen=sheen)
    return m


def _materiais():
    M.clear()
    M["tijolo"] = mat_tijolo()
    M["reboco"] = mat_reboco_corte()
    # pinturas (exterior com barra mais escura junto ao chão)
    M["p_ext"] = mat_pintura("PintExt", (0.80, 0.69, 0.47), z_base=Z_SOLO, barra=(0.55, 0.43, 0.30), barra_h=0.55, sujo=0.7)
    M["p_sala"] = mat_pintura("PintSala", (0.80, 0.72, 0.60), sujo=0.45)
    M["p_coz"] = mat_pintura("PintCoz", (0.60, 0.72, 0.58), sujo=0.5)
    M["p_cor"] = mat_pintura("PintCor", (0.88, 0.86, 0.80), sujo=0.5)
    M["p_ban"] = mat_pintura("PintBan", (0.78, 0.82, 0.84), sujo=0.35)
    M["p_qua"] = mat_pintura("PintQuarto", (0.66, 0.74, 0.83), sujo=0.4)
    M["p_muro"] = mat_pintura("PintMuro", (0.46, 0.64, 0.68), z_base=Z_SOLO, barra=(0.30, 0.42, 0.45), barra_h=0.45, sujo=0.95)
    M["p_muro_i"] = mat_pintura("PintMuroInt", (0.80, 0.78, 0.70), z_base=Z_SOLO, sujo=0.9)
    M["teto"] = mat_pintura("Teto", (0.92, 0.91, 0.88), z_base=-5.0, sujo=0.0)
    M["concreto"] = mat_concreto()
    M["concreto_corte"] = mat_concreto("ConcretoCorte", (0.50, 0.49, 0.46), 0.3, 6.0)
    M["telha"] = mat_telha()
    M["madeira"] = mat_madeira("MadeiraBruta", (0.42, 0.27, 0.15), (0.30, 0.18, 0.09), rug=0.8)
    M["madeira_v"] = mat_madeira("MadeiraVerniz", (0.52, 0.31, 0.15), (0.36, 0.20, 0.09), rug=0.4, verniz=0.7)
    M["porta"] = mat_madeira("PortaMadeira", (0.55, 0.33, 0.16), (0.40, 0.22, 0.10), rug=0.45, verniz=0.6, esc=22.0)
    M["madeira_clara"] = mat_madeira("MadeiraClara", (0.72, 0.55, 0.36), (0.58, 0.40, 0.24), rug=0.55, verniz=0.4)
    M["piso_sala"] = mat_piso("PisoSala", (0.66, 0.63, 0.58), (0.58, 0.55, 0.50), (0.45, 0.43, 0.40), 0.6, rug=0.2)
    M["piso_coz"] = mat_piso("PisoCoz", (0.78, 0.76, 0.70), (0.70, 0.68, 0.62), (0.5, 0.48, 0.45), 0.45, rug=0.25)
    M["piso_var"] = mat_piso("PisoVaranda", (0.58, 0.24, 0.13), (0.45, 0.17, 0.09), (0.5, 0.47, 0.42), 0.30, rug=0.55, sujo=0.3)
    M["piso_qua"] = mat_piso("PisoQuarto", (0.58, 0.50, 0.42), (0.52, 0.44, 0.36), (0.45, 0.42, 0.38), 0.45, rug=0.3)
    M["contrapiso"] = mat_concreto("Contrapiso", (0.50, 0.49, 0.46), 0.3, 2.0)
    M["rodape"] = mat_simples("Rodape", (0.74, 0.72, 0.68), 0.5, ruido=0.3)
    M["grama"] = mat_grama()
    M["tufo"] = mat_folhas("Tufo", (0.10, 0.26, 0.04), (0.30, 0.38, 0.08))
    M["folha"] = mat_folhas("Folha", (0.05, 0.22, 0.04), (0.12, 0.32, 0.06))
    M["folha_clara"] = mat_folhas("FolhaClara", (0.14, 0.34, 0.06), (0.26, 0.42, 0.08))
    M["asfalto"] = mat_asfalto()
    M["calcada"] = mat_concreto("Calcada", (0.55, 0.53, 0.50), 0.6, 1.2)
    M["metal_pint"] = mat_metal("PortaoFerro", (0.07, 0.17, 0.12), rug=0.4, metal=0.35, ferrugem=0.9, z_base=0.0, gasto=0.4)
    M["metal_pint2"] = mat_metal("FerroPreto", (0.04, 0.04, 0.045), rug=0.45, metal=0.5, ferrugem=0.4, z_base=0.0, gasto=0.3)
    M["aluminio"] = mat_metal("Aluminio", (0.78, 0.78, 0.80), rug=0.35, metal=1.0, aniso=0.3)
    M["aluminio_b"] = mat_simples("AluminioBranco", (0.82, 0.82, 0.80), 0.4, metal=0.5)
    M["inox"] = mat_metal("Inox", (0.72, 0.73, 0.75), rug=0.28, metal=1.0, aniso=0.6)
    M["zinco"] = mat_metal("Calha", (0.62, 0.64, 0.66), rug=0.45, metal=1.0, gasto=0.35)
    M["cromo"] = mat_metal("Cromo", (0.88, 0.88, 0.9), rug=0.1, metal=1.0)
    M["latao"] = mat_metal("Latao", (0.72, 0.52, 0.2), rug=0.3, metal=1.0)
    M["vidro"] = mat_vidro()
    M["vidro_fosco"] = mat_vidro("VidroFosco", fosco=0.45, tom=(0.9, 0.95, 0.93))
    M["granito"] = mat_granito()
    M["tecido_sofa"] = mat_tecido("TecidoSofa", (0.30, 0.38, 0.46), (0.25, 0.32, 0.40))
    M["almofada"] = mat_tecido("Almofada", (0.72, 0.42, 0.20), (0.62, 0.33, 0.14), trama=380.0)
    M["almofada2"] = mat_tecido("Almofada2", (0.78, 0.74, 0.62), (0.70, 0.66, 0.55), trama=380.0)
    M["cortina"] = mat_tecido("Cortina", (0.86, 0.80, 0.68), (0.80, 0.74, 0.62), sheen=0.7, trama=160.0, bump=0.2)
    M["colcha"] = mat_tecido("Colcha", (0.70, 0.30, 0.28), (0.62, 0.24, 0.22), trama=300.0)
    M["tapete"] = mat_tecido("Tapete", (0.58, 0.50, 0.38), (0.45, 0.38, 0.28), trama=90.0, bump=0.6)
    M["pano_prato"] = mat_xadrez("PanoPrato", (0.70, 0.06, 0.06), (0.92, 0.90, 0.86))
    M["pano_fogao"] = mat_xadrez("PanoFogao", (0.12, 0.30, 0.55), (0.92, 0.90, 0.86), esc=10.0)
    M["pano_varal2"] = mat_tecido("Toalha", (0.85, 0.85, 0.80), sheen=0.6, trama=70.0, bump=0.5)
    M["branco"] = mat_simples("EsmalteBranco", (0.88, 0.88, 0.86), 0.3, spec=0.5, ruido=0.1)
    M["armario"] = mat_simples("Armario", (0.80, 0.78, 0.72), 0.35, spec=0.5, ruido=0.12)
    M["preto"] = mat_simples("Preto", (0.02, 0.02, 0.022), 0.4, spec=0.5)
    M["cinza"] = mat_simples("Cinza", (0.35, 0.36, 0.38), 0.5, metal=0.3)
    M["terracota"] = mat_simples("Terracota", (0.55, 0.22, 0.11), 0.85, ruido=0.5)
    M["terra"] = mat_simples("Terra", (0.10, 0.06, 0.035), 0.95, ruido=0.4)
    M["plastico"] = mat_simples("PlasticoBranco", (0.82, 0.82, 0.80), 0.45)
    M["livro1"] = mat_simples("Livro1", (0.55, 0.12, 0.10), 0.6)
    M["livro2"] = mat_simples("Livro2", (0.12, 0.25, 0.45), 0.6)
    M["livro3"] = mat_simples("Livro3", (0.80, 0.72, 0.30), 0.6)
    M["livro4"] = mat_simples("Livro4", (0.15, 0.40, 0.25), 0.6)
    M["colchao"] = mat_tecido("Colchao", (0.84, 0.84, 0.88), sheen=0.3, trama=200.0)
    M["tronco"] = mat_madeira("Tronco", (0.30, 0.22, 0.14), (0.20, 0.14, 0.09), rug=0.9, esc=6.0)
    M["corda"] = mat_simples("Corda", (0.82, 0.80, 0.72), 0.8)
    M["pregador"] = mat_simples("Pregador", (0.75, 0.55, 0.30), 0.6)
    M["tanque"] = mat_concreto("Tanque", (0.62, 0.62, 0.60), 0.7, 3.0)
    M["bloco"] = mat_concreto("Bloco", (0.56, 0.55, 0.52), 0.4, 8.0)
    M["amarelo"] = mat_simples("Capacho", (0.35, 0.28, 0.18), 0.95, ruido=0.4)
    return M


# ---------------------------------------------------------------- malha utilitária
class Malha:
    """Acumula caixas/cilindros/esferas/polígonos num bmesh e vira UM objeto (com materiais por face)."""

    def __init__(self, nome, mats=()):
        self.nome = nome
        self.bm = bmesh.new()
        self.mats = list(mats)
        self.base = Matrix.Identity(4)

    def ms(self, m):
        if isinstance(m, int):
            return m
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _aplica(self, verts, mat):
        faces = set(f for v in verts for f in v.link_faces)
        for f in faces:
            sel = mat
            if isinstance(mat, tuple):
                f.normal_update()
                n = f.normal
                a = max(range(3), key=lambda i: abs(n[i]))
                sel = mat[2 * a + (1 if n[a] > 0 else 0)]
            f.material_index = self.ms(sel)

    def caixa(self, p0, p1, mat=0):
        c = (Vector(p0) + Vector(p1)) / 2
        d = (abs(p1[0] - p0[0]), abs(p1[1] - p0[1]), abs(p1[2] - p0[2]))
        mx = self.base @ Matrix.Translation(c) @ Matrix.Diagonal((max(d[0], 1e-5), max(d[1], 1e-5), max(d[2], 1e-5), 1))
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mx)
        self._aplica(r["verts"], mat)

    def caixa_c(self, c, d, mat=0, rot=None):
        mx = self.base @ Matrix.Translation(c) @ (rot if rot is not None else Matrix.Identity(4)) @ \
            Matrix.Diagonal((max(d[0], 1e-5), max(d[1], 1e-5), max(d[2], 1e-5), 1))
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mx)
        self._aplica(r["verts"], mat)

    def viga(self, p0, p1, a, b, mat=0):
        """Barra de seção a (largura) x b (altura) entre dois pontos."""
        p0, p1 = Vector(p0), Vector(p1)
        d = p1 - p0
        L = d.length
        if L < 1e-6:
            return
        up = "X" if abs(d.normalized().z) > 0.99 else "Z"
        rot = d.to_track_quat("Y", up).to_matrix().to_4x4()
        self.caixa_c((p0 + p1) / 2, (a, L, b), mat, rot)

    def cil(self, c, r, h, eixo="z", mat=0, seg=24, r2=None, tapa=True):
        rot = {"z": Matrix.Identity(4), "x": _rot(0, math.pi / 2, 0), "y": _rot(-math.pi / 2, 0, 0)}[eixo]
        mx = self.base @ Matrix.Translation(c) @ rot
        r_ = bmesh.ops.create_cone(self.bm, cap_ends=tapa, cap_tris=False, segments=seg, radius1=r,
                                   radius2=(r if r2 is None else r2), depth=h, matrix=mx, calc_uvs=False)
        self._aplica(r_["verts"], mat)

    def esfera(self, c, r, esc=(1, 1, 1), mat=0, seg=16):
        mx = self.base @ Matrix.Translation(c) @ Matrix.Diagonal((*esc, 1))
        r_ = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=max(6, seg // 2), radius=r, matrix=mx,
                                       calc_uvs=False)
        self._aplica(r_["verts"], mat)

    def poli(self, pts, mat=0, suave=False):
        vs = [self.bm.verts.new(self.base @ Vector(p)) for p in pts]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        f.material_index = self.ms(mat)
        f.smooth = suave
        return f

    def grade(self, nu, nv, fpos, mat=0, suave=True, cobre_dupla=False):
        """Grade (nu x nv) de pontos fpos(i,j)->(x,y,z); quads com normal por regra da mão direita."""
        vs = [[self.bm.verts.new(self.base @ Vector(fpos(i, j))) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv):
                try:
                    f = self.bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
                    f.material_index = self.ms(mat)
                    f.smooth = suave
                except ValueError:
                    pass
        return vs

    def obj(self, pai=None, suave=False, bevel=0.0, bsegs=2, ang=0.6, solid=0.0, sub=0, origem=None):
        me = bpy.data.meshes.new(f"{PRE}.{self.nome}")
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        if origem is not None:
            me.transform(Matrix.Translation(-Vector(origem)))
        if suave:
            for p in me.polygons:
                p.use_smooth = True
        o = bpy.data.objects.new(f"{PRE}.{self.nome}", me)
        bpy.context.collection.objects.link(o)
        if origem is not None:
            o.location = origem
        if solid:
            md = o.modifiers.new("solid", "SOLIDIFY")
            md.thickness = solid
            md.offset = -1.0
        if bevel:
            mb = o.modifiers.new("bevel", "BEVEL")
            mb.width = bevel
            mb.segments = bsegs
            mb.limit_method = "ANGLE"
            mb.angle_limit = ang
        if sub:
            ms = o.modifiers.new("sub", "SUBSURF")
            ms.levels = ms.render_levels = sub
        o["peca"] = self.nome
        if pai is not None:
            o.parent = pai
        return o


def grupo(nome, pai=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(f"{PRE}.{nome}", None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.5
    e.location = loc
    bpy.context.collection.objects.link(e)
    e["peca"] = nome
    if pai is not None:
        e.parent = pai
    return e


def peca(c, nome):
    """Devolve a peça (objeto/empty) pelo nome curto, ex.: peca(c, 'telhado')."""
    return bpy.data.objects.get(f"{c.name}.{nome}") or bpy.data.objects.get(f"{PRE}.{nome}")


# ---------------------------------------------------------------- paredes com camadas
def _seg_parede(mal, eixo, s0, s1, f0, f1, z0, z1, a0, a1, fim0, fim1, esp):
    """Um trecho de parede: núcleo de tijolo + reboco nos dois lados. Slots: 0 tijolo, 1 pint(-), 2 pint(+), 3 reboco."""
    def mats_core():
        t = [0, 0, 0, 0, 0, 0]
        return tuple(t)

    def face_fim(i_a0, i_a1, padrao):
        r = [padrao] * 2
        if s0 == a0 and fim0 is not None:
            r[0] = fim0
        if s1 == a1 and fim1 is not None:
            r[1] = fim1
        return r

    if eixo == "x":
        # espessura em y; faces: (-x,+x,-y,+y,-z,+z)
        fe = face_fim(0, 1, None)
        core = (fe[0] if fe[0] is not None else 0, fe[1] if fe[1] is not None else 0, 0, 0, 0, 0)
        neg = (fe[0] if fe[0] is not None else 3, fe[1] if fe[1] is not None else 3, 1, 3, 3, 3)
        pos = (fe[0] if fe[0] is not None else 3, fe[1] if fe[1] is not None else 3, 3, 2, 3, 3)
        mal.caixa((s0, f0 + esp, z0), (s1, f1 - esp, z1), core)
        mal.caixa((s0, f0, z0), (s1, f0 + esp, z1), neg)
        mal.caixa((s0, f1 - esp, z0), (s1, f1, z1), pos)
    else:
        fe = face_fim(0, 1, None)
        core = (0, 0, fe[0] if fe[0] is not None else 0, fe[1] if fe[1] is not None else 0, 0, 0)
        neg = (1, 3, fe[0] if fe[0] is not None else 3, fe[1] if fe[1] is not None else 3, 3, 3)
        pos = (3, 2, fe[0] if fe[0] is not None else 3, fe[1] if fe[1] is not None else 3, 3, 3)
        mal.caixa((f0 + esp, s0, z0), (f1 - esp, s1, z1), core)
        mal.caixa((f0, s0, z0), (f0 + esp, s1, z1), neg)
        mal.caixa((f1 - esp, s0, z0), (f1, s1, z1), pos)


def parede(nome, eixo, a0, a1, f0, f1, z0, z1, abertura, m_neg, m_pos, pai, fim0=None, fim1=None, esp=0.02):
    """eixo 'x': parede ao longo de x, espessura em y [f0,f1]; eixo 'y': ao longo de y, espessura em x.
    abertura: lista (b0, b1, zb0, zb1). fim0/fim1: slot (1/2) para pintar a face de topo do início/fim."""
    mal = Malha(nome, [M["tijolo"], m_neg, m_pos, M["reboco"]])
    segs = []
    cur = a0
    for (b0, b1, zb0, zb1) in sorted(abertura):
        if b0 > cur:
            segs.append((cur, b0, z0, z1))
        if zb0 > z0:
            segs.append((b0, b1, z0, zb0))
        if zb1 < z1:
            segs.append((b0, b1, zb1, z1))
        cur = b1
    if cur < a1:
        segs.append((cur, a1, z0, z1))
    for (s0, s1, zz0, zz1) in segs:
        _seg_parede(mal, eixo, s0, s1, f0, f1, zz0, zz1, a0, a1, fim0, fim1, esp)
    return mal.obj(pai)


def rodape(nome, eixo, a0, a1, f0, f1, abertura, pai, lado):
    """Rodapé fino junto à parede (lado=-1: face f0, +1: face f1)."""
    mal = Malha(nome, [M["rodape"]])
    cur = a0
    segs = []
    for (b0, b1, zb0, zb1) in sorted(abertura):
        if zb0 > 0.05:
            continue
        if b0 > cur:
            segs.append((cur, b0))
        cur = b1
    if cur < a1:
        segs.append((cur, a1))
    t = 0.012
    for (s0, s1) in segs:
        if eixo == "x":
            y = f0 - t if lado < 0 else f1
            mal.caixa((s0, y, 0.0), (s1, y + t, 0.09), 0)
        else:
            x = f0 - t if lado < 0 else f1
            mal.caixa((x, s0, 0.0), (x + t, s1, 0.09), 0)
    if not segs:
        mal.bm.free()
        return None
    return mal.obj(pai, bevel=0.003)


# ---------------------------------------------------------------- esquadrias
def _basemx(cx, cy, cz, saida):
    """Quadro local da esquadria: x ao longo da parede, +y para FORA, z para cima."""
    rz = {"-y": math.pi, "+x": -math.pi / 2, "-x": math.pi / 2, "+y": 0.0}[saida]
    return Matrix.Translation((cx, cy, cz)) @ _rot(0, 0, rz)


def janela_correr(nome, saida, cx, cy, cz, larg, alt, esp_parede, pai, cortina=False):
    """Janela de correr de alumínio com vidro; esp_parede = espessura da parede."""
    mal = Malha(nome, [M["aluminio_b"], M["vidro"], M["granito"]])
    mal.base = _basemx(cx, cy, cz, saida)
    t = 0.045
    d = 0.05
    y0 = esp_parede / 2 - d - 0.02
    hw, hh = larg / 2, alt / 2
    mal.caixa((-hw, y0, -hh), (hw, y0 + d, -hh + t), 0)
    mal.caixa((-hw, y0, hh - t), (hw, y0 + d, hh), 0)
    mal.caixa((-hw, y0, -hh), (-hw + t, y0 + d, hh), 0)
    mal.caixa((hw - t, y0, -hh), (hw, y0 + d, hh), 0)
    mal.caixa((-0.02, y0 - 0.005, -hh), (0.02, y0 + d + 0.01, hh), 0)
    for k, (a, b) in enumerate(((-hw + t, 0.0), (0.0, hw - t))):
        yy = y0 + 0.012 + 0.018 * k
        mal.caixa((a, yy, -hh + t), (b, yy + 0.012, hh - t), 1)
        mal.caixa((a, yy - 0.003, -hh + t), (b, yy + 0.015, -hh + t + 0.03), 0)
        mal.caixa((a, yy - 0.003, hh - t - 0.03), (b, yy + 0.015, hh - t), 0)
    mal.caixa((-hw - 0.05, esp_parede / 2 - 0.01, -hh - 0.025), (hw + 0.05, esp_parede / 2 + 0.06, -hh + 0.008), 2)
    mal.caixa((-hw - 0.03, -esp_parede / 2 - 0.02, -hh - 0.01), (hw + 0.03, -esp_parede / 2 + 0.01, -hh + 0.01), 2)
    return mal.obj(pai, bevel=0.003)


def porta_batente(nome, saida, cx, cy, larg, alt, esp_parede, pai, mat=None):
    """Batente (aduela) e guarnição de madeira em volta de um vão de porta."""
    mal = Malha(nome, [mat or M["madeira"]])
    mal.base = _basemx(cx, cy, 0.0, saida)
    hw = larg / 2
    for sy in (-1, 1):
        yb = sy * esp_parede / 2
        a, b = (yb - 0.012, yb + 0.012)
        mal.caixa((-hw - 0.07, a, 0.0), (-hw, b, alt + 0.07), 0)
        mal.caixa((hw, a, 0.0), (hw + 0.07, b, alt + 0.07), 0)
        mal.caixa((-hw - 0.07, a, alt), (hw + 0.07, b, alt + 0.07), 0)
    mal.caixa((-hw, -esp_parede / 2, alt - 0.02), (hw, esp_parede / 2, alt), 0)
    mal.caixa((-hw, -esp_parede / 2, 0.0), (-hw + 0.02, esp_parede / 2, alt), 0)
    mal.caixa((hw - 0.02, -esp_parede / 2, 0.0), (hw, esp_parede / 2, alt), 0)
    return mal.obj(pai, bevel=0.004)


def folha_porta(nome, larg, alt, pai, mat, pivo, ang_z=0.0, esp=0.04, painel=True, macaneta="dir"):
    """Folha de porta com almas/painéis e maçaneta; pivô na dobradiça (origem do objeto)."""
    mal = Malha(nome, [mat, M["latao"]])
    # local: dobradiça em x=0, porta se estende em +x, y é a espessura, z altura
    mal.caixa((0.0, -esp / 2, 0.0), (larg, esp / 2, alt), 0)
    if painel:
        for (a, b, z0, z1) in ((0.12, larg - 0.12, 0.15, 0.95), (0.12, larg - 0.12, 1.1, alt - 0.15)):
            mal.caixa((a, -esp / 2 - 0.006, z0), (b, esp / 2 + 0.006, z1), 0)
            mal.caixa((a + 0.02, -esp / 2 - 0.012, z0 + 0.02), (b - 0.02, esp / 2 + 0.012, z1 - 0.02), 0)
    mx = larg - 0.07 if macaneta == "dir" else 0.07
    for sy in (-1, 1):
        mal.cil((mx, sy * (esp / 2 + 0.03), 1.0), 0.012, 0.06, "y", 1, 12)
        mal.caixa((mx - 0.07 * (1 if macaneta == "dir" else -1), sy * (esp / 2 + 0.05) - 0.008, 0.99),
                  (mx, sy * (esp / 2 + 0.05) + 0.008, 1.01), 1)
    o = mal.obj(pai, bevel=0.004)
    o.location = pivo
    o.rotation_euler = (0, 0, ang_z)
    return o


# ---------------------------------------------------------------- laje, base da caixa
def _laje(raiz, g_frente):
    X_CORTE = 1.06
    ov = 0.04
    mats = [M["teto"], M["concreto"], M["p_ext"], M["concreto_corte"]]
    fixa = Malha("laje", mats)
    # (-x,+x,-y,+y,-z,+z)
    fixa.caixa((X_CORTE, Y0 - ov, Z_FORRO), (X1 + ov, Y1 + ov, Z_LAJE), (3, 2, 2, 2, 0, 1))
    o1 = fixa.obj(raiz)
    fr = Malha("forro_frente", mats)
    fr.caixa((X0 - ov, Y0 - ov, Z_FORRO), (X_CORTE, Y1 + ov, Z_LAJE), (2, 3, 2, 2, 0, 1))
    o2 = fr.obj(g_frente)
    return o1, o2


def _base_caixa(raiz):
    g = grupo("base_caixa", raiz)
    m = Malha("base_caixa_estrutura", [M["bloco"], M["madeira"], M["madeira_clara"]])
    xs = (2.95, 4.45)
    for x in (2.95, 4.30):
        m.caixa((x, 2.65, Z_LAJE), (x + 0.15, 4.15, 3.00), 0)
    for y in (2.72, 3.40, 4.08):
        m.caixa((xs[0] - 0.04, y - 0.05, 3.00), (xs[1] + 0.04, y + 0.05, 3.04), 1)
    n = 10
    for i in range(n):
        y0 = 2.65 + i * (1.50 / n)
        m.caixa((xs[0], y0 + 0.004, 3.04), (xs[1], y0 + 1.50 / n - 0.004, Z_BASE_CAIXA), 2)
    # calços de argamassa nos cantos
    m.caixa((2.90, 2.60, Z_LAJE), (3.12, 2.82, 2.83), 0)
    m.obj(g, bevel=0.006)
    return g


# ---------------------------------------------------------------- telhado
def _malha_telhas(lado, g):
    """Telhas coloniais (capa e canal) em fileiras sobrepostas, geometria real, UV em metros."""
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    ye = (Y0 - BEIRAL) if lado < 0 else (Y1 + BEIRAL)
    ze = ZC - KT * (Y_CUM - (Y0 - BEIRAL))
    L = (Y_CUM - (Y0 - BEIRAL)) / CT
    NR = 19
    P = L / NR
    ts = (0.0, 0.06, 0.40, 0.75)
    hs = (0.0, 0.034, 0.020, 0.010)
    sl = []
    for r in range(NR):
        for t, h in zip(ts, hs):
            sl.append(((r + t) * P, h))
    sl.append((L, 0.0))
    NX = 58
    xa, xb = -5.5, 5.5
    PU = (xb - xa) / NX
    ul = []
    for i in range(NX):
        for k in range(8):
            ul.append((xa + (i + k / 8.0) * PU, 0.021 * math.cos(2 * math.pi * k / 8.0)))
    ul.append((xb, 0.021))
    sgn = -1.0 if lado < 0 else 1.0
    vs = []
    uvmap = {}
    for (s, ha) in sl:
        fila = []
        for (x, w) in ul:
            h = ha + w
            y = ye + (s * CT if lado < 0 else -s * CT) + (-ST * h if lado < 0 else ST * h) * 1.0
            z = ze + s * ST + CT * h
            v = bm.verts.new((x, y, z))
            fila.append(v)
            uvmap[v] = (x - xa, s)
        vs.append(fila)
    for i in range(len(sl) - 1):
        for j in range(len(ul) - 1):
            quad = (vs[i][j], vs[i][j + 1], vs[i + 1][j + 1], vs[i + 1][j])
            if lado > 0:
                quad = quad[::-1]
            f = bm.faces.new(quad)
            f.smooth = True
            for lp in f.loops:
                lp[uvl].uv = uvmap[lp.vert]
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.75:
            e.smooth = False
    me = bpy.data.meshes.new(f"{PRE}.telhas_{'frente' if lado < 0 else 'fundo'}")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M["telha"])
    o = bpy.data.objects.new(f"{PRE}.telhas_{'frente' if lado < 0 else 'fundo'}", me)
    bpy.context.collection.objects.link(o)
    sd = o.modifiers.new("solid", "SOLIDIFY")
    sd.thickness = 0.03
    sd.offset = -1.0
    o["peca"] = "telhas"
    o.parent = g
    return o


def _cumeeira(g):
    bm = bmesh.new()
    R = 0.16
    cz = ZC - 0.045
    n_ang = 18
    xs = []
    ncap = 28
    L = 11.2
    for i in range(ncap):
        for t, k in ((0.0, 1.0), (0.04, 1.14), (0.5, 1.07), (0.96, 1.0)):
            xs.append((-L / 2 + (i + t) * (L / ncap), k))
    xs.append((L / 2, 1.0))
    ring = []
    for (x, k) in xs:
        r = []
        for a in range(n_ang + 1):
            psi = math.radians(-106 + 212 * a / n_ang)
            rr = R * (0.96 + 0.04 * k) * (1.0 + 0.0)
            r.append(bm.verts.new((x, Y_CUM + rr * math.sin(psi) * k, cz + rr * math.cos(psi) * k)))
        ring.append(r)
    for i in range(len(xs) - 1):
        for a in range(n_ang):
            f = bm.faces.new((ring[i][a], ring[i + 1][a], ring[i + 1][a + 1], ring[i][a + 1]))
            f.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(f"{PRE}.cumeeira")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(M["telha"])
    o = bpy.data.objects.new(f"{PRE}.cumeeira", me)
    bpy.context.collection.objects.link(o)
    sd = o.modifiers.new("solid", "SOLIDIFY")
    sd.thickness = 0.025
    sd.offset = -1.0
    o["peca"] = "cumeeira"
    o.parent = g
    return o


def _calha(g):
    ycal, zcal, r = Y0 - BEIRAL - 0.035, ZC - KT * (Y_CUM - (Y0 - BEIRAL)) - 0.145, 0.07
    mal = Malha("calha", [M["zinco"]])
    x0, x1 = -5.35, 5.35
    n = 14

    def f(i, j):
        ang = math.pi * (j / n)
        return (x0 + (x1 - x0) * i, ycal + r * math.cos(ang) * 1.0, zcal - r * math.sin(ang) + r * 0.0)

    mal.grade(1, n, f, 0, True)
    o = mal.obj(g, solid=0.004)
    # suportes e tabeira
    ms = Malha("tabeira_calha", [M["madeira"], M["zinco"]])
    ze = ZC - KT * (Y_CUM - (Y0 - BEIRAL))
    ms.caixa((-5.5, Y0 - BEIRAL + 0.0, ze - 0.19), (5.5, Y0 - BEIRAL + 0.035, ze - 0.03), 0)
    x = -5.1
    while x <= 5.2:
        ms.viga((x, ycal + r + 0.01, zcal + 0.01), (x, ycal - r - 0.01, zcal + 0.01), 0.012, 0.004, 1)
        ms.viga((x, ycal + r * 0.5, zcal - r - 0.006), (x, Y0 - BEIRAL + 0.035, zcal + 0.06), 0.012, 0.004, 1)
        x += 0.75
    ms.obj(g, bevel=0.003)
    return o


def _madeiramento(g):
    mad = M["madeira"]
    m = Malha("madeiramento", [mad])
    # caibros ao longo das águas, ripas, terças, cumeeira e tesouras
    for lado in (-1, 1):
        for i in range(-12, 13):
            x = i * 0.44
            y_e = Y0 - BEIRAL
            y_r = Y_CUM
            ze = ZC - KT * (Y_CUM - y_e)
            yy0 = y_e if lado < 0 else Y1 + BEIRAL
            pe = Vector((x, yy0, ze - 0.10 * CT))
            pr = Vector((x, Y_CUM, ZC - 0.10))
            m.viga(pe + Vector((0, 0.02 * lado, -0.03)), pr + Vector((0, 0, -0.03)), 0.045, 0.06, 0)
        L = 5.5 / CT
        P = L / 19
        for r_ in range(1, 20):
            s = r_ * P - 0.03
            yy = (Y0 - BEIRAL) + s * CT if lado < 0 else (Y1 + BEIRAL) - s * CT
            zz = (ZC - KT * (Y_CUM - (Y0 - BEIRAL))) + s * ST - 0.065
            m.caixa((-5.5, yy - 0.02, zz - 0.015), (5.5, yy + 0.02, zz + 0.015), 0)
    for yy in (-3.95, -1.3, Y_CUM, 3.3, 5.95):
        zp = ZC - KT * abs(yy - Y_CUM) - 0.19
        m.caixa((-5.3, yy - 0.04, zp - 0.05), (5.3, yy + 0.04, zp + 0.05), 0)
    m.caixa((-5.4, Y_CUM - 0.04, ZC - 0.33), (5.4, Y_CUM + 0.04, ZC - 0.14), 0)
    for xt in (-4.65, -2.5, -0.3, 1.9, 4.65):
        zc0 = Z_LAJE + 0.10
        m.caixa((xt - 0.03, Y0, Z_LAJE + 0.02), (xt + 0.03, Y1, zc0), 0)
        for lado in (-1, 1):
            ya = Y0 if lado < 0 else Y1
            m.viga((xt, ya, zc0), (xt, Y_CUM, ZC - 0.23), 0.06, 0.12, 0)
        m.viga((xt, Y_CUM, zc0), (xt, Y_CUM, ZC - 0.23), 0.06, 0.10, 0)
        for ya in (-2.3, 4.3):
            m.viga((xt, Y_CUM, ZC - 1.0), (xt, ya, zc0), 0.05, 0.09, 0)
    m.obj(g, bevel=0.004)


def _oitoes(g):
    for sx, nome in ((1, "oitao_dir"), (-1, "oitao_esq")):
        mal = Malha(nome, [M["p_ext"], M["reboco"]])
        xa, xb = (4.86, 4.98) if sx > 0 else (-4.98, -4.86)
        zr = lambda y: ZC - KT * abs(y - Y_CUM) - 0.13
        pts = [(Y0, Z_LAJE), (Y1, Z_LAJE), (Y1, zr(Y1)), (Y_CUM, zr(Y_CUM)), (Y0, zr(Y0))]
        mal.base = Matrix.Identity(4)
        for (xx, nrm) in ((xa, -1), (xb, 1)):
            poly = [(xx, y, z) for (y, z) in pts]
            if nrm < 0:
                poly = poly[::-1]
            mal.poli(poly, 0)
        ring = [(y, z) for (y, z) in pts]
        for i in range(len(ring)):
            (y1, z1), (y2, z2) = ring[i], ring[(i + 1) % len(ring)]
            quad = [(xa, y1, z1), (xb, y1, z1), (xb, y2, z2), (xa, y2, z2)]
            if sx > 0:
                quad = quad[::-1]
            mal.poli(quad, 1)
        mal.obj(g)


def _telhado(raiz):
    g = grupo("telhado", raiz)
    _malha_telhas(-1, g)
    _malha_telhas(1, g)
    _cumeeira(g)
    _madeiramento(g)
    _calha(g)
    _oitoes(g)
    return g


# ---------------------------------------------------------------- estrutura (paredes, pisos, esquadrias)
def _estrutura(raiz, g_pdir, g_faixa):
    zs, zi = Z_SOLO, -0.15
    ext, sala, coz, cor, ban, qua = M["p_ext"], M["p_sala"], M["p_coz"], M["p_cor"], M["p_ban"], M["p_qua"]
    S = Z_FORRO
    ab_front = [(-0.55, 0.35, 0.0, 2.15), (-3.9, -2.3, 0.95, 2.15), (3.3, 4.3, 0.95, 2.15)]
    parede("parede_frente", "x", X0, X1, Y0, Y0 + EXT, zs, S, ab_front, ext, sala, raiz, fim0=1, fim1=1)
    parede("parede_esq_sala", "y", Y0 + EXT, 2.20, X0, X0 + EXT, zs, S, [(-2.5, -1.0, 0.95, 2.15)], ext, sala, raiz)
    parede("parede_esq_coz", "y", 2.20, Y1 - EXT, X0, X0 + EXT, zs, S, [(3.6, 4.8, 0.95, 2.15)], ext, coz, raiz)
    parede("parede_fundo_coz", "x", X0, 1.12, Y1 - EXT, Y1, zs, S, [], coz, ext, raiz, fim0=2)
    parede("parede_fundo_cor", "x", 1.12, 2.60, Y1 - EXT, Y1, zs, S, [], cor, ext, raiz)
    parede("parede_fundo_ban", "x", 2.60, 4.85, Y1 - EXT, Y1, zs, S, [(3.0, 3.95, 0.0, S)], ban, ext, raiz)
    # faixa hidráulica (alvenaria + reboco), sobe/desce junto do revestimento
    parede("faixa_alvenaria", "x", 3.0, 3.95, Y1 - EXT, Y1, 0.0, S, [], ban, ext, g_faixa)
    parede("parede_dir_fixa", "y", Y0 + EXT, 2.40, 4.85, X1, zs, S, [], qua, ext, raiz)
    parede("parede_dir_movel", "y", 2.40, Y1, 4.85, X1, zs, S, [(3.8, 4.4, 1.6, 2.2)], ban, ext, g_pdir, fim1=2)
    # internas
    pi = dict(esp=0.015)
    parede("int_x1_sala", "y", Y0 + EXT, 2.20, 1.0, 1.12, zi, S, [(-1.4, -0.4, 0.0, 2.1)], sala, cor, raiz, **pi)
    parede("int_x1_coz", "y", 2.20, Y1 - EXT, 1.0, 1.12, zi, S, [(3.0, 3.9, 0.0, 2.1)], coz, cor, raiz, **pi)
    parede("int_y1", "x", X0 + EXT, 1.0, 2.20, 2.32, zi, S, [(-0.9, 0.0, 0.0, 2.1)], sala, coz, raiz, **pi)
    parede("int_x2", "y", Y0 + EXT, Y1 - EXT, 2.48, 2.60, zi, S, [(0.62, 2.28, 0.0, S)], cor, qua, raiz, **pi)
    parede("int_y2", "x", 2.60, 4.85, 2.28, 2.40, zi, S, [(2.75, 3.55, 0.0, 2.1)], cor, ban, raiz, **pi)
    parede("int_y3", "x", 2.60, 4.85, 0.50, 0.62, zi, S, [(3.5, 4.3, 0.0, 2.1)], qua, cor, raiz, **pi)
    # rodapés (lado de dentro de cada cômodo)
    rodape("rodape_sala_f", "x", X0 + EXT, 1.0, Y0 + EXT, Y0 + EXT, [(-0.55, 0.35, 0, 2.15)], raiz, 1)
    rodape("rodape_sala_e", "y", Y0 + EXT, 2.20, X0 + EXT, X0 + EXT, [], raiz, 1)
    rodape("rodape_coz_e", "y", 2.32, Y1 - EXT, X0 + EXT, X0 + EXT, [], raiz, 1)
    rodape("rodape_coz_fundo", "x", X0 + EXT, 1.0, Y1 - EXT, Y1 - EXT, [], raiz, -1)
    # pisos
    pisos = [("piso_sala", (X0 + EXT, Y0 + EXT, zi), (1.0, 2.20, 0.0), "piso_sala"),
             ("piso_coz", (X0 + EXT, 2.32, zi), (1.0, Y1 - EXT, 0.0), "piso_coz"),
             ("piso_cor", (1.12, Y0 + EXT, zi), (2.48, Y1 - EXT, 0.0), "piso_sala"),
             ("piso_qua", (2.60, Y0 + EXT, zi), (X1 - EXT, 0.50, 0.0), "piso_qua"),
             ("piso_hall", (2.60, 0.62, zi), (X1 - EXT, 2.28, 0.0), "piso_sala"),
             ("subpiso_banheiro", (2.60, 2.40, zi), (X1 - EXT, Y1 - EXT, -0.03), "contrapiso")]
    for nome, a, b, mt in pisos:
        mal = Malha(nome, [M[mt], M["bloco"]])
        mal.caixa(a, b, (1, 1, 1, 1, 1, 0))
        mal.obj(raiz)
    # soleiras / frestas sob as passagens
    mal = Malha("fundacao", [M["concreto"]])
    mal.caixa((X0 + EXT, Y0 + EXT, zs), (X1 - EXT, Y1 - EXT, zi - 0.001), 0)
    mal.obj(raiz)
    # esquadrias
    janela_correr("janela_sala_f", "-y", -3.1, Y0 + EXT / 2, 1.55, 1.6, 1.2, EXT, raiz)
    janela_correr("janela_quarto_f", "-y", 3.8, Y0 + EXT / 2, 1.55, 1.0, 1.2, EXT, raiz)
    janela_correr("janela_sala_e", "-x", X0 + EXT / 2, -1.75, 1.55, 1.5, 1.2, EXT, raiz)
    janela_correr("janela_coz_e", "-x", X0 + EXT / 2, 4.2, 1.55, 1.2, 1.2, EXT, raiz)
    porta_batente("batente_entrada", "-y", -0.10, Y0 + EXT / 2, 0.90, 2.15, EXT, raiz)
    folha_porta("porta_entrada", 0.86, 2.12, raiz, M["porta"], (-0.55 + 0.02, Y0 + EXT / 2 + 0.02, 0.0), 0.0, esp=0.04)
    porta_batente("batente_banheiro", "-y", 3.15, 2.34, 0.80, 2.10, 0.12, raiz)
    folha_porta("porta_banheiro", 0.76, 2.07, raiz, M["porta"], (2.77, 2.34, 0.0), math.radians(-38), esp=0.04,
                macaneta="dir")
    janela_basculante(g_pdir)


def janela_basculante(g):
    """Janela basculante do banheiro na parede direita: centro y=4.10, z 1.60-2.20, largura 0.60."""
    mal = Malha("janela_banheiro_caixilho", [M["aluminio_b"], M["granito"]])
    mal.base = _basemx(4.925, 4.10, 1.90, "+x")
    t = 0.035
    hw, hh = 0.30, 0.30
    y0 = -0.04
    mal.caixa((-hw, y0, -hh), (hw, y0 + 0.06, -hh + t), 0)
    mal.caixa((-hw, y0, hh - t), (hw, y0 + 0.06, hh), 0)
    mal.caixa((-hw, y0, -hh), (-hw + t, y0 + 0.06, hh), 0)
    mal.caixa((hw - t, y0, -hh), (hw, y0 + 0.06, hh), 0)
    mal.caixa((-hw - 0.04, 0.06, -hh - 0.03), (hw + 0.04, 0.14, -hh + 0.01), 1)
    mal.obj(g, bevel=0.003)
    pv = Malha("janela_banheiro_vidro", [M["vidro_fosco"], M["aluminio_b"]])
    hy, hz = 0.265, 0.265
    pv.caixa((-0.004, -hy, -hz), (0.004, hy, hz), 0)
    pv.caixa((-0.01, -hy, -0.012), (0.01, hy, 0.012), 1)
    pv.caixa((-0.01, -hy, -hz), (0.01, hy, -hz + 0.02), 1)
    pv.caixa((-0.01, -hy, hz - 0.02), (0.01, hy, hz), 1)
    o = pv.obj(g)
    o.location = (4.925, 4.10, 1.90)
    janela_banheiro(None, 28.0)
    return o


def janela_banheiro(c, graus, frame=None):
    """Abre a basculante (graus em torno do eixo horizontal central; a parte de baixo vem para fora)."""
    o = bpy.data.objects.get(f"{PRE}.janela_banheiro_vidro")
    if o is None:
        return
    o.rotation_euler = (0, math.radians(graus), 0)
    if frame is not None:
        o.keyframe_insert("rotation_euler", frame=frame)


# ---------------------------------------------------------------- mobiliário
def _almofada(nome, c, rot_z, larg, esp, mat, pai, afunda=0.04, rotx=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=8, use_grid_fill=True)
    for v in bm.verts:
        nx, ny, nz = v.co.x * 2, v.co.y * 2, v.co.z * 2
        k = max(abs(nx), abs(ny))
        v.co.x = nx * larg / 2 * (1 - 0.10 * abs(nz) * k)
        v.co.y = ny * larg / 2 * (1 - 0.10 * abs(nz) * k)
        z = nz * esp / 2 * (1 - 0.55 * k ** 3)
        if nz > 0:
            z -= afunda * math.exp(-(nx * nx + ny * ny) * 5.0)
        v.co.z = z
    me = bpy.data.meshes.new(f"{PRE}.{nome}")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)
    o = bpy.data.objects.new(f"{PRE}.{nome}", me)
    bpy.context.collection.objects.link(o)
    o.location = c
    o.rotation_euler = (rotx, 0, rot_z)
    o.parent = pai
    o["peca"] = nome
    return o


def _pano(nome, c, larg, alt, mat, pai, dobras=3, amp=0.012, rot=(0, 0, 0), plano="xz"):
    """Pano pendurado: origem no topo (ponto de apoio), pende em -z, ondulado."""
    mal = Malha(nome, [mat])
    nu, nv = 14, 10

    def f(i, j):
        u = i / nu - 0.5
        v = j / nv
        w = amp * math.sin(u * math.pi * 2 * dobras + v * 2.0) * (0.4 + 0.6 * v)
        return (u * larg, w, -v * alt)

    mal.grade(nu, nv, f, 0, True)
    o = mal.obj(pai, solid=0.003)
    o.location = c
    o.rotation_euler = rot
    return o


def _sofa(raiz):
    g = grupo("sofa", raiz)
    m = Malha("sofa_corpo", [M["tecido_sofa"], M["madeira"]])
    # sofá junto à parede esquerda, voltado para +x
    x0, y0_, y1_ = -4.80, -3.0, -0.55
    m.caixa((x0, y0_, 0.10), (x0 + 0.92, y1_, 0.38), 0)
    m.caixa((x0, y0_, 0.10), (x0 + 0.24, y1_, 0.86), 0)
    m.caixa((x0, y0_, 0.10), (x0 + 0.92, y0_ + 0.20, 0.64), 0)
    m.caixa((x0, y1_ - 0.20, 0.10), (x0 + 0.92, y1_, 0.64), 0)
    for (a, b) in ((x0 + 0.05, y0_ + 0.05), (x0 + 0.87, y0_ + 0.05), (x0 + 0.05, y1_ - 0.05), (x0 + 0.87, y1_ - 0.05)):
        m.cil((a, b, 0.05), 0.025, 0.10, "z", 1, 10)
    m.obj(g, suave=True, bevel=0.035, bsegs=3)
    ys = [y0_ + 0.20, y0_ + 0.20 + (y1_ - y0_ - 0.40) / 3, y0_ + 0.20 + 2 * (y1_ - y0_ - 0.40) / 3, y1_ - 0.20]
    for k in range(3):
        dz = -0.03 if k == 1 else 0.0   # almofada do assento afundada
        m2 = Malha(f"sofa_assento{k}", [M["tecido_sofa"]])
        m2.caixa((x0 + 0.22, ys[k] + 0.005, 0.38 + dz), (x0 + 0.90, ys[k + 1] - 0.005, 0.50 + dz), 0)
        m2.obj(g, suave=True, bevel=0.03, bsegs=3)
        m3 = Malha(f"sofa_encosto{k}", [M["tecido_sofa"]])
        m3.caixa((x0 + 0.22, ys[k] + 0.005, 0.50), (x0 + 0.36, ys[k + 1] - 0.005, 0.78), 0)
        o3 = m3.obj(g, suave=True, bevel=0.03, bsegs=3)
    _almofada("almofada_sofa1", (x0 + 0.52, ys[1] + 0.35, 0.64), 0.5, 0.40, 0.14, M["almofada"], g, afunda=0.05, rotx=-0.15)
    _almofada("almofada_sofa2", (x0 + 0.48, ys[2] + 0.42, 0.58), -0.3, 0.38, 0.13, M["almofada2"], g, afunda=0.03, rotx=-0.2)
    return g


def _estante_sala(raiz):
    g = grupo("estante", raiz)
    m = Malha("estante_corpo", [M["madeira_v"], M["madeira_clara"]])
    x0, x1_, y0_, y1_ = -3.6, -1.4, 1.75, 2.20
    m.caixa((x0, y0_, 0.08), (x1_, y1_, 0.12), 0)
    m.caixa((x0, y0_, 0.08), (x0 + 0.03, y1_, 0.55), 0)
    m.caixa((x1_ - 0.03, y0_, 0.08), (x1_, y1_, 0.55), 0)
    m.caixa((x0, y0_, 0.52), (x1_, y1_, 0.55), 0)
    m.caixa((x0 + 0.70, y0_, 0.08), (x0 + 0.73, y1_, 0.55), 0)
    m.caixa((x0, y1_ - 0.02, 0.08), (x1_, y1_, 0.55), 0)
    m.caixa((x0 + 0.73, y0_ + 0.02, 0.08), (x1_ - 0.03, y0_ + 0.04, 0.52), 1)   # porta
    for xx in (x0 + 0.1, x1_ - 0.13):
        m.cil((xx, y0_ + 0.03, 0.02), 0.025, 0.06, "z", 0, 8)
    m.obj(g, bevel=0.006)
    lv = Malha("estante_livros", [M["livro1"], M["livro2"], M["livro3"], M["livro4"]])
    x = x0 + 0.06
    for k in range(14):
        w = 0.025 + 0.012 * ((k * 7) % 3)
        h = 0.22 + 0.04 * ((k * 5) % 4)
        lv.caixa((x, y0_ + 0.08, 0.12), (x + w, y1_ - 0.06, 0.12 + h), k % 4)
        x += w + 0.003
        if x > x0 + 0.62:
            break
    lv.obj(g, bevel=0.002)
    d = Malha("estante_decor", [M["terracota"], M["folha"], M["madeira_clara"], M["preto"], M["vidro"]])
    d.cil((x0 + 0.5, y0_ + 0.2, 0.55 + 0.1), 0.07, 0.2, "z", 0, 16, r2=0.1)
    for a in range(8):
        ang = a * math.pi / 4
        d.viga((x0 + 0.5, y0_ + 0.2, 0.78), (x0 + 0.5 + 0.12 * math.cos(ang), y0_ + 0.2 + 0.12 * math.sin(ang), 0.98), 0.03, 0.005, 1)
    d.caixa((x0 + 1.15, y0_ + 0.1, 0.55), (x0 + 1.75, y0_ + 0.14, 0.58), 3)   # tv/bandeja baixa
    d.caixa((x0 + 1.18, y0_ + 0.12, 0.58), (x0 + 1.72, y0_ + 0.14, 0.88), 3)
    d.obj(g, bevel=0.004)
    return g


def _cortina(raiz):
    g = grupo("cortina", raiz)
    yb = Y0 + EXT + 0.09
    mal = Malha("cortina_trilho", [M["madeira"], M["cortina"]])
    mal.cil((-3.1, yb - 0.02, 2.36), 0.012, 2.2, "x", 0, 8)
    mal.obj(g)
    for nome, xa, xb in (("cortina_e", -4.05, -3.35), ("cortina_d", -2.85, -2.15)):
        mal = Malha(nome, [M["cortina"]])
        nu, nv = 40, 14

        def f(i, j, xa=xa, xb=xb):
            u = i / nu
            v = j / nv
            aperto = 1.0 - 0.18 * math.exp(-((v - 0.45) / 0.12) ** 2)
            xm = (xa + xb) / 2
            x = xm + (u - 0.5) * (xb - xa) * aperto
            y = yb + 0.045 * math.sin(u * 2 * math.pi * 6.0) * (0.55 + 0.45 * v) + 0.01 * math.sin(v * 5)
            return (x, y, 2.34 - v * 2.05)

        mal.grade(nu, nv, f, 0, True)
        mal.obj(g, solid=0.004)
    return g


def _tapete_mesa(raiz):
    g = grupo("sala_extra", raiz)
    m = Malha("tapete_sala", [M["tapete"]])
    m.caixa((-3.8, -2.7, 0.0), (-1.6, -0.6, 0.014), 0)
    m.obj(g, bevel=0.004)
    mm = Malha("mesa_centro", [M["madeira_v"], M["vidro"]])
    mm.caixa((-3.3, -2.2, 0.30), (-2.2, -1.2, 0.34), 0)
    for (a, b) in ((-3.27, -2.17), (-2.27, -2.17), (-3.27, -1.23), (-2.27, -1.23)):
        mm.caixa((a - 0.02, b - 0.02, 0.0), (a + 0.02, b + 0.02, 0.30), 0)
    mm.obj(g, bevel=0.005)
    # revista e copo
    r = Malha("mesa_objetos", [M["livro3"], M["vidro"], M["livro1"]])
    r.caixa((-3.1, -1.9, 0.34), (-2.8, -1.65, 0.355), 0)
    r.cil((-2.5, -1.6, 0.39), 0.035, 0.09, "z", 1, 14)
    r.obj(g, bevel=0.002)
    return g


def _cozinha(raiz):
    g = grupo("cozinha_moveis", raiz)
    yf = Y1 - EXT          # parede do fundo (face interna)
    m = Malha("coz_armarios", [M["armario"], M["madeira_v"], M["preto"], M["rodape"]])
    x_a, x_b = X0 + EXT, -1.75
    m.caixa((x_a, yf - 0.60, 0.08), (x_b, yf, 0.84), 0)
    m.caixa((x_a, yf - 0.60, 0.0), (x_b, yf - 0.04, 0.08), 2)
    x = x_a + 0.30
    while x < x_b - 0.1:
        m.caixa((x - 0.003, yf - 0.612, 0.10), (x + 0.003, yf - 0.598, 0.82), 2)
        m.cil((x - 0.05, yf - 0.62, 0.72), 0.008, 0.12, "z", 3, 8)
        x += 0.60
    m.obj(g, bevel=0.006)
    # bancada de granito com recorte da cuba
    cx = -3.25
    gr = Malha("coz_bancada", [M["granito"]])
    gr.caixa((x_a, yf - 0.62, 0.84), (cx - 0.35, yf, 0.88), 0)
    gr.caixa((cx + 0.35, yf - 0.62, 0.84), (x_b, yf, 0.88), 0)
    gr.caixa((cx - 0.35, yf - 0.62, 0.84), (cx + 0.35, yf - 0.42, 0.88), 0)
    gr.caixa((cx - 0.35, yf - 0.16, 0.84), (cx + 0.35, yf, 0.88), 0)
    gr.caixa((x_a, yf - 0.02, 0.88), (x_b, yf, 1.0), 0)
    gr.obj(g, bevel=0.004)
    pia = Malha("coz_pia", [M["inox"], M["cromo"]])
    pia.caixa((cx - 0.35, yf - 0.42, 0.84), (cx + 0.35, yf - 0.40, 0.885), 0)
    pia.caixa((cx - 0.35, yf - 0.42, 0.885), (cx + 0.35, yf - 0.16, 0.89), 0)
    pia.caixa((cx - 0.30, yf - 0.40, 0.60), (cx + 0.30, yf - 0.18, 0.62), 0)
    for sx in (-1, 1):
        pia.caixa((cx + sx * 0.30 - 0.004, yf - 0.40, 0.62), (cx + sx * 0.30 + 0.004, yf - 0.18, 0.885), 0)
    pia.caixa((cx - 0.30, yf - 0.404, 0.62), (cx + 0.30, yf - 0.396, 0.885), 0)
    pia.caixa((cx - 0.30, yf - 0.184, 0.62), (cx + 0.30, yf - 0.176, 0.885), 0)
    pia.cil((cx, yf - 0.10, 0.94), 0.014, 0.12, "z", 1, 12)
    pia.viga((cx, yf - 0.10, 1.0), (cx, yf - 0.22, 1.12), 0.022, 0.022, 1)
    pia.viga((cx, yf - 0.22, 1.12), (cx, yf - 0.28, 1.04), 0.02, 0.02, 1)
    pia.obj(g, bevel=0.003)
    # escorredor com pratos
    ex = -2.35
    esc = Malha("coz_escorredor", [M["inox"], M["branco"], M["madeira_clara"], M["terracota"]])
    esc.caixa((ex - 0.30, yf - 0.50, 0.88), (ex + 0.30, yf - 0.14, 0.895), 0)
    for k in range(9):
        esc.caixa((ex - 0.30 + k * 0.075, yf - 0.50, 0.895), (ex - 0.292 + k * 0.075, yf - 0.14, 0.93), 0)
    for k in range(6):
        px = ex - 0.22 + k * 0.045
        esc.cil((px, yf - 0.32, 1.06), 0.12, 0.007, "x", 1, 20) if False else None
        esc.cil((px, yf - 0.32, 1.04), 0.125, 0.008, "x", 1, 22)
        esc.caixa((px - 0.004, yf - 0.50, 0.93), (px + 0.004, yf - 0.48, 1.12), 0)
    esc.cil((ex + 0.20, yf - 0.40, 0.96), 0.045, 0.12, "z", 2, 14, r2=0.04)
    esc.cil((ex + 0.20, yf - 0.22, 0.95), 0.04, 0.10, "z", 3, 14)
    esc.obj(g, bevel=0.002)
    # azulejo da parede da bancada
    az = Malha("coz_azulejo", [M["branco"]])
    az.caixa((x_a, yf - 0.012, 1.0), (x_b + 0.62, yf, 1.55), 0)
    az.obj(g, bevel=0.002)
    # fogão
    fx = -1.45
    fo = Malha("coz_fogao", [M["branco"], M["preto"], M["vidro"], M["inox"], M["cromo"]])
    fo.caixa((fx - 0.28, yf - 0.60, 0.04), (fx + 0.28, yf, 0.86), 0)
    fo.caixa((fx - 0.28, yf - 0.60, 0.86), (fx + 0.28, yf, 0.89), 1)
    fo.caixa((fx - 0.24, yf - 0.50, 0.12), (fx + 0.24, yf - 0.598, 0.62), 2)
    fo.caixa((fx - 0.28, yf - 0.62, 0.74), (fx + 0.28, yf - 0.60, 0.84), 0)
    for bx, by in ((-0.12, -0.15), (0.12, -0.15), (-0.12, -0.42), (0.12, -0.42)):
        fo.cil((fx + bx, yf + by, 0.895), 0.045, 0.012, "z", 3, 16)
        fo.caixa((fx + bx - 0.09, yf + by - 0.005, 0.90), (fx + bx + 0.09, yf + by + 0.005, 0.915), 1)
        fo.caixa((fx + bx - 0.005, yf + by - 0.09, 0.90), (fx + bx + 0.005, yf + by + 0.09, 0.915), 1)
    for k in range(5):
        fo.cil((fx - 0.2 + k * 0.1, yf - 0.62, 0.79), 0.016, 0.02, "y", 4, 12)
    fo.cil((fx, yf - 0.66, 0.66), 0.011, 0.44, "x", 3, 10)
    fo.viga((fx - 0.20, yf - 0.62, 0.66), (fx - 0.20, yf - 0.66, 0.66), 0.012, 0.012, 3)
    fo.viga((fx + 0.20, yf - 0.62, 0.66), (fx + 0.20, yf - 0.66, 0.66), 0.012, 0.012, 3)
    fo.obj(g, bevel=0.004)
    # pano no puxador do forno
    _pano("pano_fogao", (fx + 0.08, yf - 0.66, 0.67), 0.26, 0.42, M["pano_fogao"], g, dobras=1, amp=0.01, rot=(0, 0, 0))
    # geladeira
    gx = -0.45
    ge = Malha("coz_geladeira", [M["branco"], M["inox"]])
    ge.caixa((gx - 0.34, yf - 0.70, 0.04), (gx + 0.34, yf, 1.78), 0)
    ge.caixa((gx - 0.34, yf - 0.705, 1.12), (gx + 0.34, yf - 0.70, 1.125), 1)
    ge.caixa((gx + 0.26, yf - 0.73, 1.2), (gx + 0.29, yf - 0.70, 1.68), 1)
    ge.caixa((gx + 0.26, yf - 0.73, 0.55), (gx + 0.29, yf - 0.70, 1.05), 1)
    ge.obj(g, bevel=0.012, bsegs=3)
    # mesinha e cadeiras
    me = Malha("coz_mesa", [M["madeira_clara"], M["madeira"]])
    me.caixa((-3.6, 3.2, 0.72), (-2.4, 3.9, 0.75), 0)
    for (a, b) in ((-3.57, 3.23), (-2.43, 3.23), (-3.57, 3.87), (-2.43, 3.87)):
        me.caixa((a - 0.025, b - 0.025, 0.0), (a + 0.025, b + 0.025, 0.72), 1)
    for (cx_, cy_, dy) in ((-3.3, 2.8, 1), (-2.7, 4.3, -1)):
        me.caixa((cx_ - 0.2, cy_ - 0.2, 0.44), (cx_ + 0.2, cy_ + 0.2, 0.47), 1)
        for (a, b) in ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18)):
            me.caixa((cx_ + a - 0.015, cy_ + b - 0.015, 0.0), (cx_ + a + 0.015, cy_ + b + 0.015, 0.44), 1)
        me.caixa((cx_ - 0.2, cy_ + dy * 0.18, 0.47), (cx_ + 0.2, cy_ + dy * 0.2, 0.9), 1)
    me.obj(g, bevel=0.004)
    return g


def _quarto(raiz):
    g = grupo("quarto", raiz)
    m = Malha("cama", [M["madeira_v"], M["colchao"], M["colcha"]])
    m.caixa((3.2, -3.7, 0.0), (4.8, -3.5, 1.0), 0)
    m.caixa((3.2, -3.7, 0.12), (4.8, -1.7, 0.30), 0)
    m.caixa((3.25, -3.5, 0.30), (4.75, -1.75, 0.48), 1)
    m.caixa((3.22, -3.0, 0.30), (4.78, -1.72, 0.52), 2)
    m.obj(g, suave=True, bevel=0.02, bsegs=3)
    _almofada("travesseiro1", (3.75, -3.28, 0.56), 0.0, 0.5, 0.14, M["colchao"], g, afunda=0.03)
    _almofada("travesseiro2", (4.30, -3.28, 0.56), 0.0, 0.5, 0.14, M["colchao"], g, afunda=0.03)
    cm = Malha("comoda", [M["madeira_clara"]])
    cm.caixa((2.70, -3.6, 0.0), (3.1, -3.2, 0.6), 0)
    cm.obj(g, bevel=0.005)
    return g


# ---------------------------------------------------------------- exterior
def _planta_samambaia(nome, c, raiz, escala=1.0, n=22, seed=3):
    rnd = random.Random(seed)
    vas = Malha(nome + "_vaso", [M["terracota"], M["terra"]])
    vas.cil((c[0], c[1], c[2] + 0.17), 0.17, 0.34, "z", 0, 24, r2=0.12)
    vas.cil((c[0], c[1], c[2] + 0.35), 0.19, 0.04, "z", 0, 24)
    vas.cil((c[0], c[1], c[2] + 0.335), 0.165, 0.01, "z", 1, 24)
    vas.obj(raiz, suave=True)
    f = Malha(nome + "_folhas", [M["folha"], M["folha_clara"]])
    for i in range(n):
        ang = rnd.uniform(0, math.tau)
        comp = rnd.uniform(0.55, 0.85) * escala
        subida = rnd.uniform(0.25, 0.5)
        base = Vector((c[0], c[1], c[2] + 0.36))
        d = Vector((math.cos(ang), math.sin(ang), 0))
        pts = []
        for k in range(9):
            t = k / 8
            h = subida * 1.6 * t - 1.25 * t * t * (0.5 + subida)
            pts.append(base + d * (comp * t) + Vector((0, 0, h * comp * 0.9 + 0.05 * t)))
        for k in range(8):
            p, q = pts[k], pts[k + 1]
            f.viga(p, q, 0.006, 0.006, 0)
            t = k / 8
            larg = 0.07 * (1 - t) * escala + 0.012
            perp = Vector((-d.y, d.x, 0))
            for s in (-1, 1):
                a1 = p + perp * (s * larg) + Vector((0, 0, -0.02))
                a2 = q + perp * (s * larg * 0.85) + Vector((0, 0, -0.02))
                f.poli([p, q, a2, a1] if s > 0 else [q, p, a1, a2], 1 if k % 2 else 0, True)
    f.obj(raiz, solid=0.002)


def _cadeira(raiz, c, rz):
    m = Malha("cadeira_varanda", [M["madeira_clara"], M["tecido_sofa"]])
    m.base = Matrix.Translation(c) @ _rot(0, 0, rz)
    m.caixa((-0.22, -0.22, 0.43), (0.22, 0.22, 0.47), 0)
    for (a, b) in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
        m.caixa((a - 0.02, b - 0.02, 0.0), (a + 0.02, b + 0.02, 0.43), 0)
    for (a, b) in ((-0.2, 0.2), (0.2, 0.2)):
        m.caixa((a - 0.02, b - 0.02, 0.47), (a + 0.02, b + 0.02, 0.92), 0)
    for k in range(3):
        m.caixa((-0.22, 0.17, 0.55 + k * 0.12), (0.22, 0.21, 0.63 + k * 0.12), 0)
    m.caixa((-0.2, -0.2, 0.47), (0.2, 0.2, 0.50), 1)
    m.obj(raiz, bevel=0.004)


def _portao(raiz):
    xa, xb = 0.90, 2.50
    y = -7.5
    m = Malha("portao", [M["metal_pint"], M["metal_pint2"], M["latao"]])
    for (x0_, x1_) in ((xa + 0.02, 1.70), (1.70, xb - 0.02)):
        m.caixa((x0_, y - 0.02, 0.12), (x1_, y + 0.02, 0.18), 0)
        m.caixa((x0_, y - 0.02, 1.62), (x1_, y + 0.02, 1.68), 0)
        m.caixa((x0_, y - 0.02, 0.85), (x1_, y + 0.02, 0.89), 0)
        m.caixa((x0_, y - 0.02, 0.12), (x0_ + 0.05, y + 0.02, 1.68), 0)
        m.caixa((x1_ - 0.05, y - 0.02, 0.12), (x1_, y + 0.02, 1.68), 0)
        m.caixa((x0_ + 0.05, y - 0.012, 0.18), (x1_ - 0.05, y + 0.012, 0.85), 0)
        xx = x0_ + 0.12
        while xx < x1_ - 0.08:
            m.cil((xx, y, 1.25), 0.008, 0.76, "z", 1, 8)
            m.esfera((xx, y, 1.64), 0.015, mat=1, seg=8)
            xx += 0.10
    m.cil((1.68, y - 0.03, 1.0), 0.012, 0.18, "z", 2, 10)
    for zz in (0.3, 1.45):
        m.cil((xa, y - 0.03, zz), 0.014, 0.06, "z", 2, 10)
        m.cil((xb, y - 0.03, zz), 0.014, 0.06, "z", 2, 10)
    m.obj(raiz, bevel=0.003)
    for xx in (xa - 0.15, xb + 0.15):
        p = Malha("pilar_portao", [M["p_muro"], M["concreto"]])
        p.caixa((xx - 0.16, y - 0.16, Z_SOLO), (xx + 0.16, y + 0.16, 1.95), 0)
        p.caixa((xx - 0.21, y - 0.21, 1.95), (xx + 0.21, y + 0.21, 2.03), 1)
        p.obj(raiz, bevel=0.01)


def _tanque(raiz):
    x0, y0_ = 5.15, 0.9
    m = Malha("tanque", [M["tanque"], M["cromo"], M["branco"]])
    m.caixa((x0, y0_, 0.0), (x0 + 0.55, y0_ + 0.70, 0.85), 0)
    m.caixa((x0 + 0.05, y0_ + 0.05, 0.60), (x0 + 0.42, y0_ + 0.65, 0.85), 2)
    m.caixa((x0 + 0.42, y0_ + 0.05, 0.50), (x0 + 0.53, y0_ + 0.65, 0.95), 0)
    for k in range(7):
        m.caixa((x0 + 0.43, y0_ + 0.08 + k * 0.08, 0.95), (x0 + 0.52, y0_ + 0.10 + k * 0.08, 0.96), 2)
    m.cil((x0 + 0.20, y0_ + 0.35, 1.05), 0.012, 0.18, "z", 1, 10)
    m.viga((x0 + 0.20, y0_ + 0.35, 1.14), (x0 + 0.08, y0_ + 0.35, 1.14), 0.02, 0.02, 1)
    m.obj(raiz, bevel=0.006)
    pa = Malha("baldes_tanque", [M["plastico"], M["azul"] if "azul" in M else M["cinza"]])
    pa.cil((x0 + 0.20, y0_ + 0.9, 0.12), 0.11, 0.24, "z", 1, 18, r2=0.09)
    pa.obj(raiz, bevel=0.002)


def _varal(raiz):
    y = 7.5
    m = Malha("varal_postes", [M["metal_pint2"], M["corda"]])
    for xx in (4.4, 6.1):
        m.cil((xx, y, 0.95), 0.025, 2.5 + 0.0, "z", 0, 10)
    m.viga((4.4, y, 2.15), (6.1, y, 2.12), 0.35 * 0.0 + 0.01, 0.01, 1)
    m.viga((4.4, y, 2.05), (6.1, y, 2.02), 0.008, 0.008, 1)
    m.obj(raiz, bevel=0.002)
    pano = _pano("pano_varal", (5.15, y, 2.12), 0.40, 0.55, M["pano_prato"], raiz, dobras=2, amp=0.012)
    toalha = _pano("toalha_varal", (5.65, y, 2.12), 0.55, 0.85, M["pano_varal2"], raiz, dobras=3, amp=0.02)
    prg = Malha("pregadores", [M["pregador"]])
    for (xx, w) in ((5.15, 0.2), (5.65, 0.27)):
        for s in (-1, 1):
            prg.caixa((xx + s * w - 0.012, y - 0.012, 2.08), (xx + s * w + 0.012, y + 0.012, 2.16), 0)
    prg.obj(raiz)
    for o, ph, amp in ((pano, 0.0, 0.10), (toalha, 1.3, 0.06)):
        for eixo in (0, 1):
            fc = o.driver_add("rotation_euler", eixo)
            fc.driver.type = "SCRIPTED"
            fc.driver.expression = f"{amp if eixo == 0 else amp*0.5}*sin(frame*0.17+{ph + eixo})"
    return pano


def _arvore(nome, c, raiz, h=4.5, seed=1):
    rnd = random.Random(seed)
    t = Malha(nome + "_tronco", [M["tronco"]])
    t.cil((c[0], c[1], c[2] + h * 0.3), 0.14, h * 0.6, "z", 0, 10, r2=0.09)
    t.viga((c[0], c[1], c[2] + h * 0.55), (c[0] + 0.6, c[1] + 0.3, c[2] + h * 0.85), 0.07, 0.07, 0)
    t.viga((c[0], c[1], c[2] + h * 0.5), (c[0] - 0.7, c[1] - 0.2, c[2] + h * 0.8), 0.07, 0.07, 0)
    t.obj(raiz, bevel=0.01)
    f = Malha(nome + "_copa", [M["folha"], M["folha_clara"]])
    for k in range(9):
        f.esfera((c[0] + rnd.uniform(-1.2, 1.2), c[1] + rnd.uniform(-1.2, 1.2), c[2] + h * 0.8 + rnd.uniform(0, 1.4)),
                 rnd.uniform(0.7, 1.1), (1, 1, 0.8), k % 2, 12)
    f.obj(raiz, suave=True, sub=1)


def _tufos(raiz, regioes, n_por_m2=14, seed=5):
    rnd = random.Random(seed)
    mal = Malha("tufos_grama", [M["tufo"]])
    bm = mal.bm
    for (xa, xb, ya, yb, evita) in regioes:
        area = (xb - xa) * (yb - ya)
        for _ in range(int(area * n_por_m2)):
            x, y = rnd.uniform(xa, xb), rnd.uniform(ya, yb)
            if any(e[0] < x < e[1] and e[2] < y < e[3] for e in evita):
                continue
            for b in range(3):
                ang = rnd.uniform(0, math.tau)
                h = rnd.uniform(0.07, 0.17)
                d = Vector((math.cos(ang), math.sin(ang), 0))
                w = 0.008
                perp = Vector((-d.y, d.x, 0)) * w
                p0 = Vector((x, y, Z_SOLO))
                tip = p0 + d * rnd.uniform(0.01, 0.05) + Vector((0, 0, h))
                v0 = bm.verts.new(p0 - perp)
                v1 = bm.verts.new(p0 + perp)
                v2 = bm.verts.new(tip)
                try:
                    f = bm.faces.new((v0, v1, v2))
                except ValueError:
                    pass
    return mal.obj(raiz)


def _exterior(raiz):
    zs = Z_SOLO
    # terreno (grama), rua, calçada
    t = Malha("terreno", [M["grama"], M["asfalto"], M["calcada"]])
    t.caixa((-400, -9.2, zs - 0.5), (400, 400, zs), 0)
    t.caixa((-400, -60, zs - 0.65), (400, -9.2, zs - 0.15), 1)
    t.caixa((-400, -9.2, zs - 0.15), (400, -7.65, zs), 2)
    t.obj(raiz)
    # piso externo
    p = Malha("calcada_jardim", [M["calcada"], M["piso_var"], M["concreto"]])
    p.caixa((1.0, -7.45, zs), (2.4, -5.8, zs + 0.012), 0)
    p.caixa((5.0, Y0, zs), (6.3, 14.0, zs + 0.012), 0)
    p.caixa((3.0, 6.0, zs), (6.3, 9.0, zs + 0.012), 0)
    p.caixa((X0, Y0 - 0.0, zs), (X0 - 0.0, Y0, zs), 0)
    p.obj(raiz, bevel=0.004)
    # varanda: piso cerâmico + degraus
    v = Malha("varanda", [M["concreto"], M["piso_var"], M["calcada"]])
    v.caixa((-1.5, -5.2, zs), (3.0, Y0, -0.04), (0, 0, 0, 0, 0, 1))
    v.caixa((0.9, -5.5, zs), (2.5, -5.2, -0.17), (0, 0, 0, 0, 0, 2))
    v.caixa((0.9, -5.8, zs), (2.5, -5.5, -0.235), (0, 0, 0, 0, 0, 2)) if False else None
    v.obj(raiz, bevel=0.004)
    # mureta da varanda baixa e coluna
    mu = Malha("varanda_mureta", [M["p_ext"], M["concreto"]])
    mu.caixa((-1.5, -5.2, -0.04), (0.9, -5.05, 0.95), 0)
    mu.caixa((-1.55, -5.25, 0.95), (0.95, -5.0, 0.99), 1)
    mu.caixa((2.5, -5.2, -0.04), (3.0, -5.05, 0.95), 0)
    mu.caixa((2.45, -5.25, 0.95), (3.05, -5.0, 0.99), 1)
    mu.obj(raiz, bevel=0.005)
    cap = Malha("capacho", [M["amarelo"]])
    cap.caixa((-0.45, -4.55, -0.04), (0.25, -4.1, -0.02), 0)
    cap.obj(raiz, bevel=0.004)
    _cadeira(raiz, (1.7, -4.55, -0.04), math.radians(25))
    _planta_samambaia("samambaia", (2.55, -4.55, -0.04), raiz)
    lamp = Malha("luminaria_entrada", [M["preto"], M["vidro"]])
    lamp.cil((0.78, Y0 - 0.04, 2.0), 0.05, 0.12, "z", 0, 12)
    lamp.esfera((0.78, Y0 - 0.04, 1.93), 0.06, mat=1, seg=12)
    lamp.obj(raiz)
    # muros
    ab_f = [(0.75, 2.65, zs, 2.5)]
    parede("muro_frente", "x", -6.3, 6.3, -7.575, -7.425, zs, 1.30, ab_f, M["p_muro"], M["p_muro_i"], raiz, fim0=1, fim1=1, esp=0.015)
    parede("muro_dir", "y", -7.575, 14.0, 6.3, 6.45, zs, 1.00, [], M["p_muro_i"], M["p_muro"], raiz, fim0=2, fim1=2, esp=0.015)
    parede("muro_esq", "y", -7.575, 14.0, -6.45, -6.3, zs, 1.80, [], M["p_muro"], M["p_muro_i"], raiz, fim0=1, fim1=1, esp=0.015)
    parede("muro_fundo", "x", -6.45, 6.45, 14.0, 14.15, zs, 1.80, [], M["p_muro_i"], M["p_muro"], raiz, esp=0.015)
    mc = Malha("muro_capas", [M["concreto"]])
    mc.caixa((-6.35, -7.62, 1.30), (0.80, -7.38, 1.34), 0)
    mc.caixa((2.60, -7.62, 1.30), (6.35, -7.38, 1.34), 0)
    mc.obj(raiz, bevel=0.004)
    _portao(raiz)
    # descida de água da calha (parede), canto direito da frente
    tub = Malha("tubo_queda", [M["plastico"]])
    tub.cil((4.82, Y0 - 0.06, 1.35), 0.035, 3.3, "z", 0, 12)
    tub.viga((4.82, Y0 - 0.06, 2.60), (4.82, Y0 - 0.55, 2.52), 0.07, 0.07, 0)
    tub.obj(raiz, bevel=0.002)
    _tanque(raiz)
    _varal(raiz)
    _arvore("arvore1", (-3.5, 10.5, zs), raiz, 5.0, 1)
    _arvore("arvore2", (2.0, 12.0, zs), raiz, 4.2, 2)
    # arbustos do jardim
    arb = Malha("arbustos", [M["folha"], M["folha_clara"]])
    rnd = random.Random(8)
    for (x, y) in ((-5.5, -6.8), (-4.6, -6.9), (-0.8, -6.9), (4.0, -6.9), (5.3, -6.8), (-2.2, -6.9)):
        for _ in range(5):
            arb.esfera((x + rnd.uniform(-0.3, 0.3), y + rnd.uniform(-0.15, 0.15), zs + rnd.uniform(0.2, 0.45)),
                       rnd.uniform(0.22, 0.38), (1, 1, 0.9), rnd.randint(0, 1), 12)
    arb.obj(raiz, suave=True, sub=1)
    ev = [(0.9, 2.6, -7.5, -5.7), (-1.6, 3.1, -5.3, -4.0), (5.0, 6.3, -4.0, 14.0), (3.0, 6.3, 6.0, 9.0), (-5.1, 5.1, -4.1, 6.1)]
    _tufos(raiz, [(-6.2, 6.2, -7.4, -4.2, ev), (-6.2, 5.0, 6.1, 13.9, ev), (-6.2, -5.1, -4.1, 6.1, [])], 11)


# ---------------------------------------------------------------- céu, sol, luzes
def _sol_vec():
    el, az = math.radians(SOL_EL), math.radians(SOL_AZ)
    return Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))


def _ambiente(raiz, cena):
    w = bpy.data.worlds.new("CeuCasa")
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    sky = nt.nodes.new("ShaderNodeTexSky")
    try:
        sky.sky_type = "MULTIPLE_SCATTERING"
    except Exception:
        pass
    sky.sun_disc = False
    sky.sun_elevation = math.radians(SOL_EL)
    sky.sun_rotation = 0.0
    sv = _sol_vec()
    # calibra a rotação do céu para o sol do céu coincidir com a lâmpada
    try:
        d0 = Vector(sky.sun_direction)
        a0 = math.atan2(d0.y, d0.x)
        sky.sun_rotation = math.atan2(sv.y, sv.x) - a0
    except Exception:
        pass
    sky.air_density = 2.2
    sky.ground_albedo = 0.35
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.35
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs[0], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cena.world = w
    ld = bpy.data.lights.new(f"{PRE}.sol", "SUN")
    ld.energy = 4.2
    ld.angle = math.radians(1.6)
    ld.color = (1.0, 0.93, 0.82)
    try:
        ld.shadow_cascade_max_distance = 90.0
    except Exception:
        pass
    sol = bpy.data.objects.new(f"{PRE}.sol", ld)
    bpy.context.collection.objects.link(sol)
    sol.location = sv * 40
    sol.rotation_euler = sv.to_track_quat("Z", "Y").to_euler()
    sol.parent = raiz
    sol["peca"] = "sol"
    # luzes de preenchimento (céu entrando): intensidade sobe quando o telhado sobe
    def area(nome, loc, tam, e, rot=(0, 0, 0), cor=(1.0, 0.95, 0.88)):
        la = bpy.data.lights.new(f"{PRE}.{nome}", "AREA")
        la.shape = "RECTANGLE"
        la.size, la.size_y = tam
        la.energy = e
        la.color = cor
        o = bpy.data.objects.new(f"{PRE}.{nome}", la)
        bpy.context.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = rot
        o.parent = raiz
        o["peca"] = nome
        o["e_base"] = e
        return o
    area("luz_ceu_sotao", (0.0, 1.0, 7.0), (11.0, 11.0), 0.0)
    area("luz_sala", (-2.4, -0.8, 2.55), (3.0, 3.0), 38.0, cor=(1.0, 0.9, 0.78))
    area("luz_cozinha", (-2.4, 4.0, 2.55), (3.0, 2.6), 38.0, cor=(1.0, 0.95, 0.85))
    area("luz_corredor", (1.8, 1.0, 2.55), (1.0, 4.0), 20.0)
    area("luz_hall", (3.7, 1.4, 2.55), (1.5, 1.5), 14.0)
    return sol


def configurar_render(cena, rascunho=True):
    """EEVEE para luz natural: sol + céu, sombras suaves, GI rápido, raytracing e reflexos."""
    cena.render.engine = "BLENDER_EEVEE"
    ev = cena.eevee
    ev.taa_render_samples = 12 if rascunho else 96
    ev.taa_samples = 8
    for k, v in (("use_shadows", True), ("use_raytracing", True), ("ray_tracing_method", "SCREEN"),
                 ("use_fast_gi", True), ("fast_gi_method", "GLOBAL_ILLUMINATION"),
                 ("shadow_ray_count", 1 if rascunho else 3), ("shadow_step_count", 4 if rascunho else 8),
                 ("fast_gi_ray_count", 2 if rascunho else 4), ("fast_gi_step_count", 8 if rascunho else 16),
                 ("fast_gi_distance", 8.0), ("light_threshold", 0.01)):
        try:
            setattr(ev, k, v)
        except Exception:
            pass
    try:
        ev.ray_tracing_options.resolution_scale = "4" if rascunho else "2"
    except Exception:
        pass
    r = cena.render
    if rascunho:
        r.resolution_x, r.resolution_y, r.resolution_percentage = 540, 960, 100
    else:
        r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
    r.image_settings.file_format = "PNG"
    try:
        cena.view_settings.view_transform = "AgX"
        cena.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    cena.view_settings.exposure = -0.4


# ---------------------------------------------------------------- construção
def construir_casa(local=(0.0, 0.0, 0.0), ambiente=True, cena=None):
    """Constrói a casa inteira e devolve o empty raiz 'Casa'."""
    cena = cena or bpy.context.scene
    _materiais()
    raiz = bpy.data.objects.new(PRE, None)
    raiz.empty_display_type = "PLAIN_AXES"
    bpy.context.collection.objects.link(raiz)
    g_pdir = grupo("parede_lateral", raiz)
    g_faixa = grupo("faixa_hidraulica", raiz)
    g_ff = grupo("forro_frente_grupo", raiz)
    _estrutura(raiz, g_pdir, g_faixa)
    _laje(raiz, g_ff)
    _base_caixa(raiz)
    _telhado(raiz)
    _sofa(raiz)
    _estante_sala(raiz)
    _cortina(raiz)
    _tapete_mesa(raiz)
    _cozinha(raiz)
    _quarto(raiz)
    _exterior(raiz)
    if ambiente:
        _ambiente(raiz, cena)
    raiz.location = local
    raiz["e_luzes"] = 1
    estado_luz(raiz, 0.0)
    return raiz


def estado_luz(c, v, frame=None):
    """Luz de céu/preenchimento que 'entra' quando o telhado sobe (v 0..1)."""
    o = peca(c, "luz_ceu_sotao")
    if o is not None:
        o.data.energy = 9000.0 * v
        if frame is not None:
            o.data.keyframe_insert("energy", frame=frame)
    for n, ganho in (("luz_sala", 1.0), ("luz_cozinha", 1.0), ("luz_corredor", 1.0), ("luz_hall", 1.0)):
        o = peca(c, n)
        if o is not None:
            o.data.energy = o["e_base"] * (0.6 + 1.2 * v) * ganho
            if frame is not None:
                o.data.keyframe_insert("energy", frame=frame)


def _mov(o, eixo, valor, frame):
    o.location[eixo] = valor
    if frame is not None:
        o.keyframe_insert("location", frame=frame)


def explodir_telhado(c, v, frame=None):
    """Telhas + madeiramento + calha sobem unidos (~3,5 m). v em 0..1; a luz de céu entra junto."""
    _mov(peca(c, "telhado"), 2, ALT_TELHADO * v, frame)
    estado_luz(c, v, frame)


def afastar_parede_lateral(c, v, frame=None):
    """Trecho da parede direita (x 4,85-5,00, y 2,40-6,00, com a janela) se afasta ~2,5 m para +x."""
    _mov(peca(c, "parede_lateral"), 0, AFASTA_PAREDE * v, frame)


def separar_revestimento(c, v, frame=None):
    """Faixa de alvenaria da parede hidráulica (x 3,0-3,95) se afasta ~0,8 m para +y.
    O revestimento do BANHEIRO pode ser filho de 'Casa.faixa_hidraulica' para acompanhar."""
    _mov(peca(c, "faixa_hidraulica"), 1, AFASTA_FAIXA * v, frame)


def abrir_forro_frente(c, v, frame=None):
    """Extra: o forro sobre sala e cozinha sobe ~2,2 m para mostrar os cômodos mobiliados."""
    _mov(peca(c, "forro_frente_grupo"), 2, ALT_FORRO_FRENTE * v, frame)


def explodir_tudo(c, v, frame=None):
    explodir_telhado(c, v, frame)
    afastar_parede_lateral(c, v, frame)
    separar_revestimento(c, v, frame)
    abrir_forro_frente(c, v, frame)


def porta_banheiro(c, graus, frame=None):
    """Abre a porta do banheiro (graus; negativo abre para o lado do corredor)."""
    o = peca(c, "porta_banheiro")
    o.rotation_euler = (0, 0, math.radians(graus))
    if frame is not None:
        o.keyframe_insert("rotation_euler", frame=frame)
