"""EP015 - cenas v1 do grupo "solda": montar_s8 (garagem, vista explodida, soldador) e montar_s9 (mascara, UV, quadro).

Cada montar_sN(res, rascunho) monta a cena animada inteira (frame_start=1, frame_end=n do segmento) e
sincroniza tudo com comum.tp(sid, palavra). Nada aqui usa numero fixo de quadro: se a voz mudar,
basta re-executar. Nao edita cenario_3d / arco_3d / solda_3d / comum: tudo que faltava foi contornado aqui
(mascara no boneco, inclinacao do porta-eletrodo, layout da vista explodida, braco IK, cortes de camera).

    blender -b --factory-startup -P cenas_v1_solda.py -- <pasta_saida> s8,s9 [--passo 12] [--quadros 1,13,...]
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

_AQUI = os.path.dirname(os.path.abspath(__file__))
if _AQUI not in sys.path:
    sys.path.insert(0, _AQUI)

import comum as cm  # noqa: E402

sd, ac, bn, cn = cm.sd, cm.ac, cm.bn, cm.cn
PI = math.pi
RAD = math.radians

# ---------------------------------------------------------------- constantes da cena de solda
E = 1.3                          # escala do kit de solda
KIT = Vector((9.2, 1.0, 0.9))    # origem do kit (tampo da bancada, ponta direita: o soldador fica fora da bancada)
S_B = 1.0                        # escala do soldador
INC = 10                         # inclinacao do tronco do soldador (graus)
TILT_W = 1.4                     # inclinacao do porta-eletrodo ao soldar (rad, topo para +x, para o soldador)
TILT_X = 0.70                    # ... e na vista explodida (quase em pe, cabe na vertical)
GRIP = 0.46                      # ponto da manopla (m, eixo do porta-eletrodo, sem escala)
H_PAIRA = 0.06                   # eletrodo "pairando" antes de encostar
LAYOUT = {                       # onde cada peca fica na vista explodida (coordenadas locais do kit)
    "inversora": (-0.25, 0.12, 0.07),
    "cabo_eletrodo": (-0.11, 0.05, 0.17),
    "cabo_terra": (-0.09, 0.10, 0.08),
    "porta_eletrodo": (-0.06, -0.10, 0.13),
    "eletrodo": (0.25, -0.10, 0.08),
    "garra_terra": (-0.02, 0.04, 0.03),
    "peca_aco": (0.0, 0.0, 0.0),
    "mascara": (0.62, 0.10, 0.0),
}


# ---------------------------------------------------------------- utilitarios
def _smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _ramp(f, a, b):
    return _smooth((f - a) / max(1e-6, (b - a)))


def _lerp(a, b, t):
    return a + (b - a) * t


def _lv(a, b, t):
    return Vector(a) * (1 - t) + Vector(b) * t


def _t(sid, palavra, oc=0, frac=0.5):
    """Quadro (1-based) em que a palavra comeca; se a palavra nao existir mais, usa uma fracao da cena."""
    q = cm.tp(sid, palavra, oc, -1)
    if q < 0:
        q = int(frac * cm.tempos()[sid]["n"])
    return q + 1


def _n(sid):
    return int(cm.tempos()[sid]["n"])


def _amostras(n, passo=2):
    return sorted(set(range(1, n + 1, passo)) | {n})


class Camera:
    """Camera com alvo (empty + TRACK_TO) para animar posicao/alvo/lente por keyframe; foco automatico no alvo."""

    def __init__(self, fstop=4.0):
        self.o = cm.camera((0, -3, 1), (0, 1, 1), 36)
        self.o.data.clip_start = 0.01
        self.alvo = bpy.data.objects.new("alvo cam", None)
        bpy.context.scene.collection.objects.link(self.alvo)
        for k in list(self.o.constraints):
            self.o.constraints.remove(k)
        k = self.o.constraints.new("TRACK_TO")
        k.target = self.alvo
        k.track_axis = "TRACK_NEGATIVE_Z"
        k.up_axis = "UP_Y"
        d = self.o.data.dof
        d.use_dof = True
        d.focus_object = self.alvo
        d.aperture_fstop = fstop

    def key(self, f, loc, alvo, lente):
        self.o.location = loc
        self.alvo.location = alvo
        self.o.data.lens = lente
        self.o.keyframe_insert("location", frame=f)
        self.alvo.keyframe_insert("location", frame=f)
        self.o.data.keyframe_insert("lens", frame=f)


def _esconde_cavalete():
    """O cavalete de madeira do cenario fica na frente da camera do soldador: some so nestas cenas."""
    for o in bpy.data.objects:
        if o.name.startswith("Cavalete") or o.name.startswith("Caixa papelao g"):
            o.hide_render = True
            o.hide_viewport = True


def _cena_base(res, rascunho, modo="tarde"):
    cm.nova_cena(modo, res, rascunho, bloom=0.4)


def _ajusta_tempos(sc, n):
    sc.frame_start = 1
    sc.frame_end = n
    sc.frame_set(1)


# ---------------------------------------------------------------- soldador (boneco + mascara + braco IK)
def _mascara_no_boneco(c, b):
    """Clona a mascara do kit para a cabeca do boneco (capuz grande, viseira na frente) e esconde a original."""
    m0 = sd.peca(c, "mascara")
    objs = [m0] + list(m0.children_recursive)
    novo = {}
    for o in objs:
        n = o.copy()
        bpy.context.scene.collection.objects.link(n)
        novo[o] = n
    for o, n in novo.items():
        n.parent = novo.get(o.parent)
    raiz = novo[m0]
    raiz.parent = b["cabeca"]
    raiz.matrix_parent_inverse = Matrix.Identity(4)
    raiz.location = (0, 0, -0.12)
    raiz.rotation_euler = (0, 0, 0)
    raiz.scale = (4.4, 3.2, 2.7)
    for o in objs:
        o.hide_render = True
        o.hide_viewport = True
    return raiz


def _soldador(c, nome="Gil"):
    b = cm.boneco(nome, (10.1, 1.2, 0), rotz=-PI / 2, camisa=(0.85, 0.2, 0.15), bermuda=(0.12, 0.14, 0.2))
    b["raiz"].scale = (S_B,) * 3
    cm.inclinar(b, INC)
    bn.expressao(b, "neutro")
    b["mascara"] = _mascara_no_boneco(c, b)
    return b


_ULT = {}


def _ik_braco(b, lado, alvo, frame=None, mistura_neutro=0.0):
    """Aponta o braco `lado` (reto) do ombro ate `alvo` (mundo) e insere keyframe. Devolve a distancia ombro-alvo."""
    s = b["raiz"].scale[0]
    rz = b["raiz"].rotation_euler[2]
    inc = b["tronco"].rotation_euler[0]
    Rz = Matrix.Rotation(rz, 3, "Z")
    Rx = Matrix.Rotation(inc, 3, "X")
    sg = 1 if lado == "D" else -1
    sh = b["raiz"].location + Rz @ ((Vector((0, 0, 0.52)) + Rx @ Vector((0.27 * sg, 0, 0.28))) * s)
    d = Vector(alvo) - sh
    d_loc = (Rz @ Rx).inverted() @ d.normalized()
    q = Vector((0, 0, -1)).rotation_difference(d_loc)
    chave = (b["nome"], lado)
    eu = q.to_euler("XYZ", _ULT[chave]) if chave in _ULT else q.to_euler("XYZ")
    _ULT[chave] = eu
    neutro = (0.0, RAD(-10 * sg), 0.0)
    e = [_lerp(eu[i], neutro[i], mistura_neutro) for i in range(3)]
    b["ombro"][lado].rotation_euler = e
    b["cotovelo"][lado].rotation_euler = (0, 0, 0)
    if frame is not None:
        b["ombro"][lado].keyframe_insert("rotation_euler", frame=frame)
        b["cotovelo"][lado].keyframe_insert("rotation_euler", frame=frame)
    return d.length


def _ombro_off(b, lado="E"):
    s = b["raiz"].scale[0]
    rz = b["raiz"].rotation_euler[2]
    inc = b["tronco"].rotation_euler[0]
    Rz = Matrix.Rotation(rz, 3, "Z")
    Rx = Matrix.Rotation(inc, 3, "X")
    sg = 1 if lado == "D" else -1
    return Rz @ ((Vector((0, 0, 0.52)) + Rx @ Vector((0.27 * sg, 0, 0.28))) * s)


def _grip(h, av, tilt):
    tip = Vector((av * sd.COMP, sd.JUNTA_Y, sd.PLACA_TOPO + h))
    return KIT + (tip + sd._ry(tilt) @ Vector((0, 0, GRIP))) * E


def _posiciona_soldador(b, h, av, tilt=TILT_W):
    """Poe o boneco (raiz) em frente a manopla: ombro-esquerdo (perto da camera) alinhado em y e z, reto ate a mao."""
    g = _grip(h, av, tilt)
    r = b["raiz"]
    off = _ombro_off(b, "D")
    alc = 0.51 * r.scale[0] * 0.97
    dz = g.z - off.z
    dx = math.sqrt(max(0.0, alc * alc - dz * dz))
    fac = 1.0 if math.sin(r.rotation_euler[2]) >= 0 else -1.0      # +1: de frente para +x
    r.location = Vector((g.x - fac * dx - off.x, g.y - off.y, 0.0))
    return g


def _vida(b, f0, f1, passo=9, fase=0.0, piscar_a=50):
    """Respirar (escala z do tronco) e piscar por keyframe."""
    tr = b["tronco"]
    f = f0
    while f <= f1:
        k = 1.0 + 0.012 * math.sin((f + fase) / 18.0 * PI)
        tr.scale = (1.0, 1.0, k)
        tr.keyframe_insert("scale", frame=f)
        f += passo
    f = f0 + int(piscar_a + fase) % 40 + 10
    while f < f1 - 6:
        bn.piscar(b, f, 4)
        f += piscar_a + int(7 * math.sin(f))


def _layout_explodido():
    base = {
        "inversora": sd.INV_LOC,
        "cabo_eletrodo": sd.INV_LOC + sd._rz(sd.INV_RZ) @ sd.SOCK_E,
        "cabo_terra": sd.INV_LOC + sd._rz(sd.INV_RZ) @ sd.SOCK_T,
        "porta_eletrodo": Vector((0, sd.JUNTA_Y, sd.PLACA_TOPO)),
        "eletrodo": Vector((0, sd.JUNTA_Y, sd.PLACA_TOPO)),
        "garra_terra": sd.CLAMP_LOC,
        "peca_aco": Vector((0, 0, 0)),
        "mascara": sd.MASC_LOC,
    }
    for k, v in LAYOUT.items():
        sd.VEC[k] = Vector(v) - base[k]


def _kit(c_nome="Solda"):
    sd.COMP = 0.12                         # cordao mais curto (boneco acompanha sem sair da zona segura)
    sd.TILT = TILT_W                       # porta-eletrodo e eletrodo ja nascem inclinados (soldando)
    _layout_explodido()
    return sd.construir_solda(local=tuple(KIT), escala=E, nome=c_nome)


def _tilt_pecas(c, tilt, tilt_e=None, frame=None):
    """Inclinacao do porta-eletrodo (e do cabo, via sd.TILT) e, separada, a do eletrodo (so difere na explodida)."""
    sd.TILT = tilt
    te = tilt if tilt_e is None else tilt_e
    for nome, t in (("porta_eletrodo", tilt), ("eletrodo", te)):
        o = sd.peca(c, nome)
        o.rotation_euler = (0, t, 0)
        if frame is not None:
            o.keyframe_insert("rotation_euler", frame=frame)


def _tip_mundo(av, h=0.0):
    return KIT + Vector((av * sd.COMP, sd.JUNTA_Y, sd.PLACA_TOPO + h)) * E


def _painel_fundo(y=1.5):
    """Painel escuro (translucido) atras do kit: apaga a bagunca da garagem na vista explodida."""
    bpy.ops.mesh.primitive_plane_add(size=1)
    p = bpy.context.object
    p.name = "painel fundo explodida"
    p.scale = (7, 4.5, 1)
    p.rotation_euler = (PI / 2, 0, 0)
    p.location = (KIT.x, y, 1.6)
    m = bpy.data.materials.new("painel fundo")
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.025, 0.04, 0.075, 1)
    bs.inputs["Roughness"].default_value = 1.0
    bs.inputs["Alpha"].default_value = 0.0
    m.surface_render_method = "BLENDED"
    p.data.materials.append(m)
    p.visible_shadow = False
    return p, bs.inputs["Alpha"]


# ======================================================================= s8 - solda explodida
def montar_s8(res=(540, 960), rascunho=True):
    sid = "s8"
    _cena_base(res, rascunho)
    sc = bpy.context.scene
    n = _n(sid)
    cm.mundo(["garagem"])
    cm.enfeites_garagem()
    _esconde_cavalete()
    # cachorro mais perto da entrada visivel (na porta, de frente para a oficina)
    cao = bpy.data.objects.get("Cachorro")
    if cao is not None:
        cao.location = (0.9, -2.0, 0.0)
        cao.rotation_euler = (0, 0, -1.2)
    c = _kit()
    b = _soldador(c)
    painel, painel_a = _painel_fundo()
    luz = cm.luz_area("luz da explodida", (KIT.x, -0.2, 2.4), (KIT.x, 1.0, 1.2), 0.0, 1.8, (1.0, 0.96, 0.9))

    # ---- tempos (quadros 1-based, vindos da narracao)
    T = dict(
        dep=_t(sid, "Depois"), mais=_t(sid, "mais."), sold=_t(sid, "soldador"), enc=_t(sid, "encosta"),
        afa=_t(sid, "afasta,"), gas=_t(sid, "gás"), queima=_t(sid, "queima"), prot=_t(sid, "protege"),
        fim_g=_t(sid, "e", 2, 0.78),
    )
    if T["afa"] <= 1:
        T["afa"] = _t(sid, "afasta")
    T["ex0"], T["ex1"] = T["dep"] - 8, T["dep"] + 30
    T["rm0"], T["rm1"] = T["mais"] - 2, T["mais"] + 22
    destaques = [("inversora", _t(sid, "ele")), ("cabo_eletrodo", _t(sid, "pouca")),
                 ("porta_eletrodo", _t(sid, "arco", 1)), ("eletrodo", _t(sid, "vinte")),
                 ("garra_terra", _t(sid, "cem"))]
    toque = T["enc"] + 16
    print("tempos s8:", T, destaques, "n=", n)

    # ---- camera: aberto -> explodida -> soldador inteiro -> close do gas -> soldador inteiro
    cam = Camera(fstop=4.0)
    wide0 = ((9.0, -3.3, 1.15), (9.5, 1.0, 0.75), 30.0)
    exp = ((KIT.x - 0.10, -0.45, 1.08), (KIT.x - 0.10, 1.0, 1.08), 36.0)
    weldw = ((9.85, -1.33, 0.62), (9.85, 0.92, 0.62), 36.0)

    def cam_em(f, av):
        w1 = _ramp(f, 6, T["dep"] - 2)
        w2 = _ramp(f, T["rm0"] + 4, T["sold"] + 10)
        w3 = _ramp(f, T["queima"], T["gas"] + 6) * (1 - _ramp(f, T["fim_g"] - 6, T["fim_g"] + 14))
        loc, tg, ln = [_lv(wide0[i], exp[i], w1) if i < 2 else _lerp(wide0[2], exp[2], w1) for i in range(3)]
        loc, tg, ln = _lv(loc, weldw[0], w2), _lv(tg, weldw[1], w2), _lerp(ln, weldw[2], w2)
        tip = _tip_mundo(av)
        loc3 = tip + Vector((-0.06, -0.44, 0.11))
        tg3 = tip + Vector((0.0, 0.0, 0.05))
        return _lv(loc, loc3, w3), _lv(tg, tg3, w3), _lerp(ln, 36.0, w3)

    # ---- estados no tempo
    def estado(f):
        ex = _ramp(f, T["ex0"], T["ex1"]) * (1 - _ramp(f, T["rm0"], T["rm1"]))
        hi, pul = None, 0.0
        if T["ex0"] + 20 <= f < T["rm0"] + 2:
            for nome, t0 in destaques:
                if f >= t0 - 1:
                    hi = nome
                    pul = math.sin(PI * min(1.0, max(0.0, (f - t0) / 22.0)))
        # altura do eletrodo: paira -> encosta -> afasta (arco normal)
        h = H_PAIRA
        h = _lerp(H_PAIRA, 0.0, _ramp(f, T["enc"] - 4, toque))
        h = _lerp(h, sd.H_ARCO, _ramp(f, T["afa"] - 3, T["afa"] + 6))
        # clarao do contato (curto) e arco de verdade depois do "afasta"
        toque_f = math.exp(-((f - (toque + 2)) / 3.0) ** 2) * 0.45
        arco = max(toque_f, _ramp(f, T["afa"], T["afa"] + 5))
        av = _ramp(f, T["afa"] + 18, n - 8)
        gas = _ramp(f, T["gas"] - 2, T["gas"] + 16)
        tilt = _lerp(TILT_W, TILT_X, ex)
        return dict(ex=ex, hi=hi, pul=pul, h=h, arco=arco, av=av, gas=gas, tilt=tilt)

    visor_t0 = T["afa"] + 1

    sc.frame_set(1)
    _vida(b, 1, n, fase=0.0)
    away_x = 11.7
    for f in _amostras(n, 2):
        st = estado(f)
        # --- kit
        _tilt_pecas(c, st["tilt"], _lerp(TILT_W, 0.10, st["ex"]), f)
        c["t_exp"] = st["ex"]
        c["h"] = st["h"] * (1 - st["ex"])
        c["avanco"] = st["av"] * (1 - st["ex"])
        sd._aplicar(c, frame=f)
        sd.arco_aceso(c, st["arco"] * (1 - st["ex"]), frame=f, visor=False)
        sd.viseira(c, _ramp(f, visor_t0, visor_t0 + 5) if st["arco"] > 0.5 else 0.0, frame=f)
        sd.gas_protetor(c, st["gas"], frame=f)
        sd.destacar(c, st["hi"], frame=f, fraca=0.3)
        for nome, _ in destaques:
            o = sd.peca(c, nome)
            k = 1.0 + (0.12 * st["pul"] if nome == st["hi"] else 0.0)
            o.scale = (k, k, k)
            o.keyframe_insert("scale", frame=f)
        # --- fundo escuro e luz de estudio
        alfa = 0.9 * _ramp(f, T["ex0"] - 12, T["ex0"] + 6) * (1 - _ramp(f, T["rm0"], T["rm1"]))
        painel_a.default_value = alfa
        painel_a.keyframe_insert("default_value", frame=f)
        luz.data.energy = 260.0 * alfa / 0.9
        luz.data.keyframe_insert("energy", frame=f)
        # --- soldador: ao lado direito da bancada; sai de cena (passo de lado) na vista explodida e volta para soldar
        r = b["raiz"]
        ida = _ramp(f, 26, 56)
        volta = _ramp(f, T["rm0"] - 8, T["sold"] + 4)
        a = ida * (1 - volta)
        vira = _ramp(f, 22, 34) * (1 - _ramp(f, T["rm0"] - 14, T["rm0"] - 4))
        r.rotation_euler[2] = -PI / 2
        g = _posiciona_soldador(b, st["h"], st["av"], TILT_W)          # onde fica soldando
        x_ik = r.location.x
        _ik_braco(b, "D", g, frame=f, mistura_neutro=a)
        r.location.x = _lerp(x_ik, away_x, a)
        r.location.z = 0.05 * abs(math.sin(f * 0.6)) if 0.03 < a < 0.97 else 0.0
        r.rotation_euler[2] = -PI / 2 * (1 - vira)
        for chave in ("location", "rotation_euler"):
            r.keyframe_insert(chave, frame=f)
        olhar = (1 - _ramp(f, 40, 62)) * (1 - vira)          # olha para a camera no inicio, depois para a peca
        b["cabeca"].rotation_euler = (RAD(18) * (1 - olhar), 0, RAD(70) * olhar)
        b["cabeca"].keyframe_insert("rotation_euler", frame=f)
        cm.braco(b, "E", -28, 8, -35, 0)
        for o in (b["ombro"]["E"], b["cotovelo"]["E"]):
            o.keyframe_insert("rotation_euler", frame=f)
        # --- camera
        loc, tg, ln = cam_em(f, st["av"])
        cam.key(f, loc, tg, ln)
    # expressoes do soldador: feliz no comeco, concentrado depois
    bn.expressao(b, "feliz", frame=1)
    bn.expressao(b, "pensativo", frame=T["sold"])
    bn.expressao(b, "feliz", frame=T["fim_g"])
    _ajusta_tempos(sc, n)
    return dict(kit=c, boneco=b, camera=cam)


# ======================================================================= s9 - seguranca
def _capacete(b, cor=(0.95, 0.75, 0.05)):
    """Capacete amarelo (calota + aba) preso a cabeca do boneco."""
    m = bpy.data.materials.new(f"{b['nome']}_capacete")
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*cor, 1)
    bs.inputs["Roughness"].default_value = 0.35
    objs = []
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=16)
    cal = bpy.context.object
    cal.scale = (0.49, 0.50, 0.33)
    cal.location = (0, 0.0, 0.73)
    objs.append(cal)
    bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=32)
    aba = bpy.context.object
    aba.scale = (0.53, 0.55, 0.035)
    aba.location = (0, -0.03, 0.56)
    objs.append(aba)
    for o in objs:
        o.data.materials.append(m)
        for p in o.data.polygons:
            p.use_smooth = True
        o.parent = b["cabeca"]
        o.matrix_parent_inverse = Matrix.Identity(4)
    return objs


def _faixa_colete(b, cor=(0.85, 0.95, 0.1)):
    m = bpy.data.materials.new(f"{b['nome']}_faixa")
    m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*cor, 1)
    bs.inputs["Roughness"].default_value = 0.4
    out = []
    for z in (0.10, 0.22):
        bpy.context.scene.collection  # noqa
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=32, ring_count=12)
        o = bpy.context.object
        o.scale = (0.318, 0.278, 0.03)
        o.location = (0, 0, z)
        o.data.materials.append(m)
        for p in o.data.polygons:
            p.use_smooth = True
        o.parent = b["tronco"]
        o.matrix_parent_inverse = Matrix.Identity(4)
        out.append(o)
    return out


def montar_s9(res=(540, 960), rascunho=True):
    sid = "s9"
    _cena_base(res, rascunho)
    sc = bpy.context.scene
    n = _n(sid)
    cm.mundo(["garagem", "corredor"])
    cm.enfeites_garagem()
    _esconde_cavalete()
    c = _kit()
    b = _soldador(c)
    T = dict(
        cut=_t(sid, "E", 1, 0.47), solta=_t(sid, "solta"), luz=_t(sid, "luz"), uv=_t(sid, "ultravioleta,"),
        olhos=_t(sid, "olhos."), mascara=_t(sid, "máscara:"), dez=_t(sid, "dezenove"), acid=_t(sid, "acidental"),
        entao=_t(sid, "Então,"), elet=_t(sid, "eletricista."), com=_t(sid, "com", 1, 0.9),
    )
    if T["uv"] <= 1:
        T["uv"] = _t(sid, "ultravioleta")
    if T["elet"] <= 1:
        T["elet"] = _t(sid, "eletricista")
    if T["mascara"] <= 1:
        T["mascara"] = _t(sid, "máscara")
    print("tempos s9:", T, "n=", n)

    # --------------------------------------------------- parte 1: close da mascara (garagem)
    AV = 0.05
    _tilt_pecas(c, TILT_W)
    c["h"], c["avanco"], c["t_exp"] = H_PAIRA, AV, 0.0
    sd._aplicar(c)
    bn.expressao(b, "neutro")
    r = b["raiz"]
    b["cabeca"].rotation_euler = (RAD(18), 0, 0)
    _posiciona_soldador(b, sd.H_ARCO, AV, TILT_W)
    bpy.context.view_layer.update()
    mk = b["mascara"]
    alvo_uv = mk.matrix_world @ Vector((0.0, -0.14, 0.20))       # janela da viseira, em coordenadas do mundo
    tip = _tip_mundo(AV, sd.H_ARCO)
    uv = ac.construir_raios_uv(tip + Vector((0, -0.02, 0.01)), alvo_uv, n=9, abertura=0.30, ondas=6, seed=11, nome="uvmasc")
    ac.uv_estado(uv, 0.0)

    cam1 = Camera(fstop=4.5)
    cabeca_mun = alvo_uv
    # camera: plano medio do soldador -> close da mascara com o arco entrando pela direita
    c0 = (Vector((9.9, -1.6, 1.0)), Vector((9.9, 1.0, 0.95)), 36.0)
    c1 = (Vector((9.75, -0.85, 1.3)), Vector((9.7, 1.2, 1.25)), 36.0)
    _vida(b, 1, T["cut"], fase=3.0)
    h0 = H_PAIRA
    for f in _amostras(T["cut"] - 1, 2):
        w = _ramp(f, T["mascara"] + 4, T["mascara"] + 36) if T["mascara"] > 1 else _ramp(f, 12, 50)
        cam1.key(f, _lv(c0[0], c1[0], w), _lv(c0[1], c1[1], w), _lerp(c0[2], c1[2], w))
        # eletrodo pairando -> arco aceso no "solta"; viseira escurece no "luz"; UV no "ultravioleta"
        h = _lerp(H_PAIRA, sd.H_ARCO, _ramp(f, T["solta"] - 4, T["solta"] + 3))
        arco = _ramp(f, T["solta"], T["solta"] + 4)
        c["h"] = h
        sd._aplicar(c, frame=f)
        sd.arco_aceso(c, arco, frame=f, visor=False)
        sd.viseira(c, _ramp(f, T["luz"], T["luz"] + 12), frame=f)
        g = _grip(h, AV, TILT_W)
        _ik_braco(b, "D", g, frame=f)
        cm.braco(b, "E", -28, 8, -35, 0)
        for o in (b["ombro"]["E"], b["cotovelo"]["E"]):
            o.keyframe_insert("rotation_euler", frame=f)
        ac.uv_estado(uv, _ramp(f, T["uv"], T["uv"] + 22), frame=f)
    # reacao: o soldador "encolhe" um pouco com o clarao (cabeca baixa) logo depois do arco
    for f, pit in ((1, 28), (T["solta"], 28), (T["solta"] + 10, 40), (T["uv"] + 30, 40)):
        b["cabeca"].rotation_euler = (RAD(pit), 0, 0)
        b["cabeca"].keyframe_insert("rotation_euler", frame=f)

    # --------------------------------------------------- parte 2: corredor com o quadro de luz
    leo = cm.boneco("Leo", (-10.38, 1.2, 0), rotz=0.40, camisa=(0.1, 0.55, 0.75))
    leo["raiz"].scale = (0.78,) * 3
    ele = cm.boneco("Eletricista", (-9.62, 1.2, 0), rotz=-0.30, camisa=(0.08, 0.15, 0.40),
                    bermuda=(0.16, 0.18, 0.22), tenis=(0.15, 0.15, 0.17), cabelo=(0.1, 0.06, 0.03))
    ele["raiz"].scale = (0.78,) * 3
    _capacete(ele)
    _faixa_colete(ele)
    bn.expressao(leo, "surpreso")
    bn.expressao(ele, "neutro")
    cam2 = Camera(fstop=5.0)
    ev0 = sc.view_settings.exposure
    for f, ev in ((1, ev0), (T["cut"] - 1, ev0), (T["cut"], ev0 - 1.0)):      # parede do corredor nao estoura
        sc.view_settings.exposure = ev
        sc.view_settings.keyframe_insert("exposure", frame=f)
    quadro = Vector((-10.0, 2.2, 1.45))
    flash = cm.luz_ponto("clarao do quadro", (-10.0, 1.75, 1.5), 0.0, (1.0, 0.55, 0.18), 0.1)
    a_loc, a_tg = Vector((-10.0, 0.45, 1.5)), quadro
    a2_loc = Vector((-10.0, 0.75, 1.5))
    b_loc, b_tg = Vector((-10.0, -2.6, 0.8)), Vector((-10.0, 1.4, 1.2))
    _vida(leo, T["cut"], n, fase=1.0)
    _vida(ele, T["cut"], n, fase=6.0, piscar_a=60)
    for f in _amostras(n, 2):
        if f < T["cut"]:
            continue
        # plano A (quadro fechado, aproxima devagar) -> plano B (os dois bonecos)
        wa = _ramp(f, T["cut"], T["entao"])
        wb = _ramp(f, T["entao"] - 16, T["entao"] - 3)
        loc = _lv(_lv(a_loc, a2_loc, wa), b_loc, wb)
        tg = _lv(a_tg, b_tg, wb)
        cam2.key(f, loc, tg, _lerp(36.0, 34.0, wb))
        # clarao laranja pelas frestas no "dezenove mil graus"
        fl = max(math.exp(-((f - T["dez"]) / 5.0) ** 2), 0.6 * math.exp(-((f - T["acid"]) / 3.0) ** 2))
        flash.data.energy = 900.0 * fl
        flash.data.keyframe_insert("energy", frame=f)
        # Leo aponta para o eletricista em "com ... eletricista"
        ap = _ramp(f, T["com"] - 4, T["elet"] + 4)
        alvo_dedo = ele["raiz"].location + Vector((-0.12, 0.0, 0.95 * 0.78))
        _ik_braco(leo, "D", alvo_dedo, frame=f, mistura_neutro=1.0 - ap)
        cm.braco(leo, "E", 0, 10, -8, 0)
        for o in (leo["ombro"]["E"], leo["cotovelo"]["E"]):
            o.keyframe_insert("rotation_euler", frame=f)
        # eletricista reage depois (0,3 s): pulinho e aceno
        re = _ramp(f, T["elet"] + 6, T["elet"] + 16)
        k = 1.0 + 0.06 * math.sin(PI * min(1.0, max(0.0, (f - T["elet"] - 6) / 20.0)))
        ele["raiz"].scale = (0.78 * k,) * 3
        ele["raiz"].keyframe_insert("scale", frame=f)
        cm.braco(ele, "D", 0, _lerp(10, 150, re), 0, -25 * re * math.sin(f * 0.5))
        for o in (ele["ombro"]["D"], ele["cotovelo"]["D"]):
            o.keyframe_insert("rotation_euler", frame=f)
    # os dois so aparecem no plano B (o plano A mostra so o quadro fechado)
    for bo in (leo, ele):
        objs = [bo["raiz"]] + list(bo["raiz"].children_recursive)
        for o in objs:
            for f, v in ((1, True), (T["entao"] - 3, True), (T["entao"] - 2, False)):
                o.hide_render = v
                o.keyframe_insert("hide_render", frame=f)
    bn.expressao(leo, "surpreso", frame=T["cut"])
    bn.expressao(leo, "pensativo", frame=T["entao"])
    bn.expressao(leo, "feliz", frame=T["elet"] + 3)
    bn.expressao(ele, "neutro", frame=T["cut"])
    bn.expressao(ele, "feliz", frame=T["elet"] + 8)
    # cortes de camera por marcadores (cam1 ate o corte, cam2 depois)
    sc.timeline_markers.clear()
    m1 = sc.timeline_markers.new("garagem", frame=1)
    m1.camera = cam1.o
    m2 = sc.timeline_markers.new("corredor", frame=T["cut"])
    m2.camera = cam2.o
    _ajusta_tempos(sc, n)
    sc.camera = cam1.o
    return dict(kit=c, soldador=b, leo=leo, eletricista=ele)


# ======================================================================= rascunho e render final
QUADROS = {"s8": montar_s8, "s9": montar_s9}
LOTE = 20


def _faltam(pasta, q, n):
    return [f for f in range(1, n + 1)
            if not (os.path.exists(os.path.join(pasta, q, f"{f:04d}.png"))
                    and os.path.getsize(os.path.join(pasta, q, f"{f:04d}.png")) > 150000)]


def main():
    import subprocess
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    pos = [a for a in argv if not a.startswith("--") and not a[0].isdigit()]
    pasta_base = pos[0] if pos else os.path.join(_AQUI, "build", "rascunho")
    quais = pos[1].split(",") if len(pos) > 1 else ["s8", "s9"]
    final = "--final" in argv
    res, rasc = ((1080, 1920), False) if final else ((540, 960), True)
    passo = int(argv[argv.index("--passo") + 1]) if "--passo" in argv else 12
    lista_arg = None
    for flag in ("--quadros", "--lote"):
        if flag in argv:
            lista_arg = [int(x) for x in argv[argv.index(flag) + 1].split(",")]
    if final and lista_arg is None:
        # orquestrador: lotes em processos separados (evita quadros em branco), retomando o que ja existe
        for q in quais:
            n = _n_sem_cena(q)
            for tentativa in range(4):
                falta = _faltam(pasta_base, q, n)
                if not falta:
                    break
                for i in range(0, len(falta), LOTE):
                    lote = ",".join(map(str, falta[i:i + LOTE]))
                    subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--",
                                    pasta_base, q, "--final", "--lote", lote])
            print("final", q, "faltando:", _faltam(pasta_base, q, n))
        return
    for q in quais:
        QUADROS[q](res=res, rascunho=rasc)
        n = _n(q)
        lista = lista_arg if lista_arg else list(range(1, n + 1, passo))
        for f in lista:
            if f > n:
                continue
            destino = os.path.join(pasta_base, q, f"{f:04d}.png")
            if final and os.path.exists(destino) and os.path.getsize(destino) > 150000:
                continue
            cm.render(destino, frame=f)


def _n_sem_cena(q):
    return _n(q)


if __name__ == "__main__":
    main()
