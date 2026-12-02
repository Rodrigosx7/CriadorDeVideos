"""EP015 - cenas v1, grupo SALA: s1 (gancho), s2 (erro + rebobina), s10 (final em loop).

    blender -b --factory-startup -P cenas_v1_sala.py -- <pasta_saida> s1,s2,s10 [--passo 12] [--quadros 1,40,80]

Cada montar_sN(res, rascunho) monta a cena animada inteira (frame_start=1, frame_end = n quadros do segmento)
e devolve um dict com os objetos. Tudo relativo a comum.tp()/n (a voz final vai mudar os tempos).
O main() renderiza o rascunho: 1 quadro a cada 12 em build/rascunho/sN/0001.png, 0013.png, ...

Nota: em comum.py o nome `tp` e redefinido no fim do arquivo (funcao de tempos) e esconde o modulo
tomada_plugue_3d; por isso aqui o modulo da tomada e importado direto (tpl) e cm.tp() so e usado para tempos.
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
import tomada_plugue_3d as tpl  # noqa: E402

ac, bn, cn = cm.ac, cm.bn, cm.cn
PI = math.pi
RAD = math.radians

BON_LOCAL = (1.05, 1.58, 0.0)      # boneco da tomada (aprovado no teste visual)
ROTZ_TOMADA = -PI / 2


# ======================================================================= utilidades
def F(sid, palavra, oc=0, padrao=0):
    """Quadro do Blender (1-based) em que a palavra comeca."""
    return cm.tp(sid, palavra, oc, padrao) + 1


def N(sid):
    return cm.tempos()[sid]["n"]


def cam_keys(co, keys):
    """keys = [(frame, loc, alvo, lente)]. Interpola posicao/rotacao/lente."""
    prev = None
    for f, loc, tgt, lente in keys:
        co.location = loc
        q = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y")
        eu = q.to_euler("XYZ", prev) if prev is not None else q.to_euler()
        prev = eu
        co.rotation_euler = eu
        co.data.lens = lente
        co.keyframe_insert("location", frame=f)
        co.keyframe_insert("rotation_euler", frame=f)
        co.data.keyframe_insert("lens", frame=f)


def anim_vis(objs, funcao, f0, f1):
    """Liga/desliga a renderizacao de `objs` conforme funcao(f)->bool, so keyframando as mudancas."""
    ant = None
    for f in range(f0, f1 + 1):
        v = bool(funcao(f))
        if v != ant:
            for o in objs:
                o.hide_render = not v
                o.keyframe_insert("hide_render", frame=f)
            ant = v


def anim_luz(lz, funcao, f0, f1):
    ant = None
    for f in range(f0, f1 + 1):
        e = funcao(f)
        if e != ant:
            lz.data.energy = e
            lz.data.keyframe_insert("energy", frame=f)
            ant = e


def _filhos(g):
    return [g] + list(g.children_recursive)


def intervalos(*pares):
    return lambda f: any(a <= f <= b for a, b in pares)


def vida_rapida(b, n, periodo=84):
    """Respirar: escala do tronco oscila de leve (chaves a cada 6 quadros)."""
    for f in range(1, n + 2, 6):
        s = 1.0 + 0.014 * math.sin(2 * PI * (f - 1) / periodo)
        b["tronco"].scale = (1.0 + 0.4 * (s - 1), 1.0 + 0.4 * (s - 1), s)
        b["tronco"].keyframe_insert("scale", frame=f)


# ----------------------------------------------------------------------- ventilador
def ventilador_anim(sala, n, pontos, w0=0.32):
    """pontos = [(frame, fracao_da_velocidade 0..1)] (interpolacao linear); integra o angulo quadro a quadro."""
    pas = bpy.data.objects.get(f"{sala.name}.ventilador.pas")
    ant = bpy.context.preferences.edit.keyframe_new_interpolation_type
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    ang = 0.0
    try:
        for f in range(1, n + 1):
            v = pontos[0][1]
            for (fa, va), (fb, vb) in zip(pontos, pontos[1:]):
                if fa <= f <= fb:
                    t = (f - fa) / max(fb - fa, 1)
                    t = t * t * (3 - 2 * t)
                    v = va + (vb - va) * t
                    break
            else:
                if f > pontos[-1][0]:
                    v = pontos[-1][1]
            ang -= w0 * v
            pas.rotation_euler[1] = ang
            pas.keyframe_insert("rotation_euler", index=1, frame=f)
    finally:
        bpy.context.preferences.edit.keyframe_new_interpolation_type = ant


# ----------------------------------------------------------------------- ator (boneco)
class Ator:
    """Acumula estados do boneco e so no fim calcula/keyframa (evita que o update do depsgraph
    sobrescreva valores durante alcancar()/cara_para_camera())."""

    def __init__(self, b, local, rotz):
        self.b, self.local, self.rotz0 = b, local, rotz
        self.ev = []

    def estado(self, f, incl=0.0, D=("d", 0, 10, -8, 0), E=("d", 0, 10, -8, 0), head=(0.0, 0.0),
               expr=None, z=0.0, rotz=None, xy=None):
        self.ev.append(dict(f=f, incl=incl, D=D, E=E, head=head, expr=expr, z=z,
                            rotz=self.rotz0 if rotz is None else rotz, xy=xy))

    def _braco(self, lado, spec, incl):
        b = self.b
        s = 1 if lado == "D" else -1
        if spec[0] == "d":
            cm.braco(b, lado, *spec[1:])
        elif spec[0] == "p":
            orx, ory, crx, cry = bn.POSES[spec[1]][lado]
            b["ombro"][lado].rotation_euler = (RAD(orx), RAD(-ory * s), 0)
            b["cotovelo"][lado].rotation_euler = (RAD(crx), RAD(-cry * s), 0)
        elif spec[0] == "a":
            cm.alcancar(b, lado, spec[1], spec[2] if len(spec) > 2 else 0.0)

    def compilar(self, n, piscadas=None):
        b = self.b
        evs = sorted(self.ev, key=lambda e: e["f"])
        regs = []
        for e in evs:
            r = b["raiz"]
            xy = e["xy"] or self.local[:2]
            r.location = (xy[0], xy[1], e["z"])
            r.rotation_euler = (0, 0, e["rotz"])
            cm.inclinar(b, e["incl"])
            for lado in "DE":
                self._braco(lado, e[lado], e["incl"])
            cm.cara_para_camera(b, yaw=e["head"][0], pitch=e["head"][1])
            regs.append(dict(
                f=e["f"], expr=e["expr"],
                loc=tuple(r.location), rot=tuple(r.rotation_euler), tr=tuple(b["tronco"].rotation_euler),
                ca=tuple(b["cabeca"].rotation_euler),
                om={l: tuple(b["ombro"][l].rotation_euler) for l in "DE"},
                co={l: tuple(b["cotovelo"][l].rotation_euler) for l in "DE"}))
        for g in regs:
            f = g["f"]
            r = b["raiz"]
            r.location, r.rotation_euler = g["loc"], g["rot"]
            r.keyframe_insert("location", frame=f)
            r.keyframe_insert("rotation_euler", frame=f)
            b["tronco"].rotation_euler = g["tr"]
            b["tronco"].keyframe_insert("rotation_euler", frame=f)
            b["cabeca"].rotation_euler = g["ca"]
            b["cabeca"].keyframe_insert("rotation_euler", frame=f)
            for l in "DE":
                b["ombro"][l].rotation_euler = g["om"][l]
                b["ombro"][l].keyframe_insert("rotation_euler", frame=f)
                b["cotovelo"][l].rotation_euler = g["co"][l]
                b["cotovelo"][l].keyframe_insert("rotation_euler", frame=f)
        # expressoes (transicao curta) e piscadas
        atual, f_atual, marcas = None, None, []
        for g in regs:
            if g["expr"] is None or g["expr"] == atual:
                continue
            if atual is not None and g["f"] - 3 > f_atual:
                bn.expressao(b, atual, g["f"] - 3)
            bn.expressao(b, g["expr"], g["f"])
            atual, f_atual = g["expr"], g["f"]
            marcas.append((g["f"], atual))
        rnd = random.Random(7)
        f = 40
        while f < n - 6:
            ativa = None
            for (fm, nm) in marcas:
                if fm <= f - 4:
                    ativa = nm
            prox = [fm for fm, _ in marcas if fm > f]
            if ativa and not (prox and prox[0] < f + 8) and ativa not in ("surpreso",):
                z = bn.EXPRESSOES[ativa][3]
                for ff, k in ((f, z), (f + 2, z * 0.08), (f + 4, z)):
                    for lado in "DE":
                        o = b["olhos"][lado]
                        o.scale = (0.062, 0.045, k)
                        o.keyframe_insert("scale", frame=ff)
            f += rnd.randint(70, 110)
        vida_rapida(b, n)


# ----------------------------------------------------------------------- camera / luz
def nova_camera(keys):
    co = cm.camera(keys[0][1], keys[0][2], keys[0][3])
    cam_keys(co, keys)
    return co


# cameras da sala (A = plano aberto do loop; B = enquadramento aprovado no teste visual)
CAM_A = ((-1.6, -1.3, 0.95), (0.45, 1.85, 0.6), 40)
CAM_B = ((-1.5, -1.2, 1.3), (-0.1, 1.9, 0.55), 30)
CAM_C = ((-0.9, -0.5, 1.3), (0.8, 1.9, 0.38), 38)

# alvo da mao esquerda do boneco no plugue (x, y(v), z)
def alvo_plugue(v):
    return (0.72, 1.84 - 0.08 * v, 0.20)


SURP_D = ("d", 0, -60, -5, 0)      # susto sem a mao cobrir o rosto (bracos abertos para os lados)
SURP_E = ("d", 0, 60, -5, 0)
ESTADO_INICIO = dict(incl=70, D=("d", 10, 15, -20, 0), E=("a", alvo_plugue(0.0)), head=(-5, 8), expr="feliz")
ESTADO_FIM_S1 = dict(incl=40, D=("p", "queixo"), E=("a", alvo_plugue(0.85)), head=(0, 8), expr="pensativo")


def _base_sala(res, rascunho, pull_cabo=0.85, fan_dx=0.75):
    cm.nova_cena("tarde", res, rascunho)
    sala = cm.mundo(["sala"])["sala"]
    cm.enfeites_sala()
    c = tpl.construir_tomada_plugue(local=cm.TOMADA, modo="externo")
    cm.cabo_ventilador(sala, pull_cabo, fan_dx=fan_dx)
    vent = bpy.data.objects.get("EP15 Sala.ventilador")
    vent.location.x += fan_dx
    cn.ventilador_angulo(sala, 0.6)
    return sala, c


def _faisca_plugue(c):
    """Faisca azul entre a ponta do pino (plugue solto) e o furo; exagerada para ler no celular."""
    pino = tpl.ponto(c, "ponta_pino_fase")
    furo = (pino[0], cm.TOMADA[1] - 0.007, pino[2])
    g = ac.construir_faisca(pino, furo, seed=3, ramos=5)
    k = 14.0
    g.scale = (k, k, k)
    f0 = Vector(furo)
    g.location = f0 + (g.location - f0) * k
    L = (Vector(pino) - f0).length
    glow = ac._mat_em("glow faisca", (0.25, 0.5, 1.0), 14.0, alpha=0.45)
    ac._esfera("glow faisca", (0, 0, 0), 0.2 * L, glow, g)
    lz = cm.luz_ponto("luz faisca", (pino[0], pino[1] - 0.10, pino[2]), 0.0, (0.45, 0.65, 1.0), 0.05)
    return g, lz, Vector(furo)


# ======================================================================= s1 - gancho
def montar_s1(res=(540, 960), rascunho=True):
    sid = "s1"
    n = N(sid)
    sala, c = _base_sala(res, rascunho)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, n
    f_tira, f_plug, f_tom = F(sid, "tirou"), F(sid, "plugue"), F(sid, "tomada")
    f_fa = F(sid, "faisquinha")                       # faisca (viu uma faisquinha)
    f_sus = f_fa + 9                                  # reacao do boneco 0,3 s depois
    f_ele = F(sid, "eletricidade")
    f_iso = F(sid, "isolante")
    f_ent = F(sid, "então")

    # --- plugue: encaixado -> tensao devagar -> estala e solta
    tpl.puxar(c, 0.0, 1)
    tpl.puxar(c, 0.0, f_tom)
    tpl.puxar(c, 0.30, f_fa - 3)
    tpl.puxar(c, 0.85, f_fa + 7)
    tpl.puxar(c, 0.85, n)

    # --- faisca (so aparece quando o contato se desfaz) + luz
    g, lz, furo = _faisca_plugue(c)
    surtos = intervalos((f_fa, f_fa + 3), (f_fa + 5, f_fa + 6), (f_fa + 8, f_fa + 15), (f_fa + 18, f_fa + 19),
                        (f_fa + 22, f_fa + 24), (f_fa + 28, f_fa + 29))
    anim_vis(_filhos(g), surtos, 1, n)
    anim_luz(lz, lambda f: 28.0 if surtos(f) else 0.0, 1, n)

    # --- ventilador: gira cheio e freia quando o plugue sai; gato acorda depois do susto
    ventilador_anim(sala, n, [(1, 1.0), (f_fa, 1.0), (f_fa + 55, 0.0)])
    cn.gato_acordar(sala, 0.0, 1)
    cn.gato_acordar(sala, 0.0, f_sus)
    cn.gato_acordar(sala, 0.85, f_sus + 26)

    # --- boneco
    b = cm.boneco("Leo", BON_LOCAL, rotz=ROTZ_TOMADA, camisa=(0.1, 0.55, 0.75))
    a = Ator(b, BON_LOCAL, ROTZ_TOMADA)
    ini = dict(ESTADO_INICIO)
    a.estado(1, **ini)
    a.estado(f_plug, **ini)
    a.estado(f_tom + 8, incl=68, D=ini["D"], E=("a", alvo_plugue(0.10)), head=(-5, 8), expr="feliz")
    a.estado(f_fa - 3, incl=60, D=("d", 14, 15, -20, 0), E=("a", alvo_plugue(0.30)), head=(-5, 8), expr="sobrancelhas_levantadas")
    a.estado(f_fa + 6, incl=54, D=("d", 10, 15, -20, 0), E=("a", alvo_plugue(0.85)), head=(-5, 8), expr="sobrancelhas_levantadas")
    a.estado(f_sus, incl=52, D=("d", 10, 15, -20, 0), E=("a", alvo_plugue(0.85)), head=(0, 6), expr="surpreso", z=0.0)
    a.estado(f_sus + 8, incl=24, D=SURP_D, E=SURP_E, head=(0, 6), expr="surpreso", z=0.27)
    a.estado(f_sus + 16, incl=20, D=SURP_D, E=SURP_E, head=(0, 6), expr="surpreso", z=0.0)
    a.estado(f_ele + 6, incl=18, D=SURP_D, E=SURP_E, head=(8, 6), expr="surpreso")
    a.estado(f_iso - 6, incl=30, D=("d", 10, 15, -20, 0), E=("a", alvo_plugue(0.85)), head=(0, 8), expr="pensativo")
    a.estado(f_ent - 4, **ESTADO_FIM_S1)
    a.estado(n, **ESTADO_FIM_S1)
    a.compilar(n)

    # --- camera: aberto -> aprovado -> close da faisca -> volta ao enquadramento do loop
    nova_camera([
        (1,) + CAM_A,
        (f_fa - 14,) + CAM_B,
        (f_fa + 6,) + CAM_C,
        (f_ele + 4,) + CAM_C,
        (f_iso - 6,) + CAM_B,
        (n,) + CAM_B,
    ])
    return dict(sala=sala, tomada=c, boneco=b, faisca=g)


# ======================================================================= s10 - final (loop com o s1)
def montar_s10(res=(540, 960), rascunho=True):
    sid = "s10"
    n = N(sid)
    sala, c = _base_sala(res, rascunho)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, n
    f_fa = F(sid, "faisquinha")
    f_par = F(sid, "parente")
    f_raio = F(sid, "raio")
    f_min = F(sid, "miniatura")
    f_que = F(sid, "Que")
    f_ver = F(sid, "ver")
    f_com = F(sid, "Comenta")
    f_rep = F(sid, "repara")
    f_plug = F(sid, "plugue")
    f_tirar = F(sid, "tirar")
    f_volta = n - 38                                   # plugue volta ao lugar (fecha o loop)

    # --- plugue: comeca solto (fim do s1) e encaixa de novo ao final
    tpl.puxar(c, 0.85, 1)
    tpl.puxar(c, 0.85, f_tirar)
    tpl.puxar(c, 0.0, f_volta + 24)
    tpl.puxar(c, 0.0, n)

    # --- faisquinha ainda viva, vira mini-raio
    g, lz, furo = _faisca_plugue(c)
    surtos = intervalos((f_fa, f_fa + 3), (f_fa + 6, f_fa + 7), (f_fa + 10, f_fa + 17), (f_fa + 22, f_fa + 24),
                        (f_fa + 27, f_fa + 29))
    anim_vis(_filhos(g), surtos, 1, n)
    anim_luz(lz, lambda f: 20.0 if surtos(f) else 0.0, 1, n)

    # nuvenzinha + mini-raio desenhado
    cpos = Vector((-0.12, 1.85, 1.22))
    nuv = ac._grupo("mini nuvem", cpos)
    mat_n = ac._mat_pbr("mini nuvem", (0.62, 0.66, 0.78), rug=0.95, em=(0.32, 0.36, 0.5), forca=0.6)
    for i, (dx, dy, dz, r) in enumerate([(0, 0, 0, .17), (.15, .02, -.02, .13), (-.16, 0, -.03, .13),
                                           (.06, -.02, .09, .12), (-.06, .03, -.07, .14), (.22, .0, .03, .09)]):
        ac._esfera(f"mini nuvem {i}", (dx, dy, dz), r, mat_n, nuv, sombra=False)
    nuv.scale = (0.001,) * 3
    nuv.keyframe_insert("scale", frame=1)
    nuv.keyframe_insert("scale", frame=f_par - 8)
    nuv.scale = (1.5, 1.5, 1.5)
    nuv.keyframe_insert("scale", frame=f_par + 4)
    nuv.keyframe_insert("scale", frame=f_min + 14)
    nuv.scale = (0.001,) * 3
    nuv.keyframe_insert("scale", frame=f_min + 28)
    base = furo + Vector((0.0, -0.05, 0.0))
    raio = ac.construir_raio(cpos + Vector((0, 0, -0.06)), base, seed=11, passos=8, espessura=0.022, ramos=3, nome="mini raio")
    ac.raio_animar_lider(raio, f_par + 2, f_raio - 1, pausa=0.4)
    ac.raio_animar_retorno(raio, f_raio, dur=18)
    ac.raio_animar_lider(raio, f_min - 4, f_min + 4, pausa=0.4)
    ac.raio_animar_retorno(raio, f_min + 5, dur=18)
    ac.raio_estado(raio, 0.0, 0.0, f_min + 26)
    # a faisquinha some quando o mini-raio assume
    anim_vis(_filhos(g), lambda f: surtos(f) and f < f_par, 1, n)

    # --- ventilador parado e gato acordado; no fim tudo volta ao primeiro quadro do s1 (gato dorme, ventilador liga)
    ventilador_anim(sala, n, [(1, 0.0), (f_volta, 0.0), (n, 1.0)])
    cn.gato_acordar(sala, 0.85, 1)
    cn.gato_acordar(sala, 0.85, f_tirar)
    cn.gato_acordar(sala, 0.0, f_volta + 10)
    cn.gato_acordar(sala, 0.0, n)

    # --- boneco: olha o plugue, ri do mini-raio, chama para comentar, recoloca o plugue (loop)
    b = cm.boneco("Leo", BON_LOCAL, rotz=ROTZ_TOMADA, camisa=(0.1, 0.55, 0.75))
    a = Ator(b, BON_LOCAL, ROTZ_TOMADA)
    fim = dict(ESTADO_FIM_S1)
    a.estado(1, **fim)
    a.estado(f_par - 4, incl=44, D=("p", "queixo"), E=("a", alvo_plugue(0.85)), head=(-18, -6), expr="pensativo")
    a.estado(f_raio + 8, incl=36, D=("d", 10, 15, -20, 0), E=("a", alvo_plugue(0.85)), head=(-10, 0), expr="surpreso")
    a.estado(f_min + 4, incl=34, D=SURP_D, E=("a", alvo_plugue(0.85)), head=(-5, 4), expr="feliz", z=0.0)
    a.estado(f_min + 12, incl=30, D=SURP_D, E=("a", alvo_plugue(0.85)), head=(0, 4), expr="feliz", z=0.12)
    a.estado(f_min + 20, incl=24, D=("d", 10, 15, -20, 0), E=("a", alvo_plugue(0.85)), head=(0, 4), expr="feliz", z=0.0)
    a.estado(f_que + 6, incl=18, D=("d", 10, 15, -20, 0), E=("p", "neutro"), head=(0, 4), expr="feliz", rotz=-1.15)
    a.estado(f_que + 22, incl=6, D=("p", "aponta"), E=("p", "neutro"), head=(0, 2), expr="feliz", rotz=-0.45)
    a.estado(f_ver + 20, incl=4, D=("p", "aponta"), E=("p", "neutro"), head=(0, 2), expr="feliz", rotz=-0.40)
    a.estado(f_com - 2, incl=4, D=("p", "aponta"), E=("p", "neutro"), head=(0, 2), expr="feliz", rotz=-0.40)
    a.estado(f_com + 10, incl=0, D=("p", "joinha"), E=("p", "neutro"), head=(0, 2), expr="feliz", rotz=-0.40, z=0.0)
    a.estado(f_com + 18, incl=0, D=("p", "joinha"), E=("p", "neutro"), head=(0, 2), expr="feliz", rotz=-0.40, z=0.13)
    a.estado(f_com + 26, incl=0, D=("p", "joinha"), E=("p", "neutro"), head=(0, 2), expr="feliz", rotz=-0.40, z=0.0)
    a.estado(f_rep, incl=6, D=("p", "joinha"), E=("p", "neutro"), head=(-6, 4), expr="feliz", rotz=-0.7)
    a.estado(f_plug + 6, incl=36, D=("d", 10, 15, -20, 0), E=("a", alvo_plugue(0.85)), head=(-8, 6), expr="pensativo", rotz=ROTZ_TOMADA)
    a.estado(f_volta, incl=60, D=("d", 10, 15, -20, 0), E=("a", alvo_plugue(0.60)), head=(-5, 8), expr="feliz")
    ini = dict(ESTADO_INICIO)
    a.estado(n, **ini)
    a.compilar(n)

    # --- camera: enquadramento do fim do s1 e, no final, o plano aberto do primeiro quadro do s1
    nova_camera([
        (1,) + CAM_B,
        (f_rep,) + CAM_B,
        (n,) + CAM_A,
    ])
    return dict(sala=sala, tomada=c, boneco=b, raio=raio)


# ======================================================================= s2 - e se o ar conduzisse? (P&B, erro, rebobina)
VOLTA_DUR = 26           # quadros do rebobinar (VHS)
VOLTA_VEL = 8.0          # velocidade do rebobinar (x)


def _tmap(f, f_volta):
    """Tempo 'do erro' mostrado no quadro f (None depois do rebobinar). Antes do 'Volta!': tempo normal."""
    if f <= f_volta:
        return float(f)
    if f <= f_volta + VOLTA_DUR:
        return f_volta - (f - f_volta) * VOLTA_VEL
    return None


def _fio(nome, pts, cor, r=0.009, forca=2.2):
    """Fio 'raio-X' desenhado sobre a parede: nucleo emissivo + halo translucido."""
    m1 = ac._mat_em(nome + "_n", cor, forca)
    m2 = ac._mat_em(nome + "_h", cor, forca * 0.8, alpha=0.22)
    objs = []
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        objs.append(ac._cil(f"{nome}_n{i}", p0, p1, r, m1, None))
        objs.append(ac._cil(f"{nome}_h{i}", p0, p1, r * 2.8, m2, None))
    return objs


def _comp_sat():
    ng = bpy.data.node_groups["comp_arco"]
    gl = [x for x in ng.nodes if x.bl_idname == "CompositorNodeGlare"][0]
    out = [x for x in ng.nodes if x.bl_idname == "NodeGroupOutput"][0]
    hs = ng.nodes.new("CompositorNodeHueSat")
    for lk in list(ng.links):
        if lk.to_node == out:
            ng.links.remove(lk)
    ng.links.new(gl.outputs["Image"], hs.inputs["Image"])
    ng.links.new(hs.outputs["Image"], out.inputs[0])
    return hs


def _sat(hs, v, frame):
    s = hs.inputs["Saturation"]
    s.default_value = v
    s.keyframe_insert("default_value", frame=frame)


def _along(pts, d):
    """Ponto a distancia d ao longo da polilinha."""
    pts = [Vector(p) for p in pts]
    for a, b in zip(pts, pts[1:]):
        L = (b - a).length
        if d <= L:
            return a.lerp(b, d / max(L, 1e-6))
        d -= L
    return pts[-1]


def montar_s2(res=(540, 960), rascunho=True):
    sid = "s2"
    n = N(sid)
    sala, c = _base_sala(res, rascunho, pull_cabo=0.0, fan_dx=0.0)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, n
    f_se = F(sid, "se")
    f_todo = F(sid, "Todo")
    f_vazar = F(sid, "vazar")
    f_inter = F(sid, "interruptor")
    f_cort = F(sid, "cortar")
    f_corr2 = F(sid, "corrente", 1)
    f_volta = F(sid, "volta")
    f_ar = F(sid, "ar", 1)
    f_ele = F(sid, "elétron")
    f_segura = F(sid, "segura")
    f_lim = F(sid, "limite")
    f_fim_v = f_volta + VOLTA_DUR

    tpl.puxar(c, 0.0, 1)
    hs = _comp_sat()
    ventilador_anim(sala, n, [(1, 1.0), (n, 1.0)])
    cn.gato_acordar(sala, 0.0, 1)

    # ------------------------------------------------ fios da casa em raio-X (desenhados sobre as paredes)
    YW = 1.991
    XR = 3.925
    ZF, ZN = 2.55, 2.49
    vermelho, azul = (0.95, 0.12, 0.08), (0.12, 0.32, 1.0)
    fios = []     # (nome, pts, cor)
    topo_f = [(-3.9, YW, ZF), (XR - 0.0, YW, ZF)]
    for nome, z, cor in (("fase", ZF, vermelho), ("neutro", ZN, azul)):
        dx = 0.014 if nome == "fase" else -0.014
        fios.append((f"fio {nome} topo", [(-3.9, YW, z), (3.9, YW, z), (XR, YW - 0.04, z), (XR, 1.5, z)], cor))
        for x, zb in ((0.6, 0.30), (-0.95, 0.30), (0.42, 1.0)):
            fios.append((f"fio {nome} {x}", [(x + dx, YW, z), (x + dx, YW, zb)], cor))
        fios.append((f"fio {nome} tv", [(XR, 1.5 + (0.014 if nome == "fase" else -0.014), z), (XR, 1.5 + dx, 0.30)], cor))
    wires = []
    for nome, pts, cor in fios:
        wires += _fio(nome, pts, cor)
    # interruptor na parede
    w = cm._W("EP15 Interruptor")
    branco = w.m("placa interruptor", (0.90, 0.90, 0.88), rug=0.4)
    cinza = w.m("tecla interruptor", (0.78, 0.78, 0.76), rug=0.4)
    SW = (0.42, 1.992, 1.0)
    cn.caixa(w, "Placa interruptor", SW, (0.09, 0.012, 0.13), branco, 0.004)
    tecla = cn.caixa(w, "Tecla interruptor", (SW[0], SW[1] - 0.009, SW[2]), (0.04, 0.012, 0.07), cinza, 0.003)

    # ------------------------------------------------ faiscas: vazam dos fios, abajur, TV, ventilador...
    lista = [  # (origem, direcao, comprimento, t0)
        ((-2.45, YW, ZF), (0.2, -1, 0.3), 0.42, f_todo - 6),
        ((-0.6, YW, ZF), (-0.1, -1, 0.2), 0.50, f_todo + 2),
        ((1.9, YW, ZF), (0.1, -1, 0.15), 0.45, f_todo + 10),
        ((0.6, YW, 1.6), (-0.3, -1, 0.1), 0.42, f_todo + 16),
        ((-0.95, YW, 1.5), (0.3, -1, -0.1), 0.42, f_todo + 22),
        ((0.42, 1.985, 1.06), (0.25, -1, 0.35), 0.55, f_todo + 4),      # faisca do interruptor (clara no aberto)
        ((-0.56, 1.66, 0.60), (-0.2, -0.7, 0.4), 0.36, f_vazar + 12),       # cabo do abajur
        ((3.58, 0.0, 0.85), (-1, -0.3, 0.4), 0.46, f_vazar + 20),           # cabo da TV
        ((XR, 1.5, 1.5), (-1, -0.2, 0.1), 0.46, f_vazar + 26),
        ((XR, 1.5, 0.60), (-1, 0.0, 0.3), 0.40, f_vazar + 32),
        ((1.9, 1.4, 0.06), (0.0, -0.4, 0.8), 0.40, f_vazar + 38),           # cabo do ventilador
        ((1.0, YW, ZF), (0.0, -1, -0.3), 0.50, f_vazar + 44),
        ((0.62, 1.95, 0.30), (0.3, -1, 0.5), 0.36, f_inter - 4),            # a tomada
    ]
    sparks, luzes = [], []
    for i, (p0, d, L, t0) in enumerate(lista):
        d = Vector(d).normalized()
        L *= 1.7
        g = ac.construir_faisca(p0, Vector(p0) + d * L, seed=20 + i, ramos=3, nome=f"faisca erro {i}")
        sparks.append((g, t0))
        lz = None
        if i % 2 == 1:
            lz = cm.luz_ponto(f"luz erro {i}", Vector(p0) + d * L * 0.5, 0.0, (0.85, 0.9, 1.0), 0.05)
        luzes.append(lz)

    def surto(i, t):
        return t is not None and t >= sparks[i][1] and ((int(t) * 7 + i * 3) % 5) < 3
    for i, (g, t0) in enumerate(sparks):
        anim_vis(_filhos(g), lambda f, i=i: surto(i, _tmap(f, f_volta)), 1, n)
        if luzes[i] is not None:
            anim_luz(luzes[i], lambda f, i=i: 9.0 if surto(i, _tmap(f, f_volta)) else 0.0, 1, n)

    # interruptor: aperta varias vezes e nada acontece; X de "nao corta"
    prs = [(f_inter + 6, f_inter + 13), (f_cort + 2, f_cort + 9), (f_cort + 18, f_cort + 25), (f_corr2 - 14, f_corr2 - 7)]

    def tecla_ang(t):
        return -0.45 if (t is not None and any(a <= t <= b for a, b in prs)) else 0.0
    ant = None
    for f in range(1, n + 1):
        ang = tecla_ang(_tmap(f, f_volta))
        if ang != ant:
            tecla.rotation_euler[0] = ang
            tecla.keyframe_insert("rotation_euler", index=0, frame=f)
            ant = ang
    mx = ac._mat_em("X nao corta", (1.0, 1.0, 1.0), 4.0)
    xg = ac._grupo("X nao corta", (SW[0] + 0.55, SW[1] - 0.12, SW[2] + 0.1))
    for rz in (PI / 4, -PI / 4):
        o = ac._obj("X barra", ac._malha("cubo", ac._m_cubo), mx, xg, (0, 0, 0), (0.28, 0.025, 0.035))
        o.rotation_euler = (0, 0, rz)
    anim_vis(_filhos(xg), lambda f: (_tmap(f, f_volta) or 0) >= f_corr2 + 2, 1, n)
    nome_x = [o for o in _filhos(xg)]

    # ------------------------------------------------ calmaria: fios com poucos eletrons azuis; ar parado
    mel = ac._mat_em("eletron azul", (0.2, 0.45, 1.0), 9.0)
    mel2 = ac._mat_em("eletron azul ar", (0.25, 0.5, 1.0), 6.0)
    f_calma = f_fim_v + 4
    elet = []
    rota = [(0.6 + 0.014, YW - 0.004, ZF), (0.6 + 0.014, YW - 0.004, 0.32)]
    rota2 = [(-0.95 + 0.014, YW - 0.004, ZF), (-0.95 + 0.014, YW - 0.004, 0.32)]
    rota3 = [(-3.0, YW - 0.004, ZN + 0.0), (-0.0, YW - 0.004, ZN)]
    for r_, ns in ((rota, 3), (rota2, 2), (rota3, 3)):
        L = sum((Vector(p) - Vector(q)).length for p, q in zip(r_, r_[1:]))
        for k in range(ns):
            e = ac._esfera("eletron fio", r_[0], 0.016, mel, None)
            d0 = L * (k + 0.5) / (ns + 0.7)
            for f in range(f_calma, n + 1, 6):
                e.location = _along(r_, d0 + 0.0045 * (f - f_calma))
                e.keyframe_insert("location", frame=f)
            elet.append(e)
    rr = random.Random(4)
    for k in range(7):                        # eletrons no ar: poucos e parados
        p = (rr.uniform(-0.2, 1.3), rr.uniform(1.55, 1.9), rr.uniform(0.7, 1.9))
        e = ac._esfera("eletron ar", p, 0.017, mel2, None)
        elet.append(e)
    anim_vis(elet, lambda f: f >= f_calma, 1, n)

    # faisquinha final (so o limite): prepara a passagem para o raio-X da tomada
    gl = ac.construir_faisca((0.6, 1.93, 0.30), (0.63, 1.985, 0.32), seed=9, ramos=2, nome="faisca limite")
    ac._esfera("glow limite", (0, 0, 0), 0.012, ac._mat_em("glow limite", (0.3, 0.55, 1.0), 12.0, alpha=0.5), gl)
    anim_vis(_filhos(gl), lambda f: f >= f_lim + 4 and ((f * 3) % 7) < 4, 1, n)

    # ------------------------------------------------ preto e branco (erro) -> cor (calmaria)
    _sat(hs, 0.35, 1)
    _sat(hs, 0.0, 9)
    _sat(hs, 0.0, f_fim_v + 4)
    _sat(hs, 1.0, f_fim_v + 22)

    # ------------------------------------------------ boneco
    BL = (-0.10, 1.60, 0.0)
    RZ = PI / 2                 # de frente para o interruptor (a direita da tela), fora da frente dele
    b = cm.boneco("Leo", BL, rotz=RZ, camisa=(0.1, 0.55, 0.75))
    a = Ator(b, BL, RZ)
    ALV = (SW[0], SW[1] - 0.04, SW[2])
    ALV_P = (SW[0], SW[1] - 0.04, SW[2] - 0.05)
    cam_h = (28, 0)             # cabeca para a camera, levemente para o lado (olhando o interruptor)
    eventos = [  # (t, estado)  -- fase do erro; reaproveitados em ordem inversa no rebobinar
        (1, dict(incl=0, D=("d", 0, 10, -8, 0), E=("d", 0, 10, -8, 0), head=(8, 6), expr="pensativo")),
        (f_se + 16, dict(incl=0, D=("p", "queixo"), E=("d", 0, 10, -8, 0), head=(8, 6), expr="pensativo")),
        (f_todo + 12, dict(incl=0, D=("p", "queixo"), E=("d", 0, 10, -8, 0), head=(0, 6), expr="sobrancelhas_levantadas")),
        (f_vazar + 6, dict(incl=-2, D=("d", 0, 25, -8, 0), E=("d", 0, 25, -8, 0), head=(0, 6), expr="surpreso", z=0.10)),
        (f_vazar + 14, dict(incl=0, D=("d", 0, 25, -8, 0), E=("d", 0, 25, -8, 0), head=(0, 6), expr="surpreso", z=0.0)),
        (f_inter - 4, dict(incl=0, D=("a", ALV), E=("d", 0, 10, -8, 0), head=(-10, 6), expr="surpreso")),
        (f_inter + 6, dict(incl=2, D=("a", ALV_P), E=("d", 0, 10, -8, 0), head=(-10, 6), expr="surpreso")),
        (f_inter + 14, dict(incl=0, D=("a", ALV), E=("d", 0, 10, -8, 0), head=(-10, 6), expr="surpreso")),
        (f_cort + 2, dict(incl=2, D=("a", ALV_P), E=("d", 0, 10, -8, 0), head=(-6, 6), expr="surpreso")),
        (f_cort + 10, dict(incl=0, D=("a", ALV), E=("d", 0, 10, -8, 0), head=(-6, 6), expr="sobrancelhas_levantadas")),
        (f_cort + 18, dict(incl=3, D=("a", ALV_P), E=SURP_E, head=(-6, 6), expr="surpreso")),
        (f_corr2 + 4, dict(incl=0, D=SURP_D, E=SURP_E, head=(0, 6), expr="surpreso", z=0.12)),
        (f_volta, dict(incl=0, D=SURP_D, E=SURP_E, head=(0, 6), expr="surpreso", z=0.0)),
    ]
    for t, st in eventos:
        a.estado(t, **st)
    # rebobinar: os mesmos estados, em ordem inversa e 8x mais rapido
    for t, st in reversed(eventos[:-1]):
        fr = f_volta + int(round((f_volta - t) / VOLTA_VEL)) + 1
        if fr <= f_fim_v:
            a.estado(fr, **st)
    # depois: calmo, explica com a mao no ar parado, fecha pensativo
    a.estado(f_fim_v + 6, incl=0, D=("d", 0, 10, -8, 0), E=("d", 0, 10, -8, 0), head=(0, 4), expr="feliz")
    a.estado(f_ar + 8, incl=0, D=("p", "aponta"), E=("d", 0, 10, -8, 0), head=(-6, 4), expr="feliz")
    a.estado(f_segura + 16, incl=0, D=("p", "aponta"), E=("d", 0, 10, -8, 0), head=(-6, 4), expr="feliz")
    a.estado(f_lim - 2, incl=2, D=("p", "queixo"), E=("d", 0, 10, -8, 0), head=(-6, 4), expr="sobrancelhas_levantadas")
    a.estado(n, incl=2, D=("p", "queixo"), E=("d", 0, 10, -8, 0), head=(-6, 4), expr="sobrancelhas_levantadas")
    a.compilar(n)

    # ------------------------------------------------ camera (com tremor/jitter no rebobinar) + efeitos VHS
    W1 = ((0.4, -1.9, 1.4), (0.4, 2.0, 1.25), 30)
    M1 = ((0.2, -1.5, 1.3), (0.2, 2.0, 1.1), 32)
    W2 = ((0.4, -1.8, 1.35), (0.4, 2.0, 1.25), 30)
    P1 = ((0.4, -1.0, 1.25), (0.5, 2.0, 1.15), 32)
    P2 = ((0.6, -0.5, 0.6), (0.6, 2.0, 0.32), 38)
    co = nova_camera([
        (1,) + W1, (f_todo + 24,) + W1, (f_inter - 10,) + M1, (f_volta - 2,) + M1,
        (f_fim_v,) + M1, (f_ar + 10,) + W2, (f_ele + 24,) + P1, (f_lim - 6,) + P1, (n,) + P2,
    ])
    rig = bpy.data.objects.new("rig cam", None)
    bpy.context.scene.collection.objects.link(rig)
    co.parent = rig
    rr = random.Random(12)
    rig.keyframe_insert("location", frame=1)
    for f in range(f_volta, f_fim_v + 1, 2):
        k = (1.0 - (f - f_volta) / VOLTA_DUR) ** 0.5
        rig.location = (rr.uniform(-1, 1) * 0.035 * k, 0, rr.uniform(-1, 1) * 0.02 * k)
        rig.keyframe_insert("location", frame=f)
    rig.location = (0, 0, 0)
    rig.keyframe_insert("location", frame=f_fim_v + 3)
    # barras de varredura + texto "<< REW" presos a camera (so durante o rebobinar)
    mb = ac._mat_em("barra vhs", (1.0, 1.0, 1.0), 1.5, alpha=0.12)
    barras = []
    for i, (hh, off) in enumerate(((0.10, 0.0), (0.05, 0.9), (0.16, 1.7))):
        o = ac._obj(f"barra vhs {i}", ac._malha("cubo", ac._m_cubo), mb, co, (0, 0, -1.2), (1.6, hh, 0.002))
        barras.append((o, off))
        for f in range(f_volta, f_fim_v + 1, 2):
            yy = 1.9 - ((f - f_volta) * 0.20 + off) % 3.8
            o.location = (0, yy, -1.2)
            o.keyframe_insert("location", frame=f)
    mt = ac._mat_em("texto vhs", (1.0, 1.0, 1.0), 3.0)
    txt = ac._texto("rew", "<< REW", (-0.42, 0.62, -1.5), 0.20, mt, co, rot=(0, 0, 0))
    anim_vis([o for o, _ in barras] + [txt], lambda f: f_volta <= f <= f_fim_v, 1, n)
    return dict(sala=sala, tomada=c, boneco=b, faiscas=[s for s, _ in sparks])


# ======================================================================= despachante
FUNCOES = {"s1": montar_s1, "s2": montar_s2, "s10": montar_s10}


def render_rascunho(pasta, sid, passo=12, quadros=None):
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    saida = os.path.join(pasta, sid)
    os.makedirs(saida, exist_ok=True)
    if quadros:
        for q in quadros:
            sc.frame_set(q)
            sc.render.filepath = os.path.join(saida, "%04d.png" % q)
            bpy.ops.render.render(write_still=True)
            print("render:", sc.render.filepath)
    else:
        sc.frame_step = passo
        sc.render.filepath = saida + os.sep
        bpy.ops.render.render(animation=True)
        print("render:", saida)


LOTE = 40      # quadros por processo do Blender no render final


def _renderizar_lote(pasta, sid, a, b):
    """Child: monta a cena em 1080x1920 e renderiza so os quadros a..b que ainda nao existem."""
    saida = os.path.join(pasta, sid)
    os.makedirs(saida, exist_ok=True)
    faltam = [q for q in range(a, b + 1) if not os.path.exists(os.path.join(saida, "%04d.png" % q))]
    if not faltam:
        return
    FUNCOES[sid](res=(1080, 1920), rascunho=False)
    sc = bpy.context.scene
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    for q in faltam:
        sc.frame_set(q)
        sc.render.filepath = os.path.join(saida, "%04d.png" % q)
        bpy.ops.render.render(write_still=True)
        print("render:", sc.render.filepath)


def render_final(pasta, sid):
    """Pai: divide 1..n em lotes e chama um Blender separado por lote (pula quadros ja renderizados)."""
    import subprocess
    n = N(sid)
    saida = os.path.join(pasta, sid)
    for a in range(1, n + 1, LOTE):
        b = min(a + LOTE - 1, n)
        if all(os.path.exists(os.path.join(saida, "%04d.png" % q)) for q in range(a, b + 1)):
            print(f"{sid}: lote {a}-{b} ja existe, pulando")
            continue
        print(f"{sid}: lote {a}-{b} de {n}")
        for tentativa in range(3):       # o Blender as vezes cai ao sair; o que importa e ter os quadros
            r = subprocess.run([bpy.app.binary_path, "-b", "--factory-startup", "-P", os.path.abspath(__file__), "--",
                                pasta, sid, "--final", "--lote", f"{a}-{b}"])
            if all(os.path.exists(os.path.join(saida, "%04d.png" % q)) for q in range(a, b + 1)):
                break
            print("lote incompleto, tentativa", tentativa + 1, "codigo", r.returncode)
        else:
            print("ERRO no lote", a, b)
            sys.exit(1)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    passo, quadros, lote = 12, None, None
    pos = []
    i = 0
    while i < len(argv):
        if argv[i] == "--passo":
            passo = int(argv[i + 1]); i += 2
        elif argv[i] == "--quadros":
            quadros = [int(x) for x in argv[i + 1].split(",")]; i += 2
        elif argv[i] == "--lote":
            lote = tuple(int(x) for x in argv[i + 1].split("-")); i += 2
        else:
            pos.append(argv[i]); i += 1
    pasta = pos[0] if pos else os.path.join(_AQUI, "build", "rascunho")
    quais = pos[1].split(",") if len(pos) > 1 else ["s1", "s2", "s10"]
    final = "--final" in argv
    for sid in quais:
        if final and lote:
            _renderizar_lote(pasta, sid, *lote)
            continue
        if final:
            render_final(pasta, sid)
            continue
        FUNCOES[sid](res=(540, 960), rascunho=True)
        if "--blend" in argv:
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(_AQUI, "build", f"{sid}_sala.blend"))
        render_rascunho(pasta, sid, passo, quadros)


if __name__ == "__main__":
    main()
