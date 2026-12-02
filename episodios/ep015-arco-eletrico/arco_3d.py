"""EP015 - efeitos do arco eletrico (agente C). Procedural, EEVEE, Blender 5.2.

Padrao do projeto: construir_*() devolve um empty raiz (grupo) e *_estado(grupo, estado, frame=None)
mexe so em escala, posicao, cor, emissao e fator de bisel; com frame= insere keyframe.
Todas as funcoes recebem pontos no mundo (metros ou qualquer unidade: o tamanho dos detalhes
e proporcional ao comprimento p0->p1), entao servem para o micro (folga da tomada) e para o raio.

Funcoes exportadas
  construir_faisca(p0,p1,seed)            faisca_estado(g,estado,frame)
  construir_ponte_metal(p0,p1)            ponte_estado(g,estado,frame)      (vermelho->laranja->amarelo, afina)
  construir_gotas(centro,raio_max)        gotas_estado(g,estado,frame)      (estouro em gotas)
  construir_nuvem_quente(centro,raio)     nuvem_estado(g,estado,frame)      (vapor laranja)
  construir_avalanche(p0,p1,geracoes)     avalanche_estado(g,estado,frame)  (1->2->4->8 + moleculas)
  construir_plasma(p0,p1)                 plasma_estado(g,estado,frame)
  construir_raio(topo,base,seed)          raio_estado(g,lider,retorno,frame,degraus)
                                          raio_animar_lider(g,f_ini,f_fim)  (degraus com pausa)
                                          raio_animar_retorno(g,f_ini,dur)
  construir_streamer(base,altura)         streamer_estado(g,estado,brilho,frame)
  construir_anel_trovao(base,altura)      anel_trovao_estado(g,estado,frame)
  construir_regua_kv(p0,p1,n_mm)          regua_estado(g,estado,frame)
  construir_raios_uv(origem,alvo)         uv_estado(g,estado,frame)
  construir_boliche(origem)               boliche_estado(g,estado,frame)
  preparar_cena(), camera(), testes_base(pasta)  (utilidades de cena e render de teste)
"""

import math
import os
import random
import sys
from math import pi, sin, cos, tau

import bpy
import bmesh
from mathutils import Vector

_REG = {}
_MALHAS = {}


# ----------------------------------------------------------------------------- utilidades
def _V(p):
    return Vector(p)


def _clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _suave(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


def _rampa(x, ini, fim):
    return _suave((x - ini) / max(fim - ini, 1e-6))


def _set(idb, attr, valor, frame=None):
    setattr(idb, attr, valor)
    if frame is not None:
        idb.keyframe_insert(attr, frame=frame)


def _vis(obj, s, frame=None):
    """Mostra/esconde um objeto escalando a escala-base guardada em obj['esc0']."""
    e = obj["esc0"]
    obj.scale = (e[0] * s, e[1] * s, e[2] * s)
    if frame is not None:
        obj.keyframe_insert("scale", frame=frame)


def _mat_em(nome, cor, forca, alpha=1.0):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nos = m.node_tree.nodes
    nos.clear()
    em = nos.new("ShaderNodeEmission")
    em.name = "EM"
    em.inputs["Color"].default_value = (*cor, 1)
    em.inputs["Strength"].default_value = forca
    saida = nos.new("ShaderNodeOutputMaterial")
    if alpha < 1.0:
        tr = nos.new("ShaderNodeBsdfTransparent")
        mix = nos.new("ShaderNodeMixShader")
        mix.name = "MIX"
        mix.inputs["Fac"].default_value = alpha
        m.node_tree.links.new(tr.outputs[0], mix.inputs[1])
        m.node_tree.links.new(em.outputs[0], mix.inputs[2])
        m.node_tree.links.new(mix.outputs[0], saida.inputs["Surface"])
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    else:
        m.node_tree.links.new(em.outputs[0], saida.inputs["Surface"])
    m.diffuse_color = (*cor, 1)
    return m


def _forca(m, v, frame=None):
    i = m.node_tree.nodes["EM"].inputs["Strength"]
    i.default_value = v
    if frame is not None:
        i.keyframe_insert("default_value", frame=frame)


def _cor_em(m, cor, frame=None):
    i = m.node_tree.nodes["EM"].inputs["Color"]
    i.default_value = (*cor, 1)
    if frame is not None:
        i.keyframe_insert("default_value", frame=frame)


def _alpha_m(m, v, frame=None):
    i = m.node_tree.nodes["MIX"].inputs["Fac"]
    i.default_value = v
    if frame is not None:
        i.keyframe_insert("default_value", frame=frame)


def _mat_pbr(nome, cor, rug=0.5, metal=0.0, em=None, forca=0.0):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rug
    b.inputs["Metallic"].default_value = metal
    if em is not None:
        b.inputs["Emission Color"].default_value = (*em, 1)
        b.inputs["Emission Strength"].default_value = forca
    m.diffuse_color = (*cor, 1)
    return m


def _colecao():
    return bpy.context.scene.collection


def _grupo(nome, centro=(0, 0, 0), pai=None):
    o = bpy.data.objects.new(nome, None)
    _colecao().objects.link(o)
    o.location = centro
    o.parent = pai
    return o


def _malha(chave, fabrica):
    if chave not in _MALHAS or _MALHAS[chave].name not in bpy.data.meshes:
        _MALHAS[chave] = fabrica()
    return _MALHAS[chave]


def _suavizar(me):
    for p in me.polygons:
        p.use_smooth = True


def _m_esfera():
    me = bpy.data.meshes.new("u_esfera")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    _suavizar(me)
    return me


def _m_cilindro():  # raio 1, z de 0 a 1 (pivo na base)
    me = bpy.data.meshes.new("u_cil")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=1.0, radius2=1.0, depth=1.0)
    for v in bm.verts:
        v.co.z += 0.5
    bm.to_mesh(me)
    bm.free()
    _suavizar(me)
    return me


def _m_cone():
    me = bpy.data.meshes.new("u_cone")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=1.0, radius2=0.0, depth=1.0)
    for v in bm.verts:
        v.co.z += 0.5
    bm.to_mesh(me)
    bm.free()
    _suavizar(me)
    return me


def _m_anel():
    me = bpy.data.meshes.new("u_anel")
    bm = bmesh.new()
    seg, sm, R, r = 56, 8, 1.0, 0.03
    aneis = []
    for i in range(seg):
        a = tau * i / seg
        c = Vector((cos(a), sin(a), 0))
        anel = []
        for j in range(sm):
            b = tau * j / sm
            p = c * (R + r * cos(b)) + Vector((0, 0, r * sin(b)))
            anel.append(bm.verts.new(p))
        aneis.append(anel)
    for i in range(seg):
        for j in range(sm):
            bm.faces.new((aneis[i][j], aneis[(i + 1) % seg][j], aneis[(i + 1) % seg][(j + 1) % sm], aneis[i][(j + 1) % sm]))
    bm.to_mesh(me)
    bm.free()
    _suavizar(me)
    return me


def _m_casca():  # cilindro aberto raio 1, z 0..1
    me = bpy.data.meshes.new("u_casca")
    bm = bmesh.new()
    seg = 40
    a = [bm.verts.new((cos(tau * i / seg), sin(tau * i / seg), 0)) for i in range(seg)]
    b = [bm.verts.new((cos(tau * i / seg), sin(tau * i / seg), 1)) for i in range(seg)]
    for i in range(seg):
        bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.to_mesh(me)
    bm.free()
    _suavizar(me)
    return me


