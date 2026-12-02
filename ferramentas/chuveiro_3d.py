"""Chuveiro elétrico em CORTE para o EP002 do Na Prática (Blender, bpy).

Uso dentro de um script do Blender:
    import sys; sys.path.insert(0, r"<projeto>/ferramentas")
    import chuveiro_3d as ch
    c = ch.construir_chuveiro(local=(0, 0, 0), escala=1.0)   # empty raiz "Chuveiro"
    ch.agua_nivel(c, 1.0)      # 0..1 enche cano, câmara de pressão, canal e câmara de aquecimento
    ch.diafragma(c, 1.0)       # 0 desce (contato aberto), 1 sobe (contato fechado)
    ch.corrente(c, 1.0)        # pontos amarelos correndo no fio e na resistência
    ch.calor(c, 1.0)           # resistência cinza -> laranja; água azul -> laranja
    ch.queimar(c, 1.0)         # resistência branca e se parte
    ch.jato(c, 0.6)            # jatos saindo do crivo (vazão 0..1)
    ch.agua_nivel(c, 1.0, frame=48)   # com frame=, a função também insere keyframes

Todas as funções só mexem em propriedades (escala, posição, cores, intensidade),
então servem para keyframe. A água fria/quente, o diafragma e a corrente usam o
frame atual (a corrente é movida por driver: não precisa keyframe do movimento).

Modo didatico (EP004): construir_chuveiro(modo="didatico") deixa a agua TRANSPARENTE, a resistencia com
aparencia de metal imerso e acrescenta sobreposicoes de temperatura (halos azul/laranja), membrana que
estufa, seletor verao/inverno, furo no espalhador e tracadores de fluxo (classe Fluxo). Funcoes extras:
membrana_(c, 0..1), halo_calor(c, 0..1), frio(c, 0..1), faixa_saida(c, 0..1), seletor(c, 0..1).
O modo padrao continua exatamente como antes.

Eixos: x lateral, y profundidade (o corte abre para -y, onde fica a câmera), z para cima.
Peças têm a propriedade personalizada "peca" (use ch.peca(c, "diafragma")).
Altura ~2,7 e largura ~4,3 (unidades do Blender), com cano à esquerda e crivo embaixo.
"""
import math

import bpy
from mathutils import Matrix, Vector

LARANJA = (1.0, 0.13, 0.008)
BRANCO = (0.92, 0.93, 0.95)
NAVY = (0.012, 0.03, 0.09)

# geometria (coordenadas locais da raiz)
YC = 0.15                      # plano central das peças internas
XE, RE = -1.0, 0.40            # câmara de pressão (esquerda): centro x e raio
XD, RD = 0.45, 0.50            # câmara de aquecimento (direita)
ZB, ZT = 1.10, 2.30            # fundo e topo das câmaras
Z_DIA0, Z_DIA1 = 1.45, 1.85    # altura do diafragma: aberto / fechado
Z_FIO = 2.62
HEL_R, HEL_Z0, HEL_Z1, HEL_VOLTAS = 0.27, 1.45, 2.05, 5.5


# ---------- materiais e primitivas ----------
def _mat(pre, nome, cor, rough=0.35, metal=0.0, emis=0.0, emis_cor=None, alpha=1.0):
    m = bpy.data.materials.new(f"{pre}.{nome}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Emission Color"].default_value = (*(emis_cor or cor), 1)
    b.inputs["Emission Strength"].default_value = emis
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        for attr, val in (("surface_render_method", "BLENDED"), ("use_transparency_overlap", True),
                          ("use_transparent_shadow", True), ("use_backface_culling", True)):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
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


class _Montador:
    def __init__(self, raiz):
        self.raiz = raiz

    def reg(self, o, nome, mat=None, pai=None):
        o.name = f"{self.raiz.name}.{nome}"
        o["peca"] = nome
        if mat:
            o.data.materials.append(mat)
        o.parent = pai or self.raiz
        if pai:
            o.matrix_parent_inverse = pai.matrix_world.inverted()
        return o

    def caixa(self, nome, tam, loc, mat, bevel=0.03, pai=None):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
        o = bpy.context.object
        o.data.transform(Matrix.Diagonal((*tam, 1)))
        o.location = loc
        _suave(o, bevel)
        return self.reg(o, nome, mat, pai)

    def cil(self, nome, raio, alt, loc, mat, rot=(0, 0, 0), origem="centro", bevel=0.0, seg=32, pai=None):
        bpy.ops.mesh.primitive_cylinder_add(radius=raio, depth=alt, vertices=seg, location=(0, 0, 0))
        o = bpy.context.object
        if origem == "base":
            o.data.transform(Matrix.Translation((0, 0, alt / 2)))
        elif origem == "topo":
            o.data.transform(Matrix.Translation((0, 0, -alt / 2)))
        o.location = loc
        o.rotation_euler = rot
        _suave(o, bevel)
        return self.reg(o, nome, mat, pai)

    def esfera(self, nome, raio, loc, mat, escala=(1, 1, 1), pai=None):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=raio, location=(0, 0, 0), segments=24, ring_count=12)
        o = bpy.context.object
        o.data.transform(Matrix.Diagonal((*escala, 1)))
        o.location = loc
        _suave(o)
        return self.reg(o, nome, mat, pai)

    def curva(self, nome, pts, raio, mat, visivel=True):
        cd = bpy.data.curves.new(nome, "CURVE")
        cd.dimensions = "3D"
        if raio:
            cd.bevel_depth = raio
            cd.bevel_resolution = 3
            cd.use_fill_caps = True
        sp = cd.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, (x, y, z) in zip(sp.points, pts):
            p.co = (x, y, z, 1)
        o = bpy.data.objects.new(nome, cd)
        bpy.context.collection.objects.link(o)
        if mat:
            cd.materials.append(mat)
        o.hide_render = not visivel
        return self.reg_obj(o, nome)

    def reg_obj(self, o, nome):
        o.name = f"{self.raiz.name}.{nome}"
        o["peca"] = nome
        o.parent = self.raiz
        return o


