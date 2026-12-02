"""Tomada NBR 14136 (10 A) + plugue de 2 pinos para o EP015 (arco elétrico). Blender 5.x, bpy, procedural.

Uso (dentro de um script do Blender):
    import sys; sys.path.insert(0, r"<projeto>/episodios/ep015-arco-eletrico")
    import tomada_plugue_3d as tp
    c = tp.construir_tomada_plugue(local=(0.6, 2.0, 0.30), modo="externo")   # ou modo="corte"
    tp.puxar(c, 0.25)            # 0 = plugue encaixado ... 1 = solto (curso 0,08 m); com frame= insere keyframe
    tp.contato_area(c, 0.4)      # 1 = mancha de contato grande (mola encostada); ->0 vira pontinho que esquenta
    tp.ponte_liquida(c, 1.0)     # ponte de metal derretido entre a mola e a ponta do pino
    tp.explodir(c, 1.0)          # vista explodida ao longo do eixo de encaixe
    tp.destacar(c, "contato_fase")   # as outras peças ficam translúcidas; destacar(c) restaura
    tp.ponto(c, "ponta_pino_fase")   # coordenada de mundo (para arco_3d)

Eixos (locais da raiz, que fica em local=(0.6,2.0,0.30) com a face para -Y): x lateral, y profundidade
(NEGATIVO = para a sala, onde o plugue sai), z para cima. Plano da parede em y=0; espelho em y de -0,007 a 0;
caixa 4x2 em y de 0 a 0,052. Pinos de 4 mm a 19 mm (fase em x=-9,5 mm, neutro em x=+9,5 mm, z=0); terra no
meio, 3 mm abaixo. Modo "corte": metade de cima (z>0) removida por Boolean, MESMA geometria do modo externo;
olhe de cima/diagonal. A ponta do pino passa pela mola em puxar ~= 0,07 (curso 0,08): é aí que nasce a ponte.
Câmera macro: use clip_start ~0,001. Peças (destacar/peca): ver PECAS e GRUPOS.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

PECAS = ["espelho", "modulo", "caixa", "contato_fase", "contato_neutro", "contato_terra",
         "fio_fase", "fio_neutro", "fio_terra", "pino_fase", "pino_neutro", "luva_fase", "luva_neutro",
         "corpo_plugue", "cabo"]
GRUPOS = {"plugue": ["pino_fase", "pino_neutro", "luva_fase", "luva_neutro", "corpo_plugue", "cabo"],
          "pinos": ["pino_fase", "pino_neutro"],
          "contatos": ["contato_fase", "contato_neutro", "contato_terra"],
          "fios": ["fio_fase", "fio_neutro", "fio_terra"],
          "tomada": ["espelho", "modulo", "caixa", "contato_fase", "contato_neutro", "contato_terra",
                     "fio_fase", "fio_neutro", "fio_terra"]}
# deslocamento da vista explodida (m), eixo de encaixe = y (negativo = sala)
OFF = {"espelho": (0, -0.045, 0), "modulo": (0, 0, 0), "contato_fase": (0, 0.055, 0), "contato_neutro": (0, 0.055, 0),
       "contato_terra": (0, 0.055, 0), "fio_fase": (0, 0.095, 0), "fio_neutro": (0, 0.095, 0), "fio_terra": (0, 0.095, 0),
       "caixa": (0, 0.150, 0), "pino_fase": (0, -0.095, 0), "pino_neutro": (0, -0.095, 0),
       "luva_fase": (0, -0.140, 0), "luva_neutro": (0, -0.140, 0), "corpo_plugue": (0, -0.175, 0), "cabo": (0, -0.215, 0)}

X_FASE, X_NEUTRO, Z_TERRA = -0.0095, 0.0095, -0.003
Y_PONTA = 0.019          # ponta do pino (plugue encaixado)
Y_MOLA = 0.0135          # ponto de contato da mola
CURSO = 0.08
HEX_IN = [(-0.01775, 0), (-0.0095, 0.00845), (0.0095, 0.00845), (0.01775, 0), (0.0095, -0.00845), (-0.0095, -0.00845)]
HEX_OUT = [(x * 1.1127, z * 1.2367) for x, z in HEX_IN]


# ---------- materiais ----------
def _mat(pre, peca, tag, cor, rough=0.35, metal=0.0, emis=0.0, emis_cor=None):
    m = bpy.data.materials.new(f"{pre}.{peca}.{tag}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Emission Color"].default_value = (*(emis_cor or cor), 1)
    b.inputs["Emission Strength"].default_value = emis
    m["base"] = tuple(cor)
    return m


def _bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


# ---------- geometria (bmesh) ----------
def _bm_cubo(sx, sy, sz, c=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=c, verts=bm.verts)
    return bm


def _bm_cil(r, y0, y1, x=0.0, z=0.0, seg=24, r2=None):
    """Cilindro/cone com eixo em y, de y0 (raio r) a y1 (raio r2)."""
    bm = bmesh.new()
    m = Matrix.Translation((x, (y0 + y1) / 2, z)) @ Matrix.Rotation(-math.pi / 2, 4, "X")
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                          radius2=r if r2 is None else r2, depth=abs(y1 - y0), matrix=m)
    return bm


def _bm_cil_z(r, z0, z1, x=0.0, y=0.0, seg=20):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r,
                          depth=z1 - z0, matrix=Matrix.Translation((x, y, (z0 + z1) / 2)))
    return bm


def _fechar(bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _bm_prisma(pts, y0, y1):
    bm = bmesh.new()
    a = [bm.verts.new((x, y0, z)) for x, z in pts]
    b = [bm.verts.new((x, y1, z)) for x, z in pts]
    n = len(pts)
    for i in range(n):
        bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    return _fechar(bm)


def _bm_anel_prisma(ext, inte, y0, y1):
    bm = bmesh.new()
    ae = [bm.verts.new((x, y0, z)) for x, z in ext]
    be = [bm.verts.new((x, y1, z)) for x, z in ext]
    ai = [bm.verts.new((x, y0, z)) for x, z in inte]
    bi = [bm.verts.new((x, y1, z)) for x, z in inte]
    n = len(ext)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((ae[i], ae[j], be[j], be[i]))
        bm.faces.new((ai[i], bi[i], bi[j], ai[j]))
        bm.faces.new((ae[i], ai[i], ai[j], ae[j]))
        bm.faces.new((be[i], be[j], bi[j], bi[i]))
    return _fechar(bm)


def _bm_tubo_oco(r_ext, r_int, y0, y1, x=0.0, z=0.0, seg=20):
    def circ(r):
        return [(x + r * math.cos(2 * math.pi * k / seg), z + r * math.sin(2 * math.pi * k / seg)) for k in range(seg)]
    return _bm_anel_prisma(circ(r_ext), circ(r_int), y0, y1)


def _anel(hw, hh, cx, cz):
    return [(-hw + cx, hh), (hw - cx, hh), (hw, hh - cz), (hw, -(hh - cz)), (hw - cx, -hh), (-hw + cx, -hh),
            (-hw, -(hh - cz)), (-hw, hh - cz)]


def _bm_loft(secs):
    bm = bmesh.new()
    rings = [[bm.verts.new((x, y, z)) for x, z in _anel(hw, hh, cx, cz)] for (y, hw, hh, cx, cz) in secs]
    n = 8
    for k in range(len(rings) - 1):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1][::-1])
    return _fechar(bm)


def _chaikin(pts, n=2):
    pts = [Vector(p) for p in pts]
    for _ in range(n):
        q = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            q += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        q.append(pts[-1])
        pts = q
    return pts


def _bm_tubo(pts, r, seg=10):
    P = [Vector(p) for p in pts]
    bm = bmesh.new()
    T0 = (P[1] - P[0]).normalized()
    N = T0.cross(Vector((0, 0, 1)))
    if N.length < 1e-3:
        N = T0.cross(Vector((1, 0, 0)))
    N.normalize()
    rings = []
    for i, p in enumerate(P):
        T = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        N = (N - N.dot(T) * T).normalized()
        B = T.cross(N)
        rings.append([bm.verts.new(p + r * (math.cos(2 * math.pi * k / seg) * N + math.sin(2 * math.pi * k / seg) * B))
                      for k in range(seg)])
    for a in range(len(rings) - 1):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((rings[a][k], rings[a][j], rings[a + 1][j], rings[a + 1][k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return _fechar(bm)


def _bm_folha(sinal, esp=0.0006, alt=0.0035):
    """Lâmina de mola de latão (perfil em x,y extrudado em z). Origem no ponto de dobradiça (rebite traseiro)."""
    c = [(0.0046, 0.0292), (0.0046, 0.0262), (0.0031, 0.0200), (0.0019, 0.0150), (0.0018, 0.0128),
         (0.0033, 0.0088), (0.0047, 0.0052)]
    c = _chaikin([(x, y, 0) for x, y in c], 2)
    c2 = [(sinal * p.x - sinal * 0.0046, p.y - 0.0292) for p in c]
    esq, dir_ = [], []
    for i, p in enumerate(c2):
        a = c2[max(i - 1, 0)]
        b = c2[min(i + 1, len(c2) - 1)]
        d = Vector((b[0] - a[0], b[1] - a[1])).normalized()
        n = Vector((-d.y, d.x))
        esq.append((p[0] + n.x * esp / 2, p[1] + n.y * esp / 2))
        dir_.append((p[0] - n.x * esp / 2, p[1] - n.y * esp / 2))
    poly = esq + dir_[::-1]
    bm = bmesh.new()
    a = [bm.verts.new((x, y, -alt)) for x, y in poly]
    b = [bm.verts.new((x, y, alt)) for x, y in poly]
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(a)
    bm.faces.new(b[::-1])
    return _fechar(bm)


def _bm_ponte():
    """Ampulheta de comprimento 1 ao longo de +y (raio 1 nas pontas, 0,55 no meio)."""
    bm = bmesh.new()
    nr, seg = 14, 12
    rings = []
    for i in range(nr):
        t = i / (nr - 1)
        r = 0.55 + 0.45 * (2 * t - 1) ** 2
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / seg), t, r * math.sin(2 * math.pi * k / seg)))
                      for k in range(seg)])
    for a in range(nr - 1):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((rings[a][k], rings[a][j], rings[a + 1][j], rings[a + 1][k]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return _fechar(bm)


def _bm_esfera(seg=14, rings=8):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    return bm


# ---------- objetos ----------
def _objeto(nome, bm, mat, pai, bevel=0.0, suave=True):
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    if mat:
        me.materials.append(mat)
    if suave:
        for p in me.polygons:
            p.use_smooth = True
    o.parent = pai
    if bevel:
        mb = o.modifiers.new("bevel", "BEVEL")
        mb.width = bevel
        mb.segments = 3
        mb.limit_method = "ANGLE"
        mb.angle_limit = math.radians(35)
        mb.harden_normals = True
    return o


def _pivo(nome, pai, loc=(0, 0, 0), peca=None):
    o = bpy.data.objects.new(nome, None)
    o.empty_display_type = "PLAIN_AXES"
    o.empty_display_size = 0.004
    bpy.context.collection.objects.link(o)
    o.parent = pai
    o.location = loc
    if peca:
        o["peca"] = peca
        o["pivo"] = True
        o["base"] = tuple(loc)
        o["off"] = OFF[peca]
    return o


class _B:
    """Montador: guarda raiz, corte e a lista de malhas."""
    def __init__(self, raiz, corte):
        self.raiz, self.pre, self.corte = raiz, raiz.name, corte
        self.malhas = []

    def obj(self, nome, bm, mat, pai, bevel=0.0, suave=True, cortavel=True, fx=False):
        o = _objeto(f"{self.pre}.{nome}", bm, mat, pai, bevel, suave)
        if fx:
            o["fx"] = True
        if cortavel:
            self.malhas.append(o)
        return o

    def furo(self, o, bm, pai=None):
        c = _objeto(o.name + ".furo", bm, None, pai or o.parent)
        c.display_type = "WIRE"
        c.hide_render = True
        c["cortador"] = True
        md = o.modifiers.new("furo", "BOOLEAN")
        md.operation = "DIFFERENCE"
        md.solver = "EXACT"
        md.object = c
        return c

    def corte_mod(self, o):
        md = o.modifiers.new("corte", "BOOLEAN")
        md.operation = "DIFFERENCE"
        md.solver = "EXACT"
        md.object = self.cutter

    def cortar_tudo(self):
        c = _objeto(f"{self.pre}.plano_corte", _bm_cubo(1.2, 1.4, 1.0, (0, 0, 0.5)), None, self.raiz, suave=False)
        c.display_type = "WIRE"
        c.hide_render = True
        c["cortador"] = True
        self.cutter = c
        for o in self.malhas:
            self.corte_mod(o)


def _ramp(h):
    """h 0..1 (frio -> ponto branco-amarelo): (cor, força de emissão)."""
    stops = [(0.0, (0.95, 0.75, 0.25), 0.3), (0.35, (1.0, 0.45, 0.10), 1.5), (0.6, (1.0, 0.12, 0.02), 4.0),
             (0.85, (1.0, 0.40, 0.04), 8.0), (1.0, (1.0, 0.80, 0.45), 8.0)]
    h = max(0.0, min(1.0, h))
    for (a, ca, sa), (b, cb, sb) in zip(stops, stops[1:]):
        if h <= b:
            t = (h - a) / (b - a)
            return tuple(ca[i] + (cb[i] - ca[i]) * t for i in range(3)), sa + (sb - sa) * t
    return stops[-1][1], stops[-1][2]


# ---------- construção ----------
def construir_tomada_plugue(local=(0.6, 2.0, 0.30), escala=1.0, nome="Tomada", modo="externo", plugue=True):
    """Devolve o empty raiz. modo: 'externo' ou 'corte' (mesma geometria, metade de cima removida)."""
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=local)
    raiz = bpy.context.object
    raiz.name = nome
    raiz.scale = (escala,) * 3
    raiz["pre"] = raiz.name
    raiz["modo"] = modo
    raiz["curso"] = CURSO
    raiz["exp"] = 0.0
    B = _B(raiz, modo == "corte")
    pre = raiz.name
    fixo = _pivo(f"{pre}.fixo", raiz)
    plug = _pivo(f"{pre}.plugue", raiz)
    raiz["plug"] = plug.name
    P = {}

    def pv(nome_, pai, loc=(0, 0, 0)):
        P[nome_] = _pivo(f"{pre}.p_{nome_}", pai, loc, peca=nome_)
        return P[nome_]

    def branco(n):
        return _mat(pre, n, "branco", (0.93, 0.93, 0.94), 0.32)

    def latao(n):
        return _mat(pre, n, "latao", (0.86, 0.60, 0.20), 0.28, 1.0)

    def prata(n):
        return _mat(pre, n, "prata", (0.84, 0.86, 0.90), 0.16, 1.0)

    def preto(n):
        return _mat(pre, n, "preto", (0.022, 0.022, 0.026), 0.42)

    def cobre(n):
        return _mat(pre, n, "cobre", (0.88, 0.40, 0.20), 0.25, 1.0)

    # --- espelho ---
    p = pv("espelho", fixo)
    e = B.obj("espelho", _bm_cubo(0.110, 0.007, 0.110, (0, -0.0035, 0)), branco("espelho"), p, bevel=0.0035, suave=False)
    B.furo(e, _bm_prisma(HEX_OUT, -0.012, 0.004))

    # --- módulo da tomada: aro hexagonal + corpo oco ---
    p = pv("modulo", fixo)
    B.obj("aro", _bm_anel_prisma(HEX_OUT, HEX_IN, -0.0085, 0.0), branco("modulo"), p, bevel=0.0006)
    corpo = B.obj("corpo", _bm_cubo(0.043, 0.040, 0.060, (0, 0.020, 0)), branco("modulo"), p, bevel=0.0008, suave=False)
    B.furo(corpo, _bm_cubo(0.039, 0.034, 0.056, (0, 0.021, 0)))
    for x0, z0 in ((X_FASE, 0), (X_NEUTRO, 0), (0, Z_TERRA)):
        B.furo(corpo, _bm_cil(0.0024, -0.002, 0.0045, x0, z0))

    # --- caixa 4x2 ---
    p = pv("caixa", fixo)
    cx = B.obj("caixa", _bm_cubo(0.051, 0.052, 0.102, (0, 0.026, 0)),
               _mat(pre, "caixa", "pvc", (0.95, 0.70, 0.12), 0.45), p, bevel=0.0012, suave=False)
    B.furo(cx, _bm_cubo(0.047, 0.051, 0.098, (0, 0.0245, 0)))
    for x0, z0 in ((X_FASE, 0), (X_NEUTRO, 0), (0, Z_TERRA)):
        B.furo(cx, _bm_cil(0.0022, 0.0485, 0.0535, x0, z0))

    # --- contatos de mola ---
    mat_patch = _mat(pre, "fx", "mancha", (0.95, 0.75, 0.25), 0.3, 0.0, emis=0.3, emis_cor=(0.95, 0.75, 0.25))
    mat_ponte = _mat(pre, "fx", "ponte", (1.0, 0.6, 0.2), 0.2, 0.0, emis=10.0, emis_cor=(1.0, 0.45, 0.08))
    for lado, x0, z0 in (("fase", X_FASE, 0.0), ("neutro", X_NEUTRO, 0.0), ("terra", 0.0, Z_TERRA)):
        nm = f"contato_{lado}"
        p = pv(nm, fixo, (x0, 0, z0))
        mt = latao(nm)
        B.obj(f"{nm}.placa", _bm_cubo(0.0104, 0.0017, 0.0080, (0, 0.0297, 0)), mt, p, bevel=0.0003, suave=False)
        bloco = B.obj(f"{nm}.bloco", _bm_cubo(0.0084, 0.0040, 0.0076, (0, 0.0325, 0)), mt, p, bevel=0.0004, suave=False)
        B.furo(bloco, _bm_cil(0.00106, 0.0300, 0.0350, 0, 0))
        B.obj(f"{nm}.parafuso", _bm_cil_z(0.0021, 0.0038, 0.0062, 0, 0.0325),
              _mat(pre, nm, "parafuso", (0.55, 0.40, 0.15), 0.35, 1.0), p, bevel=0.0003)
        for s in (1, -1):
            f = B.obj(f"{nm}.mola{'D' if s > 0 else 'E'}", _bm_folha(s), mt, p)
            f.location = (s * 0.0046, 0.0292, 0)
            if lado != "terra":
                d = f.driver_add("rotation_euler", 2).driver
                d.type = "SCRIPTED"
                v1 = d.variables.new()
                v1.name = "y"
                v1.type = "TRANSFORMS"
                v1.targets[0].id = plug
                v1.targets[0].transform_type = "LOC_Y"
                v1.targets[0].transform_space = "LOCAL_SPACE"
                v2 = d.variables.new()
                v2.name = "e"
                v2.type = "SINGLE_PROP"
                v2.targets[0].id = raiz
                v2.targets[0].data_path = '["exp"]'
                d.expression = f"{s * 0.040}*max(0,min(1,(0.019+y-0.012)/0.004))*(1-min(1,e*6))"
        if lado != "terra":
            sg = 1 if x0 < 0 else -1          # lado da mola voltado para o centro
            _pivo(f"{pre}.ancora_mola_{lado}", p, (sg * 0.0020, Y_MOLA, 0))
            for s in (1, -1):
                m = B.obj(f"{nm}.mancha{'D' if s > 0 else 'E'}", _bm_esfera(), mat_patch, p, fx=True)
                m.location = (s * 0.0020, Y_MOLA, 0)
                m.scale = (0.0004, 0.0022, 0.0035)
                m["mancha"] = lado

    # --- fios ---
    for lado, x0, z0, cor in (("fase", X_FASE, 0.0, (0.80, 0.05, 0.04)), ("neutro", X_NEUTRO, 0.0, (0.04, 0.22, 0.85)),
                              ("terra", 0.0, Z_TERRA, (0.05, 0.60, 0.15))):
        nm = f"fio_{lado}"
        p = pv(nm, fixo)
        sx = 1.0 if x0 >= 0 else -1.0
        path = _chaikin([(x0, 0.0360, z0), (x0, 0.0600, z0), (x0, 0.1000, z0), (x0 * 1.3, 0.1350, z0 + 0.010),
                         (x0 * 1.6 + sx * 0.004, 0.1550, z0 + 0.060), (x0 * 1.6 + sx * 0.004, 0.1550, z0 + 0.180)], 2)
        B.obj(f"{nm}.isolante", _bm_tubo(path, 0.0017, 12), _mat(pre, nm, "isolante", cor, 0.4), p)
        B.obj(f"{nm}.cobre", _bm_cil(0.0010, 0.0310, 0.0370, x0, z0, 12), cobre(nm), p)

    # --- plugue de 2 pinos ---
    if plugue:
        secs = [(0.0, 0.0172, 0.0082, 0.0082, 0.0074), (-0.0160, 0.0172, 0.0082, 0.0082, 0.0074),
                (-0.0300, 0.0150, 0.0100, 0.0060, 0.0050), (-0.0460, 0.0090, 0.0085, 0.0030, 0.0030),
                (-0.0560, 0.0062, 0.0062, 0.0020, 0.0020)]
        t = 0.0022
        cav = [(-0.0030,) + secs[0][1:]] + list(secs[1:]) + [(-0.0575,) + secs[-1][1:]]
        cav = [(y, hw - t, hh - t, cx_ * (hw - t) / hw, cz_ * (hh - t) / hh) for (y, hw, hh, cx_, cz_) in cav]
        p = pv("corpo_plugue", plug)
        cp = B.obj("corpo_plugue", _bm_loft(secs), preto("corpo_plugue"), p, bevel=0.0010, suave=False)
        B.furo(cp, _bm_loft(cav))
        for x0 in (X_FASE, X_NEUTRO):
            B.furo(cp, _bm_cil(0.00205, -0.006, 0.001, x0, 0))
        for k, yy in enumerate((-0.022, -0.027, -0.032, -0.037)):      # nervuras de pegada
            for s in (1, -1):
                B.obj(f"corpo_plugue.nervura{k}{'a' if s > 0 else 'b'}",
                      _bm_cubo(0.014 - 0.0008 * k, 0.0016, 0.0006, (0, yy, s * (0.0099 - 0.0004 * k))),
                      preto("corpo_plugue"), p, bevel=0.0002, suave=False)
        for lado, x0 in (("fase", X_FASE), ("neutro", X_NEUTRO)):
            p = pv(f"pino_{lado}", plug)
            mt = prata(f"pino_{lado}")
            B.obj(f"pino_{lado}.haste", _bm_cil(0.0016, -0.0225, 0.0098, x0, 0, 14), mt, p)
            B.obj(f"pino_{lado}.ponta", _bm_cil(0.0020, 0.0095, Y_PONTA, x0, 0, 20), mt, p, bevel=0.0007)
            B.obj(f"pino_{lado}.colar", _bm_cil(0.0029, -0.0140, -0.0060, x0, 0, 20), latao(f"pino_{lado}"), p,
                  bevel=0.0003)
            sg = 1 if x0 < 0 else -1
            _pivo(f"{pre}.ancora_ponta_{lado}", p, (x0 + sg * 0.0018, Y_PONTA, 0))
            p2 = pv(f"luva_{lado}", plug)
            B.obj(f"luva_{lado}", _bm_tubo_oco(0.00195, 0.00162, 0.0, 0.0095, x0, 0, 18), preto(f"luva_{lado}"), p2)
        p = pv("cabo", plug)
        cab = _chaikin([(0, -0.046, 0), (0, -0.075, 0), (0, -0.110, -0.004), (0.010, -0.160, -0.040),
                        (0.035, -0.190, -0.110), (0.060, -0.200, -0.250)], 3)
        B.obj("cabo.capa", _bm_tubo(cab, 0.0030, 14), preto("cabo"), p)
        for lado, x0, cor in (("fase", X_FASE, (0.80, 0.05, 0.04)), ("neutro", X_NEUTRO, (0.04, 0.22, 0.85))):
            sg = 1 if x0 > 0 else -1
            cond = _chaikin([(sg * 0.0012, -0.0460, 0), (sg * 0.0035, -0.0390, 0), (x0, -0.0280, 0), (x0, -0.0215, 0)], 2)
            B.obj(f"cabo.cond_{lado}", _bm_tubo(cond, 0.0009, 10), _mat(pre, "cabo", f"cond_{lado}", cor, 0.4), p)

    if modo == "corte":
        B.cortar_tudo()

    # ponte líquida (fx): nasce na âncora da mola e estica até a âncora da ponta do pino
    if plugue:
        for lado in ("fase", "neutro"):
            am = bpy.data.objects[f"{pre}.ancora_mola_{lado}"]
            at = bpy.data.objects[f"{pre}.ancora_ponta_{lado}"]
            br = B.obj(f"ponte_{lado}", _bm_ponte(), mat_ponte, am, fx=True, cortavel=False)
            br["ponte"] = lado
            if modo == "corte":
                B.corte_mod(br)
            sc = br.constraints.new("STRETCH_TO")
            sc.target = at
            sc.rest_length = 1.0
            sc.volume = "NO_VOLUME"
    contato_area(raiz, 1.0)
    ponte_liquida(raiz, 0.0)
    return raiz


construir_tomada = construir_tomada_plugue


# ---------- utilidades ----------
def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def peca(c, nome):
    for o in c.children_recursive:
        if o.get("peca") == nome and o.get("pivo"):
            return o
    raise KeyError(nome)


def _set(dono, attr, val, frame=None):
    setattr(dono, attr, val)
    if frame is not None:
        dono.keyframe_insert(attr, frame=frame)


def _vis(o, v, frame=None):
    o.hide_render = not v
    o.hide_viewport = not v
    if frame is not None:
        o.keyframe_insert("hide_render", frame=frame)
        o.keyframe_insert("hide_viewport", frame=frame)


def _fx(c, chave):
    return [o for o in c.children_recursive if o.get(chave) and o.type == "MESH"]


def ponto(c, nome):
    """Coordenada de mundo: ponta_pino_fase|neutro, mola_fase|neutro, centro_folga_fase|neutro."""
    bpy.context.view_layer.update()
    pre = c["pre"]

    def w(n):
        return bpy.data.objects[f"{pre}.{n}"].matrix_world.translation.copy()
    if nome.startswith("ponta_pino_"):
        return w("ancora_ponta_" + nome[11:])
    if nome.startswith("mola_"):
        return w("ancora_mola_" + nome[5:])
    if nome.startswith("centro_folga_"):
        lado = nome[13:]
        return (w("ancora_ponta_" + lado) + w("ancora_mola_" + lado)) / 2
    raise KeyError(nome)


# ---------- estados 0..1 ----------
def puxar(c, v, frame=None):
    """0 = plugue encaixado, 1 = solto (curso c['curso'] = 0,08 m para -y). Ponta passa pela mola em ~0,07."""
    v = _clamp(v)
    o = bpy.data.objects[c["plug"]]
    _set(o, "location", (0.0, -c["curso"] * v, 0.0), frame)


def contato_area(c, v, frame=None):
    """Mancha de contato mola-pino: 1 = grande (mola apertando), ->0 = pontinho que esquenta (vermelho->laranja->branco)."""
    v = _clamp(v)
    s = math.sqrt(max(v, 0.0025))
    cor, forca = _ramp(1.0 - v)
    for m in _fx(c, "mancha"):
        _set(m, "scale", (0.0004, 0.0022 * s, 0.0035 * s), frame)
        _vis(m, v > 0.001, frame)
    b = _bsdf(bpy.data.materials[f"{c['pre']}.fx.mancha"])
    b.inputs["Emission Color"].default_value = (*cor, 1)
    b.inputs["Emission Strength"].default_value = forca
    b.inputs["Base Color"].default_value = (*cor, 1)
    if frame is not None:
        for k in ("Emission Color", "Emission Strength", "Base Color"):
            b.inputs[k].keyframe_insert("default_value", frame=frame)
    c["contato_area"] = v


def ponte_liquida(c, v, frame=None):
    """Ponte de metal derretido entre a mola (fixa) e a ponta do pino (esticada pela distância). 0 some, 1 grossa e branca."""
    v = _clamp(v)
    r = 0.0004 + 0.0007 * v
    for o in _fx(c, "ponte"):
        _set(o, "scale", (r, 1.0, r), frame)
        _vis(o, v > 0.001, frame)
    b = _bsdf(bpy.data.materials[f"{c['pre']}.fx.ponte"])
    cor = (1.0, 0.35 + 0.30 * v, 0.05 + 0.10 * v)
    b.inputs["Emission Color"].default_value = (*cor, 1)
    b.inputs["Emission Strength"].default_value = 3.0 + 4.0 * v
    if frame is not None:
        b.inputs["Emission Color"].keyframe_insert("default_value", frame=frame)
        b.inputs["Emission Strength"].keyframe_insert("default_value", frame=frame)
    c["ponte"] = v


def explodir(c, v, frame=None):
    """Vista explodida ao longo do eixo de encaixe (y). 0 montado, 1 aberto."""
    v = _clamp(v)
    for o in c.children_recursive:
        if o.get("pivo"):
            _set(o, "location", Vector(o["base"]) + Vector(o["off"]) * v, frame)
    c["exp"] = v
    if frame is not None:
        c.keyframe_insert('["exp"]', frame=frame)


def _mats_da_peca(c, nome):
    ms = []
    for o in peca(c, nome).children_recursive:
        if o.type == "MESH" and not o.get("fx"):
            ms += [m for m in o.data.materials if m]
    return ms


def destacar(c, nome=None, frame=None, alfa=0.16):
    """Realça uma peça (ou lista, ou grupo de GRUPOS) e deixa as outras translúcidas. None restaura tudo."""
    alvo = None
    if nome is not None:
        if isinstance(nome, str):
            nome = GRUPOS.get(nome, [nome])
        alvo = set(nome)
    for pn in PECAS:
        try:
            ms = _mats_da_peca(c, pn)
        except KeyError:
            continue
        sel = alvo is None or pn in alvo
        for m in ms:
            b = _bsdf(m)
            b.inputs["Alpha"].default_value = 1.0 if sel else alfa
            b.inputs["Emission Color"].default_value = (*m["base"], 1)
            b.inputs["Emission Strength"].default_value = 0.35 if (alvo is not None and sel) else 0.0
            if frame is not None:
                for k in ("Alpha", "Emission Strength"):
                    b.inputs[k].keyframe_insert("default_value", frame=frame)
    c["destaque"] = "" if alvo is None else ",".join(sorted(alvo))


def aplicar_estado(c, puxar_=0, contato=1, ponte=0, explodir_=0, frame=None):
    puxar(c, puxar_, frame)
    contato_area(c, contato, frame)
    ponte_liquida(c, ponte, frame)
    explodir(c, explodir_, frame)
