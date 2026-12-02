"""Bonequinho 3D do Na Prática (Blender, bpy): cabeçudo, pele lisa tipo vinil.

Uso dentro de um script do Blender:
    import sys; sys.path.insert(0, r"<projeto>/ferramentas")
    import boneco_3d as bn
    b = bn.construir_boneco("Leo", local=(0, 0, 0))              # cores padrão
    b = bn.construir_boneco("Ana", local=(1, 0, 0), camisa=(0.1, 0.6, 0.7), cabelo=(0.05, 0.03, 0.02))
    bn.pose(b, "aceno", frame=10)          # neutro, aceno, surpreso, queixo, aponta, joinha
    bn.expressao(b, "surpreso", frame=40)  # neutro, feliz, surpreso, pensativo
    bn.piscar(b, frame=30)                 # fecha e abre os olhos a partir desse quadro
    bn.pulo(b, frame_ini=45, dur=16, altura=0.28)
    bn.aceno_mao(b, frame_ini=10, frame_fim=40)   # balança o antebraço direito

Eixos: z para cima, o boneco olha para -y (onde fica a câmera), +x é a direita da tela.
Altura ~1,75. Hierarquia de empties: <nome> (raiz) > tronco > cabeca / ombro.D / ombro.E > cotovelo.*
Peças são objetos rígidos presos aos empties (sem pintura de pesos).
"""
import math

import bmesh
import bpy

RAD = math.radians

PELE = (1.0, 0.58, 0.40)
CABELO = (0.22, 0.11, 0.04)
CAMISA = (1.0, 0.36, 0.06)
BERMUDA = (0.06, 0.11, 0.30)
TENIS = (0.92, 0.92, 0.95)


# ------------------------------------------------------------------ materiais
def _mat(nome, cor, rough=0.42, coat=0.35, sss=0.0, emis=0.0):
    m = bpy.data.materials.get(nome) or bpy.data.materials.new(nome)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*cor, 1)
    bsdf.inputs["Roughness"].default_value = rough
    for chave, val in (("Coat Weight", coat), ("Subsurface Weight", sss)):
        if chave in bsdf.inputs:
            bsdf.inputs[chave].default_value = val
    if "Subsurface Radius" in bsdf.inputs and sss:
        bsdf.inputs["Subsurface Radius"].default_value = (0.3, 0.12, 0.08)
    return m


# ------------------------------------------------------------------ primitivas
def _finaliza(o, mat, pai, subdiv=2):
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    if subdiv:
        mod = o.modifiers.new("sub", "SUBSURF")
        mod.levels = mod.render_levels = subdiv
    o.parent = pai
    return o


def _esfera(nome, loc, esc, mat, pai, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1, location=loc)
    o = bpy.context.active_object
    o.name = nome
    o.scale = esc
    return _finaliza(o, mat, pai, subdiv=1)


def _capsula(nome, p0, p1, raio, mat, pai):
    """Cilindro com pontas arredondadas entre p0 e p1 (coordenadas no espaço do pai)."""
    import mathutils
    a, b = mathutils.Vector(p0), mathutils.Vector(p1)
    eixo = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=raio, depth=eixo.length, location=(a + b) / 2)
    o = bpy.context.active_object
    o.name = nome
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = mathutils.Vector((0, 0, 1)).rotation_difference(eixo.normalized())
    bev = o.modifiers.new("bev", "BEVEL")
    bev.width = raio * 0.95
    bev.segments = 6
    bev.limit_method = "NONE"
    return _finaliza(o, mat, pai, subdiv=1)


def _vazio(nome, loc, pai=None):
    o = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(o)
    o.empty_display_size = 0.08
    o.location = loc
    o.parent = pai
    o.rotation_mode = "XYZ"
    return o


def _calota_cabelo(nome, centro, raio, mat, pai):
    """Casca de cabelo: esfera cortada por um plano inclinado (cobre topo e nuca)."""
    import mathutils
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=raio, location=centro)
    o = bpy.context.active_object
    o.name = nome
    bm = bmesh.new()
    bm.from_mesh(o.data)
    n = mathutils.Vector((0, 0.55, 1)).normalized()          # inclina: frente mais alta, nuca mais baixa
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
                           plane_co=(0, 0, 0.07), plane_no=n, clear_inner=True)
    bm.to_mesh(o.data)
    bm.free()
    sol = o.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.05
    sol.offset = 1
    return _finaliza(o, mat, pai, subdiv=2)