def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _comprimento_ate(pts, frac):
    """Ponto a `frac` do comprimento total de uma poli-linha."""
    seg = [(Vector(pts[i + 1]) - Vector(pts[i])).length for i in range(len(pts) - 1)]
    alvo = sum(seg) * frac
    acc = 0.0
    for i, s in enumerate(seg):
        if acc + s >= alvo:
            t = (alvo - acc) / s if s else 0
            return Vector(pts[i]).lerp(Vector(pts[i + 1]), t)
        acc += s
    return Vector(pts[-1])


def _casca_redonda(M, branco, fundo, xc=-0.15, y0=-0.37, z0=1.0, rx=1.65, ry=1.15, alt=1.85, esp=0.10, nome="carcaca_casca"):
    """Casca branca arredondada (cupula do chuveiro redondo de parede) cortada ao meio no plano y = y0:
    so a metade de tras existe; fora branco, dentro azul-marinho, borda do corte branca (parede grossa)."""
    import bmesh
    npf, nth = 28, 48
    ext, inn = [], []
    for k in range(npf + 1):
        u = k / npf                      # 0 = topo (r=0), 1 = borda inferior
        r = rx * u
        z = z0 + alt * (1 - (u ** 2.6)) ** (1 / 2.6) if u < 1 else z0
        ext.append((r, z))
    for (r, z) in ext:
        inn.append((max(r - esp * 0.6, 0.0), max(z - esp, z0)))
    inn[-1] = (rx - esp, z0)
    bm = bmesh.new()
    e = [[bm.verts.new((xc + r * math.cos(math.pi * j / nth), y0 + (ry / rx) * r * math.sin(math.pi * j / nth), z))
          for (r, z) in ext] for j in range(nth + 1)]
    i = [[bm.verts.new((xc + r * math.cos(math.pi * j / nth), y0 + (ry / rx) * r * math.sin(math.pi * j / nth), z))
          for (r, z) in inn] for j in range(nth + 1)]
    for j in range(nth):
        for k in range(npf):
            bm.faces.new((e[j][k], e[j][k + 1], e[j + 1][k + 1], e[j + 1][k])).material_index = 0
            f = bm.faces.new((i[j][k], i[j + 1][k], i[j + 1][k + 1], i[j][k + 1]))
            f.material_index = 1
        bm.faces.new((e[j][npf], i[j][npf], i[j + 1][npf], e[j + 1][npf])).material_index = 0   # labio inferior
    for j in (0, nth):                                                                           # borda do corte
        for k in range(npf):
            f = bm.faces.new((e[j][k], i[j][k], i[j][k + 1], e[j][k + 1]))
            f.material_index = 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    me.materials.append(branco)
    me.materials.append(fundo)
    for p in me.polygons:
        p.use_smooth = True
    mb = o.modifiers.new("bevel", "BEVEL")
    mb.width = 0.012
    mb.segments = 2
    M.reg_obj(o, nome)
    # costura clara (anel) e aro da base, so no corte de tras
    return o


