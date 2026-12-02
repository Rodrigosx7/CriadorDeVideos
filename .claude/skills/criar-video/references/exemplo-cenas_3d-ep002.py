"""Cenas 3D do EP002 (chuveiro) para o Blender.

blender -b --factory-startup -P cenas_3d.py -- <pasta_build> [s1,s2,...] [--rascunho]

Saida: <pasta_build>/frames/sN/0001.png... (final) ou <pasta_build>/rascunho/sN/ (rascunho:
50% da resolucao, 1 quadro a cada 12). O numero de quadros por segmento replica montar_video.py.
"""
import json
import math
import re
import sys
import time
import wave
from pathlib import Path

import bpy

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "ferramentas"))
import chuveiro_3d as ch  # noqa: E402
import mascote_robo as mr  # noqa: E402

FPS = 30
LARANJA = (1.0, 0.13, 0.008)
NAVY = (0.012, 0.03, 0.09)
BRANCO = (0.92, 0.93, 0.95)
PY = 900          # linha (px) onde fica o centro do palco
RAD = math.radians


# ----------------------------------------------------------------- tempos
def carregar_tempos():
    dados = json.loads((AQUI / "episodio.json").read_text(encoding="utf-8"))
    pausa, cauda = dados.get("pausa_entre_segmentos", 0.22), dados.get("cauda_final", 1.2)
    t, info = 0.0, {}
    segs = dados["segmentos"]
    tot = 0.0
    durs = []
    for i, s in enumerate(segs):
        with wave.open(str(AQUI / "audio" / "kokoro" / f"{s['id']}.wav"), "rb") as w:
            durs.append(w.getnframes() / w.getframerate())
        tot += durs[-1] + (cauda if i == len(segs) - 1 else pausa)
    nq = int(round(tot * FPS))
    for i, s in enumerate(segs):
        ult = i == len(segs) - 1
        fim = t + durs[i] + (cauda if ult else pausa)
        n0 = int(round(t * FPS))
        n1 = nq if ult else int(round(fim * FPS))
        pal = json.loads((AQUI / "audio" / "kokoro" / f"{s['id']}.palavras.json").read_text(encoding="utf-8"))
        info[s["id"]] = dict(n=max(1, n1 - n0), pal=pal, dur=durs[i])
        t = fim
    return info


def limpar(p):
    return re.sub(r"^[^\w]+|[^\w]+$", "", p, flags=re.UNICODE).casefold()


TEMPOS = carregar_tempos()


def tp(sid, palavra, k=0, padrao=0.0):
    """Instante (s) em que a k-esima ocorrencia da palavra comeca (ignora acentos quebrados)."""
    alvo = limpar(palavra)
    achados = [p["inicio"] for p in TEMPOS[sid]["pal"] if limpar(p["palavra"]) == alvo]
    return achados[k] if len(achados) > k else padrao


def F(t):
    return 1 + int(round(t * FPS))


# ----------------------------------------------------------------- materiais e utilidades
def mat(nome, cor, rough=0.4, metal=0.0, emis=0.0, emis_cor=None, alpha=1.0):
    return ch._mat("cena", nome, cor, rough, metal, emis, emis_cor, alpha)


def liga_interp(linear):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR" if linear else "BEZIER"


def key(o, caminho, frame, idx=-1, linear=False):
    liga_interp(linear)
    o.keyframe_insert(caminho, index=idx, frame=frame)
    liga_interp(False)


def reg(o, mat_=None, bevel=0.0, suave=True):
    if mat_:
        o.data.materials.append(mat_)
    if bevel:
        mb = o.modifiers.new("bevel", "BEVEL")
        mb.width, mb.segments, mb.limit_method = bevel, 3, "NONE"
    if suave and hasattr(o.data, "polygons"):
        for p in o.data.polygons:
            p.use_smooth = True
    return o


def caixa(tam, loc, m, bevel=0.03, pai=None, nome="caixa"):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.object
    o.name = nome
    o.data.transform(__import__("mathutils").Matrix.Diagonal((*tam, 1)))
    o.location = loc
    if pai:
        o.parent = pai
    return reg(o, m, bevel)


def cil(raio, alt, loc, m, rot=(0, 0, 0), base=False, seg=32, bevel=0.0, pai=None, nome="cil"):
    bpy.ops.mesh.primitive_cylinder_add(radius=raio, depth=alt, vertices=seg, location=(0, 0, 0))
    o = bpy.context.object
    o.name = nome
    if base:
        o.data.transform(__import__("mathutils").Matrix.Translation((0, 0, alt / 2)))
    o.location = loc
    o.rotation_euler = rot
    if pai:
        o.parent = pai
    return reg(o, m, bevel)


def esf(raio, loc, m, esc=(1, 1, 1), pai=None, nome="esf", seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=raio, location=(0, 0, 0), segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    o.name = nome
    o.scale = esc
    o.location = loc
    if pai:
        o.parent = pai
    return reg(o, m)


def vazio(loc, nome="vazio", pai=None):
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=loc)
    o = bpy.context.object
    o.name = nome
    if pai:
        o.parent = pai
    return o


def texto(corpo, tam, loc, m, extrude=0.02, pai=None):
    cv = bpy.data.curves.new("txt", "FONT")
    cv.body = corpo
    cv.size = tam
    cv.extrude = extrude
    cv.align_x = "CENTER"
    cv.align_y = "CENTER"
    o = bpy.data.objects.new("txt", cv)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = (RAD(90), 0, 0)
    o.location = loc
    cv.materials.append(m)
    if pai:
        o.parent = pai
    return o


