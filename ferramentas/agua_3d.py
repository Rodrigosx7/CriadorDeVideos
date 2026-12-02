"""agua_3d.py  -  agua do chuveiro para Blender (bpy), so codigo, sem assets externos.

PROBLEMA DA PREVIA: o jato era feito de "hastes brancas" e "esferas azuis soltas". Aqui o jato e
GERADO a partir da lista de furos do espalhador, de forma ANALITICA e SEM ESTADO:

  * cada furo solta um fio fino continuo (tubo hexagonal) que segue uma trajetoria balistica
    (velocidade inicial + gravidade, com pequena variacao por furo);
  * perto do fim do fio o raio oscila e estrangula (instabilidade de Plateau-Rayleigh estilizada) e
    o fio se rompe em GOTAS ALONGADAS (elipsoides esticados na direcao da velocidade, que relaxam);
  * algumas gotas "se soltam" (satelites: menores, com deriva lateral);
  * ao tocar uma superficie (piso z=0 sempre; mais os colisores da cena) o fio/gota termina e nascem
    respingos (gotinhas com espuma branca) que sobem e caem.

DETERMINISMO (importante para render em lote)
  Posicao de TUDO e funcao pura de (frame, parametros). Nao ha simulacao nem cache. Pode renderizar
  qualquer quadro, em qualquer ordem, em varios processos, e o resultado e identico. O ruido vem de
  um hash inteiro (`_h`), nao de random com estado.
  Como funciona no render: o modulo registra um handler `frame_change_pre`. `scene.frame_set(f)` e
  `bpy.ops.render.render(animation=True)` o disparam sozinhos. Se voce chamar
  `bpy.ops.render.render(write_still=True)` sem mudar de quadro, chame antes `agua.atualizar_tudo(f)`
  (ou `scene.frame_set(f)`).

API (tempos em QUADROS salvo dito o contrario)
  agua = importlib/import agua_3d
  furos = agua.furos_disco(centro, raio, direcao=(0,0,-1), aneis=(1,6,12,17))   # so para testes
  j = agua.Jato(furos, vazao=1.0, velocidade=2.4, raio_fio=0.0016, periodo=0.011, nome="jato")
  j.vazao(1.0)                  # valor base. 0..~2 (1 = normal; mais = fios mais grossos, mais respingos,
                                #  mais abertura do leque). Com frame=: j.vazao(1.6, frame=300) cria
                                #  uma chave; entre chaves interpola suave (smoothstep).
  j.congelar(t0, t1, rampa=6)   # relogio do jato -> 0 em [t0,t1] (tudo para no ar), volta depois.
  j.colisores([agua.Plano(ponto, normal, raio_max=None), agua.Esfera(centro, raio_ou_(rx,ry,rz))])
                                # alem do piso z=0 (sempre existe). A cena pode passar ombro/cabeca
                                # do boneco (esferas/elipsoides) e vidro (plano).
  j.atualizar(frame)            # chamada automatica pelo handler.
  j.obj                         # objeto Blender (malha unica, topologia fixa)
  agua.mat_agua()               # material de agua (transmissao/refracao EEVEE + espuma por atributo)

  v = agua.vidro_molhado(origem, eixo_u, eixo_v, largura, altura, foco_uv=(0.5,0.62), n_gotas=150,
                         n_filetes=8, faixas_limpas=[(u0,u1)], normal=None, seed=3, nome="vidro_agua")
        origem = canto inferior (x,y,z) do vidro; eixo_u = direcao da largura; eixo_v = direcao "para
        cima" no vidro; normal = lado do vidro onde a agua fica (default u x v). Gotas estaticas variadas
        (maiores perto do foco do jato) + filetes que descem em arrancos, se juntam e escorrem (animados).
  p = agua.piso_molhado(ralo=(3.70,5.40,0), raio=1.0, z=0.0025, intensidade=1.0)
        lamina fina de agua com reflexo e ondulacoes que correm para o ralo.
  h = agua.gota_hero(pos_congela, t_congela, pos_impacto, t_impacto, t_solta=None, raio=0.011,
                     t_entrada=20, material=None)
        gota grande que desce, desacelera e para em pos_congela em t_congela; fica suspensa (leve tremor)
        ate t_solta (default t_congela+30); cai (aceleracao constante) e toca pos_impacto em t_impacto,
        onde faz um pequeno respingo. h.obj.
  agua.preparar_eevee(scene, amostras=24)   # liga raytracing/refracao no EEVEE (Blender 5.x)

CUSTO (RX 6600, 540x960, EEVEE 24 amostras): ~1,5 a 3 s por quadro. A atualizacao da malha (numpy) leva
10 a 40 ms por quadro; a malha tem ~30 a 45 mil vertices com 36 furos.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

G = 9.81
_REG = []  # objetos com .atualizar(frame)


# ------------------------------------------------------------------ utilidades
def _fps(scene=None):
    sc = scene or bpy.context.scene
    return sc.render.fps / (sc.render.fps_base or 1.0)


def _h(a, b=0, salt=0):
    """Hash inteiro -> float em [0,1). Vetorizado, sem estado."""
    with np.errstate(over="ignore"):
        x = (np.asarray(a, dtype=np.int64) * np.int64(73856093)) ^ (np.asarray(b, dtype=np.int64) * np.int64(19349663)) ^ np.int64(salt * 83492791 + 12345)
        x = np.asarray(x).astype(np.uint64)
        x = x ^ (x >> np.uint64(33))
        x = x * np.uint64(0xFF51AFD7ED558CCD)
        x = x ^ (x >> np.uint64(33))
        x = x * np.uint64(0xC4CEB9FE1A85EC53)
        x = x ^ (x >> np.uint64(33))
    return (x >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _unit(v):
    v = np.asarray(v, dtype=np.float64)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def _base_perp(w):
    """u, v ortonormais a w (..., 3)."""
    ref = np.where(np.abs(w[..., 2:3]) < 0.9, np.array([0.0, 0.0, 1.0]), np.array([1.0, 0.0, 0.0]))
    u = _unit(np.cross(w, ref))
    v = np.cross(w, u)
    return u, v


def _tpl_esfera(S, L):
    """Esfera unitaria (eixo z). Retorna (verts Nx3, faces)."""
    v = [(0.0, 0.0, 1.0)]
    for i in range(1, L + 1):
        th = math.pi * i / (L + 1)
        for j in range(S):
            ph = 2 * math.pi * j / S
            v.append((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
    v.append((0.0, 0.0, -1.0))
    f = [(0, 1 + j, 1 + (j + 1) % S) for j in range(S)]
    for i in range(L - 1):
        for j in range(S):
            a = 1 + i * S + j
            b = 1 + i * S + (j + 1) % S
            c = 1 + (i + 1) * S + (j + 1) % S
            d = 1 + (i + 1) * S + j
            f.append((a, d, c, b))
    last = 1 + L * S
    for j in range(S):
        f.append((last, 1 + (L - 1) * S + (j + 1) % S, 1 + (L - 1) * S + j))
    return np.array(v, dtype=np.float64), f


def _inst(tpl, c, w, along, perp):
    """Instancia o template (esfera unitaria) em D centros: eixo w, semi-eixo along, semi-eixos perp."""
    u, v = _base_perp(w)
    x, y, z = tpl[:, 0], tpl[:, 1], tpl[:, 2]
    return (c[:, None, :]
            + perp[:, None, None] * (x[None, :, None] * u[:, None, :] + y[None, :, None] * v[:, None, :])
            + along[:, None, None] * z[None, :, None] * w[:, None, :])


def _nova_malha(nome, verts_n, faces, material=None, pai=None, colecao=None):
    me = bpy.data.meshes.new(nome + "_malha")
    me.from_pydata([(0.0, 0.0, 0.0)] * verts_n, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(nome, me)
    (colecao or bpy.context.collection).objects.link(ob)
    if material is not None:
        me.materials.append(material)
    if pai is not None:
        ob.parent = pai
    ob.visible_shadow = True
    return ob


def _set_espuma(me, valores):
    at = me.attributes.get("espuma") or me.attributes.new("espuma", "FLOAT", "POINT")
    at.data.foreach_set("value", np.asarray(valores, dtype=np.float32))


def _set_co(me, co):
    me.vertices.foreach_set("co", np.asarray(co, dtype=np.float32).ravel())
    me.update()


# ------------------------------------------------------------------ handler
def atualizar_tudo(frame=None, scene=None):
    sc = scene or bpy.context.scene
    f = (sc.frame_current + sc.frame_subframe) if frame is None else float(frame)
    for o in list(_REG):
        o.atualizar(f)


def _handler(scene, depsgraph=None):
    atualizar_tudo(scene=scene)


_handler.__name__ = "agua_3d_handler"


def _instalar():
    hs = bpy.app.handlers.frame_change_pre
    for h in list(hs):
        if getattr(h, "__name__", "") == "agua_3d_handler":
            hs.remove(h)
    hs.append(bpy.app.handlers.persistent(_handler))


def _registrar(o):
    _REG.append(o)
    _instalar()


# ------------------------------------------------------------------ material
def mat_agua(nome="agua_3d", tinta=(0.80, 0.92, 1.0), espuma=0.75, leitosidade=0.7):
    m = bpy.data.materials.get(nome)
    if m:
        return m
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    n = nt.nodes
    out = n.new("ShaderNodeOutputMaterial")
    ag = n.new("ShaderNodeBsdfPrincipled")
    ag.inputs["Base Color"].default_value = (*tinta, 1.0)
    ag.inputs["Roughness"].default_value = 0.015
    ag.inputs["IOR"].default_value = 1.333
    for k, val in (("Transmission Weight", 1.0), ("Specular IOR Level", 1.0), ("Metallic", 0.0)):
        if k in ag.inputs:
            ag.inputs[k].default_value = val
    fo = n.new("ShaderNodeBsdfPrincipled")
    fo.inputs["Base Color"].default_value = (0.96, 0.98, 1.0, 1.0)
    fo.inputs["Roughness"].default_value = 0.35
    at = n.new("ShaderNodeAttribute")
    at.attribute_name = "espuma"
    at.attribute_type = "GEOMETRY"
    mul = n.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = espuma
    mx = n.new("ShaderNodeMixShader")
    # dispersao leve (agua nao e vidro perfeito): pega a luz lateral e faz fios/gotas "acenderem"
    tl = n.new("ShaderNodeBsdfTranslucent")
    tl.inputs["Color"].default_value = (0.80, 0.92, 1.0, 1.0)
    df = n.new("ShaderNodeBsdfDiffuse")      # pega a luz lateral de frente (fios/gotas "acendem")
    df.inputs["Color"].default_value = (0.85, 0.94, 1.0, 1.0)
    m2 = n.new("ShaderNodeMixShader")
    m2.inputs["Fac"].default_value = 0.5
    nt.links.new(tl.outputs[0], m2.inputs[1])
    nt.links.new(df.outputs[0], m2.inputs[2])
    mg = n.new("ShaderNodeMixShader")
    mg.inputs["Fac"].default_value = leitosidade
    nt.links.new(ag.outputs["BSDF"], mg.inputs[1])
    nt.links.new(m2.outputs[0], mg.inputs[2])
    nt.links.new(at.outputs["Fac"], mul.inputs[0])
    nt.links.new(mul.outputs[0], mx.inputs["Fac"])
    nt.links.new(mg.outputs[0], mx.inputs[1])
    nt.links.new(fo.outputs["BSDF"], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    for attr, val in (("surface_render_method", "DITHERED"), ("use_raytrace_refraction", True),
                      ("use_transparent_shadow", True)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    try:
        m.thickness_mode = "SLAB"
    except Exception:
        pass
    return m


def preparar_eevee(scene=None, amostras=24):
    sc = scene or bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = eng
            break
        except Exception:
            continue
    e = sc.eevee
    for attr, val in (("taa_render_samples", amostras), ("use_raytracing", True),
                      ("use_shadows", True), ("use_fast_gi", False)):
        try:
            setattr(e, attr, val)
        except Exception:
            pass
    try:
        e.ray_tracing_options.resolution_scale = "1"
    except Exception:
        pass
    return sc


# ------------------------------------------------------------------ colisores
class Plano:
    def __init__(self, ponto, normal, raio_max=None):
        self.p = np.array(ponto, dtype=np.float64)
        self.n = _unit(np.array(normal, dtype=np.float64))
        self.raio_max = raio_max

    def dentro(self, pos):  # pos (...,3) -> bool "atras do plano"
        return np.einsum("...k,k->...", pos - self.p, self.n) < 0.0

    def valido(self, pos):
        if self.raio_max is None:
            return np.ones(pos.shape[:-1], bool)
        d = pos - self.p
        rad = d - np.einsum("...k,k->...", d, self.n)[..., None] * self.n
        return np.linalg.norm(rad, axis=-1) <= self.raio_max

    def normal_em(self, pos):
        return np.broadcast_to(self.n, pos.shape).copy()


class Esfera:
    def __init__(self, centro, raio):
        self.c = np.array(centro, dtype=np.float64)
        self.r = np.array(raio if np.ndim(raio) else (raio,) * 3, dtype=np.float64)

    def dentro(self, pos):
        return np.sum(((pos - self.c) / self.r) ** 2, axis=-1) < 1.0

    def valido(self, pos):
        return np.ones(pos.shape[:-1], bool)

    def normal_em(self, pos):
        return _unit((pos - self.c) / self.r ** 2)


def furos_disco(centro=(3.70, 5.55, 2.05), raio=0.09, direcao=(0.0, 0.0, -1.0), aneis=(1, 6, 12, 17), abertura=0.10):
    """Disco provisorio de furos radiais (so para testes). Saem levemente abertos (leque 'abertura' rad)."""
    c = np.array(centro, dtype=np.float64)
    d0 = _unit(np.array(direcao, dtype=np.float64))
    u, v = _base_perp(d0)
    out = []
    for k, n in enumerate(aneis):
        r = raio * k / max(len(aneis) - 1, 1) if k else 0.0
        r = raio * (k / (len(aneis) - 1)) * 0.92 if k else 0.0
        for j in range(n):
            a = 2 * math.pi * (j + 0.5 * (k % 2)) / n
            rad = math.cos(a) * u + math.sin(a) * v
            pos = c + rad * r
            dire = _unit(d0 + rad * abertura * (r / raio))
            out.append((tuple(pos), tuple(dire)))
    return out


# ------------------------------------------------------------------ relogio (congelamento)
class _Relogio:
    def __init__(self, aquecimento=2.0):
        self.cong = []
        self.aq = aquecimento
        self._tab = None
        self._fmax = 0

    def congelar(self, t0, t1, rampa=6.0):
        self.cong.append((float(t0), float(t1), max(float(rampa), 1e-3)))
        self._tab = None

    def taxa(self, f):
        f = np.asarray(f, dtype=np.float64)
        r = np.ones_like(f)
        for t0, t1, rp in self.cong:
            down = _smooth((f - (t0 - rp)) / rp)
            up = _smooth((f - t1) / rp)
            r = r * (1.0 - down * (1.0 - up))
        return r

    def tau(self, f, fps):
        if not self.cong:
            return self.aq + f / fps
        if self._tab is None or f > self._fmax:
            self._fmax = max(8000.0, f * 1.5)
            fs = np.arange(0.0, self._fmax + 1.0, 0.25)
            r = self.taxa(fs)
            self._tab = (fs, np.concatenate([[0.0], np.cumsum((r[1:] + r[:-1]) * 0.5 * 0.25)]))
        fs, cum = self._tab
        return self.aq + float(np.interp(max(f, 0.0), fs, cum)) / fps


# ------------------------------------------------------------------ Jato
class Jato:
    S = 6        # lados do fio
    J = 26       # segmentos do fio
    M = 2        # respingos por evento
    VIDA = 0.34  # vida do respingo (s)

    def __init__(self, furos, vazao=1.0, velocidade=2.4, raio_fio=0.0016, periodo=0.011, seed=5,
                 nome="jato", material=None, pai=None, aquecimento=2.0):
        self.nome = nome
        self.seed = int(seed)
        self.rel = _Relogio(aquecimento)
        self._vz = [(0.0, float(vazao))]
        self.cols = []
        N = len(furos)
        self.N = N
        P0 = np.array([f[0] for f in furos], dtype=np.float64)
        D0 = _unit(np.array([f[1] for f in furos], dtype=np.float64))
        i = np.arange(N)
        s = self.seed
        # variacao por furo: pequeno desvio angular + velocidade
        u, v = _base_perp(D0)
        ang = 0.035
        D1 = _unit(D0 + u * ((_h(i, 1, s) - 0.5) * 2 * ang)[:, None] + v * ((_h(i, 2, s) - 0.5) * 2 * ang)[:, None])
        sp = velocidade * (0.9 + 0.2 * _h(i, 3, s))
        self.P0 = P0
        self.V0 = D1 * sp[:, None]
        self.sp = sp
        self.a_break = 0.085 + 0.05 * _h(i, 4, s)            # idade em que o fio se rompe
        self.ph = _h(i, 5, s)
        self.Pper = periodo * (0.9 + 0.25 * _h(i, 6, s))      # periodo de formacao de gotas
        self.thr = _h(i, 7, s)                                # limiar de ativacao por vazao
        self.r0 = raio_fio * (0.85 + 0.3 * _h(i, 8, s))
        self.acentro = None
        self._calc_impactos()
        # topologia
        self.K = int(math.ceil((self.a_hit.max() - self.a_break.min()) / self.Pper.min())) + 3
        self.Ms = int(math.ceil(self.VIDA / self.Pper.min())) + 3
        self.tplD = _tpl_esfera(8, 5)
        self.tplS = _tpl_esfera(5, 3)
        self._montar_malha(material or mat_agua(), pai)
        _registrar(self)
        self.atualizar(1.0)

    # --- parametros
    def vazao(self, v, frame=None):
        if frame is None:
            self._vz = [(0.0, float(v))]
        else:
            self._vz = sorted([k for k in self._vz if k[0] != float(frame)] + [(float(frame), float(v))])
        return self

    def _vaz(self, f):
        ks = self._vz
        if len(ks) == 1 or f <= ks[0][0]:
            return ks[0][1]
        if f >= ks[-1][0]:
            return ks[-1][1]
        for (f0, v0), (f1, v1) in zip(ks[:-1], ks[1:]):
            if f0 <= f <= f1:
                t = float(_smooth((f - f0) / max(f1 - f0, 1e-9)))
                return v0 + (v1 - v0) * t
        return ks[-1][1]

    def congelar(self, t0, t1, rampa=6.0):
        self.rel.congelar(t0, t1, rampa)
        return self

    def colisores(self, lista):
        self.cols = list(lista)
        self._calc_impactos()
        self._recalcular_topologia()
        return self

    # --- impactos (por furo, constantes)
    def _pos(self, a):
        a = np.asarray(a)
        if a.ndim == 1:
            a = a[:, None]
        return self.P0[:, None, :] + self.V0[:, None, :] * a[..., None] + 0.5 * np.array([0, 0, -G]) * (a[..., None] ** 2)

    def _calc_impactos(self):
        N = self.N
        A = np.linspace(0.0, 1.8, 900)
        pos = self.P0[:, None, :] + self.V0[:, None, :] * A[None, :, None] + 0.5 * np.array([0, 0, -G]) * A[None, :, None] ** 2
        cols = [Plano((0, 0, 0), (0, 0, 1))] + self.cols
        best = np.full(N, 1.8)
        which = np.full(N, 0)
        for ci, c in enumerate(cols):
            ins = c.dentro(pos) & c.valido(pos)
            ins &= ~c.dentro(pos[:, :1, :])  # comeca fora
            anyi = ins.any(axis=1)
            idx = np.argmax(ins, axis=1)
            lo = A[np.maximum(idx - 1, 0)]
            hi = A[idx]
            for _ in range(16):
                mid = 0.5 * (lo + hi)
                pm = self._pos(mid)[:, 0, :]
                d = c.dentro(pm)
                hi = np.where(d, mid, hi)
                lo = np.where(d, lo, mid)
            ac = np.where(anyi, hi, 9.0)
            m = ac < best
            best = np.where(m, ac, best)
            which = np.where(m, ci, which)
        self.a_hit = best
        self.P_hit = self._pos(best)[:, 0, :]
        n = np.zeros((N, 3))
        for ci, c in enumerate(cols):
            mk = which == ci
            if mk.any():
                n[mk] = c.normal_em(self.P_hit[mk])
        self.N_hit = n
        self.a_break = np.minimum(self.a_break, np.maximum(self.a_hit - 0.004, 0.01)) if False else self.a_break

    def _recalcular_topologia(self):
        K = int(math.ceil((self.a_hit.max() - self.a_break.min()) / self.Pper.min())) + 3
        if K != self.K and hasattr(self, "obj"):
            # topologia mudou: reconstroi
            mat = self.obj.data.materials[0] if self.obj.data.materials else None
            pai = self.obj.parent
            col = self.obj.users_collection[0] if self.obj.users_collection else None
            bpy.data.objects.remove(self.obj)
            self.K = K
            self._montar_malha(mat, pai, col)

    # --- malha
    def _montar_malha(self, material, pai, colecao=None):
        N, S, J = self.N, self.S, self.J
        faces = []
        # tubos
        for i in range(N):
            base = i * (J + 1) * S
            for j in range(J):
                for k in range(S):
                    a = base + j * S + k
                    b = base + j * S + (k + 1) % S
                    faces.append((a, b, b + S, a + S))
        nv_tubo = N * (J + 1) * S
        tv, tf = self.tplD
        nvd = len(tv)
        for d in range(N * self.K):
            off = nv_tubo + d * nvd
            faces += [tuple(off + q for q in f) for f in tf]
        nv_d = nv_tubo + N * self.K * nvd
        sv, sf = self.tplS
        nvs = len(sv)
        for d in range(N * self.Ms * self.M):
            off = nv_d + d * nvs
            faces += [tuple(off + q for q in f) for f in sf]
        nv_tot = nv_d + N * self.Ms * self.M * nvs
        self.nv = (nv_tubo, nv_d, nv_tot)
        self.obj = _nova_malha(self.nome, nv_tot, faces, material, pai, colecao)
        esp = np.zeros(nv_tot)
        esp[nv_d:] = 1.0
        _set_espuma(self.obj.data, esp)

    # --- geometria por quadro
    def atualizar(self, f):
        if getattr(self, "obj", None) is None or self.obj.name not in bpy.data.objects:
            return
        fps = _fps()
        tau = self.rel.tau(float(f), fps)
        vz = max(self._vaz(float(f)), 0.0)
        N, S, J, K = self.N, self.S, self.J, self.K
        idx = np.arange(N)
        s = self.seed
        frac = min(vz, 1.0) ** 0.7
        ativo = (self.thr < frac) & (vz > 1e-3)
        esc = 0.55 + 0.45 * vz
        g = np.array([0.0, 0.0, -G])
        # ---------------- fio
        ab = self.a_break
        a_end = np.minimum(ab, self.a_hit)
        aa = a_end[:, None] * (np.arange(J + 1) / J)[None, :]
        pos = self.P0[:, None, :] + self.V0[:, None, :] * aa[..., None] + 0.5 * g * aa[..., None] ** 2
        tan = _unit(self.V0[:, None, :] + g * aa[..., None])
        rel_a = np.clip(aa / ab[:, None], 0, 1)
        fase = (tau - aa) / self.Pper[:, None] - self.ph[:, None]
        amp = 0.72 * rel_a ** 2.4
        r = self.r0[:, None] * esc * (1 - 0.2 * rel_a) * (1 + amp * np.cos(2 * math.pi * fase))
        r = np.maximum(r, 0.06 * self.r0[:, None])
        r = np.where(ativo[:, None], r, 0.0)
        u, v = _base_perp(tan)
        th = 2 * math.pi * np.arange(S) / S
        ring = (np.cos(th)[None, None, :, None] * u[:, :, None, :] + np.sin(th)[None, None, :, None] * v[:, :, None, :])
        tubo = pos[:, :, None, :] + r[:, :, None, None] * ring
        # ---------------- gotas
        nmax = np.floor((tau - ab) / self.Pper - self.ph)
        kk = np.arange(K)
        n = nmax[:, None] - kk[None, :]
        jit = (_h(n, idx[:, None], s + 11) - 0.5) * 0.3 * self.Pper[:, None]
        age = tau - (n + self.ph[:, None]) * self.Pper[:, None] + jit
        h1 = _h(n, idx[:, None], s + 12)
        h2 = _h(n, idx[:, None], s + 13)
        h3 = _h(n, idx[:, None], s + 14)
        sat = h3 < 0.22
        vis = (age >= ab[:, None]) & (age < self.a_hit[:, None]) & ativo[:, None]
        da = np.maximum(age - ab[:, None], 0.0)
        cresc = _smooth(da / 0.02)
        deriva = np.where(sat, 0.28, 0.05) * (0.6 + 0.4 * vz)
        ang = 2 * math.pi * h1
        lat = np.stack([np.cos(ang) * (0.3 + h2), np.sin(ang) * (0.3 + h2), np.zeros_like(h1)], axis=-1)
        pd = (self.P0[:, None, :] + self.V0[:, None, :] * age[..., None] + 0.5 * g * age[..., None] ** 2
              + lat * (deriva * da)[..., None])
        vd = self.V0[:, None, :] + g * age[..., None] + lat * deriva[..., None]
        wd = _unit(vd)
        vmag = np.linalg.norm(self.V0, axis=-1)[:, None]
        R = (0.75 * (self.r0[:, None] * esc) ** 2 * vmag * self.Pper[:, None]) ** (1 / 3) * (0.8 + 0.4 * h2)
        R = R * np.where(sat, 0.55, 1.0)
        stretch = 2.2 + 2.6 * np.exp(-da / 0.07) + 0.2 * np.sin(da * 70 + h1 * 6)
        along = np.where(vis, R * stretch * cresc, 0.0)
        perp = np.where(vis, R / np.sqrt(stretch) * cresc, 0.0)
        cd = np.where(vis[..., None], pd, self.P0[:, None, :])
        tv, _ = self.tplD
        gotas = _inst(tv, cd.reshape(-1, 3), wd.reshape(-1, 3), along.ravel(), perp.ravel())
        # ---------------- respingos
        Ms, M = self.Ms, self.M
        ne = np.floor((tau - self.a_hit) / self.Pper - self.ph)[:, None] - np.arange(Ms)[None, :]   # (N,Ms)
        Th = (ne + self.ph[:, None]) * self.Pper[:, None] + self.a_hit[:, None]
        sa = tau - Th                                                                              # idade do respingo
        q = np.arange(M)
        hq = lambda salt: _h(ne[..., None] * 4 + q[None, None, :], idx[:, None, None], s + salt)   # noqa
        az = 2 * math.pi * hq(21)
        hs = 0.35 + 1.0 * hq(22)
        up = 0.8 + 1.7 * hq(23)
        life = self.VIDA * (0.55 + 0.45 * hq(24))
        nrm = self.N_hit[:, None, None, :]
        t1, t2 = _base_perp(np.broadcast_to(self.N_hit, (N, 3)))
        t1 = t1[:, None, None, :]
        t2 = t2[:, None, None, :]
        vimp = self.V0 + g * self.a_hit[:, None]
        vref = (vimp - 2 * np.sum(vimp * self.N_hit, -1, keepdims=True) * self.N_hit) * 0.12
        vs = (nrm * up[..., None] * (0.7 + 0.5 * vz) + (np.cos(az)[..., None] * t1 + np.sin(az)[..., None] * t2) * (hs * (0.7 + 0.6 * vz))[..., None]
              + vref[:, None, None, :])
        sa3 = sa[..., None]
        ps = self.P_hit[:, None, None, :] + vs * sa3[..., None] + 0.5 * g * sa3[..., None] ** 2
        dn = np.sum((ps - self.P_hit[:, None, None, :]) * nrm, axis=-1)
        okS = (sa3 >= 0) & (sa3 < life) & (dn > 0.0) & ativo[:, None, None]
        fr = np.clip(1 - sa3 / life, 0, 1)
        rs = 0.0021 * (0.6 + 0.9 * hq(25)) * esc * np.sqrt(fr)
        rs = np.where(okS, rs, 0.0)
        ws = _unit(vs + g * sa3[..., None])
        cs = np.where(okS[..., None], ps, self.P_hit[:, None, None, :] + 0.0 * ps)
        sv, _ = self.tplS
        resp = _inst(sv, cs.reshape(-1, 3), ws.reshape(-1, 3), (rs * 1.7).ravel(), rs.ravel())
        co = np.concatenate([tubo.reshape(-1, 3), gotas.reshape(-1, 3), resp.reshape(-1, 3)], axis=0)
        _set_co(self.obj.data, co)


# ------------------------------------------------------------------ gota hero
class GotaHero:
    def __init__(self, pos_congela, t_congela, pos_impacto, t_impacto, t_solta=None, raio=0.011,
                 t_entrada=20, material=None, nome="gota_hero", pai=None, seed=9, altura_entrada=0.35):
        self.p1 = np.array(pos_congela, dtype=np.float64)
        self.p2 = np.array(pos_impacto, dtype=np.float64)
        self.t1 = float(t_congela)
        self.t2 = float(t_impacto)
        self.ts = float(t_solta) if t_solta is not None else self.t1 + 30.0
        self.te = float(t_entrada)
        self.hent = altura_entrada
        self.R = raio
        self.seed = seed
        self.nome = nome
        # gota em forma de lagrima: esfera deformada
        v, f = _tpl_esfera(14, 9)
        z = v[:, 2]
        k = 1 - 0.38 * np.maximum(z, 0) ** 1.5
        v2 = np.stack([v[:, 0] * k, v[:, 1] * k, z * (1 + 0.55 * np.maximum(z, 0) ** 2)], axis=1)
        self.tpl = (v2, f)
        self.tplS = _tpl_esfera(6, 4)
        self.NS = 16
        nv = len(v2)
        nvs = len(self.tplS[0])
        faces = list(f)
        for d in range(self.NS):
            off = nv + d * nvs
            faces += [tuple(off + q for q in ff) for ff in self.tplS[1]]
        self.obj = _nova_malha(nome, nv + self.NS * nvs, faces, material or mat_agua(), pai)
        esp = np.zeros(nv + self.NS * nvs)
        esp[nv:] = 1.0
        _set_espuma(self.obj.data, esp)
        self.nv = nv
        _registrar(self)
        self.atualizar(1.0)

    def posicao(self, f):
        """Posicao e velocidade (m/s) da gota no quadro f."""
        fps = _fps()
        if f < self.t1:
            s = float(np.clip((f - (self.t1 - self.te)) / self.te, 0, 1))
            e = 1 - (1 - s) ** 3          # desacelera
            p = self.p1 + np.array([0, 0, self.hent]) * (1 - e)
            vel = -np.array([0, 0, self.hent]) * 3 * (1 - s) ** 2 / (self.te / fps)
            return p, vel
        if f <= self.ts:
            tt = (f - self.t1) / fps
            tremor = np.array([0.0006 * math.sin(tt * 9.0), 0.0004 * math.sin(tt * 7.3 + 1), 0.0008 * math.sin(tt * 11.0 + 2)])
            return self.p1 + tremor, np.zeros(3)
        D = max((self.t2 - self.ts) / fps, 1e-3)
        s = float(np.clip((f - self.ts) / (self.t2 - self.ts), 0, 1))
        p = self.p1 + (self.p2 - self.p1) * np.array([s * s * 0 + (s * 0.0 + s), s, s * s])  # xy linear, z quadratica
        p = np.array([self.p1[0] + (self.p2[0] - self.p1[0]) * s, self.p1[1] + (self.p2[1] - self.p1[1]) * s,
                      self.p1[2] + (self.p2[2] - self.p1[2]) * s * s])
        vel = np.array([(self.p2[0] - self.p1[0]) / D, (self.p2[1] - self.p1[1]) / D, 2 * (self.p2[2] - self.p1[2]) * s / D])
        return p, vel

    def atualizar(self, f):
        if self.obj.name not in bpy.data.objects:
            return
        fps = _fps()
        tpl = self.tpl[0]
        p, vel = self.posicao(float(f))
        vis = float(f) < self.t2
        sp = np.linalg.norm(vel)
        if sp > 1e-4:
            w = -vel / sp           # a ponta aponta contra o movimento
        else:
            w = np.array([0.0, 0.0, 1.0])
        # oscila levemente quando parada
        osc = 1.0 + (0.035 * math.sin((float(f) - self.t1) / fps * 14.0) if (self.t1 <= f <= self.ts) else 0.0)
        along = self.R * (1.0 + min(sp * 0.07, 0.45)) * osc
        perp = self.R / math.sqrt(1.0 + min(sp * 0.07, 0.45)) / math.sqrt(osc)
        # gota tem ponta (z>0): a esfera centrada num ponto
        co1 = _inst(tpl, p[None, :], w[None, :], np.array([along if vis else 0.0]), np.array([perp if vis else 0.0]))[0]
        # respingo no impacto
        NS = self.NS
        s_ = (float(f) - self.t2) / fps
        j = np.arange(NS)
        az = 2 * math.pi * _h(j, 1, self.seed)
        hs = 0.25 + 0.55 * _h(j, 2, self.seed)
        up = 0.7 + 1.1 * _h(j, 3, self.seed)
        vs = np.stack([np.cos(az) * hs, np.sin(az) * hs, up], axis=1)
        life = 0.28 * (0.6 + 0.4 * _h(j, 4, self.seed))
        ps = self.p2[None, :] + vs * s_ + 0.5 * np.array([0, 0, -G])[None, :] * s_ ** 2
        ok = (s_ >= 0) & (s_ < life) & (ps[:, 2] >= self.p2[2])
        rr = np.where(ok, self.R * 0.17 * (0.6 + 0.8 * _h(j, 5, self.seed)) * np.sqrt(np.clip(1 - s_ / life, 0, 1)), 0.0)
        ws = _unit(vs + np.array([0, 0, -G]) * s_)
        cs = np.where(ok[:, None], ps, self.p2[None, :])
        co2 = _inst(self.tplS[0], cs, ws, rr * 1.5, rr).reshape(-1, 3)
        _set_co(self.obj.data, np.concatenate([co1, co2], axis=0))


def gota_hero(pos_congela, t_congela, pos_impacto, t_impacto, t_solta=None, raio=0.011, t_entrada=20,
              material=None, nome="gota_hero", pai=None):
    return GotaHero(pos_congela, t_congela, pos_impacto, t_impacto, t_solta, raio, t_entrada, material, nome, pai)


# ------------------------------------------------------------------ vidro molhado
class VidroMolhado:
    KP = 26   # amostras do filete

    def __init__(self, origem, eixo_u, eixo_v, largura, altura, foco_uv=(0.5, 0.62), n_gotas=150, n_filetes=8,
                 faixas_limpas=(), normal=None, seed=3, nome="vidro_agua", material=None, pai=None,
                 velocidade=0.14, afastamento=0.0006):
        self.o = np.array(origem, dtype=np.float64)
        self.u = _unit(np.array(eixo_u, dtype=np.float64))
        self.v = _unit(np.array(eixo_v, dtype=np.float64))
        self.nrm = _unit(np.array(normal, dtype=np.float64)) if normal is not None else _unit(np.cross(self.u, self.v))
        self.W, self.H = float(largura), float(altura)
        self.seed = seed
        self.vel = velocidade
        self.off = afastamento
        self.limpas = list(faixas_limpas)
        mat = material or mat_agua()
        rng = np.random.default_rng(seed)
        fu, fv = foco_uv
        # ---------- gotas estaticas
        gts = []
        tent = 0
        while len(gts) < n_gotas and tent < n_gotas * 60:
            tent += 1
            if rng.random() < 0.55:
                uu = np.clip(rng.normal(fu, 0.13), 0.02, 0.98)
                vv = np.clip(rng.normal(fv, 0.18), 0.03, 0.97)
            else:
                uu, vv = rng.random(), rng.random()
            if any(a <= uu <= b for a, b in self.limpas):
                continue
            dist = math.hypot((uu - fu) * self.W, (vv - fv) * self.H)
            r = 0.0012 + 0.0032 * rng.random() ** 1.7 + 0.0030 * math.exp(-dist / 0.18) * rng.random()
            x, y = uu * self.W, vv * self.H
            if any(math.hypot(x - g[0], y - g[1]) < 0.85 * (r + g[2]) for g in gts):
                continue
            gts.append((x, y, r, rng.random()))
        self.gts = gts
        ng = len(gts)
        self.tplG = _tpl_esfera(10, 6)
        tv, tf = self.tplG
        faces = []
        for d in range(ng):
            faces += [tuple(d * len(tv) + q for q in f) for f in tf]
        self.obj_gotas = _nova_malha(nome + "_gotas", ng * len(tv), faces, mat, pai)
        co = np.zeros((ng, len(tv), 3))
        for d, (x, y, r, rr) in enumerate(gts):
            c = self.o + self.u * x + self.v * y + self.nrm * self.off
            along_n = np.maximum(tv[:, 2], 0.0) * r * (0.32 + 0.12 * rr)       # cupula achatada
            sag = 1.0 + 0.35 * (r > 0.003)                                     # gotas grandes escorrem (esticam para baixo)
            co[d] = (c + tv[:, 0:1] * r * self.u + tv[:, 1:2] * r * sag * self.v - 0.0 * self.v + along_n[:, None] * self.nrm)
        _set_co(self.obj_gotas.data, co.reshape(-1, 3))
        _set_espuma(self.obj_gotas.data, np.zeros(ng * len(tv)))
        # ---------- filetes
        self.fil = []
        nf = n_filetes
        for i in range(nf):
            for _ in range(40):
                u0 = np.clip(rng.normal(fu, 0.16), 0.05, 0.95)
                if not any(a <= u0 <= b for a, b in self.limpas):
                    break
            v0 = np.clip(fv + rng.normal(0.08, 0.14), 0.30, 0.92)
            self.fil.append(dict(u0=u0, v0=v0, sp=self.vel * (0.6 + 0.9 * rng.random()), fase=rng.random() * 6.28,
                                 off=rng.random(), w=0.0016 + 0.0010 * rng.random(), mer=None, vm=None,
                                 pausa=0.6 + 1.2 * rng.random(), mea=0.003 + 0.004 * rng.random(), mf=rng.random() * 6.28))
        for i in range(1, nf):
            cand = [j for j in range(i) if abs(self.fil[j]["u0"] - self.fil[i]["u0"]) < 0.10 and self.fil[j]["v0"] > 0.3]
            if cand and rng.random() < 0.75:
                j = cand[int(rng.integers(0, len(cand)))]
                vm = self.fil[i]["v0"] - (0.15 + 0.3 * rng.random()) * self.fil[i]["v0"]
                if vm < self.fil[j]["v0"] - 0.05:
                    self.fil[i]["mer"] = j
                    self.fil[i]["vm"] = vm
        # caminhos u(v)
        vs = np.linspace(0, 1, self.KP)  # fracao 0 (inicio) .. 1 (fundo)
        self.path = []
        for i, f_ in enumerate(self.fil):
            vv = f_["v0"] * (1 - vs)                      # v normalizado, desce de v0 ate 0
            u_own = f_["u0"] + f_["mea"] / self.W * np.sin(vv * 18 + f_["mf"]) + 0.006 * (vv - f_["v0"]) * (1 if f_["mf"] > 3 else -1)
            if f_["mer"] is not None:
                j = f_["mer"]
                ut = np.interp(vv, self.path[j][1][::-1], self.path[j][0][::-1])
                w = _smooth((f_["v0"] - vv) / max(f_["v0"] - f_["vm"], 1e-3))
                u_p = u_own * (1 - w) + ut * w
                larg = 1.0 + 0.9 * w
                if self.path[j][2] is not None:
                    larg = np.maximum(larg, 0)
            else:
                u_p = u_own
                larg = np.ones_like(vv)
            self.path.append((u_p, vv, larg))
        # ---------- malha animada: tira (5 verts) por amostra + cabeca
        self.CS = 5
        KP = self.KP
        faces = []
        for i in range(nf):
            base = i * KP * self.CS
            for k in range(KP - 1):
                for c in range(self.CS - 1):
                    a = base + k * self.CS + c
                    faces.append((a, a + 1, a + 1 + self.CS, a + self.CS))
        nv_tira = nf * KP * self.CS
        self.tplH = _tpl_esfera(8, 5)
        hv, hf = self.tplH
        for i in range(nf):
            faces += [tuple(nv_tira + i * len(hv) + q for q in f) for f in hf]
        self.obj_filetes = _nova_malha(nome + "_filetes", nv_tira + nf * len(hv), faces, mat, pai)
        _set_espuma(self.obj_filetes.data, np.zeros(nv_tira + nf * len(hv)))
        self.nv_tira = nv_tira
        _registrar(self)
        self.atualizar(1.0)

    def _pt(self, u, v):
        return self.o + self.u * (u * self.W) + self.v * (v * self.H) + self.nrm * self.off

    def atualizar(self, f):
        if self.obj_filetes.name not in bpy.data.objects:
            return
        t = float(f) / _fps()
        nf, KP, CS = len(self.fil), self.KP, self.CS
        tira = np.zeros((nf, KP, CS, 3))
        cab = np.zeros((nf, len(self.tplH[0]), 3))
        for i, f_ in enumerate(self.fil):
            u_p, vv, larg = self.path[i]
            comp = f_["v0"] * self.H                      # comprimento total (m)
            tcic = comp / f_["sp"] + f_["pausa"]
            tp = (t + f_["off"] * tcic) % tcic
            fq = 0.8
            # arrancos: s(t) = sp*(t - A sin(2 pi f t)/(2 pi f)); A=.9 -> para-e-anda
            d = f_["sp"] * (tp - 0.9 * math.sin(2 * math.pi * fq * tp + f_["fase"]) / (2 * math.pi * fq)
                            + 0.9 * math.sin(f_["fase"]) / (2 * math.pi * fq))
            d = max(min(d, comp), 0.0)
            fade = float(_smooth(tp / 0.3)) * float(1 - _smooth((tp - (tcic - 0.5)) / 0.5))
            fs = d / comp                                  # fracao do percurso
            for k in range(KP):
                s_k = fs * k / (KP - 1)
                # indice flutuante no caminho
                x = s_k * (KP - 1)
                k0 = int(min(math.floor(x), KP - 2))
                a = x - k0
                uu = u_p[k0] * (1 - a) + u_p[k0 + 1] * a
                v_ = vv[k0] * (1 - a) + vv[k0 + 1] * a
                lw = larg[k0] * (1 - a) + larg[k0 + 1] * a
                pt = self._pt(uu, v_)
                # tangente ~ -v ; perpendicular ~ u
                w_ = f_["w"] * lw * (0.35 + 0.65 * (k / (KP - 1))) * fade
                h_ = w_ * 0.55
                tira[i, k, 0] = pt - self.u * w_
                tira[i, k, 1] = pt - self.u * w_ * 0.5 + self.nrm * h_ * 0.85
                tira[i, k, 2] = pt + self.nrm * h_
                tira[i, k, 3] = pt + self.u * w_ * 0.5 + self.nrm * h_ * 0.85
                tira[i, k, 4] = pt + self.u * w_
                if k == KP - 1:
                    head = pt
                    hw = w_
            rb = max(hw * 1.9, 1e-5) * fade
            hv = self.tplH[0]
            cab[i] = (head + self.u * hv[:, 0:1] * rb + self.v * hv[:, 1:2] * rb * 1.0 * 0 - self.v * (hv[:, 1:2] * rb * 1.0)
                      - self.v * rb * 0.9 + self.nrm * (np.maximum(hv[:, 2:3], 0.0) * rb * 0.55)) if False else \
                (head[None, :] + self.u[None, :] * hv[:, 0:1] * rb + self.v[None, :] * hv[:, 1:2] * rb * 1.4
                 + self.nrm[None, :] * np.maximum(hv[:, 2:3], 0.0) * rb * 0.6)
        _set_co(self.obj_filetes.data, np.concatenate([tira.reshape(-1, 3), cab.reshape(-1, 3)], axis=0))


def vidro_molhado(origem, eixo_u, eixo_v, largura, altura, **kw):
    return VidroMolhado(origem, eixo_u, eixo_v, largura, altura, **kw)


# ------------------------------------------------------------------ piso molhado
def piso_molhado(ralo=(3.70, 5.40, 0.0), raio=1.0, z=0.0025, intensidade=1.0, nome="piso_agua", pai=None, area=None):
    """Lamina fina d'agua sobre o piso, centrada no ralo, com reflexo e ondas indo para o ralo.
    `area` opcional: (xmin, xmax, ymin, ymax) recorta o disco num retangulo (ex.: dentro do box)."""
    fps = _fps()
    me = bpy.data.meshes.new(nome + "_malha")
    NR, NA = 28, 72
    verts = [(0.0, 0.0, 0.0)]
    for i in range(1, NR + 1):
        r = raio * i / NR
        for j in range(NA):
            a = 2 * math.pi * j / NA
            verts.append((r * math.cos(a), r * math.sin(a), 0.0))
    faces = [(0, 1 + j, 1 + (j + 1) % NA) for j in range(NA)]
    for i in range(NR - 1):
        for j in range(NA):
            a = 1 + i * NA + j
            b = 1 + i * NA + (j + 1) % NA
            faces.append((a, b, b + NA, a + NA))
    faces = [tuple(reversed(f)) if False else f for f in faces]
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(ob)
    ob.location = (ralo[0], ralo[1], z)
    if pai:
        ob.parent = pai
    ob.visible_shadow = False
    m = bpy.data.materials.new(nome + "_mat")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    n = nt.nodes
    L = nt.links
    out = n.new("ShaderNodeOutputMaterial")
    tc = n.new("ShaderNodeTexCoord")
    # tempo (driver)
    tv = n.new("ShaderNodeValue")
    tv.label = "tempo"
    d = tv.outputs[0].driver_add("default_value")
    d.driver.type = "SCRIPTED"
    d.driver.expression = f"frame/{fps}"
    wv = n.new("ShaderNodeTexWave")
    wv.wave_type = "RINGS"
    try:
        wv.rings_direction = "SPHERICAL"
    except Exception:
        pass
    wv.inputs["Scale"].default_value = 5.0
    wv.inputs["Distortion"].default_value = 3.0
    wv.inputs["Detail"].default_value = 2.0
    wv.inputs["Detail Scale"].default_value = 1.5
    ph = n.new("ShaderNodeMath")
    ph.operation = "MULTIPLY"
    ph.inputs[1].default_value = 2.2
    L.new(tv.outputs[0], ph.inputs[0])
    L.new(ph.outputs[0], wv.inputs["Phase Offset"])
    L.new(tc.outputs["Object"], wv.inputs["Vector"])
    nz = n.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 9.0
    L.new(tc.outputs["Object"], nz.inputs["Vector"])
    # normal: ondas + ruido leve
    bm = n.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = 0.18 * intensidade
    bm.inputs["Distance"].default_value = 0.01
    L.new(wv.outputs["Fac"], bm.inputs["Height"])
    # mascara: borda irregular
    ge = n.new("ShaderNodeTexGradient")
    ge.gradient_type = "SPHERICAL"
    sc = n.new("ShaderNodeMapping")
    sc.inputs["Scale"].default_value = (1.0 / raio * 0.5,) * 3
    L.new(tc.outputs["Object"], sc.inputs["Vector"])
    L.new(sc.outputs[0], ge.inputs["Vector"])
    ramp = n.new("ShaderNodeMath")
    ramp.operation = "SUBTRACT"
    ramp.inputs[0].default_value = 1.0
    L.new(ge.outputs["Fac"], ramp.inputs[1])
    # ge.Fac em [0,1] com 1 no centro e 0 a distancia 0.5*(1/scale)
    ge_c = n.new("ShaderNodeMath")
    ge_c.operation = "MULTIPLY"
    ge_c.inputs[1].default_value = 2.0
    L.new(ge.outputs["Fac"], ge_c.inputs[0])
    bord = n.new("ShaderNodeMath")
    bord.operation = "ADD"
    L.new(ge_c.outputs[0], bord.inputs[0])
    nzc = n.new("ShaderNodeMath")
    nzc.operation = "MULTIPLY"
    nzc.inputs[1].default_value = 0.35
    L.new(nz.outputs["Fac"], nzc.inputs[0])
    L.new(nzc.outputs[0], bord.inputs[1])
    mask = n.new("ShaderNodeMapRange")
    mask.inputs["From Min"].default_value = 0.35
    mask.inputs["From Max"].default_value = 0.85
    L.new(bord.outputs[0], mask.inputs["Value"])
    # shader: principled liso (reflexo forte) + transparente
    pb = n.new("ShaderNodeBsdfPrincipled")
    pb.inputs["Base Color"].default_value = (0.03, 0.05, 0.07, 1.0)
    pb.inputs["Roughness"].default_value = 0.025
    pb.inputs["IOR"].default_value = 1.33
    for k, val in (("Specular IOR Level", 1.0), ("Coat Weight", 0.0)):
        if k in pb.inputs:
            pb.inputs[k].default_value = val
    L.new(bm.outputs["Normal"], pb.inputs["Normal"])
    tr = n.new("ShaderNodeBsdfTransparent")
    mx = n.new("ShaderNodeMixShader")
    mf = n.new("ShaderNodeMath")
    mf.operation = "MULTIPLY"
    mf.inputs[1].default_value = 0.62 * intensidade
    L.new(mask.outputs[0], mf.inputs[0])
    L.new(mf.outputs[0], mx.inputs["Fac"])
    L.new(tr.outputs[0], mx.inputs[1])
    L.new(pb.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], out.inputs["Surface"])
    for attr, val in (("surface_render_method", "BLENDED"), ("use_transparent_shadow", True)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    me.materials.append(m)
    return ob
