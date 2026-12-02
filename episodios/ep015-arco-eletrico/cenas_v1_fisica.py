"""EP015 - cenas v1, grupo "fisica": s5 (avalanche + boliche) e s7 (3 kV/mm + raio).

    blender -b --factory-startup -P cenas_v1_fisica.py -- <pasta_saida> [s5,s7] [--passo 12] [--quadros 1,13,...]

Cada montar_sN(res, rascunho) monta a cena animada inteira (frame_start=1, frame_end=n do segmento) e devolve
um dict. Tudo e relativo a comum.tp(sid, palavra) / n (a voz final vai mudar os tempos). O main renderiza o
rascunho (1 quadro a cada 12) em <pasta_saida>/sN/0001.png, 0013.png...

Nao edita cenario_3d, tomada_plugue_3d, arco_3d, solda_3d nem comum: tudo que faltava foi contornado aqui.
"""
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Vector

_AQUI = os.path.dirname(os.path.abspath(__file__))
if _AQUI not in sys.path:
    sys.path.insert(0, _AQUI)

import comum as cm  # noqa: E402

import tomada_plugue_3d as tpl  # noqa: E402  (cm.tp virou funcao de tempos)
ac, cn, bn = cm.ac, cm.cn, cm.bn
PI = math.pi
TAU = 2 * PI


# ======================================================================= utilidades de tempo e animacao
def _n(sid):
    return cm.tempos()[sid]["n"]


def _F(sid, palavra, oc=0, frac=0.5):
    """Quadro do Blender (1-based) em que a palavra comeca. Se a palavra sumir (voz nova), usa frac * n."""
    q = cm.tp(sid, palavra, oc, -1)
    if q < 0:
        q = int(frac * _n(sid))
    return q + 1


def _interp(tipo):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = tipo


def _pl(pts, f):
    """Interpolacao linear por partes em [(quadro, valor), ...]."""
    if f <= pts[0][0]:
        return pts[0][1]
    for (fa, va), (fb, vb) in zip(pts, pts[1:]):
        if f <= fb:
            t = (f - fa) / max(fb - fa, 1e-6)
            return va + (vb - va) * t
    return pts[-1][1]


def _anim(fn, pts, passo=2):
    """Chama fn(valor, quadro) em todos os quadros de pts[0] a pts[-1] (de `passo` em `passo`)."""
    f0, f1 = int(pts[0][0]), int(pts[-1][0])
    for f in list(range(f0, f1, passo)) + [f1]:
        fn(_pl(pts, f), f)