def seta(m, loc, direcao, pai=None, tam=1.0):
    """Cone laranja. direcao: '+x', '-x', '-z' (aponta nesse sentido)."""
    rot = {"+x": (0, RAD(90), 0), "-x": (0, RAD(-90), 0), "-z": (RAD(180), 0, 0), "+z": (0, 0, 0)}[direcao]
    bpy.ops.mesh.primitive_cone_add(radius1=0.17 * tam, radius2=0, depth=0.42 * tam, vertices=24)
    o = bpy.context.object
    o.name = "seta"
    o.rotation_euler = rot
    o.location = loc
    if pai:
        o.parent = pai
    return reg(o, m)


# ----------------------------------------------------------------- cenario
def novo_cenario(n, cam, rascunho, piso_z=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.view_settings.view_transform = "Standard"
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = 50 if rascunho else 100
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, n
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.compression = 6
    try:
        sc.eevee.taa_render_samples = 8 if rascunho else 40
    except Exception:
        pass

    # mundo
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.72, 0.95, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.6

    # parede de azulejo azul + piso
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.72, 15), rotation=(RAD(90), 0, 0))
    par = bpy.context.object
    par.name = "parede"
    par.scale = (40, 40, 1)
    m = bpy.data.materials.new("azulejo")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.35
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Scale"].default_value = 40 / 0.55
    br.inputs["Mortar Size"].default_value = 0.012
    br.inputs["Mortar Smooth"].default_value = 0.1
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0
    br.inputs["Color1"].default_value = (0.20, 0.42, 0.82, 1)
    br.inputs["Color2"].default_value = (0.23, 0.46, 0.86, 1)
    br.inputs["Mortar"].default_value = (0.62, 0.78, 0.96, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(tc.outputs["Generated"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    par.data.materials.append(m)

    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -19.28, piso_z))
    pis = bpy.context.object
    pis.name = "piso"
    pis.scale = (60, 40, 1)
    pis.data.materials.append(mat("piso", (0.28, 0.46, 0.80), 0.6))
    # rodape
    caixa((60, 0.06, 0.18), (0, 0.69, 0.09 + piso_z), mat("rodape", (0.93, 0.95, 0.98), 0.4), 0.01, nome="rodape")

    # luzes
    def luz(loc, energia, cor=(1, 1, 1), tam=4):
        bpy.ops.object.light_add(type="AREA", location=loc)
        l = bpy.context.object
        l.data.energy, l.data.color, l.data.size = energia, cor, tam
        t = l.constraints.new("TRACK_TO")
        t.target = alvo
        t.track_axis, t.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    alvo = vazio((cam["cx"][0], 0.2, cam["cz"][0]), "alvo")
    luz((cam["cx"][0] + 3.5, -6, cam["cz"][0] + 5), 380)
    luz((cam["cx"][0] - 5, -5, cam["cz"][0] + 2), 200, (0.85, 0.92, 1.0))
    luz((cam["cx"][0] + 0.5, -5, cam["cz"][0] - 1.5), 110, (1.0, 0.95, 0.9), 3)

    # camera: perspectiva longa com sensor na horizontal; centro do palco em PY
    bpy.ops.object.camera_add(location=(0, -10, 1), rotation=(RAD(90), 0, 0))
    cm = bpy.context.object
    cm.data.lens = 70
    cm.data.sensor_fit = "HORIZONTAL"
    cm.data.shift_y = (PY - 960) / 1080.0
    sc.camera = cm
    for idx, fr in ((0, 1), (1, n)):
        W = cam["w"][idx]
        D = W * cm.data.lens / cm.data.sensor_width
        cm.location = (cam["cx"][idx], -D, cam["cz"][idx])
        cm.rotation_euler = (RAD(90 + cam.get("pitch", (0, 0))[idx]), 0, RAD(cam.get("yaw", (0, 0))[idx]))
        key(cm, "location", fr, linear=True)
        key(cm, "rotation_euler", fr, linear=True)
    return sc


def balanco(arm, base_loc, amp=1.6, per=70, fase=0.0):
    """Pequeno balanco do robo por drivers no objeto (ele nunca fica parado)."""
    arm.location = base_loc
    for idx, expr in ((2, f"{RAD(amp)}*sin(frame*{2 * math.pi / per}+{fase})"),
                      (0, f"{RAD(amp * 0.5)}*sin(frame*{2 * math.pi / (per * 1.3)}+{fase + 1})")):
        fc = arm.driver_add("rotation_euler", idx)
        fc.driver.type = "SCRIPTED"
        fc.driver.expression = expr


def robo_em(x, y, escala, rot_z=0.0, balanco_amp=1.6, nome="Robo"):
    r = mr.construir_robo(nome=nome, local=(x, y, 0))
    r.scale = (escala,) * 3
    r.rotation_euler[2] = RAD(rot_z)
    # balanco via driver somado a rotacao base
    base = RAD(rot_z)
    for idx, expr in ((2, f"{base}+{RAD(balanco_amp)}*sin(frame*0.09)"),
                      (0, f"{RAD(balanco_amp * 0.6)}*sin(frame*0.07+1)")):
        fc = r.driver_add("rotation_euler", idx)
        fc.driver.type = "SCRIPTED"
        fc.driver.expression = expr
    return r


def chave_pose(r, f, nome):
    mr.pose(r, nome)
    for pb in r.pose.bones:
        pb.keyframe_insert("rotation_euler", frame=f)
    e = mr.EXPRESSOES.get(nome, dict(olhos=(1.0, 1.0), boca="sorriso"))
    for n in ("olho.L", "olho.R"):
        o = bpy.data.objects[n]
        o.keyframe_insert("scale", frame=f)
    for n, vis in (("boca", e["boca"] != "o"), ("boca_o", e["boca"] == "o")):
        o = bpy.data.objects[n]
        o.keyframe_insert("hide_render", frame=f)
        o.keyframe_insert("hide_viewport", frame=f)


def osso_chave(r, osso, f, x=0, y=0, z=0):
    pb = r.pose.bones[osso]
    pb.rotation_euler = (RAD(x), RAD(y), RAD(z))
    pb.keyframe_insert("rotation_euler", frame=f)


def sequencia_poses(r, seq):
    """seq = [(t_seg, nome_pose), ...] (um pose-key por item; repita o nome para segurar)."""
    for t, nome in seq:
        chave_pose(r, F(t), nome)
    return seq


def pose_ativa(seq, t):
    atual = seq[0][1]
    for ts, nome in seq:
        if ts <= t:
            atual = nome
    return atual


def piscadas(r, seq, n, inicio=1.0, intervalo=2.3):
    t = inicio
    while F(t) < n - 6:
        nome = pose_ativa(seq, t)
        # nao pisca perto de uma troca de pose
        if all(abs(ts - t) > 0.35 for ts, _ in seq):
            e = mr.EXPRESSOES.get(nome, dict(olhos=(1.0, 1.0)))["olhos"]
            for dt, ab in ((-0.07, e[0]), (0.0, 0.08), (0.08, e[0])):
                for nn in ("olho.L", "olho.R"):
                    o = bpy.data.objects[nn]
                    o.scale = (e[1], 1, max(0.08, ab) * e[1])
                    o.keyframe_insert("scale", frame=F(t + dt))
        t += intervalo + 0.35 * math.sin(t * 3.1)


def estado(c, f, **kw):
    ch.aplicar_estado(c, frame=f, **kw)


# ----------------------------------------------------------------- pecas da cena
def instalar_registro(abertura_deg=0.0):
    """Cano subindo do piso (x=-3,y=0.15) com registro de volante virado para a camera."""
    cano = mat("cano", (0.85, 0.95, 1.0), 0.05, alpha=0.18)
    metal = mat("metal", (0.78, 0.8, 0.85), 0.25, 0.8)
    agua = mat("agua_riser", (0.05, 0.4, 1.0), 0.05, emis=0.5, emis_cor=(0.02, 0.25, 1.0), alpha=0.6)
    X, Y, ZR = -2.55, 0.15, 0.95
    cil(0.13, 1.3, (X, Y, 0), cano, base=True, nome="riser")
    cil(0.13, 0.55, (X, Y, 1.3), cano, rot=(0, RAD(90), 0), base=True, nome="riser_h")
    esf(0.15, (X, Y, 1.3), metal, nome="cotovelo")
    esf(0.15, (X, Y, 0.0), metal, nome="pe_cano")
    ra = cil(0.085, 1.3, (X, Y, 0), agua, base=True, nome="agua_riser")
    rh = cil(0.085, 0.55, (X, Y, 1.3), agua, rot=(0, RAD(90), 0), base=True, nome="agua_riser_h")
    # corpo do registro e haste
    cil(0.2, 0.34, (X, Y, ZR), metal, rot=(RAD(90), 0, 0), nome="corpo_reg", bevel=0.03)
    cil(0.05, 0.3, (X, Y - 0.15, ZR), metal, rot=(RAD(90), 0, 0), nome="haste_reg")
    roda = vazio((X, Y - 0.38, ZR), "roda")
    bpy.ops.mesh.primitive_torus_add(major_radius=0.3, minor_radius=0.04, major_segments=40, minor_segments=12,
                                     rotation=(RAD(90), 0, 0))
    to = bpy.context.object
    to.parent = roda
    to.location = (0, 0, 0)
    reg(to, mat("roda_laranja", LARANJA, 0.3))
    caixa((0.6, 0.05, 0.05), (0, 0, 0), mat("roda_branco", BRANCO, 0.3), 0.01, pai=roda)
    caixa((0.05, 0.05, 0.6), (0, 0, 0), mat("roda_branco", BRANCO, 0.3), 0.01, pai=roda)
    cil(0.08, 0.1, (0, 0, 0), mat("roda_navy", NAVY, 0.3), rot=(RAD(90), 0, 0), pai=roda)
    esf(0.07, (0.3, -0.02, 0), mat("roda_ponta", (1, 1, 1), 0.3, emis=0.6, emis_cor=(1, 1, 1)), pai=roda)  # marca
    roda.rotation_euler[1] = RAD(abertura_deg)
    return dict(roda=roda, agua_v=ra, agua_h=rh)


def agua_riser(rs, v, f):
    ra, rh = rs["agua_v"], rs["agua_h"]
    ra.scale = (1, 1, max(0.001, min(1, v / 0.7) if v < 0.7 else 1))
    rh.scale = (1, 1, max(0.001, (v - 0.7) / 0.3 if v > 0.7 else 0.001))
    for o in (ra, rh):
        o.keyframe_insert("scale", frame=f)
        o.hide_render = o.scale[2] <= 0.0011
        o.keyframe_insert("hide_render", frame=f)


def faisca_contato(c):
    """Esfera de faisca no contato (pontos em coordenadas do chuveiro)."""
    m = mat("faisca_c", (1.0, 0.95, 0.7), 0.2, emis=12.0, emis_cor=(1.0, 0.85, 0.4))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.13, location=(ch.XE, ch.YC - 0.2, 2.14))
    o = bpy.context.object
    o.name = "faisca_contato"
    o.parent = c
    o.scale = (0.001,) * 3
    reg(o, m)
    return o


