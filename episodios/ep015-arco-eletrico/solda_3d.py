"""Equipamento de solda por eletrodo revestido (SMAW) para o EP015 do Na Pratica (Blender, bpy).

Metros reais, Z para cima. Origem do empty raiz = superficie da bancada (contrato: (8.5, 1.0, 0.9)).
O modulo e procedural; nenhuma textura externa.

    import sys; sys.path.insert(0, r"<projeto>/episodios/ep015-arco-eletrico")
    import solda_3d as sd
    c = sd.construir_solda(local=(8.5, 1.0, 0.9))
    sd.explodir(c, 1.0, frame=100)        # 0 montado .. 1 vista explodida (cabos esticam junto)
    sd.destacar(c, "eletrodo", frame=110) # as outras pecas ficam translucidas; None restaura
    sd.arco_aceso(c, 1.0, frame=120)      # arco + poca + brilho + luz + viseira escura
    sd.eletrodo_altura(c, 0.0, frame=90)  # ponta encosta (0) / afasta (0.008 = arco normal)
    sd.soldar(c, 0.6, frame=150)          # avanca ao longo da junta e o cordao cresce (0..1)
    sd.gas_protetor(c, 1.0, frame=125)    # nuvem translucida em volta do arco e da poca
    sd.viseira(c, 1.0, frame=120)         # 0 clara .. 1 escura (arco_aceso ja chama)

Pecas (sd.peca(c, nome) devolve o empty do grupo): inversora, cabo_eletrodo, porta_eletrodo,
eletrodo, cabo_terra, garra_terra, peca_aco, mascara. ORDEM_EXPLODIDA traz a ordem sugerida.
Sem frame=, as funcoes so ajustam o valor; com frame=, inserem keyframes.
"""
import math

import bpy
from mathutils import Matrix, Vector

ORDEM_EXPLODIDA = ["inversora", "cabo_eletrodo", "porta_eletrodo", "eletrodo", "cabo_terra",
                   "garra_terra", "peca_aco", "mascara"]
PARTES = ORDEM_EXPLODIDA

# ---- layout (coordenadas locais da raiz, metros) ----
INV_LOC = Vector((-0.42, 0.14, 0.0))
INV_RZ = -0.40                         # inversora girada: painel (+x) aparece em 3/4
SOCK_E = Vector((0.14, -0.03, 0.045))  # tomada Dinse do porta-eletrodo (local da inversora)
SOCK_T = Vector((0.14, 0.03, 0.045))   # tomada Dinse da garra terra
PLACA_TOPO = 0.038
JUNTA_Y = -0.06
X0, COMP = 0.0, 0.22                   # inicio da junta e curso do cordao
TILT = -0.44                           # eletrodo arrastado: topo inclinado para -x
CLAMP_LOC = Vector((0.27, JUNTA_Y + 0.045, 0.034))
MASC_LOC = Vector((0.62, 0.10, 0.0))
H_ARCO = 0.008                         # comprimento do arco (m)
# deslocamento da vista explodida (t=1), em metros
VEC = {
    "inversora": Vector((-0.30, 0.12, 0.02)),
    "cabo_eletrodo": Vector((-0.12, -0.10, 0.20)),
    "porta_eletrodo": Vector((-0.06, -0.12, 0.42)),
    "eletrodo": Vector((0.10, -0.10, 0.52)),
    "cabo_terra": Vector((0.02, 0.16, 0.30)),
    "garra_terra": Vector((0.16, 0.16, 0.22)),
    "peca_aco": Vector((0.0, 0.0, -0.0)),
    "mascara": Vector((0.04, 0.10, 0.28)),
}


# ---------- materiais ----------
def _mat(pre, nome, cor, rough=0.4, metal=0.0, emis=0.0, emis_cor=None, alpha=1.0, bump=None, var=None):
    m = bpy.data.materials.new(f"{pre}.{nome}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Emission Color"].default_value = (*(emis_cor or cor), 1)
    b.inputs["Emission Strength"].default_value = emis
    b.inputs["Alpha"].default_value = alpha
    m["alpha_base"] = alpha
    if bump or var:
        tc = nt.nodes.new("ShaderNodeTexCoord")
    if bump:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = bump[0]
        n.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump[1]
        bp.inputs["Distance"].default_value = 0.002
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if var:
        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = var[0]
        n2.inputs["Detail"].default_value = 4.0
        nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.inputs[6].default_value = (*cor, 1)
        mx.inputs[7].default_value = (cor[0] * var[1], cor[1] * var[1], cor[2] * var[1], 1)
        nt.links.new(n2.outputs["Fac"], mx.inputs[0])
        nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    return m


def _bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def _suave(o, bevel=0.0, sub=0):
    if bevel:
        mb = o.modifiers.new("bevel", "BEVEL")
        mb.width = bevel
        mb.segments = 3
        mb.limit_method = "NONE"
    if sub:
        ms = o.modifiers.new("sub", "SUBSURF")
        ms.levels = ms.render_levels = sub
    for p in o.data.polygons:
        p.use_smooth = True