def _obj(nome, me, mat, pai, loc, esc, sombra=True):
    o = bpy.data.objects.new(nome, me)
    _colecao().objects.link(o)
    o.parent = pai
    o.location = loc
    o.scale = esc
    o["esc0"] = tuple(esc)
    if mat is not None:
        if not me.materials:
            me.materials.append(mat)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = mat
    if not sombra:
        o.visible_shadow = False
    return o


def _esfera(nome, loc, r, mat, pai, sombra=False):
    return _obj(nome, _malha("esf", _m_esfera), mat, pai, loc, (r, r, r), sombra)


def _cil(nome, p0, p1, r, mat, pai, sombra=False):
    """Cilindro de p0 a p1 (coordenadas locais do pai)."""
    a, b = _V(p0), _V(p1)
    d = b - a
    o = _obj(nome, _malha("cil", _m_cilindro), mat, pai, a, (r, r, max(d.length, 1e-6)), sombra)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()) if d.length > 1e-9 else (1, 0, 0, 0)
    return o


def _curva(nome, pts, r, mat, pai, loc=(0, 0, 0), fim=1.0):
    cu = bpy.data.curves.new(nome, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_mode = "ROUND"
    cu.bevel_depth = r
    cu.bevel_resolution = 2
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for v, p in zip(sp.points, pts):
        v.co = (p[0], p[1], p[2], 1)
    cu.bevel_factor_start = 0.0
    cu.bevel_factor_end = fim
    cu.materials.append(mat)
    o = bpy.data.objects.new(nome, cu)
    _colecao().objects.link(o)
    o.parent = pai
    o.location = loc
    o.visible_shadow = False
    return o


def _zigue(a, b, passos, amp, rnd):
    a, b = _V(a), _V(b)
    d = b - a
    eixo = d.normalized()
    u = eixo.cross(Vector((0, 0, 1)))
    if u.length < 1e-4:
        u = eixo.cross(Vector((1, 0, 0)))
    u.normalize()
    v = eixo.cross(u)
    pts = [a]
    for i in range(1, passos):
        t = i / passos
        pts.append(a + d * t + u * rnd.uniform(-amp, amp) + v * rnd.uniform(-amp, amp))
    pts.append(b)
    return pts


def _ponto_em(pts, f):
    n = len(pts) - 1
    x = _clamp(f) * n
    i = min(int(x), n - 1)
    return pts[i].lerp(pts[i + 1], x - i)


def _ortogonais(eixo):
    u = eixo.cross(Vector((0, 0, 1)))
    if u.length < 1e-4:
        u = eixo.cross(Vector((1, 0, 0)))
    u.normalize()
    return u, eixo.cross(u)


# ----------------------------------------------------------------------------- faisca
def construir_faisca(p0, p1, seed=1, nome="faisca", ramos=3):
    rnd = random.Random(seed)
    a, b = _V(p0), _V(p1)
    c = (a + b) / 2
    L = (b - a).length
    g = _grupo(nome, c)
    mn = _mat_em(nome + "_nuc", (0.9, 0.96, 1.0), 40)
    mh = _mat_em(nome + "_halo", (0.25, 0.45, 1.0), 10, alpha=0.35)
    mf = _mat_em(nome + "_flash", (0.7, 0.85, 1.0), 25, alpha=0.6)
    pts = _zigue(a - c, b - c, 7, 0.12 * L, rnd)
    curvas = []
    curvas.append(_curva(nome + "_nuc", pts, 0.010 * L, mn, g))
    curvas.append(_curva(nome + "_halo", pts, 0.045 * L, mh, g))
    for k in range(ramos):
        i = rnd.randint(1, len(pts) - 2)
        dire = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))).normalized()
        fim = pts[i] + dire * 0.3 * L
        rp = _zigue(pts[i], fim, 3, 0.04 * L, rnd)
        curvas.append(_curva(f"{nome}_r{k}", rp, 0.006 * L, mn, g))
    fl = [_esfera(nome + "_fl0", a - c, 0.05 * L, mf, g), _esfera(nome + "_fl1", b - c, 0.035 * L, mf, g)]
    _REG[g.name] = dict(curvas=curvas, mats=(mn, mh, mf), fl=fl)
    faisca_estado(g, 1.0)
    return g


def faisca_estado(g, estado, frame=None):
    r = _REG[g.name]
    mn, mh, mf = r["mats"]
    for c in r["curvas"]:
        _set(c.data, "bevel_factor_end", _rampa(estado, 0.0, 0.45), frame)
    _forca(mn, 40 * _rampa(estado, 0.2, 0.6), frame)
    _forca(mh, 10 * _rampa(estado, 0.2, 0.6), frame)
    for f in r["fl"]:
        _vis(f, _rampa(estado, 0.0, 0.35) * (1.0 + 0.5 * _rampa(estado, 0.6, 1.0)), frame)


# ----------------------------------------------------------------------------- ponte de metal
def _cor_temp(t):
    """0 vermelho escuro -> laranja -> amarelo-branco."""
    t = _clamp(t)
    if t < 0.5:
        k = t / 0.5
        return (0.6 + 0.4 * k, 0.03 + 0.25 * k, 0.0), 2 + 6 * k
    k = (t - 0.5) / 0.5
    return (1.0, 0.28 + 0.62 * k, 0.02 + 0.45 * k), 8 + 20 * k


def construir_ponte_metal(p0, p1, raio=None, nome="ponte"):
    a, b = _V(p0), _V(p1)
    c = (a + b) / 2
    L = (b - a).length
    r0 = raio or 0.16 * L
    g = _grupo(nome, c)
    m = _mat_em(nome + "_mat", (1.0, 0.3, 0.02), 6)
    d = b - a
    corpo = _cil(nome + "_corpo", a - c, b - c, r0, m, g)
    blobs = [_esfera(nome + "_b0", a - c, r0 * 1.5, m, g), _esfera(nome + "_b1", b - c, r0 * 1.5, m, g)]
    blobs[0].scale = (r0 * 1.5, r0 * 1.5, r0 * 0.9)
    blobs[0]["esc0"] = tuple(blobs[0].scale)
    blobs[1].scale = (r0 * 1.5, r0 * 1.5, r0 * 0.9)
    blobs[1]["esc0"] = tuple(blobs[1].scale)
    for bl in blobs:  # achatados no sentido do eixo (aprox., eixo Z local do mundo e usado na maioria das cenas)
        bl.rotation_mode = "QUATERNION"
        bl.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    _REG[g.name] = dict(corpo=corpo, blobs=blobs, mat=m, r0=r0)
    ponte_estado(g, 0.0)
    return g


def ponte_estado(g, estado, frame=None):
    """0 = contato quase fechado, ponte grossa e vermelha; 1 = fio fininho amarelo prestes a estourar."""
    r = _REG[g.name]
    cor, f = _cor_temp(estado)
    _cor_em(r["mat"], cor, frame)
    _forca(r["mat"], f, frame)
    esp = 1.0 - 0.86 * _rampa(estado, 0.05, 0.95)
    e = r["corpo"]["esc0"]
    r["corpo"].scale = (e[0] * esp, e[1] * esp, e[2])
    if frame is not None:
        r["corpo"].keyframe_insert("scale", frame=frame)
    for bl in r["blobs"]:
        _vis(bl, 1.0 - 0.15 * estado, frame)