def _cam_anim(cam, kfs):
    """kfs = [(quadro, loc, alvo, lente)]: keyframes suaves (Bezier) de posicao, rotacao e lente."""
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    _interp("BEZIER")
    prev = None
    for f, loc, alvo, lente in kfs:
        cam.location = loc
        e = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler("XYZ", prev) if prev else \
            (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y").to_euler("XYZ")
        prev = e
        cam.rotation_euler = e
        cam.data.lens = lente
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    _interp(ant)


def _plano(nome, mat, pai, loc, esc):
    me = bpy.data.meshes.new(nome)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bm.to_mesh(me)
    bm.free()
    o = ac._obj(nome, me, mat, pai, loc, esc, sombra=False)
    return o


def _flash(cam, f_ini, f_pico, f_fim, forca=7.0, cor=(1.0, 1.0, 1.0), pico=0.95):
    """Placa emissiva colada na camera: clarao que sobe e desce (esconde um corte de camera)."""
    m = ac._mat_em(f"flash_{cam.name}_{f_pico}", cor, forca, alpha=0.0)
    _plano(f"flash_{cam.name}_{f_pico}", m, cam, (0, 0, -0.15), (0.9, 1.6, 1.0))
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    _interp("LINEAR")
    for f, v in ((f_ini - 1, 0.0), (f_ini, 0.0), (f_pico, pico), (f_fim, 0.0), (f_fim + 1, 0.0)):
        ac._alpha_m(m, v, max(f, 1))
    _interp(ant)


def _marcador_camera(sc, nome, frame, cam):
    mk = sc.timeline_markers.new(nome, frame=frame)
    mk.camera = cam


def _vida(b, n, fase=0):
    """Boneco sempre vivo: respira (tronco) e pisca de tempos em tempos."""
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    _interp("BEZIER")
    tr = b["tronco"]
    per = 54
    f = 1 + (fase % per)
    k = 0
    while f <= n + per:
        tr.scale = (1.0, 1.0, 1.0 + (0.016 if k % 2 == 0 else 0.0))
        tr.keyframe_insert("scale", frame=f)
        f += per // 2
        k += 1
    for fp in range(18 + (fase * 7) % 40, n, 96):
        bn.piscar(b, fp)
    _interp(ant)


def _braco_key(b, lado, f, rx, ry, crx=-8.0, cry=0.0):
    cm.braco(b, lado, rx, ry, crx, cry)
    b["ombro"][lado].keyframe_insert("rotation_euler", frame=f)
    b["cotovelo"][lado].keyframe_insert("rotation_euler", frame=f)


def _ry(lado, v=10.0):
    """ry de repouso do braco (D abre para -y local do ombro, E espelha)."""
    return -v if lado == "D" else v


# ======================================================================= materiais procedurais (noite)
def _mat_proc(nome, cores, esc=0.4, esc_b=120.0, rug=0.9, bump=0.4, pos=None, metal=0.0, esc_c=None):
    """Principled com cor por ruido (rampa de `cores`), micro-relevo por ruido fino. Coordenadas de objeto."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nos, L = nt.nodes, nt.links
    bs = nos["Principled BSDF"]
    tc = nos.new("ShaderNodeTexCoord")
    n1 = nos.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = esc
    n1.inputs["Detail"].default_value = 6.0
    L.new(tc.outputs["Object"], n1.inputs["Vector"])
    rp = nos.new("ShaderNodeValToRGB")
    pos = pos or [i / (len(cores) - 1) for i in range(len(cores))]
    el = rp.color_ramp.elements
    while len(el) < len(cores):
        el.new(0.5)
    for e, p, c in zip(el, pos, cores):
        e.position = p
        e.color = (*c, 1)
    L.new(n1.outputs["Fac"], rp.inputs["Fac"])
    if esc_c:   # segunda escala de ruido multiplica o contraste (manchas grandes)
        n3 = nos.new("ShaderNodeTexNoise")
        n3.inputs["Scale"].default_value = esc_c
        L.new(tc.outputs["Object"], n3.inputs["Vector"])
        mx = nos.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.inputs["Factor"].default_value = 0.35
        mx.blend_type = "MULTIPLY"
        L.new(rp.outputs["Color"], mx.inputs["A"])
        L.new(n3.outputs["Color"], mx.inputs["B"])
        L.new(mx.outputs["Result"], bs.inputs["Base Color"])
    else:
        L.new(rp.outputs["Color"], bs.inputs["Base Color"])
    n2 = nos.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = esc_b
    n2.inputs["Detail"].default_value = 3.0
    L.new(tc.outputs["Object"], n2.inputs["Vector"])
    bp = nos.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = bump
    bp.inputs["Distance"].default_value = 0.02
    L.new(n2.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = rug
    bs.inputs["Metallic"].default_value = metal
    m.diffuse_color = (*cores[0], 1)
    return m


def _mat_calcada_noite(nome="EP15 calcada fisica"):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nos, L = nt.nodes, nt.links
    bs = nos["Principled BSDF"]
    tc = nos.new("ShaderNodeTexCoord")
    br = nos.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.squash = 1.0
    br.inputs["Color1"].default_value = (0.20, 0.20, 0.21, 1)
    br.inputs["Color2"].default_value = (0.15, 0.15, 0.16, 1)
    br.inputs["Mortar"].default_value = (0.035, 0.035, 0.04, 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Brick Width"].default_value = 0.8
    br.inputs["Row Height"].default_value = 0.8
    L.new(tc.outputs["Object"], br.inputs["Vector"])
    L.new(br.outputs["Color"], bs.inputs["Base Color"])
    n2 = nos.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 90.0
    L.new(tc.outputs["Object"], n2.inputs["Vector"])
    bp = nos.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.5
    bp.inputs["Distance"].default_value = 0.02
    L.new(n2.outputs["Fac"], bp.inputs["Height"])
    L.new(bp.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = 0.55
    return m


def _trocar_mat(prefixo, mat):
    """Troca o material de todo objeto cujo nome comeca por `prefixo` (cenario ja construido)."""
    k = 0
    for o in bpy.data.objects:
        if o.name.startswith(prefixo) and o.type == "MESH":
            if o.data.materials:
                o.data.materials[0] = mat
            else:
                o.data.materials.append(mat)
            k += 1
    return k


# ======================================================================= s5 - avalanche + boliche
def _clube_do_bairro(O, L):
    """Boliche do clube do bairro, habitado. O = origem no mundo; L = comprimento das pistas."""
    ox, oy, oz = O
    w = cn.W("EP15 Clube fisica", O, 41)
    caixa, cil, esfera = cn.caixa, cn.cil, cn.esfera
    cb = cn.cb
    mad = w.f("piso clube", lambda: cb.mat_madeira("EP15 piso clube", (0.50, 0.32, 0.16), (0.38, 0.22, 0.10), rug=0.25, verniz=0.6))
    escuro = w.m("fosso", (0.015, 0.012, 0.025), rug=0.7)
    parede = w.m("parede clube", (0.16, 0.09, 0.30), rug=0.8, ruido=0.5)
    parede2 = w.m("parede clube 2", (0.10, 0.20, 0.34), rug=0.8, ruido=0.5)
    teto = w.m("teto clube", (0.09, 0.08, 0.13), rug=0.9)
    azul_m = w.m("masking", (0.10, 0.20, 0.55), rug=0.4, verniz=0.3)
    verm = w.m("banco vermelho", (0.78, 0.12, 0.14), rug=0.5, verniz=0.3)
    amar = w.m("banco amarelo", (0.95, 0.72, 0.12), rug=0.5, verniz=0.3)
    ciano = w.m("banco ciano", (0.10, 0.65, 0.75), rug=0.5, verniz=0.3)
    preto = w.m("preto clube", (0.02, 0.02, 0.025), rug=0.4)
    branco = w.m("branco clube", (0.85, 0.85, 0.82), rug=0.5)
    metal = w.m("metal clube", (0.55, 0.57, 0.62), rug=0.3, metal=1.0)
    rosa = w.emis("neon rosa", (1.0, 0.15, 0.55), 9.0)
    cia_n = w.emis("neon ciano", (0.15, 0.85, 1.0), 8.0)
    luzp = w.emis("painel luz", (1.0, 0.92, 0.78), 6.0)
    tela = w.emis("tela placar", (0.04, 0.12, 0.30), 1.6)
    txt_a = w.emis("txt placar amarelo", (1.0, 0.85, 0.15), 7.0)
    txt_b = w.emis("txt placar ciano", (0.3, 0.9, 1.0), 7.0)
    # piso, fosso, paredes, teto
    caixa(w, "Piso", (0, -3.4, -0.02), (30, 6.2, 0.04), mad, 0)
    caixa(w, "Fosso", (0, L / 2 + 0.6, -0.2), (30, L + 2.4, 0.2), escuro, 0)
    caixa(w, "Parede fundo", (0, L + 1.7, 2.1), (30, 0.2, 4.2), parede, 0)
    caixa(w, "Parede esq", (-14.6, 0.8, 2.1), (0.2, 15, 4.2), parede2, 0)
    caixa(w, "Parede dir", (14.6, 0.8, 2.1), (0.2, 15, 4.2), parede2, 0)
    caixa(w, "Teto", (0, 0.8, 4.2), (30, 15, 0.2), teto, 0)
    caixa(w, "Parede tras", (0, -6.6, 2.1), (30, 0.2, 4.2), parede, 0)
    # caixa dos pinos (masking unit) com neon
    caixa(w, "Masking", (0, L + 0.95, 3.0), (30, 1.3, 2.4), azul_m, 0.02)
    caixa(w, "Masking baixo", (0, L + 0.95, 0.75), (30, 1.3, 1.5), w.m("masking baixo", (0.05, 0.02, 0.12), rug=0.5, verniz=0.4), 0.02)
    for zz, nn in ((0.45, rosa), (0.85, cia_n), (1.25, rosa)):
        cil(w, "Neon fundo", (-13.5, L + 0.29, zz), (13.5, L + 0.29, zz), 0.022, nn, n=6)
    cil(w, "Neon masking", (-13.5, L + 0.27, 3.95), (13.5, L + 0.27, 3.95), 0.035, rosa, n=8)
    cil(w, "Neon masking 2", (-13.5, L + 0.27, 1.9), (13.5, L + 0.27, 1.9), 0.03, cia_n, n=8)
    ac._texto("Letreiro", "CLUBE DO BAIRRO", (ox, oy + L + 0.25, oz + 3.45), 0.34, bpy.data.materials["EP15 neon rosa"], None)
    for sx in (-1, 1):   # colunas
        caixa(w, "Coluna", (sx * 6.6, -2.2, 2.1), (0.5, 0.5, 4.2), parede, 0.01)
        cil(w, "Faixa coluna", (sx * 6.6, -2.2 + 0.26, 0.4), (sx * 6.6, -2.2 + 0.26, 3.8), 0.02, cia_n, n=6)
    # paineis de luz no teto
    for yy in (-4.0, -1.0, 2.0, 5.0):
        for xx in (-9.0, -3.0, 3.0, 9.0):
            caixa(w, "Painel teto", (xx, yy, 4.08), (1.6, 0.4, 0.04), luzp, 0)
    # placar de cada pista (tela + texto)
    nomes = {0: ("LEO", "ANA"), -2.4: ("BIA", "TEO"), 2.4: ("RUI", "LU")}
    pont = {0: (7, 5), -2.4: (4, 6), 2.4: (8, 3)}
    for x, (a, b_) in nomes.items():
        caixa(w, "Tela placar", (x, L + 0.3, 2.45), (1.9, 0.06, 1.05), tela, 0.01)
        caixa(w, "Moldura placar", (x, L + 0.33, 2.45), (2.0, 0.04, 1.15), preto, 0.01)
        ac._texto(f"Placar a {x}", f"{a}  {pont[x][0]}", (ox + x, oy + L + 0.255, oz + 2.72), 0.26, txt_a, None)
        ac._texto(f"Placar b {x}", f"{b_}  {pont[x][1]}", (ox + x, oy + L + 0.255, oz + 2.38), 0.26, txt_b, None)
        ac._texto(f"Placar c {x}", "PLACAR", (ox + x, oy + L + 0.255, oz + 2.05), 0.13, txt_b, None)
    # bancos com mesinha, copos e bolas no suporte
    for i, (bx, cor) in enumerate(((-2.0, verm), (0.0, amar), (2.0, ciano), (-5.0, ciano), (5.0, verm))):
        caixa(w, "Banco assento", (bx, -3.4, 0.24), (1.6, 0.5, 0.1), cor, 0.02)
        caixa(w, "Banco encosto", (bx, -3.7, 0.55), (1.6, 0.08, 0.5), cor, 0.02)
        for sx in (-1, 1):
            cil(w, "Banco perna", (bx + sx * 0.7, -3.4, 0), (bx + sx * 0.7, -3.4, 0.2), 0.03, metal, n=6)
    caixa(w, "Mesinha", (1.0, -3.35, 0.2), (0.6, 0.6, 0.4), branco, 0.02)
    for k, (dx, dy) in enumerate(((0.8, -3.3), (1.15, -3.45), (1.0, -3.2))):
        cil(w, "Copo", (dx, dy, 0.4), (dx, dy, 0.52), 0.045, (verm, amar, ciano)[k], r2=0.036, n=10)
    caixa(w, "Suporte de bolas", (-8.2, -3.0, 0.45), (0.5, 3.4, 0.9), preto, 0.01)
    cores_b = [(0.85, 0.12, 0.12), (0.12, 0.35, 0.85), (0.15, 0.7, 0.3), (0.9, 0.55, 0.1), (0.6, 0.2, 0.8), (0.1, 0.1, 0.12)]
    for i in range(12):
        c = cores_b[i % 6]
        esfera(w, "Bola suporte", (-8.2, -4.4 + (i % 6) * 0.54, 1.0 + 0.1 * (i // 6) * 0), 0.12,
               w.m(f"bola sup {i % 6}", c, rug=0.15, verniz=0.8), seg=14).location.z = 1.0 + (0.28 if i >= 6 else 0.0)
    # retorno de bola entre as pistas
    for sx in (-1.2, 1.2):
        caixa(w, "Retorno bola", (sx, -1.5, 0.25), (0.34, 1.5, 0.5), preto, 0.03)
        esfera(w, "Bola retorno", (sx, -1.2, 0.58), 0.11, w.m("bola ret", (0.1, 0.3, 0.9), rug=0.15, verniz=0.8), seg=14)
    # maquina de refrigerante
    caixa(w, "Maquina", (11.5, -4.2, 1.0), (0.9, 0.8, 2.0), w.m("maquina", (0.7, 0.08, 0.08), rug=0.35, verniz=0.3), 0.02)
    caixa(w, "Maquina vitrine", (11.5, -4.2 + 0.41, 1.25), (0.7, 0.02, 1.0), w.emis("vitrine", (1.0, 0.92, 0.75), 4.0), 0)
    # luzes
    cm.luz_area("luz pista0", (ox, oy + 1.0, oz + 3.8), (ox, oy + 2.0, oz), 520, 6.0, (1.0, 0.92, 0.80))
    cm.luz_area("luz pinos", (ox, oy + L - 1.0, oz + 3.8), (ox, oy + L, oz), 650, 5.0, (1.0, 0.95, 0.88))
    cm.luz_area("luz aprox", (ox + 1.0, oy - 2.8, oz + 3.8), (ox, oy - 1.0, oz), 420, 6.0, (1.0, 0.9, 0.78))
    cm.luz_area("luz neon rosa", (ox - 4.0, oy + L, oz + 2.2), (ox, oy + L - 2.0, oz + 0.3), 160, 3.0, (1.0, 0.3, 0.6))
    cm.luz_area("luz neon ciano", (ox + 4.0, oy + L, oz + 2.2), (ox, oy + L - 2.0, oz + 0.3), 160, 3.0, (0.3, 0.9, 1.0))
    return w


def montar_s5(res=(540, 960), rascunho=True):
    S = "s5"
    n = _n(S)
    sc = cm.nova_cena("escuro", res, rascunho, bloom=0.35)
    _interp("LINEAR")
    sc.frame_start, sc.frame_end = 1, n
    sc.view_settings.exposure = -0.4
    f_cut = _F(S, "É", 0, 0.69)                      # "E tipo boliche": corte para a analogia
    f_cada, f_mol, f_arranca = _F(S, "Cada", 0, 0.27), _F(S, "molécula", 0, 0.33), _F(S, "arranca", 0, 0.41)
    f_viram, f_quatro, f_oito = _F(S, "Viram", 0, 0.5), _F(S, "quatro", 0, 0.56), _F(S, "oito", 0, 0.62)
    f_empurra = _F(S, "empurra", 0, 0.08)
    f_so_que, f_derrub, f_vira, f_bola = _F(S, "que", 1, 0.78), _F(S, "derrubado", 0, 0.84), _F(S, "vira", 0, 0.88), _F(S, "bola", 0, 0.91)

    # ---------------------------------------------------------------- MICRO: folga da tomada (corte)
    c = tpl.construir_tomada_plugue(local=cm.TOMADA, modo="corte")
    tpl.aplicar_estado(c, 0.88, 0.0, 0.0, 0.0)
    p0 = tpl.ponto(c, "ponta_pino_fase")
    p1 = tpl.ponto(c, "mola_fase")
    centro = (p0 + p1) / 2
    L = (p1 - p0).length
    av = ac.construir_avalanche(p0, p1, geracoes=4, n_moleculas=20, seed=5)
    cm.luz_area("luz topo", (centro.x, centro.y, centro.z + 0.30), centro, 1.1, 0.25, (1.0, 0.95, 0.9))
    cm.luz_area("luz lado", (centro.x + 0.2, centro.y - 0.2, centro.z + 0.2), centro, 0.35, 0.2, (0.8, 0.85, 1.0))
    glow = cm.luz_ponto("luz avalanche", centro, 0.0, (0.35, 0.55, 1.0), 0.01)
    # avalanche 1 -> 2 -> 4 -> 8 sincronizada com as palavras (estado 0..1; geracao k aparece em (k-.3)/G .. (k-.05)/G)
    e_pts = [(1, 0.0), (f_cada, 0.0125), (f_mol, 0.125), (f_arranca, 0.175), (f_viram, 0.2375),
             (f_quatro, 0.4875), (f_oito, 0.7375), (f_cut - 4, 1.0), (n, 1.0)]
    _anim(lambda v, f: ac.avalanche_estado(av, v, f), e_pts, 2)
    _anim(lambda v, f: ac._set(glow.data, "energy", 0.9 * (0.15 + v), f), [(p[0], p[1]) for p in e_pts], 4)
    # moleculas de fundo vibram devagar (ar nao e parado)
    rnd = random.Random(9)
    for m in ac._REG[av.name]["fundo"]:
        base = m.location.copy()
        for f in range(1, f_cut + 1, 15):
            m.location = base + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.05 * L
            m.keyframe_insert("location", frame=f)
        m.location = base
    # seta amarela: a forca do campo empurra o eletron (aparece em "empurra", some quando ele bate)
    w1 = cn.W("EP15 s5 micro", (0, 0, 0), 1)
    m_seta = ac._mat_em("seta campo", (1.0, 0.75, 0.1), 5.0, alpha=0.0)
    xs = centro.x + 0.55 * L * 0.62
    a = Vector((xs, p0.y + 0.1 * L, centro.z))
    b = Vector((xs, p1.y - 0.2 * L, centro.z))
    d = (b - a).normalized()
    cn.cil(w1, "seta haste", a, b - d * 0.1 * L, 0.018 * L, m_seta, n=10)
    cn.cil(w1, "seta ponta", b - d * 0.1 * L, b, 0.04 * L, m_seta, r2=0.0, n=10)
    _anim(lambda v, f: ac._alpha_m(m_seta, 0.8 * v, f),
          [(1, 0.0), (f_empurra - 2, 0.0), (f_empurra + 8, 1.0), (f_cada - 6, 1.0), (f_cada + 4, 0.0), (n, 0.0)], 2)
    cam_m = cm.camera((centro.x, centro.y - 0.025, centro.z + 0.12), (centro.x, centro.y - 0.010, centro.z), 50)
    cam_m.data.clip_start = 0.001
    _cam_anim(cam_m, [(1, (centro.x, centro.y - 0.026, centro.z + 0.125), (centro.x, centro.y - 0.010, centro.z), 49),
                      (f_cut, (centro.x, centro.y - 0.022, centro.z + 0.11), (centro.x, centro.y - 0.008, centro.z), 53)])

    # ---------------------------------------------------------------- ANALOGIA: boliche no clube do bairro
    O = (50.0, 0.0, 0.0)
    LP = 4.6
    clube = _clube_do_bairro(O, LP)
    pista = ac.construir_boliche((O[0], O[1], O[2]), LP, nome="boliche")
    viz_e = ac.construir_boliche((O[0] - 2.4, O[1], O[2]), LP, nome="boliche_e")
    viz_d = ac.construir_boliche((O[0] + 2.4, O[1], O[2]), LP, nome="boliche_d")
    ac.boliche_estado(viz_e, 0.58)                    # pinos ja caidos na pista vizinha
    # pista da direita: joga sem parar (laco)
    per = 70
    _anim(lambda v, f: ac.boliche_estado(viz_d, v, f),
          [(f, 0.62 * (((f - f_cut) % per) / per)) for f in range(f_cut - 2, n + 1, 2)], 2)
    # estado da pista principal: bola rola, pinos caem, cada pino vira bola em "bola"
    b_pts = [(f_cut - 3, 0.0), (f_cut + 14, 0.0), (f_so_que, 0.42), (f_derrub, 0.70), (f_vira, 0.72),
             (f_bola + 8, 0.95), (f_bola + 14, 1.0), (n, 1.0)]
    _anim(lambda v, f: ac.boliche_estado(pista, v, f), b_pts, 2)
    # bonecos (todos vivos)
    bl = cm.boneco("Leo", (O[0] + 0.05, -0.32, 0), rotz=PI, camisa=(0.1, 0.55, 0.75))
    b2 = cm.boneco("Ana", (O[0] - 2.4, -0.9, 0), rotz=PI, camisa=(0.85, 0.25, 0.5), bermuda=(0.1, 0.12, 0.3))
    b3 = cm.boneco("Rui", (O[0] + 2.4, -0.5, 0), rotz=PI, camisa=(0.9, 0.7, 0.1), bermuda=(0.15, 0.15, 0.2))
    b4 = cm.boneco("Bia", (O[0] - 1.6, -2.1, 0), rotz=PI * 0.92, camisa=(0.2, 0.6, 0.3))
    b5 = cm.boneco("Teo", (O[0] - 0.55, -2.5, 0), rotz=PI * 1.05, camisa=(0.7, 0.2, 0.2), bermuda=(0.2, 0.2, 0.25))
    for i, bb in enumerate((bl, b2, b3, b4, b5)):
        bn.pose(bb, "neutro")
        _vida(bb, n, fase=i * 11)
    # Leo arremessa: bola na frente, balanca para tras e solta (braco direito)
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    _interp("BEZIER")
    t0 = f_cut - 4
    for f, rx, crx in ((1, -45, -20), (t0, -45, -20), (t0 + 8, 55, -5), (t0 + 15, -78, -2), (t0 + 20, -88, 0), (t0 + 40, -20, -8)):
        _braco_key(bl, "D", f, rx, _ry("D"), crx)
    # Rui joga em loop; Ana espera de bracos cruzados e torce no final
    for k in range(0, n, per):
        for f, rx in ((k, -40), (k + 18, 50), (k + 28, -80), (k + 50, -30), (k + per, -40)):
            _braco_key(b3, "D", max(f, 1), rx, _ry("D"), -8)
    # torcida: Bia e Teo pulam e levantam as maos quando os pinos caem
    f_r = f_bola - 6                                   # reacao: depois que os pinos viram bolas
    for bb in (b4, b5, bl, b2):
        bn.expressao(bb, "neutro", 1)
        bn.expressao(bb, "neutro", f_r)
        bn.expressao(bb, "surpreso", f_r + 5)
        bn.expressao(bb, "feliz", f_r + 14)
        for lado in "DE":
            _braco_key(bb, lado, 1, 0, _ry(lado), -8)
            _braco_key(bb, lado, f_r, 0, _ry(lado), -8)
            _braco_key(bb, lado, f_r + 9, -165, 25 if lado == "D" else -25, 0)
            _braco_key(bb, lado, n + 30, -165, 25 if lado == "D" else -25, 0)
    for k, bb in enumerate((b4, b5, bl, b2)):
        bn.pulo(bb, f_r + 4 + 2 * k, 14, 0.22)
        bn.pulo(bb, f_r + 20 + 2 * k, 12, 0.18)
    _interp(ant)
    # cameras: S1 atras e ao lado do Leo, S2 junto dos pinos (corte em "so que")
    cam_c1 = cm.camera((O[0] + 1.9, -4.6, 2.3), (O[0] - 0.1, 1.8, 0.4), 30)
    _cam_anim(cam_c1, [(f_cut + 1, (O[0] + 1.9, -4.6, 2.3), (O[0] - 0.1, 1.8, 0.4), 30),
                       (f_so_que - 1, (O[0] + 1.6, -3.7, 2.0), (O[0], 2.2, 0.35), 32)])
    cam_c2 = cm.camera((O[0] + 0.8, LP - 2.5, 0.55), (O[0] - 0.05, LP - 0.6, 0.15), 38)
    _cam_anim(cam_c2, [(f_so_que, (O[0] + 0.8, LP - 2.5, 0.55), (O[0] - 0.05, LP - 0.6, 0.15), 38),
                       (n, (O[0] + 0.5, LP - 1.9, 0.38), (O[0], LP - 0.5, 0.14), 40)])
    # S3: reacao da torcida (de frente), apos os pinos virarem bolas
    f_c3 = f_bola + 4
    cam_c3 = cm.camera((O[0] + 0.5, 3.0, 1.55), (O[0] - 0.6, -1.8, 0.85), 27)
    _cam_anim(cam_c3, [(f_c3, (O[0] + 0.5, 3.0, 1.55), (O[0] - 0.6, -1.8, 0.85), 27), (n, (O[0] + 0.3, 2.6, 1.5), (O[0] - 0.6, -1.8, 0.85), 28)])
    _marcador_camera(sc, "reacao", f_c3, cam_c3)
    _flash(cam_c2, f_c3 - 3, f_c3 - 1, f_c3, pico=0.6)
    # bolinhas (viram bolas) menos estouradas: mais cor, menos brilho
    mb = bpy.data.materials.get("boliche_bolinha")
    if mb:
        bs = mb.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (0.05, 0.35, 1.0, 1)
        bs.inputs["Emission Color"].default_value = (0.10, 0.40, 1.0, 1)
        bs.inputs["Emission Strength"].default_value = 0.5
    # clarao branco nos dois lados do corte
    _flash(cam_m, f_cut - 6, f_cut, f_cut + 1)
    _flash(cam_c1, f_cut + 1, f_cut + 1, f_cut + 8, pico=0.9)
    sc.camera = cam_m
    _marcador_camera(sc, "micro", 1, cam_m)
    _marcador_camera(sc, "boliche1", f_cut + 1, cam_c1)
    _marcador_camera(sc, "boliche2", f_so_que, cam_c2)
    return dict(tomada=c, avalanche=av, boliche=pista, clube=clube, bonecos=(bl, b2, b3, b4, b5))


# ======================================================================= s7 - 3 kV/mm, raio, trovao
def _nuvem_volumosa(centro, raio=44.0, semente=11):
    """Cumulonimbus: metaballs (volume de verdade), convertidas em malha + deformacao fina, base plana e borda irregular.
    Devolve (objeto, z_base_mundo)."""
    rnd = random.Random(semente)
    mb = bpy.data.metaballs.new("nuvem_mb")
    mb.resolution = 1.6
    mb.render_resolution = 1.6
    mb.threshold = 0.55
    ob = bpy.data.objects.new("Nuvem fisica", mb)
    bpy.context.scene.collection.objects.link(ob)
    N = 150
    for i in range(N):
        r = raio * rnd.random() ** 0.55
        a = rnd.uniform(0, TAU)
        h = max(0.0, 1.0 - r / raio)
        el = mb.elements.new(type="ELLIPSOID")
        el.co = (r * math.cos(a), r * math.sin(a) * 0.8, rnd.uniform(-0.5, 1.5) + h * rnd.uniform(0, 12) + (i % 3) * 0.6)
        base = rnd.uniform(6.5, 10.5) * (0.55 + 0.75 * h)
        el.radius = base
        el.size_x, el.size_y, el.size_z = rnd.uniform(0.8, 1.3), rnd.uniform(0.8, 1.3), rnd.uniform(0.45, 0.7)
        el.stiffness = 2.0
    ob.location = centro
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.view_layer.objects.active
    ob.name = "Nuvem fisica"
    for p in ob.data.polygons:
        p.use_smooth = True
    # base mais plana (esmaga o que passa de baixo) e borda irregular por textura de nuvem
    tex = bpy.data.textures.new("nuvem_tex", "CLOUDS")
    tex.noise_scale = 3.2
    tex.noise_depth = 3
    ds = ob.modifiers.new("irregular", "DISPLACE")
    ds.texture = tex
    ds.strength = 2.6
    ds.mid_level = 0.5
    ds.direction = "NORMAL"
    sd = ob.modifiers.new("suave", "SUBSURF")
    sd.levels = 1
    sd.render_levels = 1
    mat = _mat_proc("nuvem fisica", [(0.07, 0.075, 0.105), (0.13, 0.14, 0.19), (0.24, 0.25, 0.30)], esc=0.09,
                    esc_b=0.5, rug=1.0, bump=0.9, pos=[0.25, 0.55, 0.85], esc_c=0.22)
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def _terreno_noturno():
    """Troca os materiais lisos do bairro: grama com textura, asfalto molhado, calcada com juntas (tons noturnos)."""
    grama = _mat_proc("EP15 grama noite fisica", [(0.006, 0.014, 0.008), (0.011, 0.022, 0.011), (0.018, 0.026, 0.014), (0.014, 0.013, 0.010)],
                      esc=0.35, esc_b=150.0, rug=0.92, bump=0.9, pos=[0.0, 0.4, 0.62, 0.9], esc_c=0.09)
    asfalto = _mat_proc("EP15 asfalto noite fisica", [(0.020, 0.021, 0.025), (0.040, 0.042, 0.048), (0.060, 0.062, 0.070)],
                        esc=0.55, esc_b=260.0, rug=0.30, bump=0.5, pos=[0.2, 0.55, 0.9], esc_c=0.15)
    calc = _mat_calcada_noite()
    out = (_trocar_mat("Terreno", grama), _trocar_mat("Rua", asfalto), _trocar_mat("Cal", calc))
    # calcada das casas (quintal) tambem ganha junta
    _trocar_mat("Calçada da casa", calc)
    return out


def _canteiros_e_tufos(w, semente=4):
    """Detalhe para nao ficar liso: trilhas de terra e tufos de grama alta nos quintais de tras (vistos do drone)."""
    rnd = random.Random(semente)
    terra = w.m("terra noite", (0.018, 0.016, 0.012), rug=0.95, ruido=0.7)
    for i in range(9):
        x = rnd.uniform(-34, 34)
        y = rnd.uniform(-30, -14)
        cn.esfera(w, "Mancha de terra", (x, y, 0.004), (rnd.uniform(1.0, 2.4), rnd.uniform(0.7, 1.5), 0.01), terra, seg=10)
    # tufos de grama: uma malha so (triangulos finos)
    bm = bmesh.new()
    for i in range(1100):
        x = rnd.uniform(-34, 34)
        y = rnd.uniform(-36, -12.8)
        h = rnd.uniform(0.3, 0.55)
        for k in range(3):
            a = rnd.uniform(0, TAU)
            dx, dy = math.cos(a) * 0.05, math.sin(a) * 0.05
            v0 = bm.verts.new((x - dx, y - dy, 0.0))
            v1 = bm.verts.new((x + dx, y + dy, 0.0))
            v2 = bm.verts.new((x + math.cos(a + 1.2) * 0.07, y + math.sin(a + 1.2) * 0.07, h))
            bm.faces.new((v0, v1, v2))
    me = bpy.data.meshes.new("tufos")
    bm.to_mesh(me)
    bm.free()
    mat = bpy.data.materials.new("tufos noite")
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.02, 0.05, 0.025, 1)
    b.inputs["Emission Color"].default_value = (0.02, 0.07, 0.025, 1)
    b.inputs["Emission Strength"].default_value = 0.6
    b.inputs["Roughness"].default_value = 0.8
    o = w.obj("Tufos", me, (0, 0, 0), mat, None)
    o.visible_shadow = False
    return o


def _chuva_fase(n, vel_pts):
    """Chuva em laco: a posicao z = -(fase mod periodo). vel_pts = [(quadro, m por quadro)] (muda na camera lenta)."""
    o = bpy.data.objects.get("Chuva")
    if o is None:
        return
    per = o["periodo"]
    fase = 0.0
    for f in range(1, n + 1):
        fase += _pl(vel_pts, f)
        o.location.z = -(fase % per)
        o.keyframe_insert("location", index=2, frame=f)


def _afinar_ramos(g):
    """Ramos mais finos perto da nuvem (a origem do ramo no topo => mais fino)."""
    r = ac._REG[g.name]
    H = r["H"]
    for k, ch in enumerate(r["canais"]):
        if k == 0:
            continue
        h = max(0.0, min(1.0, ch["pts"][0].z / H))
        ch["esc"] = ch["esc"] * (1.0 - 0.7 * h ** 1.2)


def _hud_pos(cam, px, py, d=3.0, res=(1080, 1920)):
    """Posicao local (camera) para o pixel (px, py) de 1080x1920 a distancia d."""
    hw = d * 18.0 / cam.data.lens
    hh = hw * res[1] / res[0]
    return ((px / res[0] * 2 - 1) * hw, (1 - py / res[1] * 2) * hh, -d), hw / (res[0] / 2)   # unidades por pixel


def _comparacao_sol(cam, f_cinco, f_sol, f_fim, sc_f=4.0):
    """HUD colado na camera: barras 'Sol' x 'raio' (5x). Aparece em 'cinco', Sol em 'Sol', some antes do trovao."""
    d = 3.0
    (_, _, _), upp = _hud_pos(cam, 0, 0, d)
    px_unit = 95.0
    base_y = 975.0
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    _interp("BEZIER")
    mat_painel = ac._mat_em("hud painel", (0.01, 0.02, 0.06), 1.0, alpha=0.55)
    mat_sol = ac._mat_em("hud sol", (1.0, 0.72, 0.10), 3.5)
    mat_raio = ac._mat_em("hud raio", (0.70, 0.60, 1.0), 2.2)
    mat_txt = ac._mat_em("hud txt", (1.0, 1.0, 1.0), 4.0)
    mat_cinco = ac._mat_em("hud cinco", (1.0, 0.85, 0.2), 6.0)
    itens = []

    def pos(px, py):
        (x, y, z), _ = _hud_pos(cam, px, py, d)
        return (x, y, z)

    # painel de fundo (esquerda, acima da faixa da legenda)
    pn = _plano("hud painel", mat_painel, cam, pos(235, 700), (330 * upp, 560 * upp, 1))
    itens.append(pn)
    # barra do raio (5 unidades) e do Sol (1 unidade); cilindros baseados no chao do painel
    larg = 70.0 * upp
    xr, xs = 305.0, 160.0
    br = _plano("hud barra raio", mat_raio, cam, pos(xr, base_y - 2.5 * px_unit), (larg, 5 * px_unit * upp, 1))
    bs = _plano("hud barra sol", mat_sol, cam, pos(xs, base_y - 0.5 * px_unit), (larg, 1 * px_unit * upp, 1))
    br.location.z += 0.002
    bs.location.z += 0.002
    sol = ac._esfera("hud sol disco", pos(xs, base_y - 1.5 * px_unit - 26), 30 * upp, mat_sol, cam)
    t_raio = ac._texto("hud t raio", "RAIO", pos(xr, base_y - 5 * px_unit - 34), 38 * upp, mat_txt, cam, rot=(0, 0, 0))
    t_sol = ac._texto("hud t sol", "SOL", pos(xs, base_y - 1.0 * px_unit - 68), 38 * upp, mat_txt, cam, rot=(0, 0, 0))
    t_5x = ac._texto("hud 5x", "5x", pos(235, 610), 120 * upp, mat_cinco, cam, rot=(0, 0, 0))
    for o in (pn, br, bs, sol, t_raio, t_sol, t_5x):
        o.location.z += 0.0
    for o in (pn, br, bs, sol, t_raio, t_sol, t_5x):
        o["esc0"] = tuple(o.scale)
    # animacao por escala: 0 -> 1 (barras crescem em y a partir da base)
    f_quente = f_cinco + 20

    def vis(o, pts):
        e = o["esc0"]
        for f, v in pts:
            o.scale = (e[0] * v, e[1] * v, e[2] * v)
            o.keyframe_insert("scale", frame=f)

    def barra(o, base_py, alt_px, pts):
        e = o["esc0"]
        topo = base_py - alt_px
        for f, v in pts:
            o.scale = (e[0], max(e[1] * v, 1e-5), e[2])
            o.location = pos(o.get("px_x", o.location.x), 0)
            o.keyframe_insert("scale", frame=f)

    z = 0.001
    vis(pn, [(1, z), (f_cinco - 1, z), (f_cinco + 8, 1.0), (f_fim - 8, 1.0), (f_fim, z)])
    # barra do raio cresce de baixo para cima: escala y com centro deslocado
    centro_r = Vector(br.location)
    alt_r = 5 * px_unit * upp
    for f, v in ((1, z), (f_cinco, z), (f_quente, 1.0), (f_fim - 8, 1.0), (f_fim, z)):
        br.scale = (br["esc0"][0], max(br["esc0"][1] * v, 1e-5), 1.0)
        br.location = (centro_r.x, centro_r.y - alt_r / 2 * (1 - v), centro_r.z)
        br.keyframe_insert("scale", frame=f)
        br.keyframe_insert("location", frame=f)
    centro_s = Vector(bs.location)
    alt_s = 1 * px_unit * upp
    for f, v in ((1, z), (f_sol - 18, z), (f_sol, 1.0), (f_fim - 8, 1.0), (f_fim, z)):
        bs.scale = (bs["esc0"][0], max(bs["esc0"][1] * v, 1e-5), 1.0)
        bs.location = (centro_s.x, centro_s.y - alt_s / 2 * (1 - v), centro_s.z)
        bs.keyframe_insert("scale", frame=f)
        bs.keyframe_insert("location", frame=f)
    vis(sol, [(1, z), (f_sol - 10, z), (f_sol + 6, 1.0), (f_fim - 8, 1.0), (f_fim, z)])
    vis(t_raio, [(1, z), (f_quente, z), (f_quente + 8, 1.0), (f_fim - 8, 1.0), (f_fim, z)])
    vis(t_sol, [(1, z), (f_sol - 6, z), (f_sol + 6, 1.0), (f_fim - 8, 1.0), (f_fim, z)])
    vis(t_5x, [(1, z), (f_quente, z), (f_quente + 10, 1.35), (f_quente + 18, 1.0), (f_fim - 8, 1.0), (f_fim, z)])
    for o in (pn, br, bs, sol, t_raio, t_sol, t_5x):
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=1)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=max(f_cinco - 1, 2))
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f_fim + 1)
    _interp(ant)
    return itens


def _cargas(f_aparece, f_some, arv, cx, cy, z_base, rnd):
    """Sinais - (azuis, base da nuvem) e + (laranja, arvore e telhados) que se separam e somem no raio."""
    mat_neg = ac._mat_em("carga neg", (0.35, 0.65, 1.0), 7.0)
    mat_pos = ac._mat_em("carga pos", (1.0, 0.40, 0.15), 7.0)
    itens = []
    for i in range(30):
        a = rnd.uniform(0, TAU)
        r = 20 * rnd.random() ** 0.7
        o = ac._texto(f"carga neg {i}", "-", (cx + r * math.cos(a), cy + r * math.sin(a) * 0.8 - 2.0, z_base - 1.2 - rnd.uniform(0, 1.5)),
                      6.0, mat_neg, None)
        itens.append(o)
    for i in range(22):
        if i < 8:   # em cima da arvore
            loc = (arv[0] + rnd.uniform(-2.4, 2.4), arv[1] - 1.5 + rnd.uniform(-1, 1), 9.6 + rnd.uniform(0.2, 2.4))
        else:       # telhados e postes
            loc = (rnd.uniform(-20, 22), rnd.choice((-1, 1)) * rnd.uniform(6.0, 10.0), 4.6 + rnd.uniform(0, 3.4))
            if loc[1] > 0:
                loc = (loc[0], -rnd.uniform(6.0, 10.0), loc[2])
        o = ac._texto(f"carga pos {i}", "+", loc, 2.4, mat_pos, None)
        itens.append(o)
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    _interp("BEZIER")
    for k, o in enumerate(itens):
        o["esc0"] = (1.0, 1.0, 1.0)
        atraso = int(rnd.uniform(0, 14))
        for f, v in ((1, 0.001), (f_aparece + atraso, 0.001), (f_aparece + atraso + 10, 1.0), (f_some + (k % 6), 1.0),
                     (f_some + (k % 6) + 8, 0.001)):
            o.scale = (v, v, v)
            o.keyframe_insert("scale", frame=f)
    _interp(ant)
    return itens


def montar_s7(res=(540, 960), rascunho=True):
    S = "s7"
    n = _n(S)
    sc = cm.nova_cena("noite", res, rascunho, bloom=0.3, exposicao=0.1)
    _interp("LINEAR")
    sc.frame_start, sc.frame_end = 1, n
    f_tres, f_volts, f_seco = _F(S, "três", 0, 0.18), _F(S, "volts", 0, 0.2), _F(S, "seco", 0, 0.29)
    f_cut1 = _F(S, "quando", 0, 0.34) - 4             # fim da folga: corte para o drone
    f_gigante = _F(S, "gigante", 0, 0.37)
    f_raio = _F(S, "raio", 0, 0.51)
    f_quil = _F(S, "quilômetros", 0, 0.45)
    f_cinco, f_sol = _F(S, "cinco", 0, 0.71), _F(S, "Sol", 0, 0.82)
    f_trovao = _F(S, "trovão", 0, 0.87)
    f_28 = _F(S, "vinte", 0, 0.62)

    # ---------------------------------------------------------------- MACRO: regua de 3 kV por mm na folga da tomada
    TM = (300.6, 2.0, 0.30)
    c = tpl.construir_tomada_plugue(local=TM, modo="corte")
    tpl.aplicar_estado(c, 0.88, 0.0, 0.0, 0.0)
    p0 = tpl.ponto(c, "ponta_pino_fase")
    p1 = tpl.ponto(c, "mola_fase")
    centro = (p0 + p1) / 2
    Lg = (p1 - p0).length
    pl = ac.construir_plasma(p0, p1)
    mn, mm_, mh = ac._REG[pl.name]["mats"]
    ac._forca(mn, 9)
    ac._forca(mm_, 5)
    ac._forca(mh, 1.2)
    # o plasma da cena anterior morre (continuidade com s6) antes da pergunta ser respondida
    _anim(lambda v, f: ac.plasma_estado(pl, v, f), [(1, 1.0), (14, 0.9), (40, 0.0), (n, 0.0)], 2)
    # regua 0..3 mm (3, 6, 9 kV) ao lado da folga; rotulos deitados (camera vem de cima)
    xr = centro.x + 0.40 * Lg
    reg = ac.construir_regua_kv((xr, p0.y + 0.08 * Lg, centro.z), (xr, p1.y - 0.04 * Lg, centro.z), n_mm=3, kv_por_mm=3)
    for o in reg.children:
        if o.name.startswith("regua_t"):
            o.rotation_euler = (0, 0, 0)
    reg_pts = [(1, 0.0), (f_tres, 0.0), (f_volts + 4, 0.40), (f_seco, 1.0), (n, 1.0)]
    _anim(lambda v, f: ac.regua_estado(reg, v, f), reg_pts, 2)
    # o ar rompe: faisca atravessa a folga quando a regua enche
    fa = ac.construir_faisca(p0, p1, seed=3, ramos=4)
    _anim(lambda v, f: ac.faisca_estado(fa, v, f),
          [(1, 0.0), (f_seco + 4, 0.0), (f_seco + 10, 1.0), (f_seco + 13, 0.35), (f_seco + 16, 1.0), (f_cut1, 1.0), (n, 0.0)], 2)
    cm.luz_area("luz topo", (centro.x, centro.y, centro.z + 0.30), centro, 3.5, 0.25, (1.0, 0.95, 0.9))
    cm.luz_area("luz lado", (centro.x + 0.2, centro.y - 0.2, centro.z + 0.2), centro, 0.6, 0.2, (0.8, 0.85, 1.0))
    cam_m = cm.camera((centro.x, centro.y - 0.035, centro.z + 0.18), (centro.x, centro.y + 0.002, centro.z), 50)
    cam_m.data.clip_start = 0.001
    _cam_anim(cam_m, [(1, (centro.x, centro.y - 0.035, centro.z + 0.18), (centro.x, centro.y + 0.004, centro.z), 48),
                      (f_cut1, (centro.x, centro.y - 0.02, centro.z + 0.15), (centro.x, centro.y + 0.006, centro.z), 52)])

    # ---------------------------------------------------------------- DRONE: bairro a noite, nuvem, raio
    bairro = cm.mundo(["bairro"], nuvem=False)["bairro"]
    _terreno_noturno()
    wx = cn.W("EP15 Extras fisica", (0, 0, 0), 5)
    _canteiros_e_tufos(wx)
    arv = cn.ARVORE_BAIRRO
    Z_NUV = 36.0
    nuv = _nuvem_volumosa((-1.0, 3.0, Z_NUV), 44.0, 11)
    topo_arv = (arv[0], arv[1], 9.6)
    alt_st = 7.0
    base_raio = (arv[0] + 0.3, arv[1] + 0.2, topo_arv[2] + alt_st)
    topo_raio = (arv[0] - 5.0, arv[1] + 3.0, Z_NUV - 3.0)
    raio = ac.construir_raio(topo_raio, base_raio, seed=5, passos=14, espessura=0.10)
    _afinar_ramos(raio)
    st = ac.construir_streamer(topo_arv, alt_st)
    # cargas
    rnd = random.Random(3)
    cargas = _cargas(f_cut1 + 4, f_raio + 2, arv, -1.0, 3.0, Z_NUV, rnd)
    # lider escalonado desce em passos de f_gigante ate o encontro
    f_enc = f_raio - 2
    ac.raio_animar_lider(raio, f_gigante, f_enc, pausa=0.55)
    # streamer sobe da arvore ao encontro
    _anim(lambda v, f: ac.streamer_estado(st, v, 0.0, f),
          [(1, 0.0), (f_enc - 34, 0.0), (f_enc, 1.0), (n, 1.0)], 2)
    # retorno brilhante em CAMERA LENTA (clímax): dois golpes, decaindo devagar
    ret = [(f_enc - 1, 0.0), (f_raio, 1.0), (f_raio + 7, 0.85), (f_raio + 28, 0.40), (f_raio + 41, 0.30),
           (f_raio + 45, 0.85), (f_raio + 58, 0.45), (f_raio + 85, 0.16), (f_raio + 120, 0.05), (f_raio + 160, 0.0)]

    def _retorno(v, f):
        ac.raio_estado(raio, 1.0, v, f)
        ac.streamer_estado(st, 1.0, v, f)
    _anim(_retorno, ret, 1 if False else 2)
    # canal some devagar apos o brilho (escala do grupo -> 0)
    f_apaga = f_raio + 150
    for f, v in ((1, 1.0), (f_apaga, 1.0), (f_apaga + 40, 0.001), (n, 0.001)):
        raio.scale = (v, v, v)
        raio.keyframe_insert("scale", frame=f)
        st.scale = (v, v, v)
        st.keyframe_insert("scale", frame=f)
    # clarao: luzes que banham casas/poste/nuvem; seguem o brilho do retorno
    l1 = cm.luz_ponto("clarao raio", (arv[0] - 3.0, arv[1] - 14.0, 30.0), 0.0, (0.75, 0.82, 1.0), 4.0)
    l2 = cm.luz_ponto("clarao nuvem", (topo_raio[0], topo_raio[1], Z_NUV - 5.0), 0.0, (0.65, 0.6, 1.0), 4.0)
    l3 = cm.luz_ponto("clarao rua", (-5.0, -3.0, 6.0), 0.0, (0.8, 0.85, 1.0), 1.0)
    cm.luz_ponto("luz nuvem fraca", (-1.0, 3.0, Z_NUV - 9.0), 22000.0, (0.45, 0.50, 0.95), 6.0)
    pts_ret = [(p[0], p[1]) for p in ret]
    _anim(lambda v, f: ac._set(l1.data, "energy", 20000.0 * v, f), pts_ret, 2)
    _anim(lambda v, f: ac._set(l2.data, "energy", 420000.0 * v, f), pts_ret, 2)
    _anim(lambda v, f: ac._set(l3.data, "energy", 9000.0 * v, f), pts_ret, 2)
    # chuva (cai rapido; em camera lenta cai devagar)
    _chuva_fase(n, [(1, 0.8), (f_enc, 0.8), (f_raio, 0.14), (f_raio + 120, 0.14), (f_raio + 170, 0.8), (n, 0.8)])
    # trovao: anel de ar expandindo em volta do canal
    anel = ac.construir_anel_trovao((base_raio[0], base_raio[1], 0.0), Z_NUV - 3.0, raio_max=16.0)
    mat_anel = ac._REG[anel.name]["mat"]
    m_casca = ac._mat_em("trovao casca", (0.7, 0.8, 1.0), 1.5, alpha=0.05)
    cas = ac._REG[anel.name]["casca"]
    cas.material_slots[0].link = "OBJECT"
    cas.material_slots[0].material = m_casca

    def _trov(v, f):
        ac.anel_trovao_estado(anel, v, f)
        ac._alpha_m(mat_anel, 0.55 * (1.0 - ac._rampa(v, 0.35, 1.0)) * (1.0 if v > 0 else 0.0), f)
        ac._alpha_m(m_casca, 0.07 * (1.0 - ac._rampa(v, 0.25, 1.0)) * (1.0 if v > 0 else 0.0), f)
        ac._forca(mat_anel, 7.0 * (1.0 - 0.6 * v), f)
    _anim(_trov, [(1, 0.0), (f_trovao - 1, 0.0), (f_trovao, 0.02), (f_trovao + 55, 1.0), (n, 1.0)], 3)
    # boneco na janela reage ao clarao (e ao segundo golpe)
    jb = bairro["janela_boneco"]
    bj = cm.boneco("Zeca", (jb[0], jb[1], jb[2]), rotz=0.0, camisa=(0.85, 0.3, 0.2))
    bn.pose(bj, "neutro")
    _vida(bj, n, 7)
    f_reage = f_raio + 9
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    _interp("BEZIER")
    for lado in "DE":
        _braco_key(bj, lado, 1, 0, _ry(lado), -8)
        _braco_key(bj, lado, f_reage - 1, 0, _ry(lado), -8)
        _braco_key(bj, lado, f_reage + 9, -150, 25 if lado == "D" else -25, -100)      # maos na cabeca
        _braco_key(bj, lado, f_raio + 80, -150, 25 if lado == "D" else -25, -100)
        _braco_key(bj, lado, f_raio + 115, 0, _ry(lado), -8)
    bn.expressao(bj, "neutro", 1)
    bn.expressao(bj, "neutro", f_reage - 1)
    bn.expressao(bj, "surpreso", f_reage + 5)
    bn.expressao(bj, "surpreso", f_raio + 80)
    bn.expressao(bj, "pensativo", f_raio + 115)
    bn.pulo(bj, f_raio + 45, 14, 0.16)                # segundo golpe: pulinho
    _interp(ant)

    # ---------------------------------------------------------------- cameras (A drone, B janela, C bairro iluminado + HUD)
    f_B0, f_B1 = f_raio + 33, f_raio + 66
    camA = cm.camera((-12, -29, 17), (3, -3, 19), 30)
    _cam_anim(camA, [(f_cut1 + 1, (-12.5, -30.0, 18.0), (3.0, -3.0, 20.0), 30),
                     (f_enc, (-10.0, -26.0, 14.5), (4.5, -3.0, 17.0), 34),
                     (f_B0 - 1, (-8.5, -24.0, 13.5), (4.8, -3.0, 15.5), 37)])
    camB = cm.camera((-5.4, 3.0, 1.65), (-5.1, 7.2, 1.5), 38)
    _cam_anim(camB, [(f_B0, (-5.6, 3.0, 1.65), (-5.1, 7.2, 1.5), 38), (f_B1, (-5.3, 3.4, 1.62), (-5.1, 7.2, 1.5), 43)])
    camC = cm.camera((-11, -24, 11), (3, -2, 13), 32)
    _cam_anim(camC, [(f_B1 + 1, (-12.0, -25.0, 11.5), (3.0, -2.0, 13.5), 32), (n, (-9.0, -22.0, 10.0), (4.0, -2.0, 12.5), 32)])
    _comparacao_sol(camC, f_cinco, f_sol, f_trovao)
    _flash(cam_m, f_cut1 - 5, f_cut1, f_cut1 + 1)
    _flash(camA, f_cut1 + 1, f_cut1 + 1, f_cut1 + 8, pico=0.9)
    sc.camera = cam_m
    _marcador_camera(sc, "folga", 1, cam_m)
    _marcador_camera(sc, "drone", f_cut1 + 1, camA)
    _marcador_camera(sc, "janela", f_B0, camB)
    _marcador_camera(sc, "bairro", f_B1 + 1, camC)
    return dict(bairro=bairro, raio=raio, nuvem=nuv, tomada=c, regua=reg)


# ======================================================================= render (rascunho e final)
def _renderizar(sid, pasta, passo=12, quadros=None, pular=False):
    sc = bpy.context.scene
    n = sc.frame_end
    qs = quadros or list(range(1, n + 1, passo))
    for f in qs:
        caminho = os.path.join(pasta, sid, f"{f:04d}.png")
        if pular and os.path.exists(caminho):
            continue
        sc.frame_set(f)
        cm.render(caminho)


FUNCOES = {"s5": montar_s5, "s7": montar_s7}


def _final(pasta, quais, lote):
    """Render final: 1080x1920, todos os n quadros (0001..n), em processos Blender separados (lotes).
    Pula quadros que ja existem (retoma de onde parou)."""
    import subprocess
    exe = bpy.app.binary_path
    for sid in quais:
        n = _n(sid)
        faltam = [f for f in range(1, n + 1) if not os.path.exists(os.path.join(pasta, sid, f"{f:04d}.png"))]
        print(f"[final] {sid}: {n} quadros, faltam {len(faltam)}")
        for i in range(0, len(faltam), lote):
            qs = faltam[i:i + lote]
            cmd = [exe, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--", pasta, sid,
                   "--final", "--filho", "--quadros", ",".join(map(str, qs))]
            print(f"[final] {sid}: lote {qs[0]}..{qs[-1]}")
            subprocess.run(cmd, check=False)
        resta = [f for f in range(1, n + 1) if not os.path.exists(os.path.join(pasta, sid, f"{f:04d}.png"))]
        print(f"[final] {sid}: restam {len(resta)} quadros" + (f" ({resta[:10]}...)" if resta else " - completo"))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opcoes, pos, flags = {}, [], set()
    i = 0
    while i < len(argv):
        if argv[i] in ("--passo", "--quadros", "--lote"):
            opcoes[argv[i]] = argv[i + 1]
            i += 2
        elif argv[i].startswith("--"):
            flags.add(argv[i])
            i += 1
        else:
            pos.append(argv[i])
            i += 1
    final = "--final" in flags
    pasta = pos[0] if pos else os.path.join(_AQUI, "build", "frames" if final else "rascunho")
    quais = pos[1].split(",") if len(pos) > 1 else ["s5", "s7"]
    passo = int(opcoes.get("--passo", 12))
    quadros = [int(x) for x in opcoes["--quadros"].split(",")] if "--quadros" in opcoes else None
    if final and "--filho" not in flags:
        _final(pasta, quais, int(opcoes.get("--lote", 40)))
        return
    for sid in quais:
        if final:
            FUNCOES[sid](res=(1080, 1920), rascunho=False)
            _renderizar(sid, pasta, 1, quadros or list(range(1, _n(sid) + 1)), pular=True)
        else:
            FUNCOES[sid](res=(540, 960), rascunho=True)
            _renderizar(sid, pasta, passo, quadros)


if __name__ == "__main__":
    main()