class _Parte:
    """Cria objetos filhos de um grupo (empty) com materiais proprios da peca."""

    def __init__(self, raiz, nome, loc=(0, 0, 0), rot=(0, 0, 0), pai=None):
        self.raiz, self.nome = raiz, nome
        g = bpy.data.objects.new(f"{raiz.name}.{nome}", None)
        g.empty_display_type = "PLAIN_AXES"
        g.empty_display_size = 0.02
        bpy.context.collection.objects.link(g)
        g.parent = pai or raiz
        g.location, g.rotation_euler = loc, rot
        g["peca"] = nome
        self.g = g
        self.pre = f"{raiz.name}.{nome}"

    def mat(self, nome, cor, **kw):
        return _mat(self.pre, nome, cor, **kw)

    def _fim(self, o, nome, mat, loc, rot, pai=None):
        o.name = f"{self.pre}.{nome}"
        o["peca"] = self.nome
        if mat:
            o.data.materials.append(mat)
        o.parent = pai or self.g
        o.location, o.rotation_euler = loc, rot
        return o

    def caixa(self, nome, tam, loc, mat, bevel=0.002, rot=(0, 0, 0)):
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object
        o.data.transform(Matrix.Diagonal((*tam, 1)))
        _suave(o, bevel)
        return self._fim(o, nome, mat, loc, rot)

    def cil(self, nome, raio, alt, loc, mat, rot=(0, 0, 0), origem="centro", bevel=0.0, seg=28, raio2=None):
        if raio2 is None:
            bpy.ops.mesh.primitive_cylinder_add(radius=raio, depth=alt, vertices=seg)
        else:
            bpy.ops.mesh.primitive_cone_add(radius1=raio, radius2=raio2, depth=alt, vertices=seg)
        o = bpy.context.object
        if origem == "base":
            o.data.transform(Matrix.Translation((0, 0, alt / 2)))
        _suave(o, bevel)
        return self._fim(o, nome, mat, loc, rot)

    def esfera(self, nome, raio, loc, mat, escala=(1, 1, 1), rot=(0, 0, 0), seg=24):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=raio, segments=seg, ring_count=max(8, seg // 2))
        o = bpy.context.object
        o.data.transform(Matrix.Diagonal((*escala, 1)))
        _suave(o)
        return self._fim(o, nome, mat, loc, rot)

    def curva(self, nome, pts, raio, mat, pai_raiz=False):
        cd = bpy.data.curves.new(f"{self.pre}.{nome}", "CURVE")
        cd.dimensions = "3D"
        cd.bevel_depth = raio
        cd.bevel_resolution = 4
        cd.use_fill_caps = True
        sp = cd.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, (x, y, z) in zip(sp.points, pts):
            p.co = (x, y, z, 1)
        o = bpy.data.objects.new(f"{self.pre}.{nome}", cd)
        bpy.context.collection.objects.link(o)
        cd.materials.append(mat)
        o["peca"] = self.nome
        o.parent = self.raiz if pai_raiz else self.g
        return o

    def texto(self, nome, corpo, tam, loc, mat, face="-y", extr=0.0004, centro=True):
        cd = bpy.data.curves.new(f"{self.pre}.{nome}", "FONT")
        cd.body = corpo
        cd.size = tam
        cd.extrude = extr
        if centro:
            cd.align_x = "CENTER"
            cd.align_y = "CENTER"
        o = bpy.data.objects.new(f"{self.pre}.{nome}", cd)
        bpy.context.collection.objects.link(o)
        cd.materials.append(mat)
        o["peca"] = self.nome
        o.parent = self.g
        o.location = loc
        if face == "-y":
            o.rotation_euler = (math.pi / 2, 0, 0)
        elif face == "+x":
            o.rotation_euler = (math.pi / 2, 0, math.pi / 2)
        elif face == "axial":       # le ao longo de +Z, de frente para -Y (eletrodo)
            o.matrix_basis = Matrix(((0, -1, 0, loc[0]), (0, 0, -1, loc[1]), (1, 0, 0, loc[2]), (0, 0, 0, 1)))
        return o


# ---------- construcao das pecas ----------
def _inversora(R):
    P = _Parte(R, "inversora", loc=INV_LOC, rot=(0, 0, INV_RZ))
    lar = P.mat("laranja", (0.9, 0.19, 0.012), rough=0.45, bump=(300, 0.04))
    escuro = P.mat("base", (0.05, 0.05, 0.055), rough=0.6)
    borr = P.mat("borracha", (0.025, 0.025, 0.028), rough=0.8)
    cromo = P.mat("parafuso", (0.75, 0.75, 0.78), rough=0.25, metal=1.0)
    P.caixa("base", (0.286, 0.126, 0.014), (0, 0, 0.007), escuro, 0.003)
    P.caixa("corpo", (0.28, 0.12, 0.17), (0, 0, 0.099), lar, 0.007)
    # painel lateral (+x)
    painel = P.mat("painel", (0.09, 0.09, 0.10), rough=0.5)
    P.caixa("painel", (0.004, 0.108, 0.15), (0.141, 0, 0.1), painel, 0.0015)
    P.cil("dial", 0.022, 0.016, (0.151, 0, 0.125), borr, rot=(0, math.pi / 2, 0), bevel=0.002)
    P.caixa("dial_marca", (0.003, 0.004, 0.014), (0.1595, 0, 0.133), P.mat("marca", (0.95, 0.95, 0.95), rough=0.4), 0.0005)
    P.caixa("display", (0.003, 0.05, 0.02), (0.144, 0, 0.082), P.mat("display", (0.01, 0.01, 0.01), rough=0.2), 0.0005)
    P.texto("display_txt", "100", 0.012, (0.1455, 0, 0.082), P.mat("digitos", (1.0, 0.1, 0.05), emis=3.0, rough=0.3), "+x", 0.0003)
    P.esfera("led_ligado", 0.004, (0.1445, -0.04, 0.155), P.mat("led_verde", (0.1, 1.0, 0.2), emis=4.0, rough=0.3))
    P.esfera("led_temp", 0.004, (0.1445, 0.04, 0.155), P.mat("led_ambar", (1.0, 0.45, 0.02), emis=1.0, rough=0.3))
    vermelho = P.mat("anel_mais", (0.8, 0.05, 0.04), rough=0.5)
    azul = P.mat("anel_menos", (0.05, 0.2, 0.85), rough=0.5)
    latao = P.mat("latao", (0.85, 0.62, 0.2), rough=0.3, metal=1.0)
    for sy, an in ((SOCK_E.y, azul), (SOCK_T.y, vermelho)):
        P.cil(f"tomada_anel_{sy:+.2f}", 0.021, 0.006, (0.146, sy, SOCK_E.z), an, rot=(0, math.pi / 2, 0), bevel=0.001)
        P.cil(f"tomada_{sy:+.2f}", 0.0165, 0.012, (0.149, sy, SOCK_E.z), borr, rot=(0, math.pi / 2, 0), bevel=0.001)
        P.cil(f"tomada_furo_{sy:+.2f}", 0.0095, 0.013, (0.1495, sy, SOCK_E.z), P.mat("furo", (0.02, 0.02, 0.02), rough=0.6),
              rot=(0, math.pi / 2, 0))
        P.cil(f"tomada_latao_{sy:+.2f}", 0.0068, 0.012, (0.1485, sy, SOCK_E.z), latao, rot=(0, math.pi / 2, 0))
    P.texto("sinal_mais", "+", 0.012, (0.1455, SOCK_T.y, 0.017), P.mat("branco", (0.9, 0.9, 0.9), rough=0.5), "+x", 0.0003)
    P.texto("sinal_menos", "-", 0.012, (0.1455, SOCK_E.y, 0.017), P.mat("branco2", (0.9, 0.9, 0.9), rough=0.5), "+x", 0.0003)
    # frente (-y): logo, etiqueta, ventilacao, para-choques
    yf = -0.06
    P.caixa("logo", (0.085, 0.003, 0.04), (-0.06, yf - 0.001, 0.085), P.mat("logo", (0.03, 0.03, 0.035), rough=0.5), 0.003)
    P.texto("logo_txt", "ARC 140", 0.02, (-0.06, yf - 0.0035, 0.087), lar, "-y", 0.0004)
    P.texto("slogan", "INVERTER", 0.0075, (-0.06, yf - 0.0015, 0.055), P.mat("slogan", (0.04, 0.04, 0.045), rough=0.5), "-y", 0.0003)
    P.caixa("etiqueta", (0.058, 0.0015, 0.03), (-0.09, yf - 0.0005, 0.032), P.mat("etiqueta", (1.0, 0.82, 0.08), rough=0.55), 0.0005)
    for i in range(3):
        P.caixa(f"etq_linha{i}", (0.044, 0.0008, 0.0022), (-0.09, yf - 0.0013, 0.039 - i * 0.0075),
                P.mat(f"etq_l{i}", (0.1, 0.1, 0.1), rough=0.6), 0.0002)
    P.caixa("vent_fundo", (0.07, 0.002, 0.075), (0.065, yf - 0.0005, 0.085), P.mat("vent_fundo", (0.4, 0.12, 0.01), rough=0.6), 0.002)
    for i in range(8):
        P.caixa(f"vent{i}", (0.064, 0.005, 0.0055), (0.065, yf - 0.002, 0.052 + i * 0.0095), lar, 0.0015, rot=(0.35, 0, 0))
    for sx, sz in ((-0.115, 0.03), (0.115, 0.03), (-0.115, 0.14), (0.115, 0.14)):
        P.cil(f"parafuso_{sx}_{sz}", 0.0042, 0.003, (sx, yf - 0.0012, sz), cromo, rot=(math.pi / 2, 0, 0), bevel=0.0005)
    # para-choques nervurados nos cantos de cima (frente e tras) + alca de nylon
    for lado in (-1, 1):
        for fr in (-1, 1):
            by = fr * 0.0625
            P.caixa(f"parachoque_{lado}_{fr}", (0.065, 0.013, 0.075), (lado * 0.105, by, 0.14), borr, 0.004, rot=(0, -lado * 0.25, 0))
            for k in range(6):
                P.caixa(f"nervura_{lado}_{fr}_{k}", (0.0035, 0.0035, 0.05), (lado * (0.105 + 0.009 * (k - 2.5)), by + fr * 0.007, 0.14),
                        borr, 0.001, rot=(0, -lado * 0.25 + 0.35 * lado, 0))
    nylon = P.mat("alca", (0.02, 0.02, 0.024), rough=0.9)
    P.curva("alca", [(-0.105, 0, 0.17), (-0.09, 0, 0.215), (-0.04, 0, 0.245), (0, 0, 0.25), (0.04, 0, 0.245),
                     (0.09, 0, 0.215), (0.105, 0, 0.17)], 0.0075, nylon)
    # cabo de forca saindo atras
    pts = [(-0.05, 0.06, 0.03), (-0.05, 0.12, 0.028), (-0.04, 0.25, 0.012), (0.0, 0.42, 0.007), (0.1, 0.55, 0.007)]
    P.curva("cabo_forca", pts, 0.0045, borr)
    P.caixa("plugue_corpo", (0.03, 0.045, 0.02), (0.11, 0.575, 0.012), borr, 0.004, rot=(0, 0, 0.5))
    return P


def _dinse(P, mat_b, mat_l):
    P.cil("dinse_corpo", 0.0125, 0.045, (0.0225, 0, 0), mat_b, rot=(0, math.pi / 2, 0), bevel=0.003)
    for i in range(3):
        P.cil(f"dinse_anel{i}", 0.0138, 0.003, (0.008 + i * 0.01, 0, 0), mat_b, rot=(0, math.pi / 2, 0), bevel=0.001)
    P.cil("dinse_pino", 0.0055, 0.032, (-0.012, 0, 0), mat_l, rot=(0, math.pi / 2, 0), bevel=0.0008)
    P.cil("dinse_pino_ponta", 0.0049, 0.006, (-0.03, 0, 0), mat_l, rot=(0, math.pi / 2, 0), bevel=0.0012)


def _cabos(R):
    P1 = _Parte(R, "cabo_eletrodo")
    P2 = _Parte(R, "cabo_terra")
    for P, tag in ((P1, "e"), (P2, "t")):
        borr = P.mat("borracha", (0.04, 0.04, 0.045), rough=0.75, bump=(60, 0.02))
        latao = P.mat("latao", (0.85, 0.62, 0.2), rough=0.3, metal=1.0)
        # conector Dinse no grupo (origem = encaixe na tomada, eixo +x para fora)
        _dinse(P, P.mat("dinse", (0.03, 0.03, 0.035), rough=0.55), latao)
        P.cabo = P.curva("cabo", [(0, 0, 0), (0.1, 0, 0)], 0.0065, borr, pai_raiz=True)
    return P1, P2


def _porta_eletrodo(R):
    P = _Parte(R, "porta_eletrodo", rot=(0, TILT, 0))
    aco = P.mat("aco", (0.55, 0.55, 0.58), rough=0.3, metal=1.0)
    latao = P.mat("latao", (0.85, 0.6, 0.18), rough=0.3, metal=1.0)
    verm = P.mat("bloco_vermelho", (0.85, 0.06, 0.04), rough=0.5)
    preto = P.mat("cabo_preto", (0.025, 0.025, 0.028), rough=0.7)
    P.caixa("cabeca", (0.022, 0.026, 0.055), (0, 0, 0.305), aco, 0.003)
    P.caixa("lingua_latao", (0.016, 0.005, 0.04), (0, 0.011, 0.29), latao, 0.001)
    P.caixa("alavanca", (0.006, 0.016, 0.085), (0, -0.017, 0.33), aco, 0.002, rot=(-0.22, 0, 0))
    P.cil("mola", 0.0055, 0.022, (0, -0.012, 0.365), P.mat("mola", (0.15, 0.15, 0.16), rough=0.4, metal=1.0), seg=12)
    P.cil("bloco_verm", 0.017, 0.032, (0, 0, 0.35), verm, origem="base", bevel=0.003)
    P.cil("manopla", 0.0185, 0.17, (0, 0, 0.382), preto, origem="base", bevel=0.004, raio2=0.0145)
    for i in range(4):
        P.cil(f"nervura{i}", 0.0172 - i * 0.0007, 0.004, (0, 0, 0.405 + i * 0.03), preto, origem="base", bevel=0.001)
    P.cil("saida_cabo", 0.0095, 0.02, (0, 0, 0.545), preto, origem="base", bevel=0.002)
    return P


def _eletrodo(R):
    P = _Parte(R, "eletrodo", rot=(0, TILT, 0))
    nucleo = P.mat("nucleo", (0.42, 0.43, 0.46), rough=0.35, metal=1.0)
    revest = P.mat("revestimento", (0.46, 0.38, 0.31), rough=0.88, bump=(500, 0.15), var=(150, 0.7))
    brasa = P.mat("ponta_brasa", (0.35, 0.34, 0.34), rough=0.5, metal=0.8, emis=0.0, emis_cor=(1.0, 0.35, 0.05))
    P.cil("nucleo", 0.0022, 0.30, (0, 0, 0), nucleo, origem="base", seg=12)
    P.cil("ponta_chanfro", 0.0028, 0.004, (0, 0, 0.004), revest, origem="base", seg=18, raio2=0.0041)
    P.cil("revest", 0.0041, 0.276, (0, 0, 0.008), revest, origem="base", seg=18)
    P.esfera("ponta_brasa", 0.0027, (0, 0, 0.0006), brasa, escala=(1, 1, 0.8), seg=12)
    P.texto("marca", "E6013", 0.0056, (-0.0, -0.0043, 0.14), P.mat("tinta", (0.04, 0.07, 0.4), rough=0.6), "axial", 0.00015)
    return P


def _garra(R):
    P = _Parte(R, "garra_terra", loc=CLAMP_LOC)
    aco = P.mat("aco", (0.6, 0.6, 0.63), rough=0.28, metal=1.0, bump=(400, 0.03))
    cobre = P.mat("cobre", (0.8, 0.4, 0.2), rough=0.3, metal=1.0)
    latao = P.mat("latao", (0.85, 0.62, 0.2), rough=0.3, metal=1.0)
    mola = P.mat("mola", (0.18, 0.18, 0.2), rough=0.4, metal=1.0)
    for s in (-1, 1):
        P.caixa(f"mandibula_{s}", (0.064, 0.026, 0.0055), (0.011, 0, s * 0.0095), aco, 0.0015)
        P.caixa(f"cabo_{s}", (0.082, 0.022, 0.0055), (0.085, 0, s * (0.0095 + 0.013)), aco, 0.0015, rot=(0, -s * 0.32, 0))
        P.caixa(f"dentes_{s}", (0.018, 0.022, 0.0035), (-0.012, 0, s * 0.0058), cobre, 0.0008)
        for k in range(4):
            P.caixa(f"dente_{s}_{k}", (0.002, 0.02, 0.0024), (-0.019 + k * 0.0045, 0, s * 0.0038), cobre, 0.0003)
    P.cil("pino_pivo", 0.0055, 0.034, (0.044, 0, 0), latao, rot=(math.pi / 2, 0, 0), bevel=0.001)
    P.cil("mola_espiral", 0.0075, 0.028, (0.085, 0, 0.0), mola, seg=14)
    P.cil("terminal", 0.0085, 0.022, (0.134, 0, -0.0215), latao, rot=(0, math.pi / 2, 0), bevel=0.0015)
    P.cil("capa", 0.0095, 0.03, (0.15, 0, -0.0215), P.mat("capa", (0.03, 0.03, 0.035), rough=0.7), rot=(0, math.pi / 2, 0), bevel=0.002)
    return P


def _peca_aco(R):
    P = _Parte(R, "peca_aco")
    aco = P.mat("aco_laminado", (0.27, 0.29, 0.31), rough=0.5, metal=0.9, bump=(120, 0.12), var=(30, 0.55))
    calco = P.mat("calco", (0.18, 0.19, 0.2), rough=0.6, metal=0.8, bump=(80, 0.1))
    fundo = P.mat("fundo_junta", (0.02, 0.02, 0.022), rough=0.9)
    ya, yb = JUNTA_Y - 0.002, JUNTA_Y + 0.002
    P.caixa("chapa_A", (0.30, 0.085, 0.008), (0.12, (ya - 0.085 / 2 - 0.0), 0.034), aco, 0.0012)
    P.caixa("chapa_B", (0.30, 0.085, 0.008), (0.12, (yb + 0.085 / 2), 0.034), aco, 0.0012)
    P.caixa("fresta_fundo", (0.28, 0.0035, 0.002), (0.12, JUNTA_Y, 0.031), fundo, 0.0003)
    for cx in (0.03, 0.20):
        P.caixa(f"calco_{cx}", (0.03, 0.17, 0.026), (cx, JUNTA_Y, 0.013), calco, 0.002)
    return P


def _mascara(R):
    P = _Parte(R, "mascara", loc=MASC_LOC)
    gr = P.mat("casco", (0.09, 0.1, 0.115), rough=0.4, bump=(60, 0.03))
    aco = P.mat("moldura", (0.55, 0.55, 0.58), rough=0.3, metal=1.0)
    latao = P.mat("dobradica", (0.85, 0.6, 0.18), rough=0.3, metal=1.0)
    preto = P.mat("botao", (0.02, 0.02, 0.025), rough=0.7)
    # casco: superelipsoide (mais retangular que um ovo), aberto atras e embaixo, com espessura
    import bmesh
    RX, RY, RZ, CZ, PX, PZ = 0.115, 0.15, 0.175, 0.17, 0.72, 0.85
    sg = lambda a: 1.0 if a >= 0 else -1.0
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=28, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co
        v.co = (RX * sg(x) * abs(x) ** PX, RY * sg(y) * abs(y) ** PX, CZ + RZ * sg(z) * abs(z) ** PZ)
    apagar = [f for f in bm.faces if sum(v.co.z for v in f.verts) / len(f.verts) < 0.04
              or sum(v.co.y for v in f.verts) / len(f.verts) > 0.06]
    bmesh.ops.delete(bm, geom=apagar, context="FACES")
    me = bpy.data.meshes.new(f"{P.pre}.casco")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(f"{P.pre}.casco", me)
    bpy.context.collection.objects.link(o)
    sol = o.modifiers.new("solid", "SOLIDIFY")
    sol.thickness = -0.006
    sol.offset = 1.0
    ms = o.modifiers.new("sub", "SUBSURF")
    ms.levels = ms.render_levels = 1
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(gr)
    o["peca"] = "mascara"
    o.parent = P.g
    zc = 0.20
    zs = sg(zc - CZ) * (abs(zc - CZ) / RZ) ** (1 / PZ)
    wy = -RY * (max(0.0, 1 - zs * zs) ** 0.5) ** PX + 0.0035
    # janela
    P.caixa("moldura_sup", (0.108, 0.014, 0.008), (0, wy, zc + 0.03), aco, 0.001)
    P.caixa("moldura_inf", (0.108, 0.014, 0.008), (0, wy, zc - 0.03), aco, 0.001)
    for s in (-1, 1):
        P.caixa(f"moldura_lat{s}", (0.008, 0.014, 0.068), (s * 0.05, wy, zc), aco, 0.001)
    P.caixa("dobradica", (0.045, 0.004, 0.012), (0, wy - 0.003, zc + 0.0395), latao, 0.0008)
    vis = P.mat("viseira", (0.45, 0.62, 0.5), rough=0.08)
    P.caixa("viseira", (0.092, 0.0035, 0.052), (0, wy - 0.0065, zc), vis, 0.0006)
    for s in (-1, 1):
        P.cil(f"botao_{s}", 0.012, 0.012, (s * 0.1155, -0.01, 0.15), preto, rot=(0, math.pi / 2, 0), bevel=0.002)
    return P


# ---------- efeitos de arco (emissao simples) ----------
def _efeitos(R):
    P = _Parte(R, "efeitos_arco", pai=R)
    P.g["peca"] = "efeitos"
    P.pre = f"{R.name}.efeitos"
    nucleo = P.mat("arco_nucleo", (0.85, 0.9, 1.0), emis=0.0, rough=1.0, emis_cor=(0.85, 0.92, 1.0))
    halo = P.mat("arco_halo", (0.5, 0.4, 1.0), emis=0.0, rough=1.0, alpha=0.45, emis_cor=(0.55, 0.45, 1.0))
    poca = P.mat("poca", (1.0, 0.5, 0.08), emis=0.0, rough=1.0, emis_cor=(1.0, 0.45, 0.06))
    gasm = P.mat("gas", (0.7, 0.85, 1.0), emis=0.0, rough=1.0, alpha=0.0, emis_cor=(0.65, 0.85, 1.0))
    for m in (nucleo, halo, poca, gasm):
        m["efeito"] = True
    P.cil("arco_nucleo", 0.0014, 1.0, (0, 0, 0), nucleo, origem="base", seg=10)
    P.esfera("arco_halo", 0.007, (0, 0, 0), halo, escala=(1, 1, 1.4), seg=16)
    P.esfera("poca", 0.0075, (0, 0, 0), poca, escala=(1, 1, 0.25), seg=16)
    # gas protetor: bolha + puffs em volta
    gb = P.esfera("gas_bolha", 0.034, (0, 0, 0.012), gasm, escala=(1, 1, 0.8), seg=20)
    puffs = []
    for i in range(14):
        a = i * 2.399963
        r = 0.026 + 0.012 * ((i * 37) % 5) / 5
        h = 0.004 + 0.03 * (((i * 53) % 7) / 7)
        puffs.append(P.esfera(f"gas_puff{i}", 0.006 + 0.003 * (i % 3), (r * math.cos(a), r * math.sin(a), h), gasm, seg=10))
    luz = bpy.data.lights.new(f"{R.name}.arco_luz", "POINT")
    luz.energy = 0.0
    luz.color = (0.7, 0.8, 1.0)
    luz.shadow_soft_size = 0.01
    lo = bpy.data.objects.new(f"{R.name}.arco_luz", luz)
    bpy.context.collection.objects.link(lo)
    lo.parent = R
    lo["peca"] = "efeitos"
    cordao = _cordao(R, P)
    return P, gb, puffs, lo, cordao


def _cordao(R, P):
    """Tubo ondulado ao longo de +x (origem no inicio da junta), escalado em x conforme avanca."""
    N, M = 120, 12
    vs, fs = [], []
    for i in range(N + 1):
        u = i / N
        x = u * 1.0
        rip = 1 + 0.14 * math.sin(u * COMP / 0.0042 * 1.0) * 1.0
        w = 0.0085 * rip * (0.55 + 0.45 * math.sin(min(1.0, u * 25) * math.pi / 2)) if True else 0.0062
        w *= (1.0 if u < 0.97 else max(0.2, (1 - u) / 0.03))
        for j in range(M):
            a = 2 * math.pi * j / M
            vs.append((x, w * math.cos(a), max(0.0, math.sin(a)) * 0.0042 * rip - 0.0004 * (1 if math.sin(a) < 0 else 0)))
    for i in range(N):
        for j in range(M):
            a, b = i * M + j, i * M + (j + 1) % M
            fs.append((a, b, b + M, a + M))
    me = bpy.data.meshes.new(f"{R.name}.cordao")
    me.from_pydata(vs, [], fs)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(f"{R.name}.cordao", me)
    bpy.context.collection.objects.link(o)
    m = _mat(f"{R.name}.cordao", "cordao", (0.1, 0.1, 0.11), rough=0.55, metal=0.6, bump=(900, 0.3), emis=0.0,
             emis_cor=(1.0, 0.3, 0.03))
    me.materials.append(m)
    # brasa: a ponta (u perto de 1, mesma coordenada Generated) fica incandescente
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.82
    mr.inputs["From Max"].default_value = 1.0
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.name = "brasa_fator"
    mul.inputs[1].default_value = 0.0
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["X"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], mul.inputs[0])
    nt.links.new(mul.outputs[0], _bsdf(m).inputs["Emission Strength"])
    o["peca"] = "peca_aco"
    o.parent = R
    o.scale = (0.0001, 1, 1)
    o.hide_render = True
    return o