# ----------------------------------------------------------------------------- gotas
def construir_gotas(centro, raio_max, n=36, seed=2, r_gota=None, nome="gotas"):
    rnd = random.Random(seed)
    g = _grupo(nome, centro)
    m = _mat_em(nome + "_mat", (1.0, 0.55, 0.08), 18)
    rg = r_gota or raio_max * 0.06
    itens = []
    for i in range(n):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1)))
        if d.length < 1e-3:
            d = Vector((1, 0, 0))
        d.normalize()
        t = rnd.uniform(0.5, 1.0)
        tam = rnd.uniform(0.45, 1.4) * rg
        o = _esfera(f"{nome}_{i}", (0, 0, 0), tam, m, g)
        o["dir"] = tuple(d)
        o["v"] = t
        itens.append(o)
    _REG[g.name] = dict(itens=itens, mat=m, raio=raio_max)
    gotas_estado(g, 0.0)
    return g


def gotas_estado(g, estado, frame=None):
    r = _REG[g.name]
    out = 1.0 - (1.0 - _clamp(estado)) ** 2.2
    for o in r["itens"]:
        d, v = Vector(o["dir"]), o["v"]
        pos = d * (r["raio"] * v * out)
        pos.z -= 0.35 * r["raio"] * estado * estado
        o.location = pos
        vis = _rampa(estado, 0.0, 0.04) * (1.0 - _rampa(estado, 0.6, 1.0) * v)
        if frame is not None:
            o.keyframe_insert("location", frame=frame)
        _vis(o, vis, frame)
    _forca(r["mat"], 18 * (1.0 - 0.7 * _rampa(estado, 0.3, 1.0)), frame)


# ----------------------------------------------------------------------------- nuvem quente
def construir_nuvem_quente(centro, raio, n=9, seed=3, nome="nuvem_quente"):
    rnd = random.Random(seed)
    g = _grupo(nome, centro)
    mo = _mat_em(nome + "_laranja", (1.0, 0.42, 0.06), 3.0, alpha=0.2)
    mi = _mat_em(nome + "_miolo", (1.0, 0.72, 0.25), 6.0, alpha=0.28)
    bolhas = []
    for i in range(n):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 0.7)))
        d = d.normalized() * raio * rnd.uniform(0.15, 0.55)
        s = raio * rnd.uniform(0.45, 0.75)
        bolhas.append(_esfera(f"{nome}_{i}", d, s, mo, g))
    bolhas.append(_esfera(nome + "_miolo", (0, 0, 0), raio * 0.38, mi, g))
    _REG[g.name] = dict(bolhas=bolhas, mats=(mo, mi))
    nuvem_estado(g, 0.0)
    return g


def nuvem_estado(g, estado, frame=None):
    r = _REG[g.name]
    mo, mi = r["mats"]
    s = max(0.001, estado) ** 0.7
    g.scale = (s, s, s)
    if frame is not None:
        g.keyframe_insert("scale", frame=frame)
    _alpha_m(mo, 0.2 * _rampa(estado, 0.0, 0.3), frame)
    _alpha_m(mi, 0.28 * _rampa(estado, 0.0, 0.3), frame)


# ----------------------------------------------------------------------------- avalanche
def _molecula(nome, loc, r, mat, pai, rnd):
    g = _grupo(nome, loc, pai)
    d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
    _esfera(nome + "_a", d * r * 0.55, r, mat, g, sombra=True)
    _esfera(nome + "_b", -d * r * 0.55, r, mat, g, sombra=True)
    g["esc0"] = (1.0, 1.0, 1.0)
    return g


def construir_avalanche(p0, p1, geracoes=4, n_moleculas=34, seed=5, nome="avalanche"):
    rnd = random.Random(seed)
    a, b = _V(p0), _V(p1)
    c = (a + b) / 2
    L = (b - a).length
    eixo = (b - a).normalized()
    u, v = _ortogonais(eixo)
    g = _grupo(nome, c)
    G = geracoes
    r_e = 0.03 * L
    r_m = 0.038 * L
    m_el = _mat_em(nome + "_el", (0.25, 0.55, 1.0), 12)
    m_elh = _mat_em(nome + "_elh", (0.2, 0.5, 1.0), 4, alpha=0.3)
    m_tr = _mat_em(nome + "_trilha", (0.55, 0.8, 1.0), 14)
    m_n2 = _mat_pbr(nome + "_n2", (0.62, 0.58, 0.8), 0.35)
    m_o2 = _mat_pbr(nome + "_o2", (0.85, 0.42, 0.42), 0.35)
    m_ion = _mat_em(nome + "_ion", (1.0, 0.25, 0.2), 6)
    m_fl = _mat_em(nome + "_flash", (1.0, 0.85, 0.3), 14, alpha=0.55)
    pos = {}
    ang = rnd.uniform(0, tau)
    lat = u * cos(ang) + v * sin(ang)
    for k in range(G):
        t = 0.08 + 0.84 * k / max(G - 1, 1)
        n = 2 ** k
        esp = 0.075 * L * (1.0 if k < G - 1 else 0.8)
        for j in range(n):
            off = lat * (j - (n - 1) / 2) * esp + (u * lat.dot(v) * 0 + (v if abs(lat.dot(u)) > 0.5 else u)) * rnd.uniform(-0.03, 0.03) * L
            pos[(k, j)] = (a + (b - a) * t + off) - c
    el, trilhas, hits = {}, [], {}
    for (k, j), p in pos.items():
        e = _esfera(f"{nome}_e{k}_{j}", p, r_e, m_el, g)
        h = _esfera(f"{nome}_eh{k}_{j}", p, r_e * 2.2, m_elh, g)
        el[(k, j)] = (e, h)
    ocupados = [p for p in pos.values()]
    for k in range(G - 1):
        for j in range(2 ** k):
            fil = (pos[(k + 1, 2 * j)] + pos[(k + 1, 2 * j + 1)]) / 2
            pm = pos[(k, j)] * 0.35 + fil * 0.65
            ocupados.append(pm)
            mol = _molecula(f"{nome}_hm{k}_{j}", pm, r_m, m_n2 if (j + k) % 2 else m_o2, g, rnd)
            ion = _esfera(f"{nome}_ion{k}_{j}", pm, r_m * 1.15, m_ion, g)
            fl = _esfera(f"{nome}_fl{k}_{j}", pm, r_m * 2.6, m_fl, g)
            t0 = _curva(f"{nome}_t{k}_{j}", [pos[(k, j)], pm], r_e * 0.35, m_tr, g, fim=0.0)
            t1 = _curva(f"{nome}_ta{k}_{j}", [pm, pos[(k + 1, 2 * j)]], r_e * 0.35, m_tr, g, fim=0.0)
            t2 = _curva(f"{nome}_tb{k}_{j}", [pm, pos[(k + 1, 2 * j + 1)]], r_e * 0.35, m_tr, g, fim=0.0)
            hits[(k, j)] = (mol, ion, fl, t0, t1, t2)
    fundo = []
    tent = 0
    while len(fundo) < n_moleculas and tent < 2000:
        tent += 1
        p = eixo * rnd.uniform(-0.5, 0.5) * L + u * rnd.uniform(-0.5, 0.5) * L * 0.75 + v * rnd.uniform(-0.35, 0.35) * L
        if all((p - q).length > r_m * 3.2 for q in ocupados):
            ocupados.append(p)
            fundo.append(_molecula(f"{nome}_f{len(fundo)}", p, r_m, m_n2 if len(fundo) % 3 else m_o2, g, rnd))
    _REG[g.name] = dict(G=G, el=el, hits=hits, fundo=fundo)
    avalanche_estado(g, 1.0)
    return g