def pulsos(o, instantes, pico=1.0, dur=0.12):
    """Cresce e some rapidamente em cada instante (s). Mantem oculto no resto."""
    o.scale = (0.001,) * 3
    o.keyframe_insert("scale", frame=1)
    for t in instantes:
        for dt, v in ((-0.02, 0.001), (dur * 0.4, pico), (dur, 0.001)):
            o.scale = (max(v, 0.001),) * 3
            o.keyframe_insert("scale", frame=F(t + dt))


def arrumar_cores_agua(c, v, f):
    """Aquece so a agua (jatos e camara), sem mexer na resistencia."""
    q = ch._mat_de(c, "agua_quente")
    ch._setmat(q, "Base Color", (*ch._lerp((0.05, 0.4, 1.0), (1.0, 0.22, 0.03), v), 1), f)
    ch._setmat(q, "Emission Color", (*ch._lerp((0.02, 0.25, 1.0), (1.0, 0.25, 0.02), v), 1), f)
    ch._setmat(q, "Emission Strength", 0.5 + 0.7 * v, f)


def resistencia_calor(c, v, f):
    m = ch._mat_de(c, "resistencia")
    ch._setmat(m, "Base Color", (*ch._lerp((0.55, 0.57, 0.62), (1.0, 0.12, 0.0), v), 1), f)
    ch._setmat(m, "Emission Strength", 3.0 * v, f)
    ch._setmat(m, "Metallic", 0.9 * (1 - v), f)
    luz = ch.peca(c, "luz_calor")
    luz.data.energy = 60.0 * v
    luz.data.keyframe_insert("energy", frame=f)


