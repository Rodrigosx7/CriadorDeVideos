"""Banheiro do Na Pratica (Blender, bpy): azulejo azul-marinho, registro cromado de parede e
chuveiro eletrico BRANCO e REDONDO de parede (o classico brasileiro).

Uso dentro de um script do Blender:
    import sys; sys.path.insert(0, r"<projeto>/ferramentas")
    import cenario_banheiro as bh
    b = bh.construir(pos=(0, 0, 0), largura=7.0, altura=3.6)     # devolve dict com raiz + helpers
    bh.gira_registro(b, 90, frame=40)                            # volante gira (graus, acumulado)
    ch = bh.Chuva(b["bocal"], mat=bh.mat_agua(), n=70)           # jato do chuveiro (gerido por handler)
    ch.configurar(vazao=lambda f: 1.0, tempo=lambda f: float(f)) # funcoes do quadro
    bh.instalar_handler(); bh.registrar(ch.atualizar)

Eixos: z para cima; o boneco olha para -y (onde fica a camera); +x e a direita da tela.
A parede de fundo fica em y = Y_PAREDE; o chuveiro sai dela em direcao a -y.
"""
import math
import random

import bpy
import mathutils
from mathutils import Matrix, Vector

RAD = math.radians

Y_PAREDE = 0.95
POS_CHUVEIRO = (0.52, 0.55, 1.95)     # centro do corpo do chuveiro externo
POS_REGISTRO = (0.80, Y_PAREDE, 1.12)  # eixo do registro (haste aponta para -y)
GOTA_POS = (0.15, -0.42, 1.72)         # gota congelada de s1 (mesma posicao em s7); boneco em (0.15, 0.20)

AZULEJO = (0.020, 0.050, 0.165)
AZULEJO2 = (0.026, 0.060, 0.185)
REJUNTE = (0.42, 0.52, 0.72)
BRANCO = (0.95, 0.96, 0.98)
CROMADO = (0.82, 0.84, 0.88)
LARANJA = (1.0, 0.16, 0.02)


# ---------------------------------------------------------------- materiais / primitivas
def mat(nome, cor, rough=0.4, metal=0.0, emis=0.0, emis_cor=None, alpha=1.0, coat=0.0):
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*cor, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Emission Color"].default_value = (*(emis_cor or cor), 1)
    b.inputs["Emission Strength"].default_value = emis
    if coat and "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = coat
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        for attr, val in (("surface_render_method", "BLENDED"), ("use_transparency_overlap", True),
                          ("use_transparent_shadow", True), ("use_backface_culling", True)):
            try:
                setattr(m, attr, val)
            except Exception:
                pass
    return m


def mat_agua(nome="agua_transp"):
    """Agua transparente: quase incolor, levemente azulada, com brilho fraco."""
    return mat(nome, (0.72, 0.90, 1.0), 0.05, emis=0.25, emis_cor=(0.55, 0.8, 1.0), alpha=0.28)