def avalanche_estado(g, estado, frame=None):
    r = _REG[g.name]
    G = r["G"]
    w = 1.0 / G
    for (k, j), (e, h) in r["el"].items():
        s = 1.0 if k == 0 else _rampa(estado, (k - 0.3) * w, (k - 0.05) * w)
        _vis(e, s, frame)
        _vis(h, s, frame)
    for (k, j), (mol, ion, fl, t0, t1, t2) in r["hits"].items():
        th = (k + 0.5) * w
        antes = 1.0 - _rampa(estado, th, th + 0.04 * w)
        mol.scale = (antes, antes, antes) if antes > 0.001 else (0.001, 0.001, 0.001)
        if frame is not None:
            mol.keyframe_insert("scale", frame=frame)
        _vis(ion, _rampa(estado, th, th + 0.05 * w), frame)
        pico = _rampa(estado, th - 0.02 * w, th + 0.1 * w) * (1.0 - _rampa(estado, th + 0.1 * w, th + 0.5 * w))
        _vis(fl, pico, frame)
        _set(t0.data, "bevel_factor_end", _rampa(estado, (k + 0.05) * w, th), frame)
        _set(t1.data, "bevel_factor_end", _rampa(estado, th, (k + 0.95) * w), frame)
        _set(t2.data, "bevel_factor_end", _rampa(estado, th, (k + 0.95) * w), frame)
    for m in r["fundo"]:
        m["esc0"] = (1, 1, 1)


# ----------------------------------------------------------------------------- plasma
def construir_plasma(p0, p1, raio=None, seed=4, luz=True, nome="plasma"):
    rnd = random.Random(seed)
    a, b = _V(p0), _V(p1)
    c = (a + b) / 2
    L = (b - a).length
    rr = raio or 0.035 * L
    g = _grupo(nome, c)
    m_nuc = _mat_em(nome + "_nuc", (0.92, 0.82, 1.0), 32)
    m_med = _mat_em(nome + "_med", (0.55, 0.3, 1.0), 14, alpha=0.65)
    m_hal = _mat_em(nome + "_hal", (0.45, 0.2, 0.95), 4, alpha=0.2)
    pts = _zigue(a - c, b - c, 9, 0.05 * L, rnd)
    curvas = [
        (_curva(nome + "_n", pts, rr * 0.45, m_nuc, g), 0.45),
        (_curva(nome + "_m", pts, rr * 1.5, m_med, g), 1.5),
        (_curva(nome + "_h", pts, rr * 4.0, m_hal, g), 4.0),
    ]
    fil = []
    for i in range(3):
        fp = _zigue(a - c, b - c, 11, 0.13 * L, rnd)
        fil.append(_curva(f"{nome}_f{i}", fp, rr * 0.22, m_nuc, g))
    foco = []
    for ponto in (a - c, b - c):
        foco.append(_esfera(nome + "_foco", ponto, rr * 2.2, m_med, g))
    lz = None
    if luz:
        ld = bpy.data.lights.new(nome + "_luz", "POINT")
        ld.color = (0.6, 0.4, 1.0)
        ld.energy = 0.0
        ld.shadow_soft_size = 0.05 * L
        lz = bpy.data.objects.new(nome + "_luz", ld)
        _colecao().objects.link(lz)
        lz.parent = g
        lz.location = (0, 0, 0.1 * L)
    _REG[g.name] = dict(curvas=curvas, fil=fil, foco=foco, mats=(m_nuc, m_med, m_hal), luz=lz, L=L)
    plasma_estado(g, 1.0)
    return g


def plasma_estado(g, estado, frame=None, tremor=0.0):
    r = _REG[g.name]
    m_nuc, m_med, m_hal = r["mats"]
    cresc = _rampa(estado, 0.0, 0.55)
    for c, _ in r["curvas"]:
        _set(c.data, "bevel_factor_end", cresc, frame)
    for f in r["fil"]:
        _set(f.data, "bevel_factor_end", _rampa(estado, 0.1, 0.7), frame)
    br = _rampa(estado, 0.3, 0.8) * (1.0 + 0.25 * tremor)
    _forca(m_nuc, 32 * br, frame)
    _forca(m_med, 20 * br, frame)
    _forca(m_hal, 4 * br, frame)
    for f in r["foco"]:
        _vis(f, _rampa(estado, 0.35, 0.8) * (1.0 + 0.3 * tremor), frame)
    if r["luz"] is not None:
        _set(r["luz"].data, "energy", 150.0 * r["L"] ** 2 * br, frame)


# ----------------------------------------------------------------------------- raio
def construir_raio(topo, base, seed=3, passos=12, espessura=0.35, ramos=7, nome="raio"):
    """Lider escalonado ramificado de topo (nuvem) ate base (contato). Origem do grupo = base."""
    rnd = random.Random(seed)
    t, b = _V(topo), _V(base)
    g = _grupo(nome, b)
    H = (t - b).length
    passo = H / passos
    m_n = _mat_em(nome + "_nuc", (0.9, 0.95, 1.0), 3)
    m_h = _mat_em(nome + "_halo", (0.5, 0.45, 1.0), 2, alpha=0.1)
    canais = []

    def canal(nm, pts, t0, t1, esc):
        cn = _curva(nm + "_n", pts, espessura * 0.35 * esc, m_n, g)
        ch = _curva(nm + "_h", pts, espessura * 1.5 * esc, m_h, g)
        cn.data.bevel_factor_end = 0.0
        ch.data.bevel_factor_end = 0.0
        canais.append(dict(n=cn, h=ch, pts=pts, t0=t0, t1=t1, esc=esc))

    principal = _zigue(t - b, Vector((0, 0, 0)), passos, passo * 0.45, rnd)
    canal(nome + "_p", principal, 0.0, 1.0, 1.0)
    for k in range(ramos):
        i = rnd.randint(1, passos - 3)
        orig = principal[i]
        lado = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0)).normalized()
        dire = (Vector((0, 0, -1)) * rnd.uniform(0.6, 1.0) + lado * rnd.uniform(0.5, 1.1)).normalized()
        n_p = rnd.randint(3, 6)
        fim = orig + dire * passo * n_p
        fim.z = max(fim.z, H * 0.12)
        bp = _zigue(orig, fim, n_p, passo * 0.3, rnd)
        t0 = i / passos
        canal(f"{nome}_r{k}", bp, t0, min(1.0, t0 + 0.28), 0.55)
        if rnd.random() < 0.6 and len(bp) > 3:
            j = rnd.randint(1, len(bp) - 2)
            d2 = (dire + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0))).normalized()
            f2 = bp[j] + d2 * passo * 2.2
            f2.z = max(f2.z, H * 0.1)
            sp = _zigue(bp[j], f2, 2, passo * 0.2, rnd)
            canal(f"{nome}_s{k}", sp, t0 + 0.1, min(1.0, t0 + 0.38), 0.3)
    cabeca = _esfera(nome + "_cabeca", t - b, espessura * 2.5, m_h, g)
    cabeca["esc0"] = (espessura * 2.5,) * 3
    ld = bpy.data.lights.new(nome + "_luz", "POINT")
    ld.color = (0.75, 0.8, 1.0)
    ld.energy = 0.0
    ld.shadow_soft_size = espessura * 3
    lz = bpy.data.objects.new(nome + "_luz", ld)
    _colecao().objects.link(lz)
    lz.parent = g
    lz.location = (0, 0, H * 0.35)
    _REG[g.name] = dict(canais=canais, mats=(m_n, m_h), cabeca=cabeca, luz=lz, esp=espessura, passos=passos, H=H)
    raio_estado(g, 0.0, 0.0)
    return g


