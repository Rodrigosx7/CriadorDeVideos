"""Casa SIMPLIFICADA em corte (maquete / casa de bonecas) do Na Pratica.

Silhueta inequivoca de casa: telhado de duas aguas em telhas quentes, 2 comodos cortados ao meio (banheiro de
azulejo azul-marinho + quarto), caixa-d'agua azul sob o telhado (forro), cano de vidro descendo pela parede ate o
registro cromado e o chuveiro branco redondo (os MESMOS de cenario_banheiro), chao/grama e ceu claro em gradiente.

Uso:
    import cenario_casa_corte as cc
    d = cc.construir()
    d["caminho"]                      # pontos (mundo) do percurso: saida da caixa -> registro -> entrada do chuveiro
    d["acum"]                         # fracao acumulada (por comprimento) em cada ponto do percurso
    cc.ponto_no_caminho(d, 0.0..1.0)  # posicao ao longo do percurso (por comprimento)
    cc.agua_ate(d, frac, frame)       # enche o cano depois do registro ate essa fracao (keyframe)
    d["bolha"], d["rastro"]           # esferas para animar (a cena da os keyframes)
    d["centro_casa"], d["caixa_pos"]  # para a camera

Eixos como em cenario_banheiro (parede de fundo em y = 0.95, camera em -y). O banheiro e o comodo da ESQUERDA
(interior x -0.65..1.95); o quarto fica a direita.
"""
import math

import bpy
from mathutils import Vector

import cenario_banheiro as bh
from cenario_banheiro import RAD, Y_PAREDE

# ---- cores
PAREDE = (0.93, 0.85, 0.70)      # parede em corte (creme)
QUARTO = (0.96, 0.80, 0.50)      # fundo do quarto (amarelo-pessego)
CONCRETO = (0.55, 0.57, 0.60)
TELHA1 = (0.80, 0.30, 0.14)
TELHA2 = (0.42, 0.13, 0.07)
GRAMA = (0.33, 0.62, 0.24)

# ---- medidas
ZL0, ZL1 = 2.75, 3.00            # forro (laje): face de baixo / de cima
R_TELHADO = 2.15                 # altura do cume acima da laje
PROF0, PROF1 = -1.35, 1.05       # frente (corte) e fundo da casa (y)
X_BANHO0, X_BANHO1 = -0.65, 1.95     # interior do banheiro
X_QUARTO0, X_QUARTO1 = 2.15, 4.75    # interior do quarto
XC = (X_BANHO0 + X_QUARTO1) / 2      # eixo do telhado (2.05)
MEIA = XC - (X_BANHO0 - 0.20)        # meia largura externa (paredes)
R_CANO, R_AGUA, R_BOLHA = 0.17, 0.125, 0.20