# ---------- construção ----------
def construir_chuveiro(local=(0, 0, 0), escala=1.0, nome="Chuveiro", modo="padrao"):
    did = modo == "didatico"
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    raiz = bpy.context.object
    raiz.name = nome
    pre = raiz.name
    raiz["pre"] = pre
    raiz["modo"] = modo
    M = _Montador(raiz)

    branco = _mat(pre, "branco", BRANCO, 0.3)
    laranja = _mat(pre, "laranja", (0.74, 0.80, 0.90) if did else LARANJA, 0.3)
    fundo = _mat(pre, "fundo", (0.02, 0.07, 0.22), 0.5)
    vidro = _mat(pre, "vidro", (0.85, 0.95, 1.0), 0.05, alpha=0.08 if did else 0.13)
    prata = _mat(pre, "prata", (0.8, 0.82, 0.86), 0.25, 0.8)
    ouro = _mat(pre, "ouro", (1.0, 0.58, 0.1), 0.3, 0.8)
    verde = _mat(pre, "borracha", (0.05, 0.72, 0.36), 0.5)
    fio = _mat(pre, "fio", (0.03, 0.08, 0.3), 0.4)
    if did:
        resist = _mat(pre, "resistencia", (0.80, 0.77, 0.74), 0.26, 1.0, emis=0.0, emis_cor=(1.0, 0.30, 0.05))
        agua_fria = _mat(pre, "agua_fria", (0.70, 0.90, 1.0), 0.05, emis=0.30, emis_cor=(0.50, 0.80, 1.0), alpha=0.30)
        agua_q = _mat(pre, "agua_quente", (0.70, 0.90, 1.0), 0.05, emis=0.55, emis_cor=(0.55, 0.85, 1.0), alpha=0.34)
    else:
        resist = _mat(pre, "resistencia", (0.55, 0.57, 0.62), 0.35, 0.9, emis=0.0, emis_cor=(1.0, 0.15, 0.0))
        agua_fria = _mat(pre, "agua_fria", (0.05, 0.4, 1.0), 0.05, emis=0.5, emis_cor=(0.02, 0.25, 1.0), alpha=0.55)
        agua_q = _mat(pre, "agua_quente", (0.05, 0.4, 1.0), 0.05, emis=0.5, emis_cor=(0.02, 0.25, 1.0), alpha=0.55)
    ponto = _mat(pre, "corrente", (1.0, 0.75, 0.0), 0.2, emis=0.0, emis_cor=(1.0, 0.65, 0.0))
    faisca_m = _mat(pre, "faisca", (1.0, 0.95, 0.7), 0.2, emis=0.0, emis_cor=(1.0, 0.9, 0.5))
    fumaca_m = _mat(pre, "fumaca", (0.35, 0.35, 0.38), 0.9, alpha=0.5)

    # carcaça: casca aberta na frente (corte)
    if did:
        _casca_redonda(M, branco, fundo)
        pb = M.cil("carcaca_base", 1.6, 0.1, (-0.15, -0.37, 1.05), branco, seg=64)
        pb.scale = (1.0, 0.7, 1.0)
    else:
        M.caixa("carcaca_fundo", (2.9, 0.1, 1.4), (-0.15, 0.6, 1.7), fundo, 0.02)
        M.caixa("carcaca_lado_esq", (0.1, 1.0, 1.4), (-1.55, 0.15, 1.7), branco)
        M.caixa("carcaca_lado_dir", (0.1, 1.0, 1.4), (1.25, 0.15, 1.7), branco)
        M.caixa("carcaca_topo", (2.9, 1.0, 0.1), (-0.15, 0.15, 2.35), branco)
        M.caixa("carcaca_base", (2.9, 1.0, 0.1), (-0.15, 0.15, 1.05), branco)
        M.caixa("moldura_topo", (3.0, 0.12, 0.14), (-0.15, -0.31, 2.4), laranja, 0.04)
        M.caixa("moldura_base", (3.0, 0.12, 0.14), (-0.15, -0.31, 1.0), laranja, 0.04)
        M.caixa("moldura_esq", (0.14, 0.12, 1.5), (-1.6, -0.31, 1.7), laranja, 0.04)
        M.caixa("moldura_dir", (0.14, 0.12, 1.5), (1.3, -0.31, 1.7), laranja, 0.04)


    # cano de entrada (translúcido, com água dentro) e canal entre câmaras
    rx = (0, math.pi / 2, 0)
    M.cil("cano_entrada", 0.14, 1.2, (-2.5, YC, 1.3), vidro, rx, origem="base")
    M.cil("cano_porca", 0.2, 0.16, (-1.85, YC, 1.3), laranja, rx, origem="base", bevel=0.03)
    M.cil("cano_flange", 0.24, 0.07, (-2.55, YC, 1.3), branco, rx, origem="base", bevel=0.02)
    M.cil("canal", 0.12, 1.45, (XE, YC, 1.3), vidro, rx, origem="base")

    # câmaras (vidro) e flanges
    M.cil("camara_pressao", RE, ZT - ZB, (XE, YC, ZB), vidro, origem="base", seg=48)
    M.cil("camara_aquecimento", RD, ZT - ZB, (XD, YC, ZB), vidro, origem="base", seg=48)
    for tag, xc, r in (("esq", XE, RE), ("dir", XD, RD)):
        M.cil(f"anel_{tag}_baixo", r + 0.05, 0.05, (xc, YC, ZB), branco, origem="base", bevel=0.01, seg=48)
        M.cil(f"anel_{tag}_cima", r + 0.05, 0.05, (xc, YC, ZT - 0.05), branco, origem="base", bevel=0.01, seg=48)

    # água (escala controla o enchimento)
    M.cil("agua_cano", 0.09, 1.5, (-2.5, YC, 1.3), agua_fria, rx, origem="base")
    M.cil("agua_pressao", RE - 0.03, ZT - ZB - 0.04, (XE, YC, ZB + 0.02), agua_fria, origem="base", seg=48)
    M.cil("agua_canal", 0.08, 1.45, (XE, YC, 1.3), agua_fria, rx, origem="base")
    M.cil("agua_aquecimento", RD - 0.03, ZT - ZB - 0.04, (XD, YC, ZB + 0.02), agua_q, origem="base", seg=48)

    # diafragma + haste + contato móvel (filhos do diafragma)
    dia = M.cil("diafragma", RE - 0.03, 0.07, (XE, YC, Z_DIA0), verde, bevel=0.02, seg=48)
    M.cil("diafragma_miolo", 0.12, 0.05, (XE, YC, Z_DIA0 + 0.05), branco, bevel=0.015, pai=dia)
    M.cil("haste", 0.04, 0.27, (XE, YC, Z_DIA0 + 0.135), prata, pai=dia)
    M.caixa("contato_movel", (0.72, 0.14, 0.07), (XE, YC, Z_DIA0 + 0.27), ouro, 0.015, pai=dia)

    # contatos fixos e bornes
    for tag, x in (("a", XE - 0.22), ("b", XE + 0.22)):
        M.cil(f"contato_fixo_{tag}", 0.06, 0.47, (x, YC, 2.385), prata, bevel=0.01)
        M.cil(f"ponta_{tag}", 0.09, 0.05, (x, YC, 2.17), ouro, bevel=0.01)
    xp1 = XD - HEL_R
    xp2 = XD + HEL_R + 0.08
    M.cil("borne_1", 0.06, 0.32, (xp1, YC, 2.46), prata, bevel=0.01)
    M.cil("borne_2", 0.06, 0.32, (xp2, YC, 2.46), prata, bevel=0.01)

    # resistência: fio-espiral de borne a borne
    n = int(HEL_VOLTAS * 24)
    hel = []
    for k in range(n + 1):
        a = 2 * math.pi * HEL_VOLTAS * k / n
        z = HEL_Z0 + (HEL_Z1 - HEL_Z0) * k / n
        hel.append((XD + HEL_R * math.cos(a), YC + HEL_R * math.sin(a), z))
    hel_topo_para_base = hel[::-1]
    pts_res = [(xp1, YC, ZT)] + hel_topo_para_base + [(xp2, YC, HEL_Z0), (xp2, YC, ZT)]
    ra = M.curva("resistencia", pts_res, 0.04, resist)
    rb = M.curva("resistencia_b", pts_res, 0.04, resist)
    for o, tag in ((ra, "a"), (rb, "b")):
        cd = o.data
        cd.bevel_factor_mapping_start = cd.bevel_factor_mapping_end = "SPLINE"
    rb.data.bevel_factor_start = 1.0
    rb.data.bevel_factor_end = 1.0
    meio = _comprimento_ate(pts_res, 0.5)

    # fios de entrada / meio / saída
    pts_in = [(-2.2, YC, Z_FIO), (XE - 0.22, YC, Z_FIO), (XE - 0.22, YC, 2.6)]
    pts_mid = [(XE + 0.22, YC, Z_FIO), (xp1, YC, Z_FIO), (xp1, YC, 2.6)]
    pts_out = [(xp2, YC, Z_FIO), (1.8, YC, Z_FIO)]
    M.curva("fio_entrada", pts_in, 0.035, fio)
    M.curva("fio_meio", pts_mid, 0.035, fio)
    M.curva("fio_saida", pts_out, 0.035, fio)
    M.esfera("fio_ponta_in", 0.05, pts_in[0], fio)
    M.esfera("fio_ponta_out", 0.05, pts_out[-1], fio)

    # trajeto da corrente (curva invisível) e pontos amarelos presos por driver
    z_fech = Z_DIA1 + 0.27
    caminho = ([(-2.2, YC, Z_FIO), (XE - 0.22, YC, Z_FIO), (XE - 0.22, YC, z_fech),
                (XE + 0.22, YC, z_fech), (XE + 0.22, YC, Z_FIO), (xp1, YC, Z_FIO)]
               + pts_res + [(xp2, YC, Z_FIO), (1.8, YC, Z_FIO)])
    cam = M.curva("trajeto_corrente", caminho, 0, None, visivel=False)
    cam.hide_viewport = False
    ND = 28
    for i in range(ND):
        d = M.esfera(f"corrente_{i}", 0.05, (0, 0, 0), ponto)
        d.scale = (0.001,) * 3
        fc = d.constraints.new("FOLLOW_PATH")
        fc.target = cam
        fc.use_fixed_location = True
        fc.use_curve_follow = False
        drv = fc.driver_add("offset_factor").driver
        drv.type = "SCRIPTED"
        drv.expression = f"(frame * 0.011 + {i / ND:.5f}) % 1.0"

    # faísca e fumaça (queimar)
    M.esfera("faisca", 0.11, tuple(meio), faisca_m, (1, 1, 1)).scale = (0.001,) * 3
    for i in range(3):
        f = M.esfera(f"fumaca_{i}", 0.13, (meio.x + 0.05 * (i - 1), meio.y, meio.z + 0.3), fumaca_m)
        f.scale = (0.001,) * 3

    # luz de calor (brilho da resistência)
    ld = bpy.data.lights.new(f"{pre}.luz_calor", "POINT")
    ld.energy = 0.0
    ld.color = (1.0, 0.35, 0.08)
    ld.shadow_soft_size = 0.25
    ld.use_shadow = False
    lo = bpy.data.objects.new(f"{pre}.luz_calor", ld)
    bpy.context.collection.objects.link(lo)
    lo.location = (XD, YC - 0.3, 1.75)
    M.reg_obj(lo, "luz_calor")

    # crivo/espalhador + jatos
    ZC = 0.85
    M.esfera("crivo", 0.78, (XD, YC, ZC), laranja, (1, 1, 0.35))
    M.cil("crivo_aro", 0.8, 0.07, (XD, YC, ZC + 0.02), branco, bevel=0.02, seg=48)
    posj = [(0.0, 0.0)] + [(0.42 * math.cos(a), 0.42 * math.sin(a)) for a in
                           [2 * math.pi * k / 8 for k in range(8)]]
    for i, (dx, dy) in enumerate(posj):
        r = math.hypot(dx, dy)
        zsup = ZC - 0.78 * 0.35 * math.sqrt(max(0.0, 1 - (r / 0.78) ** 2)) + 0.03
        # cilindro aponta para -z: gira 180 graus em x e abre levemente ao sair do centro
        ix = math.radians(7) * (dx / r if r else 0)
        iy = math.radians(7) * (dy / r if r else 0)
        rot = (math.pi + iy, ix, 0)
        j = M.cil(f"jato_{i}", 0.05, 1.0, (XD + dx, YC + dy, zsup), agua_q, rot, origem="base", seg=12)
        j.scale = (0.001,) * 3

    if did:
        _extras_didaticos(raiz, M, branco, laranja, prata)
    raiz.location = local
    raiz.scale = (escala,) * 3
    if did:
        # Follow Path soma a posicao do pai: cancela a transformacao da raiz para a corrente ficar no lugar
        bpy.context.view_layer.update()
        inv = raiz.matrix_world.inverted()
        for o in raiz.children:
            if str(o.get("peca", "")).startswith("corrente_"):
                o.matrix_parent_inverse = inv
    raiz["n_jatos"] = len(posj)
    raiz["n_pontos"] = ND
    for tag in ("agua", "diafragma", "corrente", "calor", "queimar", "jato", "membrana", "halo", "frio", "faixa"):
        raiz[tag] = 0.0
    agua_nivel(raiz, 0.0)
    diafragma(raiz, 0.0)
    corrente(raiz, 0.0)
    calor(raiz, 0.0)
    queimar(raiz, 0.0)
    jato(raiz, 0.0)
    if did:
        membrana_(raiz, 0.0)
        halo_calor(raiz, 0.0)
        frio(raiz, 0.0)
        faixa_saida(raiz, 0.0)
        seletor(raiz, 0.0)
    return raiz