def raio_estado(g, lider=0.0, retorno=0.0, frame=None, degraus=False):
    r = _REG[g.name]
    m_n, m_h = r["mats"]
    esp = r["esp"]
    N = r["passos"]
    if degraus and 0 < lider < 1:
        lider = math.ceil(lider * N) / N
    for c in r["canais"]:
        fim = _rampa(lider, c["t0"], c["t1"]) if c["t0"] > 0 else _clamp(lider)
        if c["t0"] > 0 and lider >= 1.0:
            fim = 1.0
        _set(c["n"].data, "bevel_factor_end", fim, frame)
        _set(c["h"].data, "bevel_factor_end", fim, frame)
        e = c["esc"]
        _set(c["n"].data, "bevel_depth", esp * e * (0.35 + 1.0 * retorno), frame)
        _set(c["h"].data, "bevel_depth", esp * e * (1.5 + 5.0 * retorno), frame)
    _forca(m_n, 3 + 140 * retorno, frame)
    _forca(m_h, 2 + 22 * retorno, frame)
    _alpha_m(m_h, 0.10 + 0.35 * retorno, frame)
    pts = r["canais"][0]["pts"]
    cab = r["cabeca"]
    cab.location = _ponto_em(pts, lider)
    if frame is not None:
        cab.keyframe_insert("location", frame=frame)
    _vis(cab, (1.0 if 0 < lider < 1 else 0.0) * (1.0 - _rampa(retorno, 0.0, 0.05)), frame)
    _set(r["luz"].data, "energy", 6.0e5 * retorno * (r["H"] / 100.0) ** 2, frame)


def raio_animar_lider(g, frame_ini, frame_fim, pausa=0.6):
    """Lider desce em degraus: avanca rapido, para (pausa = fracao do ciclo), avanca de novo."""
    N = _REG[g.name]["passos"]
    ciclo = (frame_fim - frame_ini) / N
    raio_estado(g, 0.0, 0.0, frame_ini)
    for i in range(N):
        fa = frame_ini + i * ciclo
        fb = fa + ciclo * (1.0 - pausa)
        raio_estado(g, i / N, 0.0, fa)
        raio_estado(g, (i + 1) / N, 0.0, fb)
        raio_estado(g, (i + 1) / N, 0.0, fa + ciclo)
    return frame_fim


def raio_animar_retorno(g, frame_ini, dur=24):
    raio_estado(g, 1.0, 0.0, frame_ini)
    raio_estado(g, 1.0, 1.0, frame_ini + 2)
    raio_estado(g, 1.0, 0.45, frame_ini + dur * 0.4)
    raio_estado(g, 1.0, 0.0, frame_ini + dur)


def construir_streamer(base, altura=10.0, seed=7, espessura=0.12, nome="streamer"):
    """Descarga ascendente que sai da arvore/predio e vai ao encontro do lider."""
    rnd = random.Random(seed)
    b = _V(base)
    g = _grupo(nome, b)
    m_n = _mat_em(nome + "_nuc", (0.8, 0.9, 1.0), 6)
    m_h = _mat_em(nome + "_halo", (0.4, 0.55, 1.0), 2, alpha=0.18)
    pts = _zigue((0, 0, 0), (0, 0, altura), 6, altura * 0.07, rnd)
    cs = [_curva(nome + "_n", pts, espessura * 0.4, m_n, g, fim=0.0), _curva(nome + "_h", pts, espessura * 1.6, m_h, g, fim=0.0)]
    gal = []
    for k in range(3):
        i = rnd.randint(1, 4)
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.6, 1.4))).normalized()
        fim = pts[i] + d * altura * 0.3
        gp = _zigue(pts[i], fim, 3, altura * 0.03, rnd)
        gal.append((_curva(f"{nome}_g{k}", gp, espessura * 0.25, m_n, g, fim=0.0), i / 6.0))
    _REG[g.name] = dict(cs=cs, gal=gal, mats=(m_n, m_h), esp=espessura)
    return g


def streamer_estado(g, estado, brilho=0.0, frame=None):
    r = _REG[g.name]
    m_n, m_h = r["mats"]
    for c in r["cs"]:
        _set(c.data, "bevel_factor_end", _clamp(estado), frame)
    for c, t0 in r["gal"]:
        _set(c.data, "bevel_factor_end", _rampa(estado, t0, min(1.0, t0 + 0.4)), frame)
    _forca(m_n, 6 + 120 * brilho, frame)
    _forca(m_h, 2 + 18 * brilho, frame)
    _alpha_m(m_h, 0.18 + 0.3 * brilho, frame)


def construir_anel_trovao(base, altura=60.0, raio_max=None, nome="trovao"):
    """Casca cilindrica e aneis de ar que se expandem em volta do canal (onda de choque)."""
    g = _grupo(nome, base)
    rm = raio_max or altura * 0.55
    m = _mat_em(nome + "_mat", (0.85, 0.9, 1.0), 2.5, alpha=0.06)
    casca = _obj(nome + "_casca", _malha("casca", _m_casca), m, g, (0, 0, 0), (0.01, 0.01, altura), sombra=False)
    aneis = []
    for i, f in enumerate((0.15, 0.4, 0.7)):
        aneis.append(_obj(f"{nome}_a{i}", _malha("anel", _m_anel), m, g, (0, 0, altura * f), (0.01, 0.01, 0.01), sombra=False))
    _REG[g.name] = dict(casca=casca, aneis=aneis, mat=m, rm=rm, H=altura)
    anel_trovao_estado(g, 0.0)
    return g


def anel_trovao_estado(g, estado, frame=None):
    r = _REG[g.name]
    s = max(0.01, estado) * r["rm"]
    r["casca"].scale = (s, s, r["H"])
    for a in r["aneis"]:
        a.scale = (s, s, s * 0.6)
        if frame is not None:
            a.keyframe_insert("scale", frame=frame)
    if frame is not None:
        r["casca"].keyframe_insert("scale", frame=frame)
    _alpha_m(r["mat"], 0.09 * (1.0 - _rampa(estado, 0.15, 1.0)) * (1.0 if estado > 0 else 0.0), frame)


# ----------------------------------------------------------------------------- regua 3 kV/mm
def _texto(nome, corpo, loc, tam, mat, pai, rot=(pi / 2, 0, 0)):
    cu = bpy.data.curves.new(nome, "FONT")
    cu.body = corpo
    cu.size = tam
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = tam * 0.04
    cu.materials.append(mat)
    o = bpy.data.objects.new(nome, cu)
    _colecao().objects.link(o)
    o.parent = pai
    o.location = loc
    o.rotation_euler = rot
    o["esc0"] = (1.0, 1.0, 1.0)
    o.visible_shadow = False
    return o