# ================================================================= CENAS
def cena_s1(n, rasc):
    cam = dict(w=(5.6, 5.2), cx=(0.1, 0.1), cz=(1.125, 1.2), yaw=(-0.7, 0.7))
    novo_cenario(n, cam, rasc)
    # chuveiro fechado, na parede
    brancoM = mat("ch_branco", BRANCO, 0.25)
    laranjaM = mat("ch_laranja", LARANJA, 0.3)
    navyM = mat("ch_navy", NAVY, 0.3)
    prata = mat("ch_prata", (0.8, 0.82, 0.86), 0.25, 0.8)
    X, Y, Z = 0.3, 0.2, 2.3
    corpo = esf(0.8, (X, Y, Z), brancoM, (1.05, 0.62, 0.52), nome="corpo")
    cil(0.62, 0.12, (X, Y, Z - 0.42), laranjaM, nome="crivo", bevel=0.03, seg=48)
    cil(0.52, 0.05, (X, Y, Z - 0.5), navyM, nome="crivo_furos", seg=48)
    for k in range(10):
        a = 2 * math.pi * k / 10
        esf(0.035, (X + 0.35 * math.cos(a), Y + 0.35 * math.sin(a) * 0.7, Z - 0.53), laranjaM, nome="furo")
    esf(0.13, (X, Y - 0.42, Z + 0.05), navyM, (1, 0.5, 1), nome="botao")
    esf(0.05, (X, Y - 0.5, Z + 0.05), laranjaM, (1, 0.5, 1), nome="botao_marca")
    cil(0.1, 0.55, (X, Y + 0.25, Z + 0.15), prata, rot=(RAD(90), 0, 0), nome="tubo")
    cil(0.2, 0.06, (X, 0.66, Z + 0.15), brancoM, rot=(RAD(90), 0, 0), nome="rosace")
    cil(0.1, 0.7, (X, Y + 0.26, Z + 0.15), prata, base=True, nome="tubo_alto")
    # robo
    r = robo_em(0.0, -0.6, 0.8, balanco_amp=1.4)
    seq = [(0.0, "neutro"), (0.35, "coca_cabeca"), (4.6, "coca_cabeca"), (5.3, "neutro")]
    sequencia_poses(r, seq)
    # cabeca olhando para cima durante tudo + coçar
    for t, hx in ((0.0, 0), (0.35, -16), (4.6, -16), (5.3, -4)):
        pb = r.pose.bones["cabeca"]
        pb.rotation_euler = (RAD(hx), RAD(10 if t in (0.35, 4.6) else 0), 0)
        pb.keyframe_insert("rotation_euler", frame=F(t))
    t = 0.7
    while t < 4.4:
        osso_chave(r, "antebraco.R", F(t), 0, 0, 78)
        osso_chave(r, "antebraco.R", F(t + 0.16), 0, 0, 118)
        t += 0.32
    piscadas(r, seq, n, 0.9, 2.4)
    # ponto de interrogacao sobre a cabeca
    q = texto("?", 0.9, (-0.75, -0.9, 1.75), mat("interrog", LARANJA, 0.3, emis=1.5), extrude=0.12)
    for ts, v in ((0, 0.001), (1.3, 0.001), (1.6, 1.15), (1.85, 1.0), (3.4, 1.05), (3.9, 1.0), (4.8, 1.05), (5.3, 0.001)):
        q.scale = (v, v, v)
        key(q, "scale", F(ts))
    for ts, rz in ((1.6, -10), (2.8, 10), (4.0, -8), (5.2, 6)):
        q.rotation_euler = (RAD(90), 0, RAD(rz))
        key(q, "rotation_euler", F(ts))
    return n


def montar_chuveiro_cena(**kw):
    c = ch.construir_chuveiro(**kw)
    return c