# ---------- acesso a peças ----------
def peca(c, nome):
    for o in c.children_recursive:
        if o.get("peca") == nome:
            return o
    raise KeyError(nome)


def _mat_de(c, nome):
    return bpy.data.materials[f"{c['pre']}.{nome}"]


def _set(dono, attr, val, frame=None):
    setattr(dono, attr, val)
    if frame is not None:
        dono.keyframe_insert(attr, frame=frame)


def _vis(o, visivel, frame=None):
    """Liga/desliga o render do objeto (evita restos de escala ~0)."""
    o.hide_render = not visivel
    o.hide_viewport = not visivel
    if frame is not None:
        o.keyframe_insert("hide_render", frame=frame)
        o.keyframe_insert("hide_viewport", frame=frame)


def _setmat(m, entrada, val, frame=None):
    s = _bsdf(m).inputs[entrada]
    s.default_value = val
    if frame is not None:
        s.keyframe_insert("default_value", frame=frame)


def _lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))


# ---------- estados (parâmetros 0..1) ----------
def agua_nivel(c, v, frame=None):
    """Enche cano -> câmara de pressão -> canal -> câmara de aquecimento (0 vazio, 1 cheio)."""
    v = _clamp(v)
    f = {"agua_cano": _clamp(v / 0.2), "agua_pressao": _clamp((v - 0.2) / 0.35),
         "agua_canal": _clamp((v - 0.55) / 0.1), "agua_aquecimento": _clamp((v - 0.65) / 0.35)}
    did = c.get("modo") == "didatico"
    for nome, t in f.items():
        if did and nome == "agua_pressao":
            continue
        o = peca(c, nome)
        _set(o, "scale", (1.0, 1.0, max(t, 0.001)), frame)
        _vis(o, t > 0, frame)
    c["agua"] = v
    if did:
        _pressao_agua(c, frame)