def construir_regua_kv(p0, p1, n_mm=3, kv_por_mm=3, nome="regua"):
    """Barra de ar de n_mm milimetros (p0->p1) com marcas e rotulos 3 kV, 6 kV, 9 kV."""
    a, b = _V(p0), _V(p1)
    c = (a + b) / 2
    L = (b - a).length
    eixo = (b - a).normalized()
    u, v = _ortogonais(eixo)
    g = _grupo(nome, c)
    m_barra = _mat_pbr(nome + "_barra", (0.7, 0.78, 0.9), 0.4)
    m_marca = _mat_pbr(nome + "_marca", (0.15, 0.17, 0.25), 0.5)
    m_fill = _mat_em(nome + "_fill", (1.0, 0.8, 0.1), 7)
    m_txt = _mat_em(nome + "_txt", (1.0, 0.92, 0.3), 5)
    barra = _cil(nome + "_barra", a - c, b - c, 0.012 * L, m_barra, g, sombra=True)
    fill = _cil(nome + "_fill", a - c, b - c, 0.02 * L, m_fill, g)
    fill["esc0"] = tuple(fill.scale)
    marcas, rotulos = [], []
    for i in range(n_mm + 1):
        t = i / n_mm
        pc = (a - c) + (b - a) * t
        mk = _cil(f"{nome}_m{i}", pc - u * 0.05 * L, pc + u * 0.05 * L, 0.006 * L, m_marca, g, sombra=True)
        marcas.append(mk)
        if i > 0:
            rt = _texto(f"{nome}_t{i}", f"{i * kv_por_mm} kV", pc + u * 0.14 * L, 0.075 * L, m_txt, g)
            rotulos.append((rt, t))
    _REG[g.name] = dict(fill=fill, marcas=marcas, rotulos=rotulos, mat=m_fill, n=n_mm, L=L)
    regua_estado(g, 1.0)
    return g


def regua_estado(g, estado, frame=None):
    r = _REG[g.name]
    e = r["fill"]["esc0"]
    f = _clamp(estado)
    r["fill"].scale = (e[0], e[1], max(e[2] * f, 1e-5))
    if frame is not None:
        r["fill"].keyframe_insert("scale", frame=frame)
    cor = (1.0, 0.85 - 0.6 * f, 0.1 - 0.05 * f)
    _cor_em(r["mat"], cor, frame)
    _forca(r["mat"], 7 + 10 * f, frame)
    for rt, t in r["rotulos"]:
        _vis(rt, _rampa(estado, t - 0.05, t + 0.05), frame)


# ----------------------------------------------------------------------------- raios UV
def construir_raios_uv(origem, alvo, n=7, abertura=0.28, ondas=5, seed=8, nome="uv"):
    """Raios roxos ondulados de origem (arco) a alvo (mascara/pele), com setas."""
    rnd = random.Random(seed)
    a, b = _V(origem), _V(alvo)
    g = _grupo(nome, a)
    L = (b - a).length
    eixo = (b - a).normalized()
    u, v = _ortogonais(eixo)
    m_n = _mat_em(nome + "_nuc", (0.7, 0.35, 1.0), 14)
    m_h = _mat_em(nome + "_halo", (0.5, 0.15, 1.0), 4, alpha=0.2)
    m_s = _mat_em(nome + "_seta", (0.8, 0.5, 1.0), 16)
    raios = []
    for i in range(n):
        ang = tau * i / n + rnd.uniform(-0.2, 0.2)
        raio_off = abertura * L * rnd.uniform(0.35, 1.0)
        fim = (b - a) + (u * cos(ang) + v * sin(ang)) * raio_off
        dr = fim.normalized()
        uu, vv = _ortogonais(dr)
        fase = rnd.uniform(0, tau)
        pts = []
        M = 28
        for k in range(M + 1):
            t = k / M
            amp = 0.025 * L * min(1.0, t * 5)
            pts.append(fim * t + uu * amp * sin(tau * ondas * t + fase))
        cn = _curva(f"{nome}_{i}n", pts, 0.006 * L, m_n, g, fim=0.0)
        ch = _curva(f"{nome}_{i}h", pts, 0.02 * L, m_h, g, fim=0.0)
        seta = _obj(f"{nome}_{i}s", _malha("cone", _m_cone), m_s, g, pts[-1], (0.025 * L, 0.025 * L, 0.06 * L), sombra=False)
        seta.rotation_mode = "QUATERNION"
        seta.rotation_quaternion = Vector((0, 0, 1)).rotation_difference((pts[-1] - pts[-3]).normalized())
        raios.append((cn, ch, seta, pts))
    _REG[g.name] = dict(raios=raios, mats=(m_n, m_h, m_s))
    uv_estado(g, 1.0)
    return g


def uv_estado(g, estado, frame=None):
    r = _REG[g.name]
    for i, (cn, ch, seta, pts) in enumerate(r["raios"]):
        atraso = 0.12 * (i % 3)
        f = _rampa(estado, atraso, atraso + 0.7)
        _set(cn.data, "bevel_factor_end", f, frame)
        _set(ch.data, "bevel_factor_end", f, frame)
        seta.location = _ponto_em([_V(p) for p in pts], f)
        if frame is not None:
            seta.keyframe_insert("location", frame=frame)
        _vis(seta, _rampa(f, 0.05, 0.2), frame)


# ----------------------------------------------------------------------------- boliche
def _m_pino():
    perfil = [(0.0001, 0.0), (0.05, 0.0), (0.058, 0.02), (0.062, 0.06), (0.06, 0.1), (0.05, 0.16), (0.036, 0.22),
              (0.03, 0.26), (0.036, 0.3), (0.043, 0.335), (0.04, 0.36), (0.026, 0.38), (0.0001, 0.385)]
    seg = 24
    me = bpy.data.meshes.new("u_pino")
    bm = bmesh.new()
    aneis = []
    for (rr, z) in perfil:
        aneis.append([bm.verts.new((rr * cos(tau * i / seg), rr * sin(tau * i / seg), z)) for i in range(seg)])
    for k in range(len(perfil) - 1):
        for i in range(seg):
            f = bm.faces.new((aneis[k][i], aneis[k][(i + 1) % seg], aneis[k + 1][(i + 1) % seg], aneis[k + 1][i]))
            f.material_index = 1 if k in (7, 8) else 0
    bm.to_mesh(me)
    bm.free()
    _suavizar(me)
    return me