def cena_s2(n, rasc):
    cam = dict(w=(5.5, 5.3), cx=(-1.1, -1.15), cz=(1.6, 1.58), yaw=(0.5, -0.5))
    novo_cenario(n, cam, rasc)
    c = ch.construir_chuveiro()
    rs = instalar_registro(0.0)
    r = robo_em(-3.3, -0.35, 0.85, balanco_amp=1.2)
    t_abre, t_agua, t_empurra, t_dia = tp("s2", "Abre", padrao=0.26), tp("s2", "água", padrao=1.34), tp("s2", "empurra", padrao=2.46), tp("s2", "diafragma", padrao=3.76)
    seq = [(0.0, "neutro"), (0.3, "gira_registro"), (1.55, "gira_registro"), (2.1, "neutro"), (4.9, "neutro")]
    sequencia_poses(r, seq)
    # volante gira (-360 graus) com o robo acompanhando
    for t, a in ((0.0, 0), (t_abre + 0.1, 0), (1.5, -360)):
        rs["roda"].rotation_euler[1] = RAD(a)
        key(rs["roda"], "rotation_euler", F(t))
    t = 0.45
    while t < 1.5:
        osso_chave(r, "braco_sup.L", F(t), -10, 0, -82)
        osso_chave(r, "antebraco.L", F(t), -35, 0, 0)
        osso_chave(r, "braco_sup.L", F(t + 0.12), -10, 0, -76)
        osso_chave(r, "antebraco.L", F(t + 0.12), -50, 0, 0)
        t += 0.24
    piscadas(r, seq, n, 1.0, 2.2)
    # agua: riser enche, depois camara
    for t, v in ((0.0, 0), (0.45, 0.0), (1.0, 0.7), (1.4, 1.0)):
        agua_riser(rs, v, F(t))
    pontos = [(0.0, 0, 0, 0), (t_agua, 0, 0, 0), (t_agua + 2.2, 1.0, 0.0, 0.0), (t_empurra + 0.1, 1.0, 0.05, 0.0),
              (4.0, 1.0, 0.42, 0.0)]
    for t, ag, di, jt in pontos:
        estado(c, F(t), agua=ag, diafragma_=di, corrente_=0, calor_=0, queimar_=0, jato_=jt)
    estado(c, F(4.3), agua=1.0, diafragma_=0.45, corrente_=0, calor_=0, queimar_=0, jato_=0.0)
    estado(c, F(4.9), agua=1.0, diafragma_=0.5, corrente_=0, calor_=0, queimar_=0, jato_=0.25)
    # seta apontando para o diafragma
    sm = mat("seta_laranja", LARANJA, 0.3, emis=1.2)
    dia = ch.peca(c, "diafragma")
    s = seta(sm, (-0.62, -0.22, 0.0), "+x", pai=dia, tam=1.3)
    for t, v in ((0, 0.001), (t_dia - 0.3, 0.001), (t_dia - 0.1, 1.0), (4.9, 1.0)):
        s.scale = (v, v, v)
        key(s, "scale", F(t))
    for t, dx in ((t_dia - 0.1, -0.62), (t_dia + 0.25, -0.5), (t_dia + 0.6, -0.62), (t_dia + 0.95, -0.5), (t_dia + 1.3, -0.62)):
        s.location = (dx, -0.22, 0.0)
        key(s, "location", F(t))
    return n


def cena_s3(n, rasc):
    cam = dict(w=(5.6, 5.5), cx=(-1.1, -1.15), cz=(1.6, 1.7), yaw=(-0.5, 0.5))
    novo_cenario(n, cam, rasc)
    c = ch.construir_chuveiro()
    rs = instalar_registro(-360)
    for o, v in ((rs["agua_v"], 1), (rs["agua_h"], 1)):
        pass
    agua_riser(rs, 1.0, 1)
    r = robo_em(-3.3, -0.35, 0.85, balanco_amp=1.2)
    t_sobe, t_fecha, t_so, t_corr = tp("s3", "sobe", padrao=0.78), tp("s3", "fecha", padrao=1.3), tp("s3", "Só", padrao=3.1), tp("s3", "corrente", padrao=3.48)
    seq = [(0.0, "neutro"), (t_fecha - 0.1, "neutro"), (t_fecha + 0.25, "surpreso"), (2.6, "surpreso"),
           (3.1, "aponta_lado"), (5.7, "aponta_lado")]
    sequencia_poses(r, seq)
    piscadas(r, seq, n, 0.8, 2.0)
    fa = faisca_contato(c)
    estado(c, 1, agua=1.0, diafragma_=0.5, corrente_=0, calor_=0, queimar_=0, jato_=0.5)
    estado(c, F(t_sobe), agua=1.0, diafragma_=0.5, corrente_=0, calor_=0, queimar_=0, jato_=0.5)
    estado(c, F(t_fecha + 0.15), agua=1.0, diafragma_=1.0, corrente_=0, calor_=0, queimar_=0, jato_=0.5)
    estado(c, F(t_so - 0.1), agua=1.0, diafragma_=1.0, corrente_=0, calor_=0, queimar_=0, jato_=0.5)
    estado(c, F(t_so + 0.4), agua=1.0, diafragma_=1.0, corrente_=1.0, calor_=0, queimar_=0, jato_=0.5)
    estado(c, F(5.3), agua=1.0, diafragma_=1.0, corrente_=1.0, calor_=0, queimar_=0, jato_=0.5)
    # calor sobe so um pouco
    for t, v in ((t_so + 0.4, 0.0), (5.7, 0.14)):
        resistencia_calor(c, v, F(t))
        arrumar_cores_agua(c, 0.0, F(t))
    pulsos(fa, [t_fecha + 0.15, t_fecha + 0.4, t_fecha + 0.62], pico=1.0, dur=0.14)
    # anel de destaque no contato
    ring = bpy.data.objects.new("anel", None)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.42, minor_radius=0.03, major_segments=40, minor_segments=10,
                                     location=(ch.XE, ch.YC - 0.25, 2.14), rotation=(RAD(90), 0, 0))
    an = bpy.context.object
    an.parent = c
    reg(an, mat("anel_l", LARANJA, 0.3, emis=2.5))
    for t, v in ((0.0, 0.001), (t_fecha + 0.5, 0.001), (t_fecha + 0.75, 1.0), (t_fecha + 1.2, 0.85), (t_fecha + 1.7, 1.0),
                 (t_fecha + 2.2, 0.85), (5.7, 1.0)):
        an.scale = (v, v, v)
        key(an, "scale", F(t))
    return n