# ---------- construcao ----------
def construir_solda(local=(0, 0, 0), escala=1.0, nome="Solda"):
    """Monta o conjunto na posicao `local` (origem = tampo da bancada). Devolve o empty raiz."""
    R = bpy.data.objects.new(nome, None)
    R.empty_display_type = "ARROWS"
    R.empty_display_size = 0.05
    bpy.context.collection.objects.link(R)
    R.location = local
    R.scale = (escala,) * 3
    R["pre"] = R.name
    inv = _inversora(R)
    cab_e, cab_t = _cabos(R)
    _porta_eletrodo(R)
    _eletrodo(R)
    _garra(R)
    _peca_aco(R)
    _mascara(R)
    P, gb, puffs, luz, cordao = _efeitos(R)
    R["_nomes"] = [cab_e.cabo.name, cab_t.cabo.name, gb.name, luz.name, cordao.name]
    R["t_exp"], R["h"], R["avanco"], R["arco"], R["gas"] = 0.0, H_ARCO, 0.0, 0.0, 0.0
    R["puffs"] = [p.name for p in puffs]
    _aplicar(R)
    arco_aceso(R, 0.0, visor=False)
    gas_protetor(R, 0.0)
    viseira(R, 0.0)
    return R


# ---------- acesso ----------
def peca(c, nome):
    for o in c.children_recursive:
        if o.get("peca") == nome and o.type == "EMPTY":
            return o
    raise KeyError(nome)