def construir_boliche(origem=(0, 0, 0), comprimento=8.0, largura=1.06, nome="boliche"):
    """Pista com o bowler em y=0 e pinos no fim (+Y). Origem = centro da linha de falta."""
    g = _grupo(nome, origem)
    m_madeira = bpy.data.materials.new(nome + "_madeira")
    m_madeira.use_nodes = True
    nos, lig = m_madeira.node_tree.nodes, m_madeira.node_tree.links
    onda = nos.new("ShaderNodeTexWave")
    onda.wave_type = "BANDS"
    onda.bands_direction = "X"
    onda.inputs["Scale"].default_value = 24.0
    onda.inputs["Distortion"].default_value = 3.0
    onda.inputs["Detail"].default_value = 3.0
    rampa = nos.new("ShaderNodeValToRGB")
    rampa.color_ramp.elements[0].color = (0.62, 0.38, 0.17, 1)
    rampa.color_ramp.elements[1].color = (0.82, 0.55, 0.28, 1)
    lig.new(onda.outputs["Fac"], rampa.inputs["Fac"])
    bs = nos.get("Principled BSDF")
    lig.new(rampa.outputs["Color"], bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = 0.18
    m_calha = _mat_pbr(nome + "_calha", (0.07, 0.07, 0.1), 0.5)
    m_borda = _mat_pbr(nome + "_borda", (0.15, 0.2, 0.45), 0.4)
    m_marca = _mat_pbr(nome + "_marca", (0.25, 0.12, 0.08), 0.5)
    m_branco = _mat_pbr(nome + "_branco", (0.95, 0.95, 0.92), 0.5)
    cx = _malha("cubo", lambda: _m_cubo())
    pista = _obj(nome + "_pista", cx, m_madeira, g, (0, comprimento / 2, -0.025), (largura / 2, comprimento / 2 + 0.3, 0.025), sombra=True)
    for s in (-1, 1):
        _obj(f"{nome}_calha{s}", cx, m_calha, g, (s * (largura / 2 + 0.11), comprimento / 2, -0.04), (0.11, comprimento / 2 + 0.3, 0.02), sombra=True)
        _obj(f"{nome}_borda{s}", cx, m_borda, g, (s * (largura / 2 + 0.28), comprimento / 2, 0.02), (0.06, comprimento / 2 + 0.3, 0.06), sombra=True)
    _obj(nome + "_falta", cx, m_branco, g, (0, 0.05, 0.001), (largura / 2, 0.012, 0.0015), sombra=False)
    for i in range(7):
        x = (i - 3) * largura / 8
        yy = 1.8 + abs(i - 3) * 0.12
        _obj(f"{nome}_seta{i}", _malha("cone", _m_cone), m_marca, g, (x, yy, 0.0005), (0.018, 0.018, 0.0005), sombra=False).rotation_euler = (pi / 2 * 0 + 0, 0, 0)
    # pinos: cabeca do triangulo mais perto do jogador
    m_pino = _mat_pbr(nome + "_pino", (0.97, 0.96, 0.92), 0.2)
    m_listra = _mat_pbr(nome + "_listra", (0.85, 0.08, 0.08), 0.3)
    mp = _malha("pino", _m_pino)
    pinos = []
    y0 = comprimento - 1.0
    idx = 0
    for rr in range(4):
        for i in range(rr + 1):
            x = (i - rr / 2) * 0.3
            y = y0 + rr * 0.26
            o = bpy.data.objects.new(f"{nome}_pino{idx}", mp)
            if not mp.materials:
                mp.materials.append(m_pino)
                mp.materials.append(m_listra)
            _colecao().objects.link(o)
            o.parent = g
            o.location = (x, y, 0)
            o["esc0"] = (1.0, 1.0, 1.0)
            o["base"] = (x, y, 0.0)
            o["ordem"] = rr
            o["yaw"] = random.Random(idx).uniform(-0.5, 0.5)
            o["desliza"] = random.Random(idx + 50).uniform(0.15, 0.5)
            pinos.append(o)
            idx += 1
    # bola do jogador (azul) e bolas que nascem dos pinos
    m_bola = _mat_pbr(nome + "_bola", (0.1, 0.25, 0.85), 0.12)
    m_bolinha = _mat_pbr(nome + "_bolinha", (0.2, 0.5, 1.0), 0.15, em=(0.2, 0.5, 1.0), forca=1.5)
    rb = 0.109
    bola = _esfera(nome + "_bola", (0, 0.5, rb), rb, m_bola, g, sombra=True)
    for k, (hx, hy, hz) in enumerate([(0.3, 0.0, 0.95), (-0.3, 0.2, 0.93), (0.0, 0.35, 0.93)]):
        d = Vector((hx, hy, hz)).normalized() * 0.96
        _esfera(f"{nome}_furo{k}", d, 0.14, m_calha, bola)
    bolinhas = []
    for o in pinos:
        x, y, _ = o["base"]
        bb = _esfera(f"{nome}_bb{o.name}", (x, y, rb * 0.75), rb * 0.75, m_bolinha, g, sombra=True)
        bolinhas.append(bb)
    _REG[g.name] = dict(pinos=pinos, bola=bola, bolinhas=bolinhas, rb=rb, y0=y0, L=comprimento)
    boliche_estado(g, 0.0)
    return g


def _m_cubo():
    me = bpy.data.meshes.new("u_cubo")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bm.to_mesh(me)
    bm.free()
    return me


def boliche_estado(g, estado, frame=None):
    """0..0.4 bola rola; 0.4..0.7 pinos caem (em onda); 0.7..1 cada pino derrubado vira uma bola."""
    r = _REG[g.name]
    rb = r["rb"]
    yb = 0.5 + (r["y0"] - 0.1 - 0.5) * _rampa(estado, 0.0, 0.42)
    bola = r["bola"]
    bola.location = (0.0, yb, rb)
    bola.rotation_euler = (yb / rb, 0, 0)
    sumir = 1.0 - _rampa(estado, 0.7, 0.85)
    if frame is not None:
        bola.keyframe_insert("location", frame=frame)
        bola.keyframe_insert("rotation_euler", frame=frame)
    _vis(bola, sumir, frame)
    for o, bb in zip(r["pinos"], r["bolinhas"]):
        rr = o["ordem"]
        ini = 0.42 + 0.05 * rr
        queda = _rampa(estado, ini, ini + 0.18)
        x, y, _ = o["base"]
        o.location = (x, y + o["desliza"] * queda, 0.055 * queda)
        o.rotation_euler = (-pi / 2 * queda, 0, o["yaw"] * queda)
        vira = _rampa(estado, 0.72 + 0.03 * rr, 0.85 + 0.03 * rr)
        if frame is not None:
            o.keyframe_insert("location", frame=frame)
            o.keyframe_insert("rotation_euler", frame=frame)
        _vis(o, 1.0 - vira, frame)
        bb.location = (x, y + o["desliza"] * queda * 0.4, rb * 0.75)
        if frame is not None:
            bb.keyframe_insert("location", frame=frame)
        _vis(bb, vira, frame)


# ----------------------------------------------------------------------------- cena de teste
def preparar_cena(res=(540, 960), fundo=(0.008, 0.01, 0.025), forca_fundo=1.0, amostras=48, glare=True):
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            continue
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    try:
        sc.eevee.taa_render_samples = amostras
    except Exception:
        pass
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Punchy"
    except Exception:
        pass
    w = bpy.data.worlds.new("mundo") if not sc.world else sc.world
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*fundo, 1)
    bg.inputs["Strength"].default_value = forca_fundo
    if glare:
        _glare(sc)
    return sc


def _glare(sc):
    """Bloom pelo compositor (EEVEE do Blender 5 nao tem bloom proprio)."""
    try:
        ng = bpy.data.node_groups.new("comp_arco", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        gl = ng.nodes.new("CompositorNodeGlare")
        sai = ng.nodes.new("NodeGroupOutput")
        for nome, val in (("Type", "Bloom"), ("Quality", "High"), ("Threshold", 1.0), ("Strength", 0.45), ("Size", 0.55)):
            try:
                gl.inputs[nome].default_value = val
            except Exception as e:
                print("glare:", nome, e)
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], sai.inputs[0])
        sc.compositing_node_group = ng
        return True
    except Exception as e:
        print("glare indisponivel:", e)
        return False