# ------------------------------------------------------------------ construção
def construir_boneco(nome="Boneco", local=(0, 0, 0), pele=PELE, cabelo=CABELO,
                     camisa=CAMISA, bermuda=BERMUDA, tenis=TENIS, sem_camisa=False):
    """sem_camisa=True pinta tronco e mangas com a cor da pele (cena de banho); padrao inalterado."""
    if sem_camisa:
        camisa = pele
    mp = _mat(f"{nome}_pele", pele, rough=0.45, coat=0.2, sss=0.04)
    mc = _mat(f"{nome}_cabelo", cabelo, rough=0.55, coat=0.3)
    ms = _mat(f"{nome}_camisa", camisa, rough=0.5, coat=0.25)
    mb = _mat(f"{nome}_bermuda", bermuda, rough=0.55, coat=0.15)
    mt = _mat(f"{nome}_tenis", tenis, rough=0.35, coat=0.4)
    mo = _mat(f"{nome}_olho", (0.01, 0.01, 0.012), rough=0.08, coat=1.0)
    mboca = _mat(f"{nome}_boca", (0.38, 0.05, 0.06), rough=0.4, coat=0.3)

    raiz = _vazio(nome, local)
    raiz["boneco"] = True
    # pernas, tênis e bermuda ficam presos à raiz
    for s, lado in ((1, "D"), (-1, "E")):
        _capsula(f"{nome}_perna.{lado}", (0.13 * s, 0, 0.12), (0.13 * s, 0, 0.44), 0.11, mp, raiz)
        _esfera(f"{nome}_tenis.{lado}", (0.13 * s, -0.05, 0.09), (0.14, 0.19, 0.09), mt, raiz)
    _esfera(f"{nome}_bermuda", (0, 0, 0.47), (0.31, 0.27, 0.17), mb, raiz)

    tronco = _vazio(f"{nome}.tronco", (0, 0, 0.52), raiz)
    _esfera(f"{nome}_camisa", (0, 0, 0.16), (0.31, 0.27, 0.30), ms, tronco)

    cabeca = _vazio(f"{nome}.cabeca", (0, 0, 0.40), tronco)       # pescoço (z 0.92 no mundo)
    _capsula(f"{nome}_pescoco", (0, 0, -0.08), (0, 0, 0.06), 0.11, mp, cabeca)
    _esfera(f"{nome}_cabeca", (0, 0, 0.36), (0.44, 0.42, 0.43), mp, cabeca, seg=48)
    for s, lado in ((1, "D"), (-1, "E")):
        _esfera(f"{nome}_orelha.{lado}", (0.43 * s, 0, 0.33), (0.06, 0.05, 0.085), mp, cabeca)
    _calota_cabelo(f"{nome}_cabelo", (0, 0.02, 0.40), 0.46, mc, cabeca)
    _esfera(f"{nome}_franja", (0.06, -0.20, 0.70), (0.30, 0.20, 0.10), mc, cabeca)

    olhos, sobr = {}, {}
    for s, lado in ((1, "D"), (-1, "E")):
        olhos[lado] = _esfera(f"{nome}_olho.{lado}", (0.15 * s, -0.375, 0.38), (0.062, 0.045, 0.085), mo, cabeca)
        sobr[lado] = _capsula(f"{nome}_sobrancelha.{lado}", (0.08 * s, -0.40, 0.52), (0.21 * s, -0.36, 0.51), 0.022, mo, cabeca)
    boca = _esfera(f"{nome}_boca", (0, -0.40, 0.18), (0.075, 0.035, 0.024), mboca, cabeca)

    for s, lado in ((1, "D"), (-1, "E")):
        ombro = _vazio(f"{nome}.ombro.{lado}", (0.27 * s, 0, 0.28), tronco)
        _esfera(f"{nome}_manga.{lado}", (0, 0, -0.04), (0.12, 0.12, 0.12), ms, ombro)
        _capsula(f"{nome}_braco.{lado}", (0, 0, 0), (0, 0, -0.24), 0.085, mp, ombro)
        cot = _vazio(f"{nome}.cotovelo.{lado}", (0, 0, -0.24), ombro)
        _capsula(f"{nome}_antebraco.{lado}", (0, 0, 0), (0, 0, -0.20), 0.08, mp, cot)
        _esfera(f"{nome}_mao.{lado}", (0, 0, -0.27), (0.105, 0.10, 0.11), mp, cot)

    b = dict(nome=nome, raiz=raiz, tronco=tronco, cabeca=cabeca, olhos=olhos, sobr=sobr, boca=boca,
             ombro={l: bpy.data.objects[f"{nome}.ombro.{l}"] for l in "DE"},
             cotovelo={l: bpy.data.objects[f"{nome}.cotovelo.{l}"] for l in "DE"})
    pose(b, "neutro")
    expressao(b, "neutro")
    return b


# ------------------------------------------------------------------ animação
def _key(o, caminho, frame):
    if frame is not None:
        o.keyframe_insert(caminho, frame=frame)