def diafragma(c, v, frame=None):
    """0 = embaixo (contato aberto); 1 = em cima (contato fechado)."""
    v = _clamp(v)
    o = peca(c, "diafragma")
    _set(o, "location", (XE, YC, Z_DIA0 + (Z_DIA1 - Z_DIA0) * v), frame)
    c["diafragma"] = v
    if c.get("modo") == "didatico":
        _pressao_agua(c, frame)


def corrente(c, v, frame=None):
    """Pontos amarelos no fio e na resistência (0 some, 1 cheio). O movimento é por driver do frame."""
    v = _clamp(v)
    s = max(v, 0.001)
    for i in range(c["n_pontos"]):
        o = peca(c, f"corrente_{i}")
        _set(o, "scale", (s, s, s), frame)
        _vis(o, v > 0, frame)
    _setmat(_mat_de(c, "corrente"), "Emission Strength", 4.0 * v, frame)
    c["corrente"] = v


def calor(c, v, frame=None):
    """Resistência de cinza metálico a laranja brilhante; água da câmara e dos jatos de azul a laranja."""
    v = _clamp(v)
    m = _mat_de(c, "resistencia")
    if c.get("modo") == "didatico":
        # metal imerso: continua metalico, ganha so um brilho quente leve (o calor aparece nos halos)
        _setmat(m, "Base Color", (*_lerp((0.80, 0.77, 0.74), (0.95, 0.62, 0.42), v), 1), frame)
        _setmat(m, "Emission Strength", 1.8 * v, frame)
        _setmat(m, "Metallic", 1.0 - 0.25 * v, frame)
        luz = peca(c, "luz_calor")
        luz.data.energy = 45.0 * v
        if frame is not None:
            luz.data.keyframe_insert("energy", frame=frame)
        c["calor"] = v
        halo_calor(c, v, frame)
        return
    _setmat(m, "Base Color", (*_lerp((0.55, 0.57, 0.62), (1.0, 0.12, 0.0), v), 1), frame)
    _setmat(m, "Emission Strength", 3.0 * v, frame)
    _setmat(m, "Metallic", 0.9 * (1 - v), frame)
    q = _mat_de(c, "agua_quente")
    _setmat(q, "Base Color", (*_lerp((0.05, 0.4, 1.0), (1.0, 0.22, 0.03), v), 1), frame)
    _setmat(q, "Emission Color", (*_lerp((0.02, 0.25, 1.0), (1.0, 0.25, 0.02), v), 1), frame)
    _setmat(q, "Emission Strength", 0.5 + 0.7 * v, frame)
    luz = peca(c, "luz_calor")
    luz.data.energy = 60.0 * v
    if frame is not None:
        luz.data.keyframe_insert("energy", frame=frame)
    c["calor"] = v