def cena_s4(n, rasc):
    cam = dict(w=(5.3, 5.5), cx=(-1.1, -1.1), cz=(1.7, 1.6), yaw=(0.5, -0.5))
    novo_cenario(n, cam, rasc)
    c = ch.construir_chuveiro()
    rs = instalar_registro(-360)
    agua_riser(rs, 1.0, 1)
    r = robo_em(-3.3, -0.35, 0.85, balanco_amp=1.2)
    t_esq = tp("s4", "esquenta", padrao=2.68)
    t_ni = tp("s4", "níquel-cromo", padrao=1.36)
    seq = [(0.0, "aponta_lado"), (t_esq - 0.2, "aponta_lado"), (t_esq + 0.3, "calor"), (5.8, "calor")]
    sequencia_poses(r, seq)
    # abana a mao
    t = t_esq + 0.45
    while t < 5.6:
        osso_chave(r, "antebraco.L", F(t), -105, 0, 0)
        osso_chave(r, "antebraco.L", F(t + 0.14), -70, 0, 0)
        t += 0.28
    piscadas(r, seq, n, 0.9, 2.0)
    base = dict(agua=1.0, diafragma_=1.0, corrente_=1.0, queimar_=0)
    estado(c, 1, calor_=0.14, jato_=0.5, **base)
    estado(c, F(2.2), calor_=0.14, jato_=0.5, **base)
    estado(c, F(3.0), calor_=0.30, jato_=0.55, **base)
    estado(c, F(4.7), calor_=1.0, jato_=0.65, **base)
    estado(c, F(5.8), calor_=1.0, jato_=0.7, **base)
    # agua esquenta depois da resistencia (atraso)
    for t, v in ((0, 0.0), (3.1, 0.0), (4.2, 0.35), (5.8, 0.95)):
        arrumar_cores_agua(c, v, F(t))
    sm = mat("seta_laranja", LARANJA, 0.3, emis=1.2)
    s = seta(sm, (ch.XD + 0.85, ch.YC - 0.3, 1.75), "-x", pai=c, tam=1.3)
    for t, v in ((0, 0.001), (t_ni - 0.1, 0.001), (t_ni + 0.1, 1.0), (t_esq + 0.2, 1.0), (t_esq + 0.45, 0.001)):
        s.scale = (v, v, v)
        key(s, "scale", F(t))
    for k in range(5):
        for dt, dx in ((0, ch.XD + 0.85), (0.3, ch.XD + 0.7)):
            s.location = (dx, ch.YC - 0.3, 1.75)
            key(s, "location", F(t_ni + 0.1 + 0.6 * k + dt))
    return n


def cena_s5(n, rasc):
    cam = dict(w=(5.5, 5.7), cx=(-1.1, -1.1), cz=(1.6, 1.6), yaw=(-0.5, 0.5))
    novo_cenario(n, cam, rasc)
    c = ch.construir_chuveiro()
    rs = instalar_registro(0)
    r = robo_em(-3.3, -0.35, 0.85, balanco_amp=1.2)
    t_fe = tp("s5", "Fechou", padrao=0.26)
    t_desce = tp("s5", "desce", padrao=2.62)
    t_corr = tp("s5", "corrente", padrao=3.18)
    t_quem = tp("s5", "Quem", padrao=4.16)
    seq = [(0.0, "neutro"), (0.08, "gira_registro"), (1.45, "gira_registro"), (2.0, "neutro"), (t_quem - 0.1, "neutro"),
           (t_quem + 0.3, "joinha"), (6.3, "joinha")]
    sequencia_poses(r, seq)
    for t, a in ((0.0, 0), (0.28, 0), (1.35, 360)):
        rs["roda"].rotation_euler[1] = RAD(a)
        key(rs["roda"], "rotation_euler", F(t))
    t = 0.3
    while t < 1.4:
        osso_chave(r, "braco_sup.L", F(t), -10, 0, -82)
        osso_chave(r, "antebraco.L", F(t), -35, 0, 0)
        osso_chave(r, "braco_sup.L", F(t + 0.12), -10, 0, -76)
        osso_chave(r, "antebraco.L", F(t + 0.12), -50, 0, 0)
        t += 0.24
    piscadas(r, seq, n, 1.0, 2.2)
    for t, v in ((0.0, 1.0), (0.5, 1.0), (1.3, 0.4), (1.9, 0.0)):
        agua_riser(rs, v, F(t))
    full = dict(corrente_=1.0, queimar_=0)
    estado(c, 1, agua=1.0, diafragma_=1.0, calor_=1.0, jato_=0.7, **full)
    estado(c, F(t_fe + 0.5), agua=1.0, diafragma_=1.0, calor_=1.0, jato_=0.7, **full)
    estado(c, F(1.7), agua=0.85, diafragma_=1.0, calor_=1.0, jato_=0.0, **full)
    estado(c, F(t_desce), agua=0.8, diafragma_=1.0, calor_=1.0, jato_=0.0, **full)
    estado(c, F(t_desce + 1.0), agua=0.55, diafragma_=0.0, calor_=1.0, jato_=0.0, **full)
    estado(c, F(t_corr + 0.1), agua=0.55, diafragma_=0.0, calor_=1.0, jato_=0.0, **full)
    estado(c, F(t_corr + 0.5), agua=0.55, diafragma_=0.0, corrente_=0.0, calor_=0.85, jato_=0.0, queimar_=0)
    estado(c, F(6.3), agua=0.5, diafragma_=0.0, corrente_=0.0, calor_=0.0, jato_=0.0, queimar_=0)
    return n