def camera(loc, alvo, lente=50.0):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lente
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_end = 2000
    co = bpy.data.objects.new("cam", cd)
    _colecao().objects.link(co)
    co.location = loc
    d = _V(alvo) - _V(loc)
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = co
    return co


def _render(caminho):
    sc = bpy.context.scene
    sc.render.filepath = caminho
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("render:", caminho)


def _limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _REG.clear()
    _MALHAS.clear()


def _luz_area(loc, alvo, energia, tam, cor=(1, 1, 1)):
    ld = bpy.data.lights.new("a", "AREA")
    ld.energy = energia
    ld.size = tam
    ld.color = cor
    o = bpy.data.objects.new("a", ld)
    _colecao().objects.link(o)
    o.location = loc
    o.rotation_euler = (_V(alvo) - _V(loc)).to_track_quat("-Z", "Y").to_euler()
    return o


def _chao(z=0.0, cor=(0.05, 0.06, 0.08), tam=400, rug=0.7):
    me = bpy.data.meshes.new("chao")
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=tam)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("chao", me)
    _colecao().objects.link(o)
    o.location = (0, 0, z)
    o.data.materials.append(_mat_pbr("chao", cor, rug))
    return o


def _caixa(nome, loc, tam, mat):
    return _obj(nome, _malha("cubo", _m_cubo), mat, None, loc, tuple(t / 2 for t in tam), sombra=True)


def teste_plasma(pasta):
    _limpar()
    preparar_cena(fundo=(0.01, 0.008, 0.02))
    laton = _mat_pbr("laton", (0.8, 0.55, 0.2), 0.3, 1.0)
    aco = _mat_pbr("mola", (0.75, 0.72, 0.68), 0.3, 1.0)
    # pino (esq) e contato de mola (dir), folga de 1.0
    _obj("pino", _malha("cil", _m_cilindro), laton, None, (-1.6, 0, 0), (0.16, 0.16, 1.1), True).rotation_euler = (0, pi / 2, 0)
    _caixa("mola", (0.9, 0, 0), (0.8, 0.5, 0.32), aco)
    _caixa("fundo_caixa", (0, 0.55, 0), (4.4, 0.08, 1.9), _mat_pbr("pvc", (0.3, 0.32, 0.35), 0.6))
    p0, p1 = (-0.5, 0, 0), (0.5, 0, 0)
    g = construir_plasma(p0, p1)
    construir_nuvem_quente((0, 0, 0), 0.5)
    construir_gotas((0, 0, 0), 0.9)
    gotas_estado(_G("gotas"), 0.35)
    nuvem_estado(_G("nuvem_quente"), 0.9)
    plasma_estado(g, 1.0)
    _luz_area((0.5, -3, 2.0), (0, 0, 0), 40, 3)
    camera((0.3, -3.1, 0.55), (0, 0, 0), 50)
    _render(os.path.join(pasta, "arco_plasma.png"))


def _G(nome):
    return bpy.data.objects[nome]


def teste_avalanche(pasta):
    _limpar()
    preparar_cena(fundo=(0.012, 0.012, 0.03))
    aco = _mat_pbr("placa", (0.5, 0.52, 0.58), 0.35, 1.0)
    _caixa("catodo", (-1.45, 0, 0), (0.25, 1.4, 1.4), aco)
    _caixa("anodo", (1.45, 0, 0), (0.25, 1.4, 1.4), aco)
    g = construir_avalanche((-1.2, 0, 0), (1.2, 0, 0), geracoes=4)
    avalanche_estado(g, 1.0)
    _luz_area((0, -3, 3), (0, 0, 0), 400, 4)
    camera((0, -5.8, 0.4), (0, 0, 0), 50)
    sc = bpy.context.scene
    _render(os.path.join(pasta, "arco_avalanche.png"))


def teste_raio(pasta):
    _limpar()
    preparar_cena(fundo=(0.01, 0.014, 0.04), forca_fundo=1.0, amostras=32)
    _chao(0.0, (0.05, 0.07, 0.06), 600)
    mc = [_mat_pbr(f"casa{i}", c, 0.7) for i, c in enumerate([(0.55, 0.45, 0.4), (0.4, 0.5, 0.6), (0.6, 0.55, 0.35), (0.5, 0.35, 0.35)])]
    rnd = random.Random(2)
    for i in range(14):
        x = -30 + (i % 7) * 11 + rnd.uniform(-1, 1)
        y = 6 if i < 7 else -22
        h = rnd.uniform(4, 7)
        _caixa(f"casa{i}", (x, y, h / 2), (7, 8, h), mc[i % 4])
    # arvore em (6,-4)
    _obj("tronco", _malha("cil", _m_cilindro), _mat_pbr("tronco", (0.25, 0.15, 0.08), 0.8), None, (6, -4, 0), (0.6, 0.6, 5.0), True)
    _obj("copa", _malha("esf", _m_esfera), _mat_pbr("copa", (0.08, 0.25, 0.1), 0.8), None, (6, -4, 7.0), (3.2, 3.2, 3.2), True)
    nuvem = _mat_pbr("nuvem", (0.12, 0.12, 0.16), 0.9)
    for i in range(14):
        _obj(f"nuv{i}", _malha("esf", _m_esfera), nuvem, None, (-45 + i * 8 + rnd.uniform(-3, 3), rnd.uniform(-8, 8), 96 + rnd.uniform(-2, 4)), (14, 12, 5), True)
    topo_arv = (6, -4, 10.4)
    st_alt = 9.0
    base_raio = (6.3, -3.8, topo_arv[2] + st_alt)
    r = construir_raio((-2, 2, 96), base_raio, seed=5, passos=14, espessura=0.28)
    st = construir_streamer(topo_arv, st_alt)
    tr = construir_anel_trovao((6, -4, 0), 60, raio_max=14)
    raio_estado(r, 1.0, 1.0)
    streamer_estado(st, 1.0, 1.0)
    anel_trovao_estado(tr, 0.45)
    camera((34, -62, 24), (3, 0, 44), 38)
    _render(os.path.join(pasta, "arco_raio.png"))


def teste_boliche(pasta):
    _limpar()
    preparar_cena(fundo=(0.05, 0.045, 0.07), forca_fundo=0.6, glare=False)
    _chao(-0.2, (0.08, 0.06, 0.12), 60)
    g = construir_boliche((0, 0, 0), 6.0)
    boliche_estado(g, 0.92)
    _luz_area((0, 3.5, 3), (0, 5.2, 0), 900, 4, (1.0, 0.95, 0.85))
    _luz_area((2.5, -1, 2), (0, 4, 0), 300, 3, (0.7, 0.8, 1.0))
    camera((1.2, 3.3, 0.85), (0, 5.5, 0.12), 40)
    _render(os.path.join(pasta, "arco_boliche.png"))


def testes_base(pasta, quais=None):
    os.makedirs(pasta, exist_ok=True)
    todos = dict(plasma=teste_plasma, avalanche=teste_avalanche, raio=teste_raio, boliche=teste_boliche)
    for nome, fn in todos.items():
        if quais and nome not in quais:
            continue
        try:
            fn(pasta)
        except Exception:
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    pasta = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "teste_base")
    quais = args[1].split(",") if len(args) > 1 else None
    testes_base(pasta, quais)
