"""EP015 - cenas v1, grupo "tomada": s3 (contato derrete), s4 (ponte explode), s6 (plasma).

    blender -b --factory-startup -P cenas_v1_tomada.py -- <pasta_saida> s3,s4,s6 [--quadros 1,13,25]

Cada montar_sN(res, rascunho) monta a cena ANIMADA inteira (frame_start=1, frame_end=n do segmento) e
sincroniza as acoes com comum.tp(). Nada aqui usa numero fixo de quadro: tudo vem de F(sid, palavra) / n.
Rascunho: 1 quadro a cada 12 em 540x960 (0001, 0013, ...) em build/rascunho/sN/.

Escala: a folga da tomada tem milimetros. A camera macro usa lente 50 mm a 2-8 cm da peca (sem DOF: a
lente de 50 mm nao foca a 3 cm; o desfoque seria falso).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

_AQUI = os.path.dirname(os.path.abspath(__file__))
if _AQUI not in sys.path:
    sys.path.insert(0, _AQUI)

import comum as cm  # noqa: E402

PI = math.pi
import tomada_plugue_3d as tp  # noqa: E402  (cm.tp e a funcao de tempos: comum.py sobrescreve o modulo)

ac = cm.ac


# ====================================================================== utilidades
def F(sid, palavra, k=0):
    """Quadro do Blender (1-based) em que a palavra comeca. Falha alto se a palavra nao existe."""
    q = cm.tp(sid, palavra, k, -999)
    if q == -999:
        raise KeyError(f"palavra nao encontrada em {sid}: {palavra}")
    return q + 1


def _n(sid):
    return cm.tempos()[sid]["n"]


def _mix(a, b, t):
    if isinstance(a, (tuple, list, Vector)):
        return type(a)(x + (y - x) * t for x, y in zip(a, b)) if not isinstance(a, Vector) else a.lerp(b, t)
    return a + (b - a) * t


def _tl(f, pts):
    """Valor no quadro f por chaves [(quadro, valor), ...] com suavizacao (smoothstep) entre elas."""
    if f <= pts[0][0]:
        return pts[0][1]
    for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
        if f <= f1:
            t = (f - f0) / max(f1 - f0, 1e-9)
            return _mix(v0, v1, t * t * (3 - 2 * t))
    return pts[-1][1]


def _rnd(seed, f):
    """Ruido deterministico em [-1, 1] por quadro."""
    return math.sin(f * 12.9898 + seed * 78.233) * 0.5 + math.sin(f * 4.1414 + seed * 3.7) * 0.5


def _quadros(ini, fim, passo=2):
    f = ini
    while f < fim:
        yield f
        f += passo
    yield fim


def _glare(thr=2.2, forca=0.15, tam=0.5):
    """Bloom do compositor mais contido (o espelho branco estourava no teste do usuario)."""
    ng = bpy.data.node_groups.get("comp_arco")
    if ng is None:
        return
    for n in ng.nodes:
        if n.bl_idname == "CompositorNodeGlare":
            n.inputs["Threshold"].default_value = thr
            n.inputs["Strength"].default_value = forca
            n.inputs["Size"].default_value = tam


def _filho(o, pai):
    o.parent = pai
    return o


def _cam(res_lente=50.0, clip=0.003):
    co = cm.camera((0, -1, 1), (0, 0, 0), res_lente)
    co.data.clip_start = clip
    co.data.clip_end = 500
    return co


def _cam_key(cam, f, loc, alvo, lente):
    cam.location = Vector(loc)
    q = (Vector(alvo) - Vector(loc)).to_track_quat("-Z", "Y")
    cam.rotation_euler = q.to_euler("XYZ", cam.rotation_euler)
    cam.data.lens = lente
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)
    cam.data.keyframe_insert("lens", frame=f)


def _luz_pt(nome, loc, energia, cor, raio, pai=None):
    o = cm.luz_ponto(nome, loc, energia, cor, raio)
    if pai is not None:
        o.parent = pai
    return o


def _luz_key(o, f, energia):
    o.data.energy = energia
    o.data.keyframe_insert("energy", frame=f)


def _tomada_corte(nome="TomadaCorte", pai=None):
    """Tomada em corte (mesma geometria da sala). Devolve (c, mola_fase, ponta_fase_em_puxar0)."""
    c = tp.construir_tomada_plugue(local=cm.TOMADA, modo="corte", nome=nome)
    if pai is not None:
        c.parent = pai
    tp.puxar(c, 0.0)
    for m in bpy.data.materials:                     # pino menos branco/estourado no macro
        if m.name.startswith(f"{c['pre']}.pino_") and m.name.endswith(".prata"):
            bs = tp._bsdf(m)
            bs.inputs["Base Color"].default_value = (0.30, 0.31, 0.34, 1)
            bs.inputs["Roughness"].default_value = 0.5
            bs.inputs["Emission Strength"].default_value = 0.0
    return c, tp.ponto(c, "mola_fase"), tp.ponto(c, "ponta_pino_fase")


def _ponta(P0, v):
    """Ponta do pino fase com o plugue puxado em v (puxar desloca o plugue 0,08 m para -y)."""
    return P0 + Vector((0, -0.08 * v, 0))


def _calor_mancha(c, h, frame):
    """Cor/brilho da mancha de contato por 'calor' h (0 frio-dourado ... .55 vermelho ... 1 branco-amarelo)."""
    cor, forca = tp._ramp(h)
    b = tp._bsdf(bpy.data.materials[f"{c['pre']}.fx.mancha"])
    b.inputs["Emission Color"].default_value = (*cor, 1)
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Emission Strength"].default_value = forca
    for k in ("Emission Color", "Base Color", "Emission Strength"):
        b.inputs[k].keyframe_insert("default_value", frame=frame)


def _luzes_macro(centro, pai=None, topo=1.0, lado=1.0):
    """Duas luzes de area suaves (menos fortes que no teste: o espelho branco nao pode estourar)."""
    c = Vector(centro)
    a = cm.luz_area("luz topo", (c.x, c.y - 0.03, c.z + 0.16), c, 0.30 * topo, 0.20, (1.0, 0.95, 0.9))
    b = cm.luz_area("luz lado", (c.x + 0.10, c.y - 0.10, c.z + 0.10), c, 0.07 * lado, 0.15, (0.8, 0.85, 1.0))
    if pai is not None:
        a.parent = pai
        b.parent = pai
    return a, b


def _plano_flash(cam, cor=(0.45, 0.85, 1.0), forca=3.0, dist=0.02):
    """Plano emissivo colado na camera (alpha animado): cobre a troca sala -> corte."""
    me = bpy.data.meshes.new("flash raio-x")
    larg, alt = 0.09, 0.16
    vs = [(-larg / 2, -alt / 2, 0), (larg / 2, -alt / 2, 0), (larg / 2, alt / 2, 0), (-larg / 2, alt / 2, 0)]
    me.from_pydata(vs, [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new("flash raio-x", me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = cam
    o.location = (0, 0, -dist)
    o.visible_shadow = False
    m = ac._mat_em("flash raio-x", cor, forca, alpha=0.0001)
    me.materials.append(m)
    return o, m


def _respirar(b, f0, f1, per=64, amp=0.012):
    """Vida do boneco: tronco respira (escala) entre f0 e f1."""
    for f in range(f0, f1 + 1, 8):
        s = math.sin((f - f0) / per * 2 * PI)
        b["tronco"].scale = (1 + amp * s * 0.5, 1 + amp * s * 0.5, 1 + amp * s)
        b["tronco"].keyframe_insert("scale", frame=f)


# ====================================================================== s3 - contato derrete
def _cabo_preso_ao_plugue(ce):
    """Cabo do ventilador preso ao plugue (acompanha o puxao); fica construido no puxar = 0."""
    antes = set(bpy.data.objects)
    cm.cabo_ventilador(None, 0.0, fan_dx=0.75)
    novos = [o for o in bpy.data.objects if o not in antes]
    bpy.context.view_layer.update()
    piv = bpy.data.objects[ce["plug"]]
    inv = piv.matrix_world.inverted()
    for o in novos:
        if o.type == "MESH":
            mw = o.matrix_world.copy()
            o.parent = piv
            o.matrix_parent_inverse = inv
            o.matrix_world = mw


def montar_s3(res=(540, 960), rascunho=True):
    N = _n("s3")
    sc = cm.nova_cena("tarde", res, rascunho, bloom=0.15)
    sc.frame_start, sc.frame_end = 1, N
    sc.render.fps = 30
    _glare(thr=2.2, forca=0.15, tam=0.5)

    # ---- tempos (todos por palavra)
    f_puxa = F("s3", "puxa")
    f_plug = F("s3", "plugue")
    f_sw = F("s3", "contato") - 3                 # quadro da troca sala -> corte
    f_dim = F("s3", "diminuindo")
    f_pont = F("s3", "pontinho")
    f_esq = F("s3", "esquenta")
    f_der = F("s3", "derrete")
    f_liq = F("s3", "líquido")
    f_biz = F("s3", "bizarro")
    assert 1 < f_puxa < f_sw < f_dim < f_pont < f_esq < f_der < f_liq < f_biz <= N, (f_puxa, f_sw, f_dim, f_pont, f_esq, f_der, f_liq, f_biz, N)

    # ---- fase 1: a sala (a mesma da abertura)
    sala = cm.mundo(["sala"])["sala"]
    cm.enfeites_sala()
    ce = tp.construir_tomada_plugue(local=cm.TOMADA, modo="externo", nome="TomadaSala")
    _cabo_preso_ao_plugue(ce)
    vent = bpy.data.objects.get("EP15 Sala.ventilador")
    vent.location.x += 0.75
    cm.cn.gato_acordar(sala, 0.0)
    cm.cn.ventilador_roda(sala, 1, f_sw, 4.0, freando=True)
    b = cm.boneco("Leo", (1.05, 1.58, 0), rotz=-PI / 2, camisa=(0.1, 0.55, 0.75))
    cm.inclinar(b, 70)
    bn = cm.bn
    # pose-base (mao D relaxada) e expressao
    cm.braco(b, "D", 10, 15, -20, 0)
    bn.expressao(b, "pensativo", 1)
    # puxao: 0 .. 0,62 (6 cm) entre "puxa" e a troca; a mao E acompanha o cabo do plugue
    f_fim_pux = f_sw - 6
    def v_sala(f):
        return _tl(f, [(1, 0.0), (f_puxa, 0.0), (f_fim_pux, 0.62)])
    for f in _quadros(1, f_sw - 1, 2):
        tp.puxar(ce, v_sala(f), f)
    for f in (1, f_puxa, (f_puxa + f_fim_pux) // 2, f_fim_pux):
        v = v_sala(f)
        tp.puxar(ce, v)                                   # posiciona para o alcance
        dist, alc = cm.alcancar(b, "E", (0.72, 1.868 - 0.08 * v, 0.18))
        b["ombro"]["E"].keyframe_insert("rotation_euler", frame=f)
        b["cotovelo"]["E"].keyframe_insert("rotation_euler", frame=f)
    print("alcance s3:", round(dist, 2), "de", alc)
    cm.cara_para_camera(b, yaw=-5, pitch=8)
    b["cabeca"].keyframe_insert("rotation_euler", frame=1)
    bn.expressao(b, "neutro", f_puxa)
    bn.expressao(b, "sobrancelhas_levantadas", f_fim_pux + 3)
    bn.piscar(b, f_puxa - 14)
    _respirar(b, 1, f_sw, per=50)
    cm.cara_para_camera(b, yaw=-5, pitch=8)

    # snapshot do que e "sala" (some na troca)
    sala_objs = [o for o in bpy.data.objects]

    # ---- fase 2: a tomada em corte (mesma geometria), escondida ate a troca
    holder = bpy.data.objects.new("holder macro", None)
    bpy.context.scene.collection.objects.link(holder)
    cc, M, P0 = _tomada_corte("TomadaCorte", holder)
    tp.puxar(cc, 0.0)
    # luzes do macro filhas do holder (somem junto com ele antes da troca)
    centro = M + Vector((0.0, 0.004, 0.0))
    l_topo, l_lado = _luzes_macro(centro, holder, topo=1.0, lado=1.0)
    l_xray = cm.luz_area("luz raio-x", (centro.x, centro.y - 0.05, centro.z + 0.06), centro, 0.0, 0.2, (0.35, 0.8, 1.0))
    l_xray.parent = holder
    l_calor = _luz_pt("luz calor", (M.x, M.y - 0.002, M.z + 0.004), 0.0, (1.0, 0.45, 0.12), 0.002, holder)

    # holder: longe ate f_sw-1, no lugar em f_sw (chaves em quadros vizinhos: so valores inteiros sao vistos)
    holder.location = (0, 0, -100)
    holder.keyframe_insert("location", frame=1)
    holder.keyframe_insert("location", frame=f_sw - 1)
    holder.location = (0, 0, 0)
    holder.keyframe_insert("location", frame=f_sw)
    # sala some em f_sw
    for o in sala_objs:
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f_sw - 1)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f_sw)
    # mundo e exposicao: dia na sala, escuro no corte
    wd = sc.world.node_tree.nodes["Background"].inputs["Strength"]
    wd.default_value = 0.35
    wd.keyframe_insert("default_value", frame=f_sw - 1)
    wd.default_value = 0.0
    wd.keyframe_insert("default_value", frame=f_sw)
    ex_sala = sc.view_settings.exposure
    sc.view_settings.exposure = ex_sala
    sc.view_settings.keyframe_insert("exposure", frame=f_sw - 1)
    sc.view_settings.exposure = -0.7
    sc.view_settings.keyframe_insert("exposure", frame=f_sw)

    # ---- camera unica (room -> macro), flash raio-x colado nela
    cam = _cam(30.0)
    flash, m_flash = _plano_flash(cam)
    # sala: empurra da abertura para perto da tomada
    A = ((-1.5, -1.2, 1.3), (-0.1, 1.9, 0.55), 30.0)
    B = ((-0.70, -0.40, 1.25), (0.80, 1.90, 0.40), 30.0)
    for f in _quadros(1, f_sw - 1, 4):
        t = _tl(f, [(1, 0.0), (f_sw - 1, 1.0)])
        _cam_key(cam, f, _mix(Vector(A[0]), Vector(B[0]), t), _mix(Vector(A[1]), Vector(B[1]), t), 30.0)
    _cam_key(cam, f_sw - 1, B[0], B[1], 30.0)

    # macro: empurra da vista aberta (os dois contatos) para o ponto de contato
    def d_macro(f):
        return _tl(f, [(f_sw, 0.075), (f_dim, 0.046), (f_pont, 0.030), (f_esq, 0.026), (f_der, 0.022),
                       (f_liq, 0.020), (N, 0.019)])

    def v_macro(f):
        return _tl(f, [(f_sw, 0.0), (f_dim, 0.026), (f_pont, 0.050), (f_der, 0.0700), (f_liq, 0.082), (N, 0.088)])

    def a_macro(f):
        return _tl(f, [(f_sw, 1.0), (f_dim, 1.0), (f_pont, 0.045), (f_der, 0.02), (f_der + 8, 0.0)])

    def h_macro(f):
        return _tl(f, [(f_sw, 0.0), (f_dim, 0.15), (f_pont, 0.55), (f_esq, 0.72), (f_der, 0.97)])

    def p_macro(f):
        return 0.0 if f < f_der else _tl(f, [(f_der, 0.02), (f_liq, 1.0), (N, 0.45)])

    for f in _quadros(f_sw, N, 2):
        v, a, h, p = v_macro(f), a_macro(f), h_macro(f), p_macro(f)
        tp.puxar(cc, v, f)
        tp.contato_area(cc, a, f)
        if a > 0.001:
            _calor_mancha(cc, h, f)
        tp.ponte_liquida(cc, p, f)
        tip = _ponta(P0, v)
        gapmid = (M + tip) / 2 if v > 0.069 else M
        # camera: acima do corte, levemente do lado da sala, sempre olhando o ponto de contato
        d = d_macro(f)
        C = Vector((M.x - 0.0001, gapmid.y + 0.0004, 0.0 + cm.TOMADA[2]))
        loc = C + Vector((0.0, -0.40 * d, 0.92 * d))
        _cam_key(cam, f, loc, C, 50.0)
        # luz do calor cresce com o ponto
        calor = (h ** 2) * 0.004 + 0.0003 + 0.004 * p
        _luz_key(l_calor, f, calor)
        _luz_key(l_xray, f, 2.5 * max(0.0, 1.0 - (f - f_sw) / 26.0))
    # primeiro quadro do macro: luz e plugue partem do estado 0
    # ---- X-ray: anel ciano que se expande na parede e flash que cobre a troca
    anel_mat = ac._mat_em("anel raio-x", (0.35, 0.85, 1.0), 6.0, alpha=0.6)
    anel = ac._obj("anel raio-x", ac._malha("anel", ac._m_anel), anel_mat, None,
                   (cm.TOMADA[0], cm.TOMADA[1] - 0.02, cm.TOMADA[2]), (0.02, 0.02, 0.02), False)
    anel.rotation_euler = (PI / 2, 0, 0)
    f_an0 = f_plug - 4
    for f, s in ((f_an0 - 1, 0.01), (f_an0, 0.02), (f_sw - 2, 0.55), (f_sw - 1, 0.7), (f_sw, 0.001)):
        anel.scale = (s, s, s)
        anel.keyframe_insert("scale", frame=f)
    # flash: sobe antes da troca, sustenta, e abre revelando o corte
    for f, al in ((f_sw - 14, 0.0), (f_sw - 5, 0.9), (f_sw + 1, 0.9), (f_sw + 9, 0.0)):
        ac._alpha_m(m_flash, al, f)
    ac._alpha_m(m_flash, 0.0, 1)
    ac._alpha_m(m_flash, 0.0, N)
    return dict(sala=sala, tomada=cc, tomada_sala=ce, boneco=b, camera=cam)


# ====================================================================== s4 - ponte explode
def montar_s4(res=(540, 960), rascunho=True):
    N = _n("s4")
    sc = cm.nova_cena("escuro", res, rascunho, bloom=0.15)
    sc.frame_start, sc.frame_end = 1, N
    sc.render.fps = 30
    _glare(thr=2.2, forca=0.15, tam=0.5)
    sc.view_settings.exposure = -0.7

    f_exp = F("s4", "explode")
    f_folga = F("s4", "folga")
    f_ar = F("s4", "ar")
    f_graus = F("s4", "graus")
    f_aval = F("s4", "avalanche")
    assert 1 < f_exp < f_folga < f_ar < f_graus < f_aval <= N

    c, M, P0 = _tomada_corte("TomadaCorte")
    v = 0.088                                       # folga de ~1,5 mm (continua o fim da s3)
    tp.puxar(c, v)
    tip = _ponta(P0, v)
    mid = (M + tip) / 2
    centro = Vector(mid)
    _luzes_macro(centro, topo=1.0, lado=1.0)
    l_calor = _luz_pt("luz calor", (centro.x, centro.y - 0.004, centro.z + 0.006), 0.0, (1.0, 0.5, 0.12), 0.002)

    gotas = ac.construir_gotas(centro, 0.0055, n=40, seed=2, r_gota=0.0004, nome="gotas metal")
    g_ar = ac.construir_gotas(centro, 0.0065, n=34, seed=9, r_gota=0.00026, nome="gotas ar")
    ac._cor_em(ac._REG[g_ar.name]["mat"], (0.55, 0.72, 1.0))
    nuvem = ac.construir_nuvem_quente(centro, 0.0052, n=9, seed=3)
    # clarao do estouro (esfera branco-amarela que cresce e some)
    mf = ac._mat_em("clarao estouro", (1.0, 0.85, 0.5), 14.0, alpha=0.7)
    clarao = ac._esfera("clarao estouro", centro, 0.0008, mf, None)
    # ponte fina antes do estouro; some em f_exp
    for f in _quadros(1, f_exp - 1, 2):
        p = _tl(f, [(1, 0.42), (f_exp - 1, 0.25)])
        tp.ponte_liquida(c, p, f)
    tp.ponte_liquida(c, 0.0, f_exp)                # estourou: some
    tp.contato_area(c, 0.0, 1)
    tp.contato_area(c, 0.0, N)

    # camera: continua a s3 (d = 0,019) e se afasta devagar, com um tranco no estouro
    cam = _cam(50.0)

    def d_cam(f):
        return _tl(f, [(1, 0.019), (f_exp, 0.020), (f_ar, 0.026), (f_graus, 0.030), (N, 0.032)])
    for f in _quadros(1, N, 2):
        d = d_cam(f)
        sh = 0.0
        if f_exp <= f <= f_exp + 14:
            sh = 0.0007 * (1 - (f - f_exp) / 14.0)
        C = centro + Vector((sh * _rnd(1, f), sh * _rnd(2, f), 0.0))
        loc = C + Vector((0.0, -0.40 * d, 0.92 * d))
        _cam_key(cam, f, loc, C, 50.0)

    # estouro em camera lenta: gotas e nuvem
    f_g1 = f_exp + 70                              # gotas voam ate aqui (fim do voo)
    for f in _quadros(1, N, 2):
        eg = 0.0 if f < f_exp else _tl(f, [(f_exp, 0.0), (f_g1, 1.0)])
        ac.gotas_estado(gotas, eg, f)
        ea = 0.0 if f < f_ar - 6 else _tl(f, [(f_ar - 6, 0.0), (f_ar + 70, 1.0)])
        ac.gotas_estado(g_ar, ea, f)
        en = 0.0 if f < f_exp else _tl(f, [(f_exp, 0.0), (f_exp + 22, 0.38), (f_graus, 0.92), (N, 1.0)])
        ac.nuvem_estado(nuvem, en, f)
        # clarao
        if f_exp <= f <= f_exp + 22:
            s = 0.0008 * _tl(f, [(f_exp, 1.0), (f_exp + 4, 2.4), (f_exp + 22, 0.4)])
        else:
            s = 0.00001
        clarao.scale = (s, s, s)
        clarao.keyframe_insert("scale", frame=f)
        # luz: pico no estouro, depois brasa que acompanha a nuvem
        luz = 0.0004 if f < f_exp else (0.05 * _tl(f, [(f_exp, 1.0), (f_exp + 3, 1.0), (f_exp + 20, 0.0)]) + 0.0035 * en + 0.0004)
        _luz_key(l_calor, f, luz)
    return dict(tomada=c, gotas=gotas, nuvem=nuvem, camera=cam)



def _canal_plasma(p0, p1, seed=4):
    """Canal de plasma continuo: nucleo branco fino + miolo violeta + halo, com ramificacoes leves. Sem esferas."""
    rnd = random.Random(seed)
    a, b = Vector(p0), Vector(p1)
    c = (a + b) / 2
    L = (b - a).length
    g = ac._grupo("canal plasma", c)
    m_n = ac._mat_em("canal_nuc", (0.95, 0.9, 1.0), 30)
    m_m = ac._mat_em("canal_med", (0.6, 0.35, 1.0), 12, alpha=0.7)
    m_h = ac._mat_em("canal_hal", (0.5, 0.25, 1.0), 3, alpha=0.18)
    pts = ac._zigue(a - c, b - c, 16, 0.035 * L, rnd)
    pts = tp._chaikin([tuple(q) for q in pts], 2) if False else pts
    curvas = [(ac._curva("canal_n", pts, 0.00012, m_n, g)),
              (ac._curva("canal_m", pts, 0.00032, m_m, g)),
              (ac._curva("canal_h", pts, 0.00085, m_h, g))]
    ram = []
    for k in range(5):
        i = rnd.randint(3, len(pts) - 4)
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-0.3, 0.3), rnd.uniform(-1, 1))).normalized()
        rp = ac._zigue(pts[i], pts[i] + d * 0.32 * L, 4, 0.03 * L, rnd)
        ram.append(ac._curva(f"canal_r{k}", rp, 0.0001, m_n, g))
    luz = None
    return dict(g=g, curvas=curvas, ram=ram, mats=(m_n, m_m, m_h))


def _canal_estado(cn, e, frame=None, tremor=0.0):
    m_n, m_m, m_h = cn["mats"]
    cresc = ac._rampa(e, 0.0, 0.55)
    for cu in cn["curvas"]:
        ac._set(cu.data, "bevel_factor_end", cresc, frame)
    for r in cn["ram"]:
        ac._set(r.data, "bevel_factor_end", ac._rampa(e, 0.15, 0.75), frame)
    br = ac._rampa(e, 0.3, 0.8) * (1.0 + 0.25 * tremor)
    ac._forca(m_n, 55 * br, frame)
    ac._forca(m_m, 22 * br, frame)
    ac._forca(m_h, 5 * br, frame)


# ====================================================================== s6 - plasma
def montar_s6(res=(540, 960), rascunho=True):
    N = _n("s6")
    sc = cm.nova_cena("escuro", res, rascunho, bloom=0.15)
    sc.frame_start, sc.frame_end = 1, N
    sc.render.fps = 30
    _glare(thr=2.2, forca=0.15, tam=0.5)
    sc.view_settings.exposure = -0.7

    f_vira = F("s6", "vira")
    f_gas = F("s6", "gás")
    f_carga = F("s6", "carga")
    f_conduz = F("s6", "conduz")
    f_abriu = F("s6", "Abriu")
    f_brilha = F("s6", "brilha")
    f_estala = F("s6", "estala")
    assert 1 < f_vira < f_gas < f_carga < f_conduz < f_abriu < f_brilha < f_estala <= N

    c, M, P0 = _tomada_corte("TomadaCorte")
    v = 0.105                                       # folga ~2,9 mm
    tp.puxar(c, v)
    tp.contato_area(c, 0.0)
    tp.ponte_liquida(c, 0.0)
    tip = _ponta(P0, v)
    centro = (M + tip) / 2
    L = (M - tip).length
    _luzes_macro(centro, topo=0.9, lado=1.0)

    # nuvem quente que sobra da s4 (fundo laranja suave) e eletrons soltos (azuis) que o plasma "acende"
    nuvem = ac.construir_nuvem_quente(centro, 0.0042, n=9, seed=3)
    pl = _canal_plasma(tip, M)
    _canal_estado(pl, 0.0)
    l_viol = _luz_pt("luz plasma", (centro.x, centro.y - 0.002, centro.z + 0.004), 0.0, (0.62, 0.42, 1.0), 0.0015)

    # onda de estalo: casca + aneis ao longo do canal (eixo z do grupo girado para o eixo do canal)
    onda = ac.construir_anel_trovao(tip, altura=L, raio_max=0.0085)
    onda.rotation_mode = "QUATERNION"
    onda.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((M - tip).normalized())
    m_onda2 = ac._mat_em("onda 2", (0.9, 0.85, 1.0), 4.0, alpha=0.5)
    ar2 = ac._obj("onda anel", ac._malha("anel", ac._m_anel), m_onda2, None, centro, (0.0001, 0.0001, 0.0001), False)
    ar2.rotation_euler = (0, PI / 2, 0)             # anel em volta do eixo y (o canal)

    # eletrons soltos (azuis) a deriva dentro da folga antes do plasma
    m_el = ac._mat_em("el livre", (0.3, 0.6, 1.0), 10.0)
    eletrons = []
    for i in range(14):
        rr = random.Random(100 + i)
        o = ac._esfera(f"el livre {i}", centro, 0.00016, m_el, None)
        o["p0"] = (rr.uniform(-0.0016, 0.0016), rr.uniform(-0.6, 0.6) * L, rr.uniform(0.0002, 0.0018))
        eletrons.append(o)
    # corrente amarela: pontinhos descendo da mola (+y, parede) ate o pino (-y, sala) atravessando o canal
    m_cor = ac._mat_em("corrente amarela", (1.0, 0.82, 0.12), 9.0)
    y_top, y_bot = M.y + 0.0105, tip.y - 0.0105
    ncor, espac = 10, (y_top - y_bot) / 10.0
    pts_cor = []
    for i in range(ncor):
        o = ac._esfera(f"corrente {i}", (M.x, y_top, centro.z + 0.0007), 0.00024, m_cor, None)
        o["esc0"] = (0.00024, 0.00042, 0.00024)
        o.scale = o["esc0"]
        pts_cor.append(o)
    vel = 0.00026                                   # m por quadro

    # camera: de cima (como na s3/s4), travelling lateral em x (+ paralaxe) a ~1,6 cm
    cam = _cam(50.0)
    d6 = 0.017

    def s_cam(f):
        return _tl(f, [(1, -0.0055), (N, 0.0055)])

    # ---- animacao quadro a quadro (a cada 2)
    for f in _quadros(1, N, 2):
        # camera
        sh = 0.0
        if f_estala <= f <= f_estala + 12:
            sh = 0.00035 * (1 - (f - f_estala) / 12.0)
        s = s_cam(f)
        C = centro + Vector((0.0, 0.0, 0.0))
        loc = C + Vector((s + sh * _rnd(5, f), -0.40 * d6 + sh * _rnd(3, f), 0.92 * d6))
        alvo = C + Vector((s * 0.35, 0.0, 0.0))
        _cam_key(cam, f, loc, alvo, 50.0)
        # nuvem de fundo: forte no comeco (herda a s4), recolhe quando o plasma acende
        en = _tl(f, [(1, 0.6), (f_gas, 0.4), (f_conduz, 0.3), (N, 0.28)])
        ac.nuvem_estado(nuvem, en, f)
        # eletrons livres: deriva e fade ate o plasma tomar o lugar
        vis = 1.0 - _tl(f, [(f_vira - 4, 0.0), (f_gas, 1.0)])
        for i, o in enumerate(eletrons):
            p0 = Vector(o["p0"])
            fr = 0.0017 * (f / 6.0 + i)
            o.location = centro + Vector((p0.x + 0.0005 * math.sin(fr * 3.1 + i), p0.y + 0.0006 * math.sin(fr * 2.3 + i * 1.7),
                                          p0.z + 0.0004 * math.sin(fr * 4.4 + i)))
            s_el = max(0.0001, vis)
            o.scale = (0.00016 * s_el,) * 3
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
        # plasma: cresce de "vira" ate "conduz"; palpita; pico no estalo
        e = _tl(f, [(f_vira, 0.0), (f_gas, 0.55), (f_carga, 0.85), (f_conduz, 1.0)])
        tr = 0.5 + 0.5 * _rnd(6, f)
        pico = 0.0
        if f_estala <= f <= f_estala + 14:
            pico = 1.0 - (f - f_estala) / 14.0
        elif f_abriu <= f <= f_abriu + 8:
            pico = 0.45 * (1.0 - (f - f_abriu) / 8.0)
        elif f_brilha <= f < f_estala:
            pico = 0.3
        _canal_estado(pl, e, f, tremor=tr * 0.6 + 1.2 * pico)
        _luz_key(l_viol, f, 0.0 if e <= 0.0 else 0.006 * (_tl(f, [(f_vira, 0.0), (f_gas, 0.6), (f_conduz, 1.0)]) + 2.5 * pico))
        # corrente amarela: entra suave apos "conduz", flui em fila do +y para -y
        vis_c = _tl(f, [(f_conduz - 4, 0.0), (f_conduz + 10, 1.0)])
        for i, o in enumerate(pts_cor):
            y = y_top - ((i * espac + vel * (f - 1)) % (y_top - y_bot))
            o.location = (M.x, y, centro.z + 0.0007)
            ex = o["esc0"]
            k = max(0.0001, vis_c)
            o.scale = (ex[0] * k, ex[1] * k, ex[2] * k)
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("scale", frame=f)
        # onda de som em "estala"
        eo = 0.0 if f < f_estala else _tl(f, [(f_estala, 0.0), (f_estala + 22, 1.0)])
        ac.anel_trovao_estado(onda, eo, f)
        so = 0.0001 if f < f_estala else max(0.0001, 0.0085 * _tl(f, [(f_estala + 2, 0.12), (f_estala + 22, 1.0)]))
        ar2.scale = (so, so, so)
        ar2.keyframe_insert("scale", frame=f)
        ac._alpha_m(m_onda2, 0.0 if f < f_estala else 0.5 * (1.0 - _tl(f, [(f_estala + 4, 0.0), (f_estala + 22, 1.0)])), f)
    return dict(tomada=c, plasma=pl, camera=cam)


QUADROS = {"s3": montar_s3, "s4": montar_s4, "s6": montar_s6}


LOTE = 20


def _faltam(pasta, q, ini, fim):
    return [f for f in range(ini, fim + 1) if not os.path.exists(os.path.join(pasta, q, f"{f:04d}.png"))]


def main():
    import subprocess
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    final = "--final" in argv
    lote = None
    if "--lote" in argv:
        i, j = argv[argv.index("--lote") + 1].split("-")
        lote = (int(i), int(j))
    sel = None
    if "--quadros" in argv:
        sel = [int(x) for x in argv[argv.index("--quadros") + 1].split(",")]
    skip = {argv[argv.index(o) + 1] for o in ("--quadros", "--lote") if o in argv}
    pos = [a for a in argv if not a.startswith("--") and a not in skip]
    pasta = pos[0] if pos else os.path.join(_AQUI, "build", "rascunho")
    quais = pos[1].split(",") if len(pos) > 1 else ["s3", "s4", "s6"]
    for q in quais:
        n = _n(q)
        if final and lote is None:
            # processo-pai: um Blender novo por lote (so dos quadros que faltam)
            for ini in range(1, n + 1, LOTE):
                fim = min(n, ini + LOTE - 1)
                if not _faltam(pasta, q, ini, fim):
                    print(f"{q} {ini}-{fim}: ja existe, pulando")
                    continue
                subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "-P", os.path.abspath(__file__),
                                "--", pasta, q, "--final", "--lote", f"{ini}-{fim}"], check=True)
            continue
        if final:
            frames = _faltam(pasta, q, lote[0], lote[1])
            if not frames:
                continue
            QUADROS[q](res=(1080, 1920), rascunho=False)
        else:
            QUADROS[q](res=(540, 960), rascunho=True)
            frames = sel or list(range(1, bpy.context.scene.frame_end + 1, 12))
        for f in frames:
            cm.render(os.path.join(pasta, q, f"{f:04d}.png"), frame=f)


if __name__ == "__main__":
    main()