def cena_s6(n, rasc):
    cam = dict(w=(6.4, 6.0), cx=(-0.45, -0.4), cz=(2.05, 2.05), yaw=(0.5, -0.5))
    novo_cenario(n, cam, rasc)
    esc = 0.62
    cA = ch.construir_chuveiro(local=(-1.65, 0, 1.37), escala=esc, nome="ChuveiroA")
    cB = ch.construir_chuveiro(local=(1.3, 0, 1.37), escala=esc, nome="ChuveiroB")
    t_mais, t_fecha, t_quanto = tp("s6", "quanto", padrao=2.22), tp("s6", "fechar", padrao=5.18), tp("s6", "fria", padrao=3.52)
    r = robo_em(0.9, -0.5, 0.85, balanco_amp=1.2)
    seq = [(0.0, "neutro"), (4.2, "neutro"), (4.7, "testa_agua"), (7.2, "testa_agua")]
    sequencia_poses(r, seq)
    t = 5.0
    while t < 7.0:
        osso_chave(r, "antebraco.L", F(t), -30, 0, -5)
        osso_chave(r, "antebraco.L", F(t + 0.18), -45, 0, 8)
        t += 0.36
    piscadas(r, seq, n, 1.0, 2.1)
    # ambos funcionando (quente e vazao medios), depois: A fria/grosso, B quente/fino
    common = dict(agua=1.0, diafragma_=1.0, corrente_=0.0, queimar_=0)
    estado(cA, 1, calor_=0.5, jato_=0.6, **common)
    estado(cB, 1, calor_=0.5, jato_=0.6, **common)
    estado(cA, F(t_quanto - 0.8), calor_=0.5, jato_=0.6, **common)
    estado(cA, F(t_quanto + 0.8), calor_=0.0, jato_=1.0, **common)
    estado(cA, F(7.2), calor_=0.0, jato_=1.0, **common)
    estado(cB, F(t_fecha - 0.4), calor_=0.5, jato_=0.6, **common)
    estado(cB, F(t_fecha + 1.3), calor_=1.0, jato_=0.28, **common)
    estado(cB, F(7.2), calor_=1.0, jato_=0.28, **common)
    return n


def cena_s7(n, rasc):
    cam = dict(w=(5.7, 5.4), cx=(-1.1, -1.1), cz=(1.65, 1.7), yaw=(0.5, -0.5))
    novo_cenario(n, cam, rasc)
    c = ch.construir_chuveiro()
    rs = instalar_registro(-360 + 360)
    agua_riser(rs, 0.0, 1)
    r = robo_em(-3.3, -0.35, 0.85, balanco_amp=1.2)
    t_queima = tp("s7", "queima", padrao=1.98)
    seq = [(0.0, "neutro"), (1.1, "neutro"), (1.7, "cobre_olhos"), (6.0, "cobre_olhos")]
    sequencia_poses(r, seq)
    # tremor leve de susto ao romper
    for t, a in ((t_queima, 0), (t_queima + 0.06, 3), (t_queima + 0.14, -2), (t_queima + 0.3, 0)):
        pb = r.pose.bones["cabeca"]
        pb.rotation_euler = (RAD(10), 0, RAD(a))
        pb.keyframe_insert("rotation_euler", frame=F(t))
    piscadas(r, seq, n, 0.5, 2.0)
    base = dict(agua=0.0, diafragma_=1.0)
    estado(c, 1, corrente_=1.0, calor_=0.0, queimar_=0, jato_=0, **base)
    estado(c, F(1.2), corrente_=1.0, calor_=1.0, queimar_=0, jato_=0, **base)
    estado(c, F(1.6), corrente_=1.0, calor_=1.0, queimar_=0.15, jato_=0, **base)
    estado(c, F(t_queima - 0.1), corrente_=1.0, calor_=1.0, queimar_=0.5, jato_=0, **base)
    estado(c, F(t_queima + 0.7), corrente_=0.0, calor_=1.0, queimar_=1.0, jato_=0, **base)
    estado(c, F(6.0), corrente_=0.0, calor_=1.0, queimar_=1.0, jato_=0, **base)
    # baforadas de fumaca extras
    fl = ch.peca(c, "faisca")
    loc0 = fl.location.copy()
    t = t_queima + 0.1
    i = 0
    while t < 5.9:
        m = mat(f"fumaca_x{i}", (0.22, 0.22, 0.25), 0.9, alpha=0.7)
        p = esf(0.24, (loc0.x + 0.05 * math.sin(i * 2.1), loc0.y - 0.05, loc0.z + 0.1), m, nome="puff", pai=c)
        p.scale = (0.001,) * 3
        key(p, "scale", F(t - 0.01))
        for dt, v in ((0.4, 0.8), (1.6, 1.6), (2.4, 2.0)):
            p.scale = (v, v, v)
            key(p, "scale", F(t + dt))
        p.scale = (0.001,) * 3
        key(p, "scale", F(t + 2.6))
        for dt, dz in ((0, 0.0), (2.4, 1.0)):
            p.location = (loc0.x + 0.05 * math.sin(i * 2.1) + 0.2 * math.sin(dt), loc0.y - 0.05, loc0.z + 0.1 + dz)
            key(p, "location", F(t + dt), linear=True)
        t += 0.35
        i += 1
    return n