def mat_brilho(nome, cor, forca=2.0, opac=1.0):
    """Esfera/casca de brilho suave: mais opaca no centro, some na borda (halo)."""
    m = bpy.data.materials.new(nome)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs["Color"].default_value = (*cor, 1)
    emi.inputs["Strength"].default_value = forca
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    ramp = nt.nodes.new("ShaderNodeMapRange")
    ramp.inputs["From Min"].default_value = 0.0
    ramp.inputs["From Max"].default_value = 1.0
    ramp.inputs["To Min"].default_value = opac
    ramp.inputs["To Max"].default_value = 0.0
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Value"])
    nt.links.new(ramp.outputs["Result"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emi.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    for attr, val in (("surface_render_method", "BLENDED"), ("use_transparency_overlap", True),
                      ("use_transparent_shadow", False), ("use_backface_culling", True)):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    return m


def _suave(o, bevel=0.0):
    if bevel:
        mb = o.modifiers.new("bevel", "BEVEL")
        mb.width, mb.segments, mb.limit_method = bevel, 3, "NONE"
    if hasattr(o.data, "polygons"):
        for p in o.data.polygons:
            p.use_smooth = True


def _fim(o, nome, m, pai, bevel=0.0):
    o.name = nome
    if m:
        o.data.materials.append(m)
    _suave(o, bevel)
    if pai:
        o.parent = pai
    return o


def vazio(loc, nome="vazio", pai=None):
    o = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if pai:
        o.parent = pai
    return o


def caixa(tam, loc, m, bevel=0.03, pai=None, nome="caixa"):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
    o = bpy.context.object
    o.data.transform(Matrix.Diagonal((*tam, 1)))
    o.location = loc
    return _fim(o, nome, m, pai, bevel)


def cil(raio, alt, loc, m, rot=(0, 0, 0), seg=32, bevel=0.0, pai=None, nome="cil"):
    bpy.ops.mesh.primitive_cylinder_add(radius=raio, depth=alt, vertices=seg, location=(0, 0, 0))
    o = bpy.context.object
    o.location = loc
    o.rotation_euler = rot
    return _fim(o, nome, m, pai, bevel)


def cil_entre(p0, p1, raio, m, pai=None, nome="cano", seg=20):
    """Cilindro entre dois pontos (espaco do pai)."""
    a, b = Vector(p0), Vector(p1)
    eixo = b - a
    bpy.ops.mesh.primitive_cylinder_add(radius=raio, depth=eixo.length, vertices=seg, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(eixo.normalized())
    return _fim(o, nome, m, pai)


def esf(raio, loc, m, esc=(1, 1, 1), pai=None, nome="esf", seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=raio, location=(0, 0, 0), segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    o.scale = esc
    o.location = loc
    return _fim(o, nome, m, pai)


def toro(raio, raio_menor, loc, m, rot=(0, 0, 0), pai=None, nome="toro"):
    bpy.ops.mesh.primitive_torus_add(major_radius=raio, minor_radius=raio_menor, major_segments=48, minor_segments=12)
    o = bpy.context.object
    o.location = loc
    o.rotation_euler = rot
    return _fim(o, nome, m, pai)


def plano_vertical(larg, alt, centro_x, z0, y, m, pai=None, nome="parede"):
    """Plano voltado para -y. Mapeamento 'Generated' (0..1) funciona com a escala do objeto."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=(centro_x, y, z0 + alt / 2), rotation=(RAD(90), 0, 0))
    o = bpy.context.object
    o.scale = (larg, alt, 1)
    return _fim(o, nome, m, pai)


def mat_azulejo(larg, alt, lado=0.30, cor1=AZULEJO, cor2=AZULEJO2, rejunte=REJUNTE, rough=0.5):
    """Azulejo quadrado (lado em unidades) com rejunte claro, mapeado em 'Generated' do plano."""
    m = bpy.data.materials.new("azulejo")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    if "Coat Weight" in b.inputs:
        b.inputs["Coat Weight"].default_value = 0.0
        b.inputs["Coat Roughness"].default_value = 0.3
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.0
    br.inputs["Mortar Size"].default_value = 0.028
    br.inputs["Mortar Smooth"].default_value = 0.05
    br.inputs["Brick Width"].default_value = 1.0
    br.inputs["Row Height"].default_value = 1.0
    br.inputs["Bias"].default_value = 0.0
    br.inputs["Color1"].default_value = (*cor1, 1)
    br.inputs["Color2"].default_value = (*cor2, 1)
    br.inputs["Mortar"].default_value = (*rejunte, 1)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (larg / lado, alt / lado, 1.0)
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return m


# ---------------------------------------------------------------- luz / mundo
def luz_area(loc, energia, alvo, cor=(1, 1, 1), tam=4.0, nome="luz"):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o = bpy.context.object
    o.name = nome
    o.data.energy, o.data.color, o.data.size = energia, cor, tam
    t = o.constraints.new("TRACK_TO")
    t.target = alvo
    t.track_axis, t.up_axis = "TRACK_NEGATIVE_Z", "UP_Y"
    return o


def mundo(cor=(0.30, 0.40, 0.58), forca=0.55):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*cor, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = forca
    return w


def luzes(centro, escala=1.0, nome="banho"):
    """Chave suave + preenchimento + contra-luz (rim). centro = (x, y, z) do alvo."""
    alvo = vazio(centro, f"alvo_{nome}")
    cx, cy, cz = centro
    s = escala
    luz_area((cx + 3.2 * s, cy - 5.5 * s, cz + 3.6 * s), 520 * s * s, alvo, (1.0, 0.97, 0.93), 5 * s, f"chave_{nome}")
    luz_area((cx - 4.5 * s, cy - 4.5 * s, cz + 1.0 * s), 230 * s * s, alvo, (0.82, 0.90, 1.0), 5 * s, f"preench_{nome}")
    luz_area((cx - 1.0 * s, cy + 1.8 * s, cz + 3.6 * s), 300 * s * s, alvo, (0.9, 0.95, 1.0), 3 * s, f"rim_{nome}")
    return alvo


# ---------------------------------------------------------------- handler (movimentos por funcao do quadro)
_ATIVOS = []


def registrar(fn):
    _ATIVOS.append(fn)


def limpar_handlers():
    _ATIVOS.clear()
    for h in list(bpy.app.handlers.frame_change_pre):
        if getattr(h, "__name__", "") == "_handler_banheiro":
            bpy.app.handlers.frame_change_pre.remove(h)


def _handler_banheiro(scene, depsgraph=None):
    for fn in _ATIVOS:
        fn(scene.frame_current)


def instalar_handler():
    if not any(getattr(h, "__name__", "") == "_handler_banheiro" for h in bpy.app.handlers.frame_change_pre):
        bpy.app.handlers.frame_change_pre.append(_handler_banheiro)


# ---------------------------------------------------------------- chuva (jato do chuveiro)
class Chuva:
    """Filetes de agua que caem de um ponto (bocal). tempo(f) devolve o 'relogio' do fluxo
    (use um relogio que desacelera para congelar a queda); vazao(f) vai de 0 a 1."""

    def __init__(self, bocal, mat_=None, n=70, raio=0.19, queda=1.85, seed=7, pai=None, nome="chuva",
                 deriva=(-0.34, -0.12), ciclo=20.0):
        rnd = random.Random(seed)
        self.bocal = Vector(bocal)
        self.queda = queda
        self.ciclo = ciclo
        self.deriva = deriva
        self.f_tempo = lambda f: float(f)
        self.f_vazao = lambda f: 1.0
        self.f_abre = lambda f: 1.0
        self.piso = 0.03
        malha = bpy.data.meshes.new(f"{nome}_malha")
        bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=8)
        tmp = bpy.context.object
        malha = tmp.data.copy()
        bpy.data.objects.remove(tmp)
        for p in malha.polygons:
            p.use_smooth = True
        if mat_:
            malha.materials.append(mat_)
        self.itens = []
        for i in range(n):
            r = raio * math.sqrt(rnd.random())
            a = 2 * math.pi * rnd.random()
            o = bpy.data.objects.new(f"{nome}_{i}", malha)
            bpy.context.collection.objects.link(o)
            o.rotation_mode = "QUATERNION"
            o.scale = (0.001, 0.001, 0.001)
            if pai:
                o.parent = pai
            self.itens.append(dict(o=o, ca=math.cos(a), sa=math.sin(a), r=r, fase=rnd.random(),
                                   vel=0.85 + 0.3 * rnd.random(), comp=0.16 + 0.16 * rnd.random(),
                                   esp=0.9 + 0.3 * rnd.random(), ordem=rnd.random()))
        self.itens.sort(key=lambda d: d["ordem"])

    def configurar(self, vazao=None, tempo=None, abertura=None):
        if vazao:
            self.f_vazao = vazao
        if tempo:
            self.f_tempo = tempo
        if abertura:
            self.f_abre = abertura

    def atualizar(self, f):
        v = max(0.0, min(1.0, self.f_vazao(f)))
        tau = self.f_tempo(f)
        n = len(self.itens)
        abre = self.f_abre(f)
        for i, d in enumerate(self.itens):
            o = d["o"]
            vis = (i + 1) <= v * n + 0.001 and v > 0
            if not vis:
                o.scale = (0.0005, 0.0005, 0.0005)
                o.hide_render = True
                continue
            p = (tau / self.ciclo * d["vel"] + d["fase"]) % 1.0
            dist = p * self.queda
            dx = self.deriva[0] + abre * d["ca"] * 0.30
            dy = self.deriva[1] + abre * d["sa"] * 0.30
            dire = Vector((dx, dy, -1.0))
            L = d["comp"] * (0.7 + 0.5 * v)
            c = self.bocal + Vector((d["r"] * d["ca"], d["r"] * d["sa"], 0.0)) + dire * dist
            if c.z - dire.normalized().z * 0 < self.piso:
                o.scale = (0.0005, 0.0005, 0.0005)
                o.hide_render = True
                continue
            o.hide_render = False
            o.location = c
            o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(dire.normalized())
            e = 0.011 * d["esp"] * (0.7 + 0.5 * v)
            o.scale = (e, e, L)


def relogio_com_parada(f_ini, f_fim):
    """tau(f) = f ate f_ini; depois a velocidade cai linearmente a 0 em f_fim (queda 'congela')."""
    def tau(f):
        if f <= f_ini:
            return float(f)
        d = f - f_ini
        D = f_fim - f_ini
        if f >= f_fim:
            return f_ini + D / 2.0
        return f_ini + d - d * d / (2.0 * D)
    return tau


# ---------------------------------------------------------------- gota
def mat_gota():
    return mat("gota", (0.80, 0.93, 1.0), 0.03, emis=0.7, emis_cor=(0.6, 0.85, 1.0), alpha=0.82)


def gota(loc, raio=0.06, pai=None, nome="gota"):
    """Gota em forma de lagrima (esfera + cone no topo), um unico objeto malha."""
    m = mat_gota()
    corpo = esf(raio, (0, 0, 0), m, esc=(1, 1, 1.12), nome=nome, seg=24)
    bpy.ops.mesh.primitive_cone_add(radius1=raio * 0.78, radius2=0.0, depth=raio * 1.5, vertices=24,
                                    location=(0, 0, raio * 1.25))
    cone = bpy.context.object
    _fim(cone, nome + "_ponta", m, corpo)
    corpo.location = loc
    if pai:
        corpo.parent = pai
    return corpo


# ---------------------------------------------------------------- registro de parede
def construir_registro(pai, pos=POS_REGISTRO):
    x, y, z = pos
    cromo = mat("cromado", CROMADO, 0.15, 1.0)
    cromo2 = mat("cromado_esc", (0.55, 0.57, 0.62), 0.25, 1.0)
    branco = mat("registro_branco", BRANCO, 0.3)
    cil(0.20, 0.05, (x, y - 0.025, z), cromo, rot=(RAD(90), 0, 0), pai=pai, nome="reg_canopla", bevel=0.01)
    cil(0.12, 0.12, (x, y - 0.09, z), cromo, rot=(RAD(90), 0, 0), pai=pai, nome="reg_corpo", bevel=0.015)
    cil(0.055, 0.16, (x, y - 0.19, z), cromo2, rot=(RAD(90), 0, 0), pai=pai, nome="reg_haste")
    roda = vazio((x, y - 0.30, z), "registro_roda", pai)
    roda.rotation_mode = "XYZ"
    caixa((0.50, 0.05, 0.09), (0, 0, 0), cromo, 0.02, roda, "reg_braco_h")
    caixa((0.09, 0.05, 0.50), (0, 0, 0), cromo, 0.02, roda, "reg_braco_v")
    cil(0.095, 0.07, (0, -0.02, 0), cromo2, rot=(RAD(90), 0, 0), pai=roda, nome="reg_miolo", bevel=0.02)
    esf(0.045, (0.22, -0.045, 0), mat("reg_marca", LARANJA, 0.3, emis=0.9), pai=roda, nome="reg_marca")
    return roda


def gira_registro(b, graus, frame=None):
    """Define o angulo do volante (em torno do eixo da haste, y). Com frame, insere keyframe."""
    r = b["registro_roda"]
    r.rotation_euler[1] = RAD(graus)
    if frame is not None:
        r.keyframe_insert("rotation_euler", index=1, frame=frame)


# ---------------------------------------------------------------- chuveiro eletrico externo (branco, redondo)
def construir_chuveiro_externo(pai, pos=POS_CHUVEIRO):
    """Corpo redondo branco + espalhador embaixo + braco/cano saindo da parede + seletor fixo."""
    branco = mat("ch_ext_branco", BRANCO, 0.28, coat=0.3)
    cinza = mat("ch_ext_cinza", (0.80, 0.82, 0.86), 0.35)
    furos = mat("ch_ext_furos", (0.15, 0.17, 0.22), 0.5)
    cromo = mat("cromado", CROMADO, 0.15, 1.0)
    sel = mat("ch_ext_seletor", LARANJA, 0.3, emis=0.4)
    raiz = vazio(pos, "chuveiro_ext", pai)
    esf(0.30, (0, 0, 0), branco, esc=(1.0, 1.0, 0.58), pai=raiz, nome="ch_corpo", seg=48)
    toro(0.292, 0.016, (0, 0, -0.012), cinza, pai=raiz, nome="ch_costura")
    cil(0.27, 0.05, (0, 0, -0.145), branco, pai=raiz, nome="ch_espalhador", bevel=0.012, seg=48)
    cil(0.285, 0.022, (0, 0, -0.118), cinza, pai=raiz, nome="ch_aro", bevel=0.008, seg=48)
    for k in range(18):
        a = 2 * math.pi * k / 18
        esf(0.014, (0.19 * math.cos(a), 0.19 * math.sin(a), -0.172), furos, pai=raiz, nome="ch_furo", seg=8)
    for k in range(7):
        a = 2 * math.pi * k / 7
        esf(0.012, (0.09 * math.cos(a), 0.09 * math.sin(a), -0.172), furos, pai=raiz, nome="ch_furo", seg=8)
    # cano: sobe do corpo, curva e entra na parede (y local +0.40)
    dy = Y_PAREDE - pos[1]
    cil(0.05, 0.28, (0, 0, 0.27), cromo, pai=raiz, nome="ch_cano_v")
    esf(0.06, (0, 0, 0.41), cromo, pai=raiz, nome="ch_cotovelo")
    cil(0.05, dy, (0, dy / 2, 0.41), cromo, rot=(RAD(90), 0, 0), pai=raiz, nome="ch_cano_h")
    cil(0.11, 0.035, (0, dy - 0.015, 0.41), branco, rot=(RAD(90), 0, 0), pai=raiz, nome="ch_canopla", bevel=0.01)
    # seletor fixo (verao/inverno): alavanca laranja na frente
    cil(0.07, 0.025, (0, -0.265, 0.02), cinza, rot=(RAD(90), 0, 0), pai=raiz, nome="ch_seletor_base", bevel=0.008)
    cil(0.028, 0.10, (0.015, -0.32, 0.03), sel, rot=(RAD(90), RAD(0), RAD(0)), pai=raiz, nome="ch_seletor", bevel=0.01)
    esf(0.04, (0.015, -0.375, 0.03), sel, pai=raiz, nome="ch_seletor_ponta")
    return raiz


# ---------------------------------------------------------------- cenario completo
def construir(pos=(0, 0, 0), largura=7.0, altura=3.6, piso=True, nome="Banheiro", com_chuveiro=True,
              com_registro=True, cx=0.0, pos_chuveiro=None, pos_registro=None):
    """Parede de azulejo azul-marinho, piso, registro cromado e chuveiro branco redondo.
    Devolve dict(raiz, registro_roda, chuveiro, bocal (mundo), parede, piso)."""
    raiz = vazio(pos, nome)
    parede = plano_vertical(largura, altura, cx, 0.0, Y_PAREDE, mat_azulejo(largura, altura), raiz, "parede_fundo")
    d = {"raiz": raiz, "parede": parede}
    if piso:
        bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, Y_PAREDE - 6.0, -0.002))
        p = bpy.context.object
        p.scale = (largura, 12.0, 1)
        _fim(p, "piso", mat("piso", (0.10, 0.18, 0.36), 0.28, coat=0.4), raiz)
        d["piso"] = p
        caixa((largura, 0.05, 0.16), (cx, Y_PAREDE - 0.03, 0.08), mat("rodape", (0.78, 0.84, 0.94), 0.35), 0.01, raiz,
              "rodape")
    if com_registro:
        d["registro_roda"] = construir_registro(raiz, pos_registro or POS_REGISTRO)
    if com_chuveiro:
        pc = pos_chuveiro or POS_CHUVEIRO
        d["chuveiro"] = construir_chuveiro_externo(raiz, pc)
        d["bocal"] = (pos[0] + pc[0], pos[1] + pc[1], pos[2] + pc[2] - 0.20)
    return d