def _curva(pts, raio, m, nome, pai=None, caps=True, bevel_res=4):
    cd = bpy.data.curves.new(nome, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = raio
    cd.bevel_resolution = bevel_res
    cd.use_fill_caps = caps
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, (x, y, z) in zip(sp.points, pts):
        p.co = (x, y, z, 1)
    cd.bevel_factor_mapping_start = cd.bevel_factor_mapping_end = "SPLINE"
    o = bpy.data.objects.new(nome, cd)
    bpy.context.collection.objects.link(o)
    cd.materials.append(m)
    if pai:
        o.parent = pai
    return o


def _comprimentos(pts):
    seg = [(Vector(pts[i + 1]) - Vector(pts[i])).length for i in range(len(pts) - 1)]
    tot = sum(seg)
    acum = [0.0]
    for s in seg:
        acum.append(acum[-1] + s / tot)
    return acum, tot


def ponto_no_caminho(d, frac):
    """Posicao (Vector, mundo) a `frac` (0..1) do comprimento do percurso completo."""
    pts, acum = d["caminho"], d["acum"]
    frac = max(0.0, min(1.0, frac))
    for i in range(len(pts) - 1):
        if acum[i + 1] >= frac:
            t = (frac - acum[i]) / max(acum[i + 1] - acum[i], 1e-9)
            return Vector(pts[i]).lerp(Vector(pts[i + 1]), t)
    return Vector(pts[-1])


def agua_ate(d, frac, frame=None):
    """Enche o cano (depois do registro) ate `frac` (0..1) do percurso total."""
    v = max(d["f_registro"], min(1.0, frac))
    d["agua_baixa"].data.bevel_factor_end = v
    if frame is not None:
        d["agua_baixa"].data.keyframe_insert("bevel_factor_end", frame=frame)


# ---------------------------------------------------------------- materiais
def _mat_telha():
    m = bpy.data.materials.new("telha")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.55
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w = nt.nodes.new("ShaderNodeTexWave")
    w.wave_type, w.bands_direction, w.wave_profile = "BANDS", "X", "SAW"
    w.inputs["Scale"].default_value = 1.15
    w.inputs["Distortion"].default_value = 0.0
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.interpolation = "LINEAR"
    rp.color_ramp.elements[0].position = 0.0
    rp.color_ramp.elements[0].color = (*TELHA1, 1)
    rp.color_ramp.elements[1].position = 1.0
    rp.color_ramp.elements[1].color = (*TELHA2, 1)
    e = rp.color_ramp.elements.new(0.78)
    e.color = (*TELHA1, 1)
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    nt.links.new(w.outputs["Fac"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    return m


def _mat_ceu(nome="ceu"):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.06
    rp.color_ramp.elements[0].color = (0.92, 0.97, 1.0, 1)
    rp.color_ramp.elements[1].position = 0.34
    rp.color_ramp.elements[1].color = (0.50, 0.74, 0.97, 1)
    nt.links.new(tc.outputs["Generated"], sp.inputs["Vector"])
    nt.links.new(sp.outputs["Y"], rp.inputs["Fac"])
    nt.links.new(rp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def _prisma_tri(pts, y0, y1, m, pai, nome):
    """Prisma triangular: triangulo (x,z) extrudado de y0 a y1."""
    v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    f = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    me = bpy.data.meshes.new(nome)
    me.from_pydata(v, [], f)
    me.update()
    me.materials.append(m)
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = False
    o.parent = pai
    return o


def _nuvem(x, z, y, esc, m, pai):
    for dx, dz, r in ((0, 0, 1.0), (0.9, -0.1, 0.8), (-0.9, -0.1, 0.75), (0.4, 0.4, 0.7), (-0.35, 0.35, 0.6)):
        bh.esf(r * esc, (x + dx * esc, y, z + dz * esc), m, esc=(1, 0.5, 0.7), pai=pai, nome="nuvem", seg=16)


def _arvore(x, y, esc, pai, tronco, folha):
    bh.cil(0.13 * esc, 1.0 * esc, (x, y, -0.22 + 0.5 * esc), tronco, pai=pai, nome="tronco", seg=12)
    bh.esf(0.75 * esc, (x, y, -0.22 + 1.45 * esc), folha, esc=(1, 1, 1.1), pai=pai, nome="copa", seg=16)
    bh.esf(0.5 * esc, (x + 0.35 * esc, y - 0.1, -0.22 + 1.1 * esc), folha, pai=pai, nome="copa2", seg=14)


def construir(pos=(0, 0, 0), largura=2.6, nome="Casa", cx0=0.65):
    ox, oy, oz = pos
    raiz = bh.vazio(pos, nome)
    meio_y = (PROF0 + PROF1) / 2
    prof = PROF1 - PROF0

    # ---------------- banheiro (mesmo azulejo / registro / chuveiro das outras cenas)
    banho = bh.construir(pos=(0, 0, 0), largura=largura, altura=ZL0, piso=False, nome="Banheiro", cx=cx0)
    banho["raiz"].parent = raiz
    parede = bh.mat("casa_parede", PAREDE, 0.6)
    concreto = bh.mat("casa_concreto", CONCRETO, 0.7)
    fundo_q = bh.mat("casa_fundo_quarto", QUARTO, 0.7)
    piso_b = bh.mat("casa_piso_banho", (0.10, 0.18, 0.36), 0.3, coat=0.3)
    piso_q = bh.mat("casa_piso_quarto", (0.60, 0.38, 0.20), 0.5)
    rodape = bh.mat("rodape", (0.78, 0.84, 0.94), 0.35)
    grama = bh.mat("casa_grama", GRAMA, 0.9)
    telha = _mat_telha()

    # chao: grama + base de concreto da casa
    bh.caixa((70, 46, 1.0), (XC, -7.0, -0.22 - 0.5), grama, 0.0, raiz, "grama")
    bh.caixa((2 * MEIA + 0.5, prof + 0.5, 0.22), (XC, meio_y, -0.11), concreto, 0.03, raiz, "base_casa")
    bh.caixa((largura, prof, 0.05), (cx0, meio_y, 0.025), piso_b, 0.0, raiz, "piso_banho")
    bh.caixa((X_QUARTO1 - X_QUARTO0, prof, 0.05), ((X_QUARTO0 + X_QUARTO1) / 2, meio_y, 0.025), piso_q, 0.0, raiz,
             "piso_quarto")
    bh.caixa((largura, 0.05, 0.16), (cx0, Y_PAREDE - 0.03, 0.08), rodape, 0.01, raiz, "rodape_banho")
    # paredes em corte: externas e divisoria (corte creme, bem visivel)
    for xw in (X_BANHO0 - 0.10, XC, X_QUARTO1 + 0.10):
        bh.caixa((0.20, prof, ZL0), (xw, meio_y, ZL0 / 2), parede, 0.02, raiz, "parede_corte")
    # fundo do quarto e fundo (atras) do banheiro
    bh.caixa((X_QUARTO1 - X_QUARTO0, 0.10, ZL0), ((X_QUARTO0 + X_QUARTO1) / 2, Y_PAREDE + 0.05, ZL0 / 2), fundo_q,
             0.0, raiz, "fundo_quarto")
    bh.caixa((largura, 0.10, ZL0), (cx0, Y_PAREDE + 0.06, ZL0 / 2), parede, 0.0, raiz, "fundo_banho")
    # forro (laje) com furo para o cano
    xs = bh.POS_REGISTRO[0]
    gap = R_CANO + 0.05
    x_ext0, x_ext1 = X_BANHO0 - 0.20, X_QUARTO1 + 0.20
    bh.caixa((xs - gap - x_ext0, prof, ZL1 - ZL0), ((x_ext0 + xs - gap) / 2, meio_y, (ZL0 + ZL1) / 2), parede, 0.015,
             raiz, "laje_e")
    bh.caixa((x_ext1 - xs - gap, prof, ZL1 - ZL0), ((xs + gap + x_ext1) / 2, meio_y, (ZL0 + ZL1) / 2), parede, 0.015,
             raiz, "laje_d")

    # ---------------- quarto: janela, cama (poucos objetos)
    branco = bh.mat("casa_branco", (0.96, 0.96, 0.98), 0.4)
    vidro_j = bh.mat("janela_ceu", (0.62, 0.82, 0.98), 0.1, emis=0.8, emis_cor=(0.62, 0.82, 0.98))
    qx = (X_QUARTO0 + X_QUARTO1) / 2
    yb = Y_PAREDE - 0.01
    bh.caixa((0.95, 0.04, 0.95), (qx + 0.55, yb, 1.65), branco, 0.015, raiz, "janela_moldura")
    bh.caixa((0.80, 0.03, 0.80), (qx + 0.55, yb - 0.02, 1.65), vidro_j, 0.0, raiz, "janela_vidro")
    bh.caixa((0.05, 0.05, 0.82), (qx + 0.55, yb - 0.04, 1.65), branco, 0.0, raiz, "janela_v")
    bh.caixa((0.82, 0.05, 0.05), (qx + 0.55, yb - 0.04, 1.65), branco, 0.0, raiz, "janela_h")
    madeira = bh.mat("cama_madeira", (0.45, 0.26, 0.14), 0.5)
    colchao = bh.mat("cama_colchao", (0.98, 0.96, 0.92), 0.6)
    coberta = bh.mat("cama_coberta", (0.15, 0.55, 0.62), 0.6)
    bh.caixa((1.55, 0.95, 0.30), (qx - 0.35, 0.40, 0.20), madeira, 0.02, raiz, "cama_base")
    bh.caixa((1.50, 0.90, 0.16), (qx - 0.35, 0.40, 0.44), colchao, 0.04, raiz, "cama_colchao")
    bh.caixa((1.00, 0.94, 0.10), (qx - 0.12, 0.40, 0.56), coberta, 0.04, raiz, "cama_coberta")
    bh.caixa((0.35, 0.60, 0.12), (qx - 0.90, 0.40, 0.58), branco, 0.05, raiz, "cama_travesseiro")
    bh.caixa((0.10, 0.95, 0.80), (qx - 1.15, 0.40, 0.55), madeira, 0.02, raiz, "cama_cabeceira")

    # ---------------- telhado de duas aguas
    th = math.atan2(R_TELHADO, MEIA)
    slope = math.hypot(MEIA, R_TELHADO)
    ext = 0.55
    Ls = slope + ext + 0.18
    esp = 0.24
    apex = Vector((XC, 0.0, ZL1 + R_TELHADO))
    for s in (-1, 1):
        direc = Vector((s * math.cos(th), 0.0, -math.sin(th)))
        centro = apex + direc * ((slope + ext - 0.18) / 2) + Vector((0, 0, 0.0))
        o = bh.caixa((Ls, prof + 0.7, esp), (centro.x, meio_y, centro.z), telha, 0.02, raiz, "telhado")
        # s=-1 (esquerda sobe para a direita): rotacao em y negativa; s=+1: positiva
        if s == -1:
            o.rotation_euler = (0, -th, 0)
        else:
            o.rotation_euler = (0, th, 0)
    # cumeeira e oitao (parede de fundo triangular do sotao)
    bh.cil(0.17, prof + 0.7, (XC, meio_y, ZL1 + R_TELHADO + 0.12), bh.mat("cumeeira", TELHA2, 0.5),
           rot=(RAD(90), 0, 0), seg=16, pai=raiz, nome="cumeeira")
    _prisma_tri([(XC - MEIA - 0.25, ZL1), (XC + MEIA + 0.25, ZL1), (XC, ZL1 + R_TELHADO + 0.25)], Y_PAREDE,
                Y_PAREDE + 0.12, bh.mat("oitao", (0.85, 0.76, 0.62), 0.7), raiz, "oitao")

    # ---------------- caixa-d'agua azul (no sotao, sobre a laje)
    TX, TY = XC - 0.45, 0.30
    RT, HT = 0.64, 0.86
    plast = bh.mat("tanque_plastico", (0.10, 0.42, 0.95), 0.25, emis=0.15, emis_cor=(0.10, 0.4, 0.95), alpha=0.62)
    aguaT = bh.mat("tanque_agua", (0.55, 0.85, 1.0), 0.05, emis=0.35, emis_cor=(0.45, 0.78, 1.0), alpha=0.5)
    tampa = bh.mat("tanque_tampa", (0.05, 0.24, 0.72), 0.3)
    base_t = ZL1 + 0.08
    bh.cil(RT + 0.07, 0.08, (TX, TY, ZL1 + 0.04), tampa, (0, 0, 0), 48, 0.02, raiz, "tanque_base")
    bh.cil(RT, HT, (TX, TY, base_t + HT / 2), plast, (0, 0, 0), 48, 0.03, raiz, "tanque")
    bh.cil(RT - 0.06, HT * 0.66, (TX, TY, base_t + 0.03 + HT * 0.33), aguaT, (0, 0, 0), 48, 0.0, raiz, "tanque_agua")
    bh.cil(RT + 0.04, 0.10, (TX, TY, base_t + HT + 0.05), tampa, (0, 0, 0), 48, 0.02, raiz, "tanque_tampa")
    bh.cil(0.12, 0.09, (TX, TY, base_t + HT + 0.14), tampa, (0, 0, 0), 24, 0.02, raiz, "tanque_alca")

    # ---------------- percurso da agua (coordenadas locais; raiz sem rotacao)
    ys = 0.82
    zr = bh.POS_REGISTRO[2]
    xc_ch = bh.POS_CHUVEIRO[0]
    zc = bh.POS_CHUVEIRO[2] + 0.41
    z_saida = ZL1 + 0.20
    p = [(TX, ys, base_t + 0.50), (TX, ys, z_saida), (xs, ys, z_saida), (xs, ys, zr), (xc_ch, ys, zr),
         (xc_ch, ys, zc), (xc_ch, bh.POS_CHUVEIRO[1], zc), (xc_ch, bh.POS_CHUVEIRO[1], bh.POS_CHUVEIRO[2] + 0.12)]
    acum, tot = _comprimentos(p)
    caminho = [(a + ox, b + oy, c + oz) for a, b, c in p]

    vidro = bh.mat("cano_vidro", (0.85, 0.95, 1.0), 0.05, alpha=0.22)
    agua = bh.mat("cano_agua", (0.45, 0.78, 1.0), 0.05, emis=0.4, emis_cor=(0.40, 0.75, 1.0), alpha=0.6)
    _curva(p, R_CANO, vidro, "cano_vidro", raiz)
    i_reg = 3
    f_reg = acum[i_reg]
    _curva(p[: i_reg + 1], R_AGUA, agua, "agua_alta", raiz)
    agua_baixa = _curva(p, R_AGUA, agua, "agua_baixa", raiz)
    agua_baixa.data.bevel_factor_start = f_reg
    agua_baixa.data.bevel_factor_end = f_reg
    cromo = bh.mat("cromado", bh.CROMADO, 0.15, 1.0)
    for q in (p[2], p[3], p[4], p[5]):
        bh.esf(R_CANO + 0.04, q, cromo, pai=raiz, nome="junta", seg=20)

    # bolha que a corrente leva (+ rastro)
    bolha_m = bh.mat("bolha", (0.88, 0.97, 1.0), 0.03, emis=1.6, emis_cor=(0.75, 0.93, 1.0), alpha=0.92)
    bolha = bh.esf(R_BOLHA, p[0], bolha_m, pai=raiz, nome="bolha", seg=24)
    rastro = [bh.esf(r, p[0], bolha_m, pai=raiz, nome=f"bolha_r{i}", seg=16) for i, r in enumerate((0.13, 0.10, 0.07))]
    for o in [bolha] + rastro:
        o.scale = (0.001,) * 3

    # ---------------- ceu em gradiente, nuvens, arvores
    ceu = bh.plano_vertical(70, 40, XC, -3.0, 9.0, _mat_ceu(), raiz, "ceu")
    nuvem_m = bh.mat("nuvem", (1, 1, 1), 1.0, emis=1.0, emis_cor=(1, 1, 1))
    _nuvem(XC - 5.2, 6.4, 7.5, 0.9, nuvem_m, raiz)
    _nuvem(XC + 5.0, 7.6, 7.5, 1.1, nuvem_m, raiz)
    _nuvem(XC + 0.5, 9.4, 7.5, 0.8, nuvem_m, raiz)
    tronco = bh.mat("arvore_tronco", (0.40, 0.26, 0.15), 0.8)
    folha = bh.mat("arvore_folha", (0.20, 0.52, 0.20), 0.8)
    _arvore(XC - 5.2, 1.4, 1.1, raiz, tronco, folha)
    _arvore(XC + 5.3, 1.8, 1.3, raiz, tronco, folha)

    d = dict(raiz=raiz, banho=banho, caminho=[(x + ox, y + oy, z + oz) for x, y, z in p], acum=acum, comprimento=tot,
             f_registro=f_reg, agua_baixa=agua_baixa, bolha=bolha, rastro=rastro,
             tanque=(TX, TY, ZL1, RT, HT), registro_roda=banho["registro_roda"], chuveiro=banho["chuveiro"],
             bocal=(ox + bh.POS_CHUVEIRO[0], oy + bh.POS_CHUVEIRO[1], oz + bh.POS_CHUVEIRO[2] - 0.20),
             mundo_pos=pos, centro_casa=(XC + ox, 2.75 + oz), caixa_pos=(TX + ox, base_t + 0.4 + oz),
             zl1=ZL1, indices=dict(tanque=0, saida=1, topo=2, registro=3, chuv_x=4, subida=5, entra=6, fim=7))
    return d