def queimar(c, v, frame=None):
    """Resistência fica branca (0..0.5) e se parte (0.4..1): some um trecho, com faísca e fumaça."""
    v = _clamp(v)
    m = _mat_de(c, "resistencia")
    branco = _clamp(v / 0.5)
    if v > 0:
        _setmat(m, "Emission Color", (*_lerp((1.0, 0.15, 0.0), (1.0, 0.8, 0.55), branco), 1), frame)
        _setmat(m, "Emission Strength", 3.0 + 2.0 * branco, frame)
        _setmat(m, "Base Color", (*_lerp((1.0, 0.2, 0.01), (1.0, 0.95, 0.9), branco), 1), frame)
    else:
        _setmat(m, "Emission Color", (1.0, 0.15, 0.0, 1), frame)
    ab = _clamp((v - 0.4) / 0.6)
    gap = 0.07 * ab
    a, b = peca(c, "resistencia").data, peca(c, "resistencia_b").data
    _set(a, "bevel_factor_end", 0.5 - gap if ab > 0 else 1.0, frame)
    _set(b, "bevel_factor_start", 0.5 + gap if ab > 0 else 1.0, frame)
    _set(b, "bevel_factor_end", 1.0, frame)
    sp = 4 * ab * (1 - ab)
    fa = peca(c, "faisca")
    _set(fa, "scale", (max(sp, 0.001),) * 3, frame)
    _vis(fa, sp > 0.01, frame)
    _setmat(_mat_de(c, "faisca"), "Emission Strength", 15.0 * sp, frame)
    for i in range(3):
        o = peca(c, f"fumaca_{i}")
        s = max(ab * (0.6 + 0.2 * i), 0.001)
        _set(o, "scale", (s, s, s), frame)
        _vis(o, ab > 0, frame)
        _set(o, "location", (o.location.x, o.location.y, peca(c, "faisca").location.z + (0.1 + 0.15 * i) * ab), frame)
    c["queimar"] = v


def jato(c, vazao, frame=None):
    """Jatos saindo do crivo: quantidade e espessura crescem com a vazão (0 nada, 1 todos)."""
    vz = _clamp(vazao)
    nj = c["n_jatos"]
    for i in range(nj):
        t = _clamp(vz * nj - i)
        esp = (0.45 + 0.55 * vz) * t
        comp = (0.6 + 0.4 * vz) * t
        o = peca(c, f"jato_{i}")
        _set(o, "scale", (max(esp, 0.001), max(esp, 0.001), max(comp, 0.001)), frame)
        _vis(o, t > 0, frame)
    c["jato"] = vz


def aplicar_estado(c, agua=0, diafragma_=0, corrente_=0, calor_=0, queimar_=0, jato_=0, frame=None):
    """Atalho: aplica todos os estados de uma vez (e keyframa se frame for dado)."""
    agua_nivel(c, agua, frame)
    diafragma(c, diafragma_, frame)
    corrente(c, corrente_, frame)
    calor(c, calor_, frame)
    queimar(c, queimar_, frame)
    jato(c, jato_, frame)


