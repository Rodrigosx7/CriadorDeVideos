"""Chuveiro elétrico brasileiro COMPACTO (branco, redondo, de parede) para o EP004 do Na Prática (Blender, bpy).

Módulo NOVO (não substitui chuveiro_3d.py, que segue usado pelos episódios antigos).

Uso dentro de um script do Blender:
    import sys; sys.path.insert(0, r"<projeto>/ferramentas")
    import chuveiro_compacto_3d as cc
    c = cc.construir_chuveiro_compacto(montagem=cc.MONTAGEM_MUNDO, modo="corte")   # raiz (empty)
    cc.pressao(c, 1.0)                       # 0 repouso/contatos abertos ... 1 membrana estufada/contatos tocando
    cc.agua(c, 1.0)                          # enchimento
    cc.termica(c, 1.0, intensidade=1.0, avanco=0.6)   # sobreposição térmica âmbar
    cc.fluxo(c, 1.0)                         # linhas de corrente com "cometas" no sentido entrada -> saída
    cc.seletor(c, "inverno")                 # "verao" | "inverno"
    cc.pressao(c, 1.0, frame=48)             # com frame=, a função também insere keyframes
    furos = cc.furos_espalhador(c)           # [(pos_mundo, dir_mundo), ...] para o jato (agente AGUA)

Eixos locais (raiz): z para cima (eixo do corpo), +y = lado da parede (onde entra o braço), -y = lado do banheiro.
Medidas reais: carcaça Ø ~0,195 m, altura ~0,135 m (de -0,075 a +0,061 em z), niple de entrada em +y.

Ponto de montagem: ponta do niple (entrada), em coordenadas locais MONTAGEM_LOCAL = (0, 0.1335, -0.012).
Para encaixar no braço do banheiro use construir_chuveiro_compacto(montagem=(3.70, 5.55, 2.10)) ou
posicao_raiz_para_montagem(). Com rot=(0,0,0) o aparelho já fica com a entrada voltada para a parede (+y).

Modo "corte": corte lateral no plano x = 0 (mantém a metade x >= 0). A câmera de corte fica em -x olhando +x
(entrada à esquerda da imagem, saída para o espalhador embaixo). Faces de corte do plástico: cor cáqui hachurada.
Peças têm o nome "<raiz>.<peca>"; use peca(c, "membrana") para pegar uma.
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

# ----------------------------------------------------------------- medidas (m, coordenadas locais da raiz)
Y_PONTA = 0.1335                      # ponta do niple (ponto de montagem)
Z_ENTRADA = -0.012                    # altura do eixo do niple
MONTAGEM_LOCAL = Vector((0.0, Y_PONTA, Z_ENTRADA))
MONTAGEM_MUNDO = (3.70, 5.55, 2.10)   # contrato do mundo: ponta do braço do banheiro

ESP = 0.0045                          # espessura da carcaça
Z_SPLIT = 0.0125                      # emenda carcaça inferior / tampa
Z_TETO_CAMARA = 0.0000                # teto da câmara de água (face de baixo do anel)
Z_ANEL = 0.0045                       # topo do anel inferior (onde a borda do diafragma assenta)
Z_ANEL2 = 0.0075                      # face de baixo da parte de cima do aro
R_MEMB = 0.0455                       # raio da parte flexível do diafragma
Z_E = 0.0053                          # altura da borda (linha média) do diafragma
TH_M = 0.0016                         # espessura da membrana
DISH = 0.0035                         # quanto o centro fica para baixo em repouso
D_MEMB = 0.0125                       # curso do centro (repouso -> estufado)
D_HASTE = D_MEMB + 0.0002
PLACA_K = 1.3                         # curvatura da placa perfurada: z_baixo = Z0 + K r^2
PLACA_Z0 = -0.0745
PLACA_ESP = 0.0065
FURO_R = 0.0028
ANEIS = ((0.014, 6), (0.030, 12), (0.046, 18), (0.062, 24), (0.076, 30))
BOBINA_C = (0.030, -0.030)            # eixo da resistência (x, y)
BOBINA_R = 0.0105
FIO_R = 0.00085
Z_BOBINA = (-0.0535, -0.0211)

INTENSIDADE_SELETOR = {"verao": 0.35, "inverno": 1.0}
ANG_SELETOR = {"verao": 42.0, "inverno": -42.0}

AMBAR = (1.0, 0.42, 0.04)


def intensidade_seletor(modo):
    """Intensidade da faixa térmica (mesma escala) para cada posição do seletor."""
    return INTENSIDADE_SELETOR[modo]


# ----------------------------------------------------------------- perfis
def _chaikin(pts, n=3):
    for _ in range(n):
        novo = [pts[0]]
        for a, b in zip(pts[:-1], pts[1:]):
            novo.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            novo.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        novo.append(pts[-1])
        pts = novo
    return pts


def _desloc_interno(pts, d):
    saida = []
    n = len(pts)
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        tr, tz = b[0] - a[0], b[1] - a[1]
        L = math.hypot(tr, tz) or 1.0
        nr, nz = tz / L, -tr / L
        saida.append((p[0] - d * nr, p[1] - d * nz))
    return saida


def _fatia_z(pts, z0, z1):
    """Sub-polilinha (z crescente) entre z0 e z1, com pontas interpoladas."""
    out = []
    for a, b in zip(pts[:-1], pts[1:]):
        lo, hi = min(a[1], b[1]), max(a[1], b[1])
        if hi < z0 or lo > z1:
            continue
        for p in (a, b):
            pass
        pa = list(a)
        pb = list(b)
        if b[1] != a[1]:
            if a[1] < z0 <= b[1]:
                t = (z0 - a[1]) / (b[1] - a[1])
                pa = [a[0] + t * (b[0] - a[0]), z0]
            if a[1] <= z1 < b[1]:
                t = (z1 - a[1]) / (b[1] - a[1])
                pb = [a[0] + t * (b[0] - a[0]), z1]
        if not out:
            out.append(tuple(pa))
        out.append(tuple(pb))
    return out


def _r_em(pts, z):
    for a, b in zip(pts[:-1], pts[1:]):
        if (a[1] <= z <= b[1]) and b[1] != a[1]:
            t = (z - a[1]) / (b[1] - a[1])
            return a[0] + t * (b[0] - a[0])
    return pts[-1][0]


_CTRL = [(0.0905, -0.0625), (0.0945, -0.0540), (0.0968, -0.0400), (0.0977, -0.0220), (0.0970, -0.0050),
         (0.0945, 0.0110), (0.0890, 0.0270), (0.0790, 0.0400), (0.0640, 0.0500), (0.0440, 0.0572),
         (0.0220, 0.0600), (0.0100, 0.0610), (0.0, 0.0611)]
_EXT = _chaikin(_CTRL, 3)
_INT = _desloc_interno(_EXT, ESP)


def r_ext(z):
    return _r_em(_EXT, z)


def r_int(z):
    return _r_em(_INT, z)


def z_placa_baixo(r):
    return PLACA_Z0 + PLACA_K * r * r


def z_placa_cima(r):
    return z_placa_baixo(r) + PLACA_ESP


R_PLACA = r_int(-0.0600) + 0.0003


def w_membrana(r):
    if r >= R_MEMB:
        return 0.0
    return (1.0 - (r / R_MEMB) ** 2) ** 2


def _ret(r0, r1, h0, h1):
    return [(r0, h0), (r1, h0), (r1, h1), (r0, h1)]


def _cil_perfil(r, h0, h1):
    return [(0.0, h0), (r, h0), (r, h1), (0.0, h1)]


# ----------------------------------------------------------------- malhas
def _revolucao(perfil, corte, passos=64, xform=None):
    """Sólido de revolução em torno de z. perfil = polígono fechado [(r, h)].
    corte=True: meia revolução (x >= 0) com as duas faces de corte (plano x=0)."""
    bm = bmesh.new()
    n = len(perfil)
    nr = passos // 2 if corte else passos
    aneis = nr + 1 if corte else nr
    grade = []
    eixo = {}
    for i in range(aneis):
        a = -math.pi * i / nr if corte else 2 * math.pi * i / nr
        ca, sa = math.cos(a), math.sin(a)
        linha = []
        for j, (r, h) in enumerate(perfil):
            if r < 1e-9:
                if j not in eixo:
                    eixo[j] = bm.verts.new((0.0, 0.0, h))
                linha.append(eixo[j])
            else:
                linha.append(bm.verts.new((-r * sa, r * ca, h)))
        grade.append(linha)

    def unico(vs):
        out = []
        for v in vs:
            if not out or out[-1] is not v:
                out.append(v)
        if len(out) > 1 and out[0] is out[-1]:
            out.pop()
        return out

    segs = nr if corte else nr
    for i in range(segs):
        i2 = i + 1 if (corte or i + 1 < aneis) else 0
        for j in range(n):
            j2 = (j + 1) % n
            vs = unico([grade[i][j], grade[i][j2], grade[i2][j2], grade[i2][j]])
            if len(vs) >= 3:
                try:
                    bm.faces.new(vs)
                except ValueError:
                    pass
    if corte:
        try:
            bm.faces.new(unico(grade[0]))
            bm.faces.new(unico(grade[-1][::-1]))
        except ValueError:
            pass
    if xform is not None:
        bmesh.ops.transform(bm, matrix=xform, verts=bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _acabar_bm(bm, angulo=32.0):
    """Faces suaves + arestas vivas acima do ângulo (normais cortadas)."""
    for f in bm.faces:
        f.smooth = True
    lim = math.radians(angulo)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            try:
                e.smooth = e.calc_face_angle() < lim
            except ValueError:
                pass
        else:
            e.smooth = False


def _marcar_cortes(bm, idx=1):
    for f in bm.faces:
        if all(abs(v.co.x) < 1e-6 for v in f.verts) and abs(f.normal.x) > 0.9:
            f.material_index = idx


class _Ctx:
    """Estado da construção (raiz, modo, materiais)."""

    def __init__(self, raiz, corte):
        self.raiz = raiz
        self.corte = corte
        self.mat = {}
        self.partes = {}

    def objeto(self, nome, bm, mats, pai=None, bevel=0.0004, sombra=True, loc=(0, 0, 0), marcar=True,
               angulo=32.0):
        if marcar and self.corte:
            _marcar_cortes(bm, 1 if len(mats) > 1 else 0)
        _acabar_bm(bm, angulo)
        me = bpy.data.meshes.new(f"{self.raiz.name}.{nome}")
        bm.to_mesh(me)
        bm.free()
        for m in mats:
            me.materials.append(m)
        o = bpy.data.objects.new(f"{self.raiz.name}.{nome}", me)
        bpy.context.collection.objects.link(o)
        o.parent = pai or self.raiz
        o.location = loc
        o["peca"] = nome
        if bevel:
            mb = o.modifiers.new("bevel", "BEVEL")
            mb.width = bevel
            mb.segments = 2
            mb.limit_method = "ANGLE"
            mb.angle_limit = math.radians(40)
        if not sombra:
            try:
                o.visible_shadow = False
            except Exception:
                pass
        self.partes[nome] = o
        return o

    def solido(self, nome, perfil, mats, corte=None, passos=64, xform=None, **kw):
        corte = self.corte if corte is None else corte
        bm = _revolucao(perfil, corte, passos, xform)
        antigo = self.corte
        self.corte = corte
        try:
            return self.objeto(nome, bm, mats, **kw)
        finally:
            self.corte = antigo


def _bm_cilindro(bm, centro, eixo, raio, largo, seg=14):
    eixo = Vector(eixo).normalized()
    q = Vector((0, 0, 1)).rotation_difference(eixo)
    m = Matrix.Translation(centro) @ q.to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=raio, radius2=raio,
                          depth=largo, matrix=m)


def _bm_caixa(bm, tam, xform):
    bmesh.ops.create_cube(bm, size=1.0, matrix=xform @ Matrix.Diagonal((*tam, 1.0)))


def _bool_dif(o, bm_cortador, nome="cortador"):
    me = bpy.data.meshes.new(nome)
    bm_cortador.to_mesh(me)
    bm_cortador.free()
    cut = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(cut)
    mod = o.modifiers.new("furos", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cut
    with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]):
        bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cut)
    bpy.data.meshes.remove(me)


# ----------------------------------------------------------------- materiais
def _set(b, nome, valor):
    try:
        b.inputs[nome].default_value = valor
    except Exception:
        pass


def _nos(m):
    m.use_nodes = True
    return m.node_tree.nodes, m.node_tree.links


def _blend(m):
    for attr, val in (("surface_render_method", "BLENDED"), ("use_backface_culling", False),
                      ("use_transparency_overlap", True)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass


def _mat_plastico(pre):
    m = bpy.data.materials.new(f"{pre}.plastico_branco")
    n, l = _nos(m)
    b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    ru = n.new("ShaderNodeTexNoise")
    ru.inputs["Scale"].default_value = 38.0
    ru.inputs["Detail"].default_value = 4.0
    l.new(tc.outputs["Object"], ru.inputs["Vector"])
    cor = n.new("ShaderNodeValToRGB")
    cor.color_ramp.elements[0].color = (0.885, 0.895, 0.915, 1)
    cor.color_ramp.elements[1].color = (0.955, 0.960, 0.970, 1)
    l.new(ru.outputs["Fac"], cor.inputs["Fac"])
    l.new(cor.outputs["Color"], b.inputs["Base Color"])
    rg = n.new("ShaderNodeMapRange")
    rg.inputs["To Min"].default_value = 0.13
    rg.inputs["To Max"].default_value = 0.24
    l.new(ru.outputs["Fac"], rg.inputs["Value"])
    l.new(rg.outputs["Result"], b.inputs["Roughness"])
    _set(b, "Coat Weight", 0.35)
    _set(b, "Coat Roughness", 0.06)
    _set(b, "Subsurface Weight", 0.08)
    _set(b, "Subsurface Radius", (0.8, 0.55, 0.45))
    _set(b, "Subsurface Scale", 0.004)
    _set(b, "Specular IOR Level", 0.5)
    return m


def _mat_corte(pre, cor=(0.80, 0.72, 0.50), linha=(0.46, 0.38, 0.22)):
    m = bpy.data.materials.new(f"{pre}.corte_plastico")
    n, l = _nos(m)
    b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    mp = n.new("ShaderNodeMapping")
    l.new(tc.outputs["Object"], mp.inputs["Vector"])
    w = n.new("ShaderNodeTexWave")
    w.wave_type = "BANDS"
    w.bands_direction = "DIAGONAL"
    w.inputs["Scale"].default_value = 260.0
    w.inputs["Distortion"].default_value = 0.0
    l.new(mp.outputs["Vector"], w.inputs["Vector"])
    rp = n.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.46
    rp.color_ramp.elements[0].color = (*linha, 1)
    rp.color_ramp.elements[1].position = 0.54
    rp.color_ramp.elements[1].color = (*cor, 1)
    l.new(w.outputs["Fac"], rp.inputs["Fac"])
    l.new(rp.outputs["Color"], b.inputs["Base Color"])
    _set(b, "Roughness", 0.55)
    return m


def _mat_borracha(pre, cor=(0.14, 0.15, 0.17)):
    m = bpy.data.materials.new(f"{pre}.borracha")
    n, l = _nos(m)
    b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    ru = n.new("ShaderNodeTexNoise")
    ru.inputs["Scale"].default_value = 300.0
    ru.inputs["Detail"].default_value = 6.0
    l.new(tc.outputs["Object"], ru.inputs["Vector"])
    bp = n.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.08
    bp.inputs["Distance"].default_value = 0.0004
    l.new(ru.outputs["Fac"], bp.inputs["Height"])
    l.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = 0.88
    _set(b, "Specular IOR Level", 0.25)
    return m


def _mat_metal(pre, nome, cor, rug=(0.18, 0.40), aniso=0.45, escala=140.0):
    m = bpy.data.materials.new(f"{pre}.{nome}")
    n, l = _nos(m)
    b = n["Principled BSDF"]
    tc = n.new("ShaderNodeTexCoord")
    ru = n.new("ShaderNodeTexNoise")
    ru.inputs["Scale"].default_value = escala
    ru.inputs["Detail"].default_value = 5.0
    l.new(tc.outputs["Object"], ru.inputs["Vector"])
    rg = n.new("ShaderNodeMapRange")
    rg.inputs["To Min"].default_value = rug[0]
    rg.inputs["To Max"].default_value = rug[1]
    l.new(ru.outputs["Fac"], rg.inputs["Value"])
    l.new(rg.outputs["Result"], b.inputs["Roughness"])
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Metallic"].default_value = 1.0
    _set(b, "Anisotropic", aniso)
    _set(b, "Anisotropic Rotation", 0.25)
    return m


def _mat_simples(pre, nome, cor, rug=0.4, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(f"{pre}.{nome}")
    n, l = _nos(m)
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rug
    b.inputs["Metallic"].default_value = metal
    _set(b, "Coat Weight", coat)
    return m


def _valor(n, nome, v=0.0):
    nd = n.new("ShaderNodeValue")
    nd.name = nome
    nd.label = nome
    nd.outputs[0].default_value = v
    return nd


def _mat_agua(pre, nome, eixo, sinal, y0=0.0):
    """Água translúcida com recorte por plano (nível). eixo 'Z' -> visível onde z <= nivel; 'Y' -> y >= nivel."""
    m = bpy.data.materials.new(f"{pre}.{nome}")
    n, l = _nos(m)
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.22, 0.52, 0.95, 1)
    b.inputs["Roughness"].default_value = 0.03
    _set(b, "Specular IOR Level", 0.6)
    _set(b, "IOR", 1.33)
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Object"], sep.inputs["Vector"])
    nivel = _valor(n, "nivel", 1.0 if sinal > 0 else -1.0)
    alvo = sep.outputs[eixo]
    cmp = n.new("ShaderNodeMath")
    cmp.operation = "LESS_THAN" if sinal > 0 else "GREATER_THAN"
    l.new(alvo, cmp.inputs[0])
    l.new(nivel.outputs[0], cmp.inputs[1])
    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = 0.34
    l.new(cmp.outputs[0], mul.inputs[0])
    l.new(mul.outputs[0], b.inputs["Alpha"])
    _blend(m)
    return m


def _mat_termica(pre, nome, com_u=True):
    """Faixa térmica âmbar: Value nodes 'v', 'int', 'avanco', 'banda'. Alpha = v*int*janela(u)*suavidade."""
    m = bpy.data.materials.new(f"{pre}.{nome}")
    n, l = _nos(m)
    for x in list(n):
        if x.type != "OUTPUT_MATERIAL":
            n.remove(x)
    saida = n["Material Output"]
    v = _valor(n, "v", 0.0)
    it = _valor(n, "int", 1.0)
    av = _valor(n, "avanco", 2.0)
    bd = _valor(n, "banda", 10.0)
    if com_u:
        at = n.new("ShaderNodeAttribute")
        at.attribute_name = "u"
        u = at.outputs["Fac"]
        # frente: clamp((avanco - u)/0.12)
        s1 = n.new("ShaderNodeMath"); s1.operation = "SUBTRACT"
        l.new(av.outputs[0], s1.inputs[0]); l.new(u, s1.inputs[1])
        d1 = n.new("ShaderNodeMath"); d1.operation = "DIVIDE"; d1.use_clamp = True
        d1.inputs[1].default_value = 0.12
        l.new(s1.outputs[0], d1.inputs[0])
        # cauda: clamp((u - (avanco - banda))/0.12)
        s2 = n.new("ShaderNodeMath"); s2.operation = "SUBTRACT"
        l.new(av.outputs[0], s2.inputs[0]); l.new(bd.outputs[0], s2.inputs[1])
        s3 = n.new("ShaderNodeMath"); s3.operation = "SUBTRACT"
        l.new(u, s3.inputs[0]); l.new(s2.outputs[0], s3.inputs[1])
        d2 = n.new("ShaderNodeMath"); d2.operation = "DIVIDE"; d2.use_clamp = True
        d2.inputs[1].default_value = 0.12
        l.new(s3.outputs[0], d2.inputs[0])
        jan = n.new("ShaderNodeMath"); jan.operation = "MULTIPLY"
        l.new(d1.outputs[0], jan.inputs[0]); l.new(d2.outputs[0], jan.inputs[1])
        base = jan.outputs[0]
    else:
        base = None
    lw = n.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    sf = n.new("ShaderNodeMath"); sf.operation = "MULTIPLY_ADD"
    sf.inputs[1].default_value = -0.85
    sf.inputs[2].default_value = 1.0
    l.new(lw.outputs["Fresnel"], sf.inputs[0])
    a1 = n.new("ShaderNodeMath"); a1.operation = "MULTIPLY"
    l.new(v.outputs[0], a1.inputs[0]); l.new(it.outputs[0], a1.inputs[1])
    a2 = n.new("ShaderNodeMath"); a2.operation = "MULTIPLY"
    l.new(a1.outputs[0], a2.inputs[0]); l.new(sf.outputs[0], a2.inputs[1])
    if base is not None:
        a3 = n.new("ShaderNodeMath"); a3.operation = "MULTIPLY"
        l.new(a2.outputs[0], a3.inputs[0]); l.new(base, a3.inputs[1])
        a2 = a3
    a4 = n.new("ShaderNodeMath"); a4.operation = "MULTIPLY"; a4.use_clamp = True
    a4.inputs[1].default_value = 0.62
    l.new(a2.outputs[0], a4.inputs[0])
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*AMBAR, 1)
    ce = n.new("ShaderNodeMath"); ce.operation = "MULTIPLY"
    ce.inputs[1].default_value = 1.6
    l.new(it.outputs[0], ce.inputs[0])
    l.new(ce.outputs[0], em.inputs["Strength"])
    tr = n.new("ShaderNodeBsdfTransparent")
    mx = n.new("ShaderNodeMixShader")
    l.new(a4.outputs[0], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(em.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], saida.inputs["Surface"])
    _blend(m)
    return m


def _mat_fluxo(pre, nome, comete=True, ncom=8.0):
    """Linhas de corrente: cometas (cabeça brilhante, cauda que some) correndo no sentido de u crescente."""
    m = bpy.data.materials.new(f"{pre}.{nome}")
    n, l = _nos(m)
    for x in list(n):
        if x.type != "OUTPUT_MATERIAL":
            n.remove(x)
    saida = n["Material Output"]
    vis = _valor(n, "vis", 0.0)
    t = _valor(n, "tempo", 0.0)
    lw = n.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    sf = n.new("ShaderNodeMath"); sf.operation = "MULTIPLY_ADD"
    sf.inputs[1].default_value = -0.8
    sf.inputs[2].default_value = 1.0
    l.new(lw.outputs["Fresnel"], sf.inputs[0])
    if comete:
        at = n.new("ShaderNodeAttribute")
        at.attribute_name = "u"
        mu = n.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
        mu.inputs[1].default_value = ncom
        l.new(at.outputs["Fac"], mu.inputs[0])
        sb = n.new("ShaderNodeMath"); sb.operation = "SUBTRACT"
        l.new(mu.outputs[0], sb.inputs[0]); l.new(t.outputs[0], sb.inputs[1])
        fr = n.new("ShaderNodeMath"); fr.operation = "FRACT"
        l.new(sb.outputs[0], fr.inputs[0])
        pw = n.new("ShaderNodeMath"); pw.operation = "POWER"
        pw.inputs[1].default_value = 3.5
        l.new(fr.outputs[0], pw.inputs[0])
        pa = n.new("ShaderNodeMath"); pa.operation = "MULTIPLY_ADD"
        pa.inputs[1].default_value = 0.85
        pa.inputs[2].default_value = 0.10
        l.new(pw.outputs[0], pa.inputs[0])
        forma = pa.outputs[0]
    else:
        forma = None
    a1 = n.new("ShaderNodeMath"); a1.operation = "MULTIPLY"
    l.new(vis.outputs[0], a1.inputs[0]); l.new(sf.outputs[0], a1.inputs[1])
    if forma is not None:
        a2 = n.new("ShaderNodeMath"); a2.operation = "MULTIPLY"
        l.new(a1.outputs[0], a2.inputs[0]); l.new(forma, a2.inputs[1])
        a1 = a2
    a3 = n.new("ShaderNodeMath"); a3.operation = "MULTIPLY"; a3.use_clamp = True
    a3.inputs[1].default_value = 0.9
    l.new(a1.outputs[0], a3.inputs[0])
    em = n.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.45, 0.80, 1.0, 1)
    em.inputs["Strength"].default_value = 2.2
    tr = n.new("ShaderNodeBsdfTransparent")
    mx = n.new("ShaderNodeMixShader")
    l.new(a3.outputs[0], mx.inputs[0])
    l.new(tr.outputs[0], mx.inputs[1])
    l.new(em.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], saida.inputs["Surface"])
    _blend(m)
    try:
        d = t.outputs[0].driver_add("default_value")
        d.driver.type = "SCRIPTED"
        var = d.driver.variables.new()
        var.name = "vel"
        var.type = "SINGLE_PROP"
        var.targets[0].id_type = "MATERIAL"
        var.targets[0].id = m
        var.targets[0].data_path = '["vel"]'
        d.driver.expression = "frame/24*vel"
        m["vel"] = 1.0
    except Exception:
        pass
    return m


# ----------------------------------------------------------------- tubos / caminhos
def _catmull(pts, por_seg=10):
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(por_seg):
            t = k / por_seg
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(pts[-1])
    return out


def _tubo(bm, pts, raio, seg=8, com_u=False, raio_fn=None, tampas=True, pt_u=None):
    """Tubo ao longo da polilinha (transporte paralelo). com_u grava o atributo 'u' (0..1 ao longo)."""
    n = len(pts)
    comp = [0.0]
    for i in range(1, n):
        comp.append(comp[-1] + (pts[i] - pts[i - 1]).length)
    total = comp[-1] or 1.0
    lay = bm.verts.layers.float.get("u") or bm.verts.layers.float.new("u") if com_u else None
    tan = []
    for i in range(n):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n - 1)]
        tan.append((b - a).normalized())
    ref = Vector((0, 0, 1)) if abs(tan[0].z) < 0.9 else Vector((1, 0, 0))
    nrm = tan[0].cross(ref).normalized()
    aneis = []
    for i in range(n):
        t = tan[i]
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bn = t.cross(nrm)
        r = raio_fn(comp[i] / total) if raio_fn else raio
        anel = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            p = pts[i] + (nrm * math.cos(a) + bn * math.sin(a)) * r
            v = bm.verts.new(p)
            if lay is not None:
                v[lay] = comp[i] / total if pt_u is None else pt_u[i]
            anel.append(v)
        aneis.append(anel)
    for i in range(n - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            try:
                bm.faces.new((aneis[i][k], aneis[i][k2], aneis[i + 1][k2], aneis[i + 1][k]))
            except ValueError:
                pass
    if tampas:
        try:
            bm.faces.new(aneis[0][::-1])
            bm.faces.new(aneis[-1])
        except ValueError:
            pass
    return comp, total


# ----------------------------------------------------------------- furos e rotas
def _furos_locais():
    saida = []
    for r, n in ANEIS:
        for k in range(n):
            ph = math.pi / 2 + 2 * math.pi * k / n
            x, y = r * math.cos(ph), r * math.sin(ph)
            z = z_placa_baixo(r)
            dr = 2 * PLACA_K * r
            d = Vector((dr * math.cos(ph), dr * math.sin(ph), -1.0)).normalized()
            saida.append((Vector((x, y, z)), d))
    return saida


def _rotas():
    """Cinco linhas de corrente: niple -> sob o diafragma -> ao redor da bobina -> furos."""
    xc, yc = BOBINA_C
    furos = [p for p, _d in _furos_locais() if math.hypot(p.x - xc, p.y - yc) > 0.016 and p.x > 0.004]
    ref = Vector((xc + 0.34 * 0.019, yc - 0.94 * 0.019, 0))
    furos.sort(key=lambda p: (Vector((p.x, p.y, 0)) - ref).length)
    alvos = sorted(furos[:5], key=lambda p: p.x)
    entradas = [(0.0016, 0.0036), (0.0036, 0.0), (0.0016, -0.0036), (0.0044, 0.0022), (0.0044, -0.0022)]
    ordem = [0, 3, 1, 4, 2]  # linha i (por x de entrada crescente em x_mid) -> furo
    rotas = []
    mid = [0.012, 0.020, 0.029, 0.039, 0.048]
    ent_ord = sorted(range(5), key=lambda i: entradas[i][0] + 0.001 * entradas[i][1])
    for rank, i in enumerate(ent_ord):
        xin, dz = entradas[i]
        zin = Z_ENTRADA + dz
        xm = mid[rank]
        rc = 0.0172 + 0.0014 * rank
        za = -0.0225 - 0.0016 * rank
        zb = -0.0500 - 0.0012 * rank
        K = [Vector((xin, Y_PONTA + 0.012, zin)), Vector((xin, Y_PONTA, zin)), Vector((xin, 0.1050, zin)),
             Vector((xin + (xm - xin) * 0.4, 0.0700, -0.0075 + dz * 0.4)),
             Vector((xin + (xm - xin) * 0.8, 0.0300, -0.0040)),
             Vector((xm * 0.55 + xc * 0.45, 0.0020, -0.0105 - 0.001 * rank))]
        i_hel = len(K)
        for t in [j / 6 for j in range(7)]:
            ph = math.radians(90 + 8 * rank) + math.radians(205) * t
            K.append(Vector((xc + rc * math.cos(ph), yc + rc * math.sin(ph), za + (zb - za) * t)))
        f = alvos[rank]
        K.append(Vector((f.x, f.y, z_placa_cima(math.hypot(f.x, f.y)) + 0.0045)))
        K.append(Vector((f.x, f.y, f.z - 0.004)))
        P = _catmull(K, 9)
        rotas.append((P, i_hel * 9))
    return rotas


# ----------------------------------------------------------------- construção
def posicao_raiz_para_montagem(montagem=MONTAGEM_MUNDO, rot=(0, 0, 0), escala=1.0):
    """Posição da raiz para que a ponta do niple (entrada) caia em `montagem` (mundo)."""
    m = Euler(rot).to_matrix() @ Matrix.Diagonal((escala, escala, escala))
    return Vector(montagem) - m @ MONTAGEM_LOCAL


def construir_chuveiro_compacto(local=(0, 0, 0), modo="externo", rot=(0, 0, 0), escala=1.0, montagem=None,
                                azimute_seletor=24.0, passos=64, nome="ChuveiroCompacto"):
    """Constrói o chuveiro e devolve a raiz (empty). modo = "externo" | "corte".
    montagem=(x,y,z): posiciona a raiz de modo que a ponta do niple fique nesse ponto do mundo."""
    corte = modo == "corte"
    raiz = bpy.data.objects.new(nome, None)
    raiz.empty_display_type = "PLAIN_AXES"
    raiz.empty_display_size = 0.02
    bpy.context.collection.objects.link(raiz)
    raiz["modo"] = modo
    raiz["seletor"] = "verao"
    cx = _Ctx(raiz, corte)
    pre = raiz.name

    mp = _mat_plastico(pre)
    mc = _mat_corte(pre)
    mb = _mat_borracha(pre)
    mbc = _mat_borracha(pre + ".c", (0.34, 0.35, 0.37))
    mbc.name = f"{pre}.borracha_corte"
    mpl = [mp, mc]
    mpr = _mat_simples(pre, "plastico_cinza", (0.70, 0.72, 0.76), 0.35, coat=0.2)
    mcer = _mat_simples(pre, "porcelana", (0.92, 0.89, 0.82), 0.22, coat=0.4)
    mnylon = _mat_simples(pre, "nylon", (0.86, 0.82, 0.70), 0.45)
    mprata = _mat_metal(pre, "prata", (0.86, 0.87, 0.89), (0.12, 0.30), 0.5)
    mlat = _mat_metal(pre, "latao", (0.83, 0.62, 0.26), (0.20, 0.42), 0.5)
    maco = _mat_metal(pre, "niquel_cromo", (0.50, 0.51, 0.53), (0.28, 0.50), 0.2, 240.0)
    mlatc = _mat_metal(pre, "latao_corte", (0.88, 0.70, 0.36), (0.30, 0.45), 0.0)
    mprc = _mat_metal(pre, "prata_corte", (0.90, 0.91, 0.92), (0.30, 0.45), 0.0)

    # --- carcaça inferior, tampa, divisória, placa perfurada, niple
    inf_o = _fatia_z(_EXT, -0.0625, Z_SPLIT)
    inf_i = _fatia_z(_INT, _INT[0][1], Z_SPLIT)
    perf_inf = inf_o + inf_i[::-1]
    cx.solido("carcaca", perf_inf, mpl, passos=passos, bevel=0.0006)
    cap_o = _fatia_z(_EXT, Z_SPLIT, 0.07)
    cap_i = _fatia_z(_INT, Z_SPLIT, 0.07)
    perf_cap = cap_o + cap_i[::-1]
    cx.solido("tampa", perf_cap, mpl, passos=passos, bevel=0.0006)

    # furo de entrada na carcaça (boreal do niple)
    bmf = bmesh.new()
    _bm_cilindro(bmf, (0, 0.0955, Z_ENTRADA), (0, 1, 0), 0.0066, 0.030, 20)
    _bool_dif(cx.partes["carcaca"], bmf)
    if corte:
        _marcar_cortes_obj(cx.partes["carcaca"], 1)

    xr = Matrix.Translation((0, 0, Z_ENTRADA)) @ Matrix.Rotation(math.radians(-90), 4, "X")
    nip = [(0.0066, 0.0900), (0.0160, 0.0900), (0.0160, 0.0955), (0.0112, 0.1000), (0.0112, 0.1010),
           (0.0142, 0.1010), (0.0142, 0.1150), (0.0104, 0.1150), (0.0104, Y_PONTA), (0.0066, Y_PONTA)]
    cx.solido("niple", nip, mpl, passos=passos, xform=xr, bevel=0.0005)
    rosca = [(0.0104, 0.1190 + 0.0030 * k) for k in range(0)]  # reservado

    # placa perfurada (espalhador)
    pb = [(r, z_placa_baixo(r)) for r in [R_PLACA * k / 18 for k in range(19)]]
    pc = [(r, z_placa_cima(r)) for r in [R_PLACA * k / 18 for k in range(18, -1, -1)]]
    cx.solido("espalhador", pb + pc, mpl, passos=passos, bevel=0.0004)
    bmh = bmesh.new()
    for p, d in _furos_locais():
        meio = p + d * (-PLACA_ESP * 0.5)
        _bm_cilindro(bmh, meio, d, FURO_R, 0.016, 14)
    _bool_dif(cx.partes["espalhador"], bmh)
    if corte:
        _marcar_cortes_obj(cx.partes["espalhador"], 1)

    # --- seletor verão/inverno (por fora)
    _seletor_build(cx, mp, mpr, azimute_seletor)

    if corte:
        _interior(cx, mpl, mp, mb, mbc, mcer, mnylon, mprata, mlat, maco, mlatc, mprc, passos)

    # raiz
    raiz.rotation_euler = rot
    raiz.scale = (escala,) * 3
    raiz.location = posicao_raiz_para_montagem(montagem, rot, escala) if montagem is not None else local
    bpy.context.view_layer.update()
    _estado_inicial(raiz)
    return raiz


def _marcar_cortes_obj(o, idx):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.faces.ensure_lookup_table()
    for f in bm.faces:
        if all(abs(v.co.x) < 1e-6 for v in f.verts) and abs(f.normal.x) > 0.9:
            f.material_index = idx
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


def _empty(cx, nome, loc=(0, 0, 0), rot=(0, 0, 0), pai=None):
    e = bpy.data.objects.new(f"{cx.raiz.name}.{nome}", None)
    e.empty_display_type = "PLAIN_AXES"
    e.empty_display_size = 0.006
    bpy.context.collection.objects.link(e)
    e.parent = pai or cx.raiz
    e.location = loc
    e.rotation_euler = rot
    e["peca"] = nome
    cx.partes[nome] = e
    return e


def _seletor_build(cx, mp, mpr, az):
    phi = math.radians(az)
    n = Vector((math.sin(phi), -math.cos(phi), 0.0))
    zk = -0.022
    R = r_ext(zk)
    P0 = Vector((n.x * R, n.y * R, zk))
    q = n.to_track_quat("Z", "Y")
    piv = _empty(cx, "seletor_base", P0, (0, 0, 0))
    piv.rotation_mode = "QUATERNION"
    piv.rotation_quaternion = q
    mcinza = _mat_simples(cx.raiz.name, "seletor_escudo", (0.74, 0.77, 0.82), 0.32, coat=0.3)
    mknob = _mat_simples(cx.raiz.name, "seletor_botao", (0.93, 0.94, 0.96), 0.22, coat=0.5)
    mlev = _mat_simples(cx.raiz.name, "seletor_alavanca", (0.08, 0.10, 0.15), 0.35, coat=0.2)
    msol = _mat_simples(cx.raiz.name, "simbolo_sol", (1.0, 0.72, 0.08), 0.4)
    mneve = _mat_simples(cx.raiz.name, "simbolo_neve", (0.35, 0.68, 1.0), 0.4)
    # escudo
    cx.solido("seletor_escudo", _cil_perfil(0.0205, -0.0045, 0.0030), [mcinza], corte=False, passos=48, pai=piv,
              bevel=0.0007, marcar=False)
    # símbolos (sol à esquerda de quem olha, neve à direita)
    ang = math.radians(42)
    rr = 0.0148
    for nome, sgn, mat in (("simbolo_sol", -1, msol), ("simbolo_neve", 1, mneve)):
        bm = bmesh.new()
        cxy = Vector((sgn * rr * math.sin(ang), rr * math.cos(ang), 0.0030))
        if sgn < 0:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.0026, radius2=0.0026, depth=0.0008,
                                  matrix=Matrix.Translation(cxy + Vector((0, 0, 0.0004))))
            for k in range(8):
                a = 2 * math.pi * k / 8
                m = (Matrix.Translation(cxy + Vector((0.0042 * math.cos(a), 0.0042 * math.sin(a), 0.0004)))
                     @ Matrix.Rotation(a, 4, "Z"))
                _bm_caixa(bm, (0.0030, 0.0008, 0.0008), m)
        else:
            for k in range(3):
                a = math.pi * k / 3
                m = Matrix.Translation(cxy + Vector((0, 0, 0.0004))) @ Matrix.Rotation(a, 4, "Z")
                _bm_caixa(bm, (0.0082, 0.0008, 0.0008), m)
                for s in (-1, 1):
                    m2 = (Matrix.Translation(cxy + Vector((s * 0.0024 * math.cos(a), s * 0.0024 * math.sin(a),
                                                           0.0004))) @ Matrix.Rotation(a + math.radians(60), 4, "Z"))
                    _bm_caixa(bm, (0.0030, 0.0006, 0.0006), m2)
        cx.objeto(nome, bm, [mat], pai=piv, bevel=0.0001, marcar=False, angulo=60.0)
    # botão giratório
    giro = _empty(cx, "seletor_giro", (0, 0, 0.0030), (0, 0, math.radians(ANG_SELETOR["verao"])), pai=piv)
    cx.solido("seletor_botao", _cil_perfil(0.0108, 0.0, 0.0072), [mknob], corte=False, passos=40, pai=giro,
              bevel=0.0009, marcar=False)
    bm = bmesh.new()
    _bm_caixa(bm, (0.0058, 0.0172, 0.0034), Matrix.Translation((0, 0.0066, 0.0089)))
    cx.objeto("seletor_alavanca", bm, [mlev], pai=giro, bevel=0.0008, marcar=False, angulo=50.0)


def _interior(cx, mpl, mp, mb, mbc, mcer, mnylon, mprata, mlat, maco, mlatc, mprc, passos):
    pre = cx.raiz.name
    # divisória com ranhura que prende a borda da membrana
    r0, ro = R_MEMB, 0.0945
    perf = [(r0, Z_TETO_CAMARA), (ro, Z_TETO_CAMARA), (ro, Z_SPLIT), (r0, Z_SPLIT), (r0, Z_ANEL2),
            (0.0555, Z_ANEL2), (0.0555, Z_ANEL), (r0, Z_ANEL)]
    cx.solido("aro_diafragma", perf, mpl, passos=passos, bevel=0.0004)

    # membrana (borda presa, centro deforma por shape key)
    amostras = [R_MEMB * k / 16 for k in range(17)]
    inf = [(r, Z_E - DISH * w_membrana(r) - TH_M / 2) for r in amostras]
    sup = [(r, Z_E - DISH * w_membrana(r) + TH_M / 2) for r in amostras]
    bead = [(0.0535, 0.0044), (0.0545, 0.0054), (0.0545, 0.0066), (0.0535, 0.0076), (R_MEMB, 0.0076)]
    perfil = [inf[0]] + inf[1:] + [(R_MEMB, 0.0044)] + bead[:] + [sup[-1]] + sup[-2::-1]
    # perfil: centro-baixo ... borda-baixo, bead, borda-cima ... centro-cima
    perfil = [(r, z) for (r, z) in inf] + bead + [(r, z) for (r, z) in sup[::-1][0:]]
    m = cx.solido("membrana", perfil, [mb, mbc], passos=passos, bevel=0.0002)
    _shape_key(m, 0.0, None)

    # água da câmara (inclui o "bolsão" sob a membrana, que acompanha o shape key)
    topo = []
    rr = R_PLACA - 0.0004
    base = [(r, z_placa_cima(r) + 0.0001) for r in [rr * k / 20 for k in range(21)]]
    parede = [(r_int(z) - 0.0005, z) for z in [z_placa_cima(rr) + 0.0003 + (0.0 - z_placa_cima(rr) - 0.0003) * k / 14
                                               for k in range(15)]]
    sob = [(r, Z_E - DISH * w_membrana(r) - TH_M / 2 - 0.00015) for r in amostras[::-1]]
    agua_perfil = base + parede + [(R_MEMB, 0.0 + 0.0), (R_MEMB, Z_ANEL - 0.00015)] + sob[1:]
    mag_c = _mat_agua(pre, "agua_camara", "Z", +1)
    ac = cx.solido("agua_camara", agua_perfil, [mag_c], passos=passos, bevel=0.0, sombra=False, marcar=False)
    _shape_key(ac, 0.0, 0.0002)
    # água no niple
    xr = Matrix.Translation((0, 0, Z_ENTRADA)) @ Matrix.Rotation(math.radians(-90), 4, "X")
    mag_e = _mat_agua(pre, "agua_entrada", "Y", -1)
    cx.solido("agua_entrada", _cil_perfil(0.0063, 0.0860, Y_PONTA - 0.0005), [mag_e], passos=passos, xform=xr,
              bevel=0.0, sombra=False, marcar=False)

    # mecanismo: sapata + haste + contato móvel (sobem juntos)
    mec = _empty(cx, "mecanismo", (0, 0, 0))
    z_top_c = Z_E - DISH + TH_M / 2
    cx.solido("sapata", _cil_perfil(0.0115, z_top_c, z_top_c + 0.0022), [mnylon, mnylon], passos=passos, pai=mec,
              bevel=0.0004)
    cx.solido("haste", _cil_perfil(0.0033, z_top_c + 0.0022, z_top_c + 0.0267), [mnylon, mnylon], passos=passos,
              pai=mec, bevel=0.0003)
    zc0 = z_top_c + 0.0267
    cx.solido("contato_movel", _cil_perfil(0.0066, zc0, zc0 + 0.0022), [mprata, mprc], passos=passos, pai=mec,
              bevel=0.0007)
    # contato fixo + haste de latão presa na tampa
    zf = zc0 + 0.0022 + D_MEMB
    cx.solido("contato_fixo", _cil_perfil(0.0066, zf, zf + 0.0022), [mlat, mlatc], passos=passos, bevel=0.0007)
    cx.solido("terminal_fixo", _cil_perfil(0.0033, zf + 0.0022, 0.0572), [mlat, mlatc], passos=passos,
              bevel=0.0003)
    # tira de latão do terminal até um parafuso lateral
    bm = bmesh.new()
    _bm_caixa(bm, (0.0070, 0.0460, 0.0028), Matrix.Translation((0, 0.0230 + 0.0, 0.0500)))
    cx.objeto("tira_terminal", bm, [mlat], bevel=0.0004, marcar=False, angulo=50.0)
    cx.solido("parafuso_terminal", _cil_perfil(0.0050, 0.0486, 0.0526), [mlat, mlatc], corte=False, passos=24,
              xform=Matrix.Translation((0, 0.0400, 0)), bevel=0.0005, marcar=False)

    # suporte cerâmico + resistência
    xc, yc = BOBINA_C
    zb_ped = z_placa_cima(math.hypot(xc, yc)) - 0.0004
    cx.solido("pedestal", _cil_perfil(0.0105, zb_ped, zb_ped + 0.0050), [mcer], corte=False, passos=40,
              xform=Matrix.Translation((xc, yc, 0)), bevel=0.0007, marcar=False)
    cx.solido("suporte_ceramico", _cil_perfil(0.0060, zb_ped + 0.0050, -0.0115), [mcer], corte=False, passos=32,
              xform=Matrix.Translation((xc, yc, 0)), bevel=0.0008, marcar=False)
    n_voltas = 9
    zlo, zhi = Z_BOBINA
    helice = []
    for i in range(n_voltas * 22 + 1):
        t = i / (n_voltas * 22)
        a = 2 * math.pi * n_voltas * t
        helice.append(Vector((xc + BOBINA_R * math.cos(a), yc + BOBINA_R * math.sin(a), zlo + (zhi - zlo) * t)))
    bm = bmesh.new()
    _tubo(bm, helice, FIO_R, seg=8)
    # pernas até os terminais no pedestal
    _tubo(bm, [helice[0], Vector((xc + BOBINA_R + 0.004, yc, zb_ped + 0.0085)),
               Vector((xc + 0.0088, yc, zb_ped + 0.0054))], FIO_R * 1.3, seg=8)
    _tubo(bm, [helice[-1], Vector((xc - BOBINA_R - 0.0035, yc, zhi - 0.004)),
               Vector((xc - 0.0088, yc, zb_ped + 0.0054))], FIO_R * 1.3, seg=8)
    cx.objeto("resistencia", bm, [maco], bevel=0.0, marcar=False, angulo=60.0)
    bm = bmesh.new()
    for sx in (+1, -1):
        _bm_cilindro(bm, (xc + sx * 0.0088, yc, zb_ped + 0.0050 + 0.0006), (0, 0, 1), 0.0022, 0.0030, 12)
    cx.objeto("terminais_bobina", bm, [mlat], bevel=0.0003, marcar=False, angulo=50.0)

    _fluxo_e_termica(cx)


def _shape_key(o, valor, _tol):
    """Cria Basis + 'pressao'. Desloca em z (r < R_MEMB) os vértices da superfície da membrana."""
    o.shape_key_add(name="Basis", from_mix=False)
    k = o.shape_key_add(name="pressao", from_mix=False)
    nome = o.name
    agua = nome.endswith("agua_camara")
    for i, v in enumerate(o.data.vertices):
        r = math.hypot(v.co.x, v.co.y)
        if r >= R_MEMB - 1e-6:
            continue
        if agua and v.co.z < 0.0003:
            continue
        k.data[i].co = Vector((v.co.x, v.co.y, v.co.z + D_MEMB * w_membrana(r)))
    k.value = valor


def _fluxo_e_termica(cx):
    pre = cx.raiz.name
    mf = _mat_fluxo(pre, "fluxo_linhas", True, 8.0)
    ms = _mat_fluxo(pre, "fluxo_seta", False)
    mt = _mat_termica(pre, "termica_fita", True)
    mh = _mat_termica(pre, "termica_bainha", False)
    rotas = _rotas()
    bm = bmesh.new()
    for P, _ih in rotas:
        _tubo(bm, P, 0.00085, seg=6, com_u=True)
    cx.objeto("fluxo_linhas", bm, [mf], bevel=0.0, marcar=False, sombra=False, angulo=70.0)
    # setas pequenas no sentido do fluxo
    bm = bmesh.new()
    for P, ih in rotas:
        for frac in (0.10, 0.34):
            i = int(len(P) * frac)
            t = (P[i + 1] - P[i - 1]).normalized()
            q = Vector((0, 0, 1)).rotation_difference(t)
            bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.0026, radius2=0.0, depth=0.0070,
                                  matrix=Matrix.Translation(P[i]) @ q.to_matrix().to_4x4())
    cx.objeto("fluxo_setas", bm, [ms], bevel=0.0, marcar=False, sombra=False, angulo=70.0)
    # faixas térmicas: do fio até a saída
    bm = bmesh.new()
    for P, ih in rotas:
        sub = P[ih + 10:]
        _tubo(bm, sub, 0.0034, seg=8, com_u=True,
              raio_fn=lambda u: 0.0034 - 0.0012 * u)
    cx.objeto("termica_fita", bm, [mt], bevel=0.0, marcar=False, sombra=False, angulo=70.0)
    # bainha junto ao fio
    xc, yc = BOBINA_C
    bm = bmesh.new()
    perf = [(0.0165, Z_BOBINA[0] - 0.002), (0.0165, Z_BOBINA[1] + 0.003)]
    seg = 28
    zs = [Z_BOBINA[0] - 0.002 + (Z_BOBINA[1] - Z_BOBINA[0] + 0.005) * k / 8 for k in range(9)]
    for z in zs:
        pass
    ring = []
    for z in zs:
        rs = 0.0150 + 0.0012 * math.sin(math.pi * (z - zs[0]) / (zs[-1] - zs[0]))
        ring.append([bm.verts.new((xc + rs * math.cos(2 * math.pi * k / seg), yc + rs * math.sin(2 * math.pi * k / seg), z))
                     for k in range(seg)])
    for i in range(len(ring) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            bm.faces.new((ring[i][k], ring[i][k2], ring[i + 1][k2], ring[i + 1][k]))
    cx.objeto("termica_bainha", bm, [mh], bevel=0.0, marcar=False, sombra=False, angulo=70.0)
    for nome in ("fluxo_linhas", "fluxo_setas", "termica_fita", "termica_bainha"):
        cx.partes[nome]["u_sombra"] = 0


def _estado_inicial(c):
    if c["modo"] == "corte":
        pressao(c, 0.0)
        agua(c, 1.0)
        termica(c, 0.0)
        fluxo(c, 0.0)
    seletor(c, "verao")


# ----------------------------------------------------------------- acesso e keyframes
def peca(c, nome):
    return bpy.data.objects.get(f"{c.name}.{nome}")


def _key(dono, caminho, frame, idx=-1):
    if frame is None:
        return
    try:
        dono.keyframe_insert(caminho, index=idx, frame=frame)
    except Exception:
        pass


def _mat(c, nome):
    for m in bpy.data.materials:
        if m.name == f"{c.name}.{nome}":
            return m
    return None


def _setnode(c, mat_nome, no, valor, frame=None):
    m = _mat(c, mat_nome)
    if m is None:
        return
    nd = m.node_tree.nodes[no]
    nd.outputs[0].default_value = valor
    if frame is not None:
        try:
            nd.outputs[0].keyframe_insert("default_value", frame=frame)
        except Exception:
            try:
                m.node_tree.keyframe_insert(f'nodes["{no}"].outputs[0].default_value', frame=frame)
            except Exception:
                pass


def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def pressao(c, v, frame=None):
    """0 = membrana em repouso (centro para baixo), haste recuada, folga aberta; 1 = centro estufado, haste
    avançada, contatos se tocando."""
    v = _clamp(v)
    for nome in ("membrana", "agua_camara"):
        o = peca(c, nome)
        if o is not None and o.data.shape_keys:
            k = o.data.shape_keys.key_blocks["pressao"]
            k.value = v
            if frame is not None:
                k.keyframe_insert("value", frame=frame)
    mec = peca(c, "mecanismo")
    if mec is not None:
        mec.location.z = D_HASTE * v
        _key(mec, "location", frame, 2)


def agua(c, v, frame=None):
    """Enchimento 0..1: primeiro o niple, depois a câmara (plano de nível no shader)."""
    v = _clamp(v)
    f1 = _clamp(v / 0.3)
    f2 = _clamp((v - 0.25) / 0.75)
    _setnode(c, "agua_entrada", "nivel", Y_PONTA + 0.001 - (Y_PONTA - 0.086 + 0.002) * f1, frame)
    _setnode(c, "agua_camara", "nivel", -0.0760 + (0.0300 + 0.0760) * f2, frame)


def termica(c, v, intensidade=1.0, avanco=None, banda=None, frame=None):
    """Sobreposição térmica âmbar translúcida. v = presença (0..1); intensidade = escala de cor (verão ~0,35,
    inverno 1,0); avanco 0..1.3 = quanto o escoamento já levou o calor pelo caminho (None = regime permanente);
    banda = largura da faixa viajante em u (None = sem cauda)."""
    v = _clamp(v)
    steady = avanco is None
    av = 2.0 if steady else avanco
    bd = 10.0 if (banda is None) else banda
    _setnode(c, "termica_fita", "v", v, frame)
    _setnode(c, "termica_fita", "int", intensidade, frame)
    _setnode(c, "termica_fita", "avanco", av, frame)
    _setnode(c, "termica_fita", "banda", bd, frame)
    bainha = 0.30 * v * (1.0 if steady else (1.0 - 0.45 * _clamp(av)))
    _setnode(c, "termica_bainha", "v", bainha, frame)
    _setnode(c, "termica_bainha", "int", intensidade, frame)


def fluxo(c, v=1.0, frame=None, velocidade=1.0):
    """Linhas de corrente com cometas no sentido entrada -> câmara -> resistência -> espalhador."""
    v = _clamp(v)
    _setnode(c, "fluxo_linhas", "vis", v, frame)
    _setnode(c, "fluxo_seta", "vis", v * 0.7, frame)
    m = _mat(c, "fluxo_linhas")
    if m is not None:
        m["vel"] = velocidade


def seletor(c, modo, frame=None):
    """Gira o botão: modo 'verao' (sol) ou 'inverno' (floco)."""
    g = peca(c, "seletor_giro")
    if g is None:
        return
    g.rotation_euler = (0, 0, math.radians(ANG_SELETOR[modo]))
    c["seletor"] = modo
    _key(g, "rotation_euler", frame, 2)


def furos_espalhador(c):
    """Lista [(posicao_mundo, direcao_mundo)] de cada furo do espalhador (face de baixo, direção do jato)."""
    bpy.context.view_layer.update()
    mw = c.matrix_world
    r3 = mw.to_3x3()
    return [(mw @ p, (r3 @ d).normalized()) for p, d in _furos_locais()]


def montagem_mundo(c):
    """Ponto de montagem (ponta do niple) em coordenadas de mundo para a raiz atual."""
    bpy.context.view_layer.update()
    return c.matrix_world @ MONTAGEM_LOCAL


def dimensoes():
    return {"diametro": 2 * r_ext(-0.0220), "altura": 0.0611 - (-0.0745), "montagem_local": tuple(MONTAGEM_LOCAL)}