def _obj(c, sufixo):
    return bpy.data.objects[f"{c.name}.{sufixo}"]


def _key(o, attr, frame):
    if frame is not None:
        o.keyframe_insert(attr, frame=frame)


def _vis(o, visivel, frame=None):
    o.hide_render = not visivel
    o.hide_viewport = not visivel
    if frame is not None:
        o.keyframe_insert("hide_render", frame=frame)
        o.keyframe_insert("hide_viewport", frame=frame)


def _mats_de(c, prefixo):
    return [m for m in bpy.data.materials if m.name.startswith(f"{c.name}.{prefixo}.")]


def _set_in(m, entrada, val, frame=None):
    s = _bsdf(m).inputs[entrada]
    s.default_value = val
    if frame is not None:
        s.keyframe_insert("default_value", frame=frame)


def _bezier(p0, d0, p3, d3, n=44, bojo=0.0):
    L = (p3 - p0).length
    a, b = 0.35 * L + 0.10, 0.35 * L + 0.10
    p1, p2 = p0 + d0 * a, p3 + d3 * b
    out = []
    for i in range(n + 1):
        t = i / n
        q = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3
        out.append(Vector((q.x, q.y + bojo * math.sin(math.pi * t), max(q.z, 0.0068))))
    return out


def _rz(a):
    return Matrix.Rotation(a, 3, "Z")