# =====================================================================================
# MODO DIDATICO (EP004): agua transparente + sobreposicoes de temperatura
# =====================================================================================
def _mat_brilho(nome, cor, forca=2.0, opac=1.0):
    """Casca de brilho suave: mais opaca no centro, some na borda (halo)."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*cor, 1)
    emi.inputs["Strength"].default_value = forca
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    rp = nt.nodes.new("ShaderNodeMapRange")
    rp.inputs["From Min"].default_value = 0.0
    rp.inputs["From Max"].default_value = 1.0
    rp.inputs["To Min"].default_value = opac
    rp.inputs["To Max"].default_value = 0.0
    nt.links.new(lw.outputs["Facing"], rp.inputs["Value"])
    nt.links.new(rp.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emi.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    for attr, val in (("surface_render_method", "BLENDED"), ("use_transparency_overlap", True),
                      ("use_transparent_shadow", False), ("use_backface_culling", True)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    return m


def _emissao(m, cor=None, forca=None, frame=None):
    e = [n for n in m.node_tree.nodes if n.type == "EMISSION"][0]
    if cor is not None:
        e.inputs["Color"].default_value = (*cor, 1)
        if frame is not None:
            e.inputs["Color"].keyframe_insert("default_value", frame=frame)
    if forca is not None:
        e.inputs["Strength"].default_value = forca
        if frame is not None:
            e.inputs["Strength"].keyframe_insert("default_value", frame=frame)


def _mat_didatico(c, nome):
    return bpy.data.materials[f"{c['pre']}.{nome}"]


def _extras_didaticos(raiz, M, branco, laranja, prata):
    pre = raiz["pre"]
    verde = bpy.data.materials[f"{pre}.borracha"]
    dia = None
    for o in raiz.children:
        if o.get("peca") == "diafragma":
            dia = o
    # furo central na base da camara e no espalhador (a camera/agua atravessa em s4)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.14, depth=1.3, vertices=24, location=(XD, YC, 0.85))
    corte = bpy.context.object
    M.reg(corte, "corte_furo")
    corte.hide_render = True
    corte.display_type = "WIRE"
    for o in raiz.children:
        if o.get("peca") in ("carcaca_base", "crivo", "crivo_aro"):
            bm = o.modifiers.new("furo", "BOOLEAN")
            bm.operation = "DIFFERENCE"
            bm.object = corte
            bm.solver = "EXACT"
    # membrana que estufa (lente verde presa ao diafragma)
    me = M.esfera("membrana", RE - 0.05, (XE, YC, Z_DIA0 + 0.03), verde, pai=dia)
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.001], context="VERTS")
    bm.to_mesh(me.data)
    bm.free()
    me.scale = (1, 1, 0.15)
    # halos de calor (3 cascas) em volta da resistencia
    mh = _mat_brilho(f"{pre}.halo", (1.0, 0.38, 0.05), 1.0, 0.55)
    for i in range(3):
        h = M.esfera(f"halo_{i}", 1.0, (XD, YC, 1.78), mh)
        h.scale = (0.5, 0.5, 0.6)
    # halos de agua fria (entrada e camara de pressao)
    mf = _mat_brilho(f"{pre}.frio", (0.20, 0.55, 1.0), 1.0, 0.45)
    f0 = M.esfera("frio_0", 1.0, (-2.0, YC, 1.3), mf)
    f0.scale = (0.62, 0.21, 0.21)
    f1 = M.esfera("frio_1", 1.0, (XE, YC, 1.27), mf)
    f1.scale = (0.40, 0.32, 0.16)
    # faixa de temperatura na saida (cone sob o espalhador)
    mfx = _mat_brilho(f"{pre}.faixa", (1.0, 0.5, 0.1), 1.0, 0.85)
    bpy.ops.mesh.primitive_cone_add(radius1=0.95, radius2=0.55, depth=1.1, vertices=48, location=(XD, YC, 0.08))
    fx = bpy.context.object
    for p in fx.data.polygons:
        p.use_smooth = True
    M.reg(fx, "faixa_saida", mfx)
    # seletor verao/inverno (botao giratorio na frente)
    emp = bpy.data.objects.new("seletor", None)
    bpy.context.collection.objects.link(emp)
    emp.location = (1.12, -0.40, 2.0)
    M.reg_obj(emp, "seletor")
    M.cil("seletor_base", 0.13, 0.07, (1.12, -0.40, 2.0), prata, rot=(math.pi / 2, 0, 0), bevel=0.012, pai=emp)
    mp = _mat(pre, "ponta_seletor", LARANJA, 0.3, emis=0.8)
    M.caixa("seletor_ponta", (0.035, 0.05, 0.12), (1.12, -0.44, 2.05), mp, 0.01, pai=emp)


def _pressao_agua(c, frame=None):
    """Agua da camara de pressao fica so ABAIXO do diafragma (lado seco em cima)."""
    o = peca(c, "agua_pressao")
    nivel = _clamp((c["agua"] - 0.2) / 0.35)
    zdia = Z_DIA0 + (Z_DIA1 - Z_DIA0) * c["diafragma"] - 0.035
    h = max(0.0, zdia - (ZB + 0.02)) * nivel
    _set(o, "scale", (1.0, 1.0, max(h / (ZT - ZB - 0.04), 0.001)), frame)
    _vis(o, h > 0.002, frame)


def membrana_(c, v, frame=None):
    """0 plana; 1 bem estufada (deforma pela pressao da agua)."""
    v = _clamp(v)
    o = peca(c, "membrana")
    _set(o, "scale", (1.0, 1.0, 0.15 + 0.55 * v), frame)
    c["membrana"] = v


def halo_calor(c, v, frame=None):
    """Halo laranja se espalhando a partir do fio para a agua ao redor (sobreposicao didatica)."""
    v = _clamp(v)
    m = _mat_didatico(c, "halo")
    _emissao(m, forca=0.20 + 1.1 * v, frame=frame)
    for i, k in enumerate((1.0, 0.72, 0.48)):
        o = peca(c, f"halo_{i}")
        f = (0.42 + 0.58 * v) * k
        _set(o, "scale", (0.46 * f + 0.04, 0.44 * f + 0.04, 0.60 * f + 0.05), frame)
        _vis(o, v > 0.02, frame)
    c["halo"] = v


def frio(c, v, frame=None):
    """Brilho azul suave (agua fria) na entrada e na camara de pressao."""
    v = _clamp(v)
    m = _mat_didatico(c, "frio")
    _emissao(m, forca=0.10 + 0.55 * v, frame=frame)
    for i in range(2):
        o = peca(c, f"frio_{i}")
        _vis(o, v > 0.02, frame)
    c["frio"] = v


def cor_temperatura(t):
    """0 azul (frio) -> 0.5 ambar -> 1 laranja forte."""
    if t < 0.5:
        return _lerp((0.20, 0.55, 1.0), (1.0, 0.62, 0.15), t / 0.5)
    return _lerp((1.0, 0.62, 0.15), (1.0, 0.22, 0.03), (t - 0.5) / 0.5)


def faixa_saida(c, t, frame=None):
    """Faixa de temperatura sob o espalhador: cor e intensidade crescem com t (0..1)."""
    t = _clamp(t)
    m = _mat_didatico(c, "faixa")
    _emissao(m, cor=cor_temperatura(t), forca=0.2 + 1.7 * t, frame=frame)
    o = peca(c, "faixa_saida")
    _set(o, "scale", (0.85 + 0.2 * t, 0.85 + 0.2 * t, 0.8 + 0.3 * t), frame)
    _vis(o, t > 0.02, frame)
    c["faixa"] = t


def seletor(c, v, frame=None):
    """Botao verao (0) / inverno (1): a ponta gira de um lado ao outro."""
    o = peca(c, "seletor")
    _set(o, "rotation_euler", (0, math.radians(55 - 110 * _clamp(v)), 0), frame)


# ---------- tracadores de fluxo (bolhas que a corrente leva) ----------
def _trajeto():
    pts = [(-2.45, YC, 1.30), (XE, YC, 1.30), (XD - 0.43, YC, 1.30)]
    n, voltas = 30, 1.5
    for k in range(1, n + 1):
        a = math.pi + 2 * math.pi * voltas * k / n
        z = 1.30 + (2.15 - 1.30) * k / n
        pts.append((XD + 0.43 * math.cos(a), YC + 0.43 * math.sin(a), z))
    pts += [(XD + 0.2, YC, 2.20), (XD, YC, 2.18), (XD, YC, 1.60), (XD, YC, 1.0), (XD, YC, 0.55),
            (XD + 0.12, YC, 0.05), (XD + 0.25, YC, -0.45)]
    seg = [(Vector(pts[i + 1]) - Vector(pts[i])).length for i in range(len(pts) - 1)]
    tot = sum(seg)
    acum = [0.0]
    for s in seg:
        acum.append(acum[-1] + s)
    return pts, [a / tot for a in acum], tot


def _pos_trajeto(pts, acum, u):
    u = max(0.0, min(1.0, u))
    for i in range(len(pts) - 1):
        if acum[i + 1] >= u:
            t = (u - acum[i]) / max(acum[i + 1] - acum[i], 1e-9)
            return Vector(pts[i]).lerp(Vector(pts[i + 1]), t)
    return Vector(pts[-1])


class Fluxo:
    """Bolhas transparentes que a agua leva: entrada -> camara de pressao -> canal -> em volta da bobina ->
    desce pelo eixo -> espalhador. A cor segue a temperatura (azul antes da bobina, laranja depois,
    proporcional a `calor`). Registre `atualizar(frame)` num handler (ver cenario_banheiro.registrar)."""

    def __init__(self, c, n=14, raio=0.05, nome="fluxo"):
        self.c = c
        self.pts, self.acum, self.tot = _trajeto()
        self.u_a = self.acum[3]
        self.u_b = self.acum[3 + 30]
        self.u_c0 = self.acum[37]      # depois de passar pela bobina, a agua volta ao aspecto transparente
        self.u_c1 = self.acum[39]
        self.limpar = True
        self.f_tempo = lambda f: float(f)
        self.f_calor = lambda f: 0.0
        self.f_ate = lambda f: 1.0
        self.f_vis = lambda f: 1.0
        self.vel = 1.0 / 190.0     # percursos por quadro
        m = bpy.data.materials.new(f"{c['pre']}.fluxo")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        oi = m.node_tree.nodes.new("ShaderNodeObjectInfo")
        m.node_tree.links.new(oi.outputs["Color"], b.inputs["Base Color"])
        m.node_tree.links.new(oi.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Roughness"].default_value = 0.1
        b.inputs["Emission Strength"].default_value = 1.4
        b.inputs["Alpha"].default_value = 0.78
        for attr, val in (("surface_render_method", "BLENDED"), ("use_transparency_overlap", True),
                          ("use_transparent_shadow", False), ("use_backface_culling", True)):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
        self.itens = []
        for i in range(n):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=raio, segments=16, ring_count=8, location=(0, 0, 0))
            o = bpy.context.object
            o.name = f"{c.name}.{nome}_{i}"
            o.data.materials.append(m)
            for p in o.data.polygons:
                p.use_smooth = True
            o.parent = c
            o.scale = (0.001,) * 3
            self.itens.append(dict(o=o, fase=i / n, esc=0.8 + 0.5 * ((i * 7) % 5) / 4.0))

    def configurar(self, tempo=None, calor=None, ate=None, visivel=None):
        if tempo:
            self.f_tempo = tempo
        if calor:
            self.f_calor = calor
        if ate:
            self.f_ate = ate
        if visivel:
            self.f_vis = visivel

    def atualizar(self, f):
        tau = self.f_tempo(f)
        calor = self.f_calor(f)
        ate = self.f_ate(f)
        vis = self.f_vis(f)
        for d in self.itens:
            u = (tau * self.vel + d["fase"]) % 1.0
            o = d["o"]
            if u > ate or vis <= 0.01:
                o.scale = (0.0005,) * 3
                o.hide_render = True
                continue
            o.hide_render = False
            o.location = _pos_trajeto(self.pts, self.acum, u)
            quente = _clamp((u - self.u_a) / max(self.u_b - self.u_a, 1e-6)) * calor
            cor = cor_temperatura(quente)
            if self.limpar:
                cor = _lerp(cor, (0.70, 0.90, 1.0), _clamp((u - self.u_c0) / max(self.u_c1 - self.u_c0, 1e-6)))
            o.color = (*cor, 1.0)
            e = d["esc"] * vis
            o.scale = (e, e, e)