# (ombro rx, ombro ry, cotovelo rx, cotovelo ry) em graus para o lado DIREITO (+x).
# O lado esquerdo espelha ry. rx negativo = braço para frente (em direção à câmera).
POSES = {
    "neutro":   dict(D=(0, 10, -8, 0), E=(0, 10, -8, 0), incl=0),
    "aceno":    dict(D=(0, 150, 0, -25), E=(0, 10, -8, 0), incl=-4),
    "surpreso": dict(D=(-10, 155, 0, -10), E=(-10, 155, 0, -10), incl=0),
    "queixo":   dict(D=(-108, 0, -18, -44), E=(0, 10, -8, 0), incl=9),
    "aponta":   dict(D=(-80, 30, -5, 0), E=(0, 10, -8, 0), incl=0),
    "joinha":   dict(D=(-30, 15, -95, 0), E=(0, 10, -8, 0), incl=-3),
    # --- poses do EP004 (banho) ---
    "tira_espuma": dict(D=(-143, 2, -6, 0), E=(0, 10, -8, 0), incl=0),    # mao direita na altura do olho/tempora
    "registro":    dict(D=(-179, -57, 0, 0), E=(0, 10, -8, 0), incl=0),   # braco direito estendido p/ o registro (gire a raiz ~45 graus em z)
}


def pose(b, nome, frame=None):
    p = POSES[nome]
    for lado, s in (("D", 1), ("E", -1)):
        orx, ory, crx, cry = p[lado]
        # ry positivo abre o braço para fora: no lado D (+x) isso é rotação negativa em y
        b["ombro"][lado].rotation_euler = (RAD(orx), RAD(-ory * s), 0)
        b["cotovelo"][lado].rotation_euler = (RAD(crx), RAD(-cry * s), 0)
        _key(b["ombro"][lado], "rotation_euler", frame)
        _key(b["cotovelo"][lado], "rotation_euler", frame)
    b["cabeca"].rotation_euler = (0, RAD(p["incl"]), 0)
    _key(b["cabeca"], "rotation_euler", frame)


EXPRESSOES = {
    #             sobrancelha z, inclinação sobrancelha, boca (x, z), olho z
    "neutro":    (0.00, 0.00, (0.075, 0.024), 0.085),
    "feliz":     (0.02, -0.02, (0.085, 0.034), 0.080),
    "surpreso":  (0.06, 0.00, (0.050, 0.070), 0.105),
    "pensativo": (0.01, 0.05, (0.055, 0.018), 0.080),
    "sobrancelhas_levantadas": (0.11, 0.0, (0.06, 0.040), 0.105),
}


def expressao(b, nome, frame=None):
    dz, incl, (bx, bz), oz = EXPRESSOES[nome]
    for lado, s in (("D", 1), ("E", -1)):
        sob = b["sobr"][lado]
        sob.delta_location = (0, 0, dz + (incl if lado == "D" else -incl) * 0.5)
        _key(sob, "delta_location", frame)
        olho = b["olhos"][lado]
        olho.scale = (0.062, 0.045, oz)
        _key(olho, "scale", frame)
    b["boca"].scale = (bx, 0.035, bz)
    _key(b["boca"], "scale", frame)


def piscar(b, frame, dur=4):
    for lado in "DE":
        o = b["olhos"][lado]
        z = o.scale[2]
        for f, k in ((frame, z), (frame + dur // 2, z * 0.1), (frame + dur, z)):
            o.scale = (o.scale[0], o.scale[1], k)
            o.keyframe_insert("scale", frame=f)
        o.scale = (o.scale[0], o.scale[1], z)


def pulo(b, frame_ini, dur=16, altura=0.28):
    r = b["raiz"]
    z0 = r.location[2]
    for f, z in ((frame_ini, z0), (frame_ini + dur // 2, z0 + altura), (frame_ini + dur, z0)):
        r.location[2] = z
        r.keyframe_insert("location", index=2, frame=f)


def aceno_mao(b, frame_ini, frame_fim, ciclo=12, amp=25):
    cot = b["cotovelo"]["D"]
    base = cot.rotation_euler[1]
    f, s = frame_ini, 1
    while f <= frame_fim:
        cot.rotation_euler[1] = base + RAD(amp) * s
        cot.keyframe_insert("rotation_euler", index=1, frame=f)
        f += ciclo // 2
        s = -s


# ------------------------------------------------------------------ extras do EP004 (opcionais)
def espuma_testa(b, nome_mat="espuma"):
    """Mecha/bolinhas de espuma branca na testa (presas a cabeca). Devolve a lista de objetos."""
    m = _mat(f"{b['nome']}_{nome_mat}", (0.97, 0.98, 1.0), rough=0.6, coat=0.2)
    bolas = [((-0.07, -0.335, 0.645), 0.072), ((0.02, -0.345, 0.675), 0.056), ((-0.16, -0.305, 0.605), 0.052),
             ((-0.02, -0.372, 0.585), 0.040), ((0.09, -0.33, 0.635), 0.042)]
    objs = []
    for i, (loc, r) in enumerate(bolas):
        objs.append(_esfera(f"{b['nome']}_espuma{i}", loc, (r, r, r), m, b["cabeca"]))
    return objs