def _ry(a):
    return Matrix.Rotation(a, 3, "Y")


def _aplicar(c, frame=None):
    """Recalcula posicoes de todos os grupos, dos cabos, do arco e do cordao a partir do estado."""
    t = c["t_exp"]
    h = c["h"]
    av = c["avanco"]
    tip_x = X0 + av * COMP
    tip = Vector((tip_x, JUNTA_Y, PLACA_TOPO + h))
    base = {
        "inversora": INV_LOC,
        "cabo_eletrodo": INV_LOC + _rz(INV_RZ) @ SOCK_E,
        "cabo_terra": INV_LOC + _rz(INV_RZ) @ SOCK_T,
        "porta_eletrodo": tip,
        "eletrodo": tip,
        "garra_terra": CLAMP_LOC,
        "peca_aco": Vector((0, 0, 0)),
        "mascara": MASC_LOC,
    }
    locs = {}
    for n in PARTES:
        # eletrodo e porta-eletrodo explodem em cima da posicao viva da ponta
        locs[n] = base[n] + VEC[n] * t
        o = peca(c, n)
        o.location = locs[n]
        _key(o, "location", frame)
    # cabos (curvas) ligando conector -> porta / garra
    R = _rz(INV_RZ)
    n0 = R @ Vector((1, 0, 0))
    plug_e = locs["cabo_eletrodo"] + n0 * 0.05
    plug_t = locs["cabo_terra"] + n0 * 0.05
    rt = _ry(TILT)
    entrada = locs["porta_eletrodo"] + rt @ Vector((0, 0, 0.555))
    sobe = rt @ Vector((0, 0, 1))
    lug = locs["garra_terra"] + Vector((0.16, 0, -0.0215))
    pe = _bezier(plug_e, n0, entrada, sobe)
    pt = _bezier(plug_t, n0, lug, Vector((1, 0, 0)), bojo=0.16 * (1 - t))
    for nome, pts in ((c["_nomes"][0], pe), (c["_nomes"][1], pt)):
        o = bpy.data.objects[nome]
        sp = o.data.splines[0]
        if len(sp.points) != len(pts):
            sp.points.add(len(pts) - len(sp.points))
        for p, q in zip(sp.points, pts):
            p.co = (q.x, q.y, q.z, 1)
        if frame is not None:
            for i in range(len(sp.points)):
                sp.points[i].keyframe_insert("co", frame=frame)
    # efeitos
    pt_placa = Vector((tip_x, JUNTA_Y, PLACA_TOPO))
    arc = c["arco"]
    nuc = _obj(c, "efeitos.arco_nucleo")
    nuc.location = pt_placa
    nuc.scale = (1, 1, max(h, 0.003))
    halo = _obj(c, "efeitos.arco_halo")
    halo.location = pt_placa + Vector((0, 0, h / 2))
    halo.scale = (1, 1, max(h, 0.003) / 0.008)
    poca = _obj(c, "efeitos.poca")
    poca.location = pt_placa + Vector((0, 0, 0.0008))
    for o in (nuc, halo, poca):
        _key(o, "location", frame)
        _key(o, "scale", frame)
    luz = bpy.data.objects[c["_nomes"][3]]
    luz.location = pt_placa + Vector((0, 0, h + 0.012))
    _key(luz, "location", frame)
    gl = [_obj(c, "efeitos.gas_bolha")] + [bpy.data.objects[n] for n in c["puffs"]]
    # gas acompanha a ponta (posicoes locais dos puffs foram criadas em torno da origem)
    for o in gl:
        if "_off" not in o:
            o["_off"] = tuple(o.location)
        off = Vector(o["_off"])
        o.location = pt_placa + off
        _key(o, "location", frame)
    cd = bpy.data.objects[c["_nomes"][4]]
    cd.location = Vector((X0, JUNTA_Y, PLACA_TOPO))
    cd.scale = (max(av, 0.0001), 1, 1)
    # o tubo tem comprimento 1 em x -> escalar por COMP*av (cordao ja em metros nas proporcoes)
    cd.scale = (max(av * COMP, 0.0001), 1, 1)
    _key(cd, "location", frame)
    _key(cd, "scale", frame)
    _vis(cd, av > 0.001, frame)