def cena_s8(n, rasc):
    cam = dict(w=(5.68, 5.3), cx=(-0.45, -0.4), cz=(0.2, 0.25), yaw=(-0.5, 0.5))
    novo_cenario(n, cam, rasc, piso_z=-6.0)
    # a parede ja existe; quadro de luz fica sobre ela (y ~ 0.5)
    cinza = mat("quadro_cinza", (0.78, 0.8, 0.85), 0.35, 0.3)
    escuro = mat("quadro_fundo", (0.10, 0.13, 0.19), 0.6)
    prata = mat("trilho", (0.8, 0.82, 0.86), 0.25, 0.9)
    branco = mat("q_branco", BRANCO, 0.3)
    navy = mat("q_navy", NAVY, 0.3)
    laranja = mat("q_laranja", LARANJA, 0.3)
    Y0 = 0.0
    # caixa do quadro (centro z = 0)
    caixa((3.5, 0.5, 2.3), (0, Y0 + 0.4, 0.0), cinza, 0.05, nome="q_caixa")
    caixa((3.2, 0.06, 2.0), (0, Y0 + 0.13, 0.0), escuro, 0.02, nome="q_fundo")
    for z in (0.55, -0.55):
        caixa((3.1, 0.07, 0.1), (0, Y0 + 0.08, z - 0.5 if z < 0 else z - 0.5), prata, 0.01, nome="trilho")
    ZT = 0.55  # topo dos disjuntores da fileira de cima
    def disj(x, z0, h, larg, cor_corpo, pivo_alavanca, nome="disj"):
        caixa((larg, 0.4, h), (x, Y0 - 0.0, z0), cor_corpo, 0.03, nome=nome)
        # alavanca
        pv = vazio((x, Y0 - 0.22, z0 + h * 0.3), nome + "_pivo")
        al = caixa((larg * 0.45, 0.14, 0.2), (0, -0.04, 0.1), navy, 0.02, pai=pv)
        pv.rotation_euler[0] = RAD(-25)
        return pv
    pivos = []
    for x in (-1.4, -1.05, -0.7):
        pivos.append(disj(x, 0.15, 0.85, 0.3, branco, 0))
    for x in (1.05, 1.4):
        pivos.append(disj(x, 0.15, 0.85, 0.3, branco, 0))
    # linha de baixo (apenas cenario)
    for x in (-1.3, -0.95, -0.6, -0.25, 0.1, 0.45, 0.8, 1.15, 1.5):
        caixa((0.3, 0.38, 0.8), (x, Y0 - 0.0, -0.8), branco, 0.03, nome="disj_baixo")
        caixa((0.14, 0.12, 0.18), (x, Y0 - 0.22, -0.68), navy, 0.02, nome="al_baixo")
    # DR (maior, laranja/branco)
    xdr = 0.2
    # brilho de destaque atras do DR
    glow = caixa((1.3, 0.05, 1.7), (xdr, Y0 + 0.3, 0.2), mat("glow", (1.0, 0.45, 0.05), 0.5, emis=3.0, emis_cor=(1.0, 0.4, 0.03)),
                 0.05, nome="glow")
    caixa((0.95, 0.5, 1.35), (xdr, Y0 - 0.0, 0.2), laranja, 0.05, nome="DR")
    caixa((0.8, 0.06, 1.2), (xdr, Y0 - 0.26, 0.2), branco, 0.02, nome="DR_frente")
    pv = vazio((xdr, Y0 - 0.34, 0.62), "DR_pivo")
    caixa((0.28, 0.16, 0.4), (0, 0, 0.18), navy, 0.03, pai=pv)
    cil(0.05, 0.05, (0, -0.02, 0.4), laranja, rot=(RAD(90), 0, 0), pai=pv)
    pv.rotation_euler[0] = RAD(-30)
    texto("DR 30 mA", 0.17, (xdr, Y0 - 0.32, 0.2), navy, extrude=0.01)
    texto("NBR 5410", 0.1, (xdr, Y0 - 0.32, 0.02), navy, extrude=0.01)
    caixa((0.22, 0.04, 0.16), (xdr, Y0 - 0.3, -0.25), mat("q_botao", (0.1, 0.3, 0.9), 0.3), 0.01, nome="teste")
    texto("T", 0.12, (xdr, Y0 - 0.335, -0.25), branco, extrude=0.005)
    # robo aponta para a camera
    r = robo_em(-2.7, -0.7, 0.75, rot_z=0.0, balanco_amp=1.3)
    caixa((1.2, 1.0, 0.16), (-2.6, -0.6, -0.08), mat("pedestal", (0.93, 0.95, 0.98), 0.4), 0.05, nome="pedestal")
    caixa((1.0, 0.05, 0.06), (-2.6, -1.1, -0.1), laranja, 0.02, nome="pedestal_faixa")
    t_dr = tp("s8", "DR", padrao=1.04)
    t_des = tp("s8", "desliga", padrao=4.38)
    seq = [(0.0, "neutro"), (0.3, "aponta"), (7.0, "aponta")]
    sequencia_poses(r, seq)
    piscadas(r, seq, n, 1.2, 2.2)
    # pulsos do brilho (sempre em movimento)
    t = 0.0
    while t < 7.3:
        for dt, v in ((0, 1.0), (0.4, 1.06), (0.8, 1.0)):
            glow.scale = (v, 1, v)
            key(glow, "scale", F(t + dt))
        t += 0.8
    # alavanca desarma
    for t, a in ((0.0, -30), (t_des - 0.05, -30), (t_des + 0.12, 28), (t_des + 0.2, 20), (t_des + 0.3, 26), (7.2, 26)):
        pv.rotation_euler[0] = RAD(a)
        key(pv, "rotation_euler", F(t))
    return n


CENAS = {"s1": cena_s1, "s2": cena_s2, "s3": cena_s3, "s4": cena_s4, "s5": cena_s5, "s6": cena_s6,
         "s7": cena_s7, "s8": cena_s8}


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    rasc = "--rascunho" in args
    pos = [a for a in args if not a.startswith("--")]
    build = Path(pos[0]).resolve()
    quais = pos[1].split(",") if len(pos) > 1 else list(CENAS)
    salvar_blend = "--blend" in args
    for sid in quais:
        n = TEMPOS[sid]["n"]
        t0 = time.time()
        CENAS[sid](n, rasc)
        sc = bpy.context.scene
        saida = build / ("rascunho" if rasc else "frames") / sid
        saida.mkdir(parents=True, exist_ok=True)
        sc.render.filepath = str(saida) + "/"
        if rasc:
            sc.frame_step = 12
        if salvar_blend:
            bpy.ops.wm.save_as_mainfile(filepath=str(build / f"{sid}.blend"))
        bpy.ops.render.render(animation=True)
        print(f"CENA {sid}: {n} quadros, {time.time() - t0:.1f}s")


main()