def explodir(c, t, frame=None):
    """0 = montado, 1 = vista explodida; os cabos esticam junto das pecas."""
    c["t_exp"] = float(t)
    _aplicar(c, frame)


def eletrodo_altura(c, h, frame=None):
    """Altura da ponta do eletrodo sobre a chapa (m). 0 encosta (curto), ~0.008 e o arco normal."""
    c["h"] = max(0.0, float(h))
    _aplicar(c, frame)
    arco_aceso(c, c["arco"], frame=frame, visor=False)


def soldar(c, v, frame=None):
    """Avanca o eletrodo ao longo da junta (0..1); o cordao cresce atras da ponta."""
    c["avanco"] = max(0.0, min(1.0, float(v)))
    _aplicar(c, frame)


def arco_aceso(c, v, frame=None, visor=True):
    """Liga o arco (0..1): nucleo branco-azulado, halo violeta, poca laranja, luz, brasa na ponta e viseira."""
    v = max(0.0, min(1.0, float(v)))
    c["arco"] = v
    on = v > 0.001
    for n, k, alfa in (("arco_nucleo", 40.0, None), ("arco_halo", 7.0, 0.5), ("poca", 9.0, None)):
        o = _obj(c, f"efeitos.{n}")
        _vis(o, on, frame)
        m = o.data.materials[0]
        _set_in(m, "Emission Strength", v * k, frame)
        if alfa is not None:
            _set_in(m, "Alpha", alfa * v, frame)
    # poca so existe com arco e a ponta perto; no raio do arco o halo acompanha a altura
    luz = bpy.data.objects[c["_nomes"][3]]
    luz.data.energy = v * 6.0
    if frame is not None:
        luz.data.keyframe_insert("energy", frame=frame)
    for m in [bpy.data.materials[f"{c.name}.eletrodo.ponta_brasa"]]:
        _set_in(m, "Emission Strength", v * 14.0, frame)
    cd = bpy.data.objects[c["_nomes"][4]]
    f = cd.data.materials[0].node_tree.nodes["brasa_fator"].inputs[1]
    f.default_value = v * 10.0
    if frame is not None:
        f.keyframe_insert("default_value", frame=frame)
    if visor:
        viseira(c, v, frame)


def viseira(c, v, frame=None):
    """Viseira da mascara: 0 clara (vidro verde translucido) .. 1 escura (arco aceso)."""
    v = max(0.0, min(1.0, float(v)))
    m = bpy.data.materials[f"{c.name}.mascara.viseira"]
    cl, es = (0.45, 0.62, 0.5), (0.003, 0.005, 0.004)
    _set_in(m, "Base Color", (*[cl[i] + (es[i] - cl[i]) * v for i in range(3)], 1), frame)
    _set_in(m, "Alpha", c.get("dim_mascara", 1.0), frame)


def gas_protetor(c, v, frame=None):
    """Nuvem de gas do revestimento em volta do arco e da poca (0..1)."""
    v = max(0.0, min(1.0, float(v)))
    c["gas"] = v
    objs = [_obj(c, "efeitos.gas_bolha")] + [bpy.data.objects[n] for n in c["puffs"]]
    for o in objs:
        _vis(o, v > 0.001, frame)
    m = objs[0].data.materials[0]
    _set_in(m, "Alpha", 0.05 * v, frame)
    _set_in(m, "Emission Strength", 0.12 * v, frame)
    for o in objs:
        base = 1.0 if o is not objs[0] else 1.0
        o.scale = (base * (0.4 + 0.6 * v),) * 3
        _key(o, "scale", frame)


def destacar(c, nome=None, frame=None, fraca=0.1):
    """Deixa so a peca `nome` opaca; as outras ficam quase transparentes. nome=None restaura."""
    for n in PARTES:
        sel = nome is None or n == nome
        c[f"dim_{n}"] = 1.0 if sel else fraca
        for m in _mats_de(c, n):
            base = m.get("alpha_base", 1.0)
            _set_in(m, "Alpha", base * (1.0 if sel else fraca), frame)
    # cordao e efeitos seguem a peca de aco / sempre visiveis; nada a fazer
