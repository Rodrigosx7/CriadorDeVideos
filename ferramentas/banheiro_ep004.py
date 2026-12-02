"""Banheiro mobiliado + hidraulica do EP004 v3 do Na Prática (Blender 5.x, bpy, SO CODIGO).

Espaco do contrato (metros, z para cima): interior x 2,60-4,85, y 2,40-5,85, piso z 0, teto z 2,70.
Camera da porta olha +y: esquerda = x 2,60 (bancada), direita = x 4,85 (vaso e janela).
NAO constroi paredes estruturais, janela nem porta (dono: casa_brasileira.py). Constroi revestimentos,
louças, box, objetos, braço do chuveiro, registro, caixa-d'água e o PVC.

Uso:
    import sys; sys.path.insert(0, r"<projeto>/ferramentas")
    import banheiro_ep004 as bn
    b = bn.construir_banheiro()                  # empty raiz "Banheiro"
    h = bn.construir_hidraulica()                # empty raiz "Hidraulica"
    r = bn.registro(b)                           # empty do registro (filho de b)
    bn.gira_registro(r, 90, frame=120)           # cruzeta gira em torno do eixo y (graus)
    bn.ponto_pega(r)                             # Vector mundo onde a mao segura a cruzeta
    pts = bn.caminho_agua()                      # lista de Vector (mundo): caixa -> entrada do chuveiro
    info = bn.caminho_info()                     # indices/distancias (registro etc.)
    bn.tubo_corte(h, 1.0, frame=300)             # janela de corte no trecho que SOBE (x 3,50), tubo cheio
    bn.pulso(h, 12.0, 15.0)                      # pulso azul andando pela agua (segundos; usa fps da cena)
    bn.pvc_translucido(h, 1.0, frame=300)        # opcional: PVC fica translucido p/ ver a agua em todo o caminho
    bn.separar_faixa_azulejo(b, 1.0, frame=270)  # faixa de azulejo da parede hidraulica (movel p/ revelar tubo)
    bn.luz_sol_janela()                          # sol de +x pela janela basculante (+ ceu procedural opcional)

Pecas: cada objeto tem a propriedade "peca" e nome "<raiz>.<peca>". Sao importantes:
  Banheiro.bancada / .cuba / .espelho / .gabinete / .cesto / .toalha / .vaso_* / .papeleira / .lixeira / .tapete
  Banheiro.box_* (vidros, perfis, trilho, puxador) / .azulejo_* / .nicho_* / .ralo / .esponja / .braco_* / .registro
  Hidraulica.caixa_* / .flange_* / .pvc_* / .joelho_* / .agua_*
"""
import math

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

# ---------------------------------------------------------------- contrato
X0, X1, Y0, Y1, ZT = 2.60, 4.85, 2.40, 5.85, 2.70
JATO = (3.70, 5.55, 2.10)           # ponta do braço (entrada do chuveiro)
BRACO_PAREDE = (3.70, 5.85, 2.15)   # braço sai da parede aqui
REGISTRO_C = (3.25, 5.85, 1.15)     # centro do registro (face da parede)
RALO = (3.70, 5.40, 0.0)
NICHO = (4.25, 5.85, 1.30)          # centro x, face da parede (y), centro z; abertura 0,60 x 0,30, fundo 0,10
NICHO_L, NICHO_A, NICHO_P = 0.60, 0.30, 0.10
PEGA_REGISTRO = (3.25, 5.755, 1.15)  # onde a mao segura a cruzeta (mundo, com raiz em (0,0,0))
JANELA = dict(x=(4.85, 5.00), yc=4.10, z=(1.60, 2.20), larg=0.60)
PORTA = dict(y=2.40, x=(2.75, 3.55))
# aberturas que a parede da CASA precisa ter (alem de janela e porta)
RECORTES_PAREDE = [
    dict(nome="nicho", x=(NICHO[0] - NICHO_L / 2, NICHO[0] + NICHO_L / 2), y=(5.85, 5.85 + NICHO_P),
         z=(NICHO[2] - NICHO_A / 2, NICHO[2] + NICHO_A / 2)),
]

# caminho da água (ponto -> indice): ver caminho_agua()
_CAM = [
    (3.70, 4.00, 3.20),   # 0 A flange na saída lateral inferior da caixa (face externa)
    (3.70, 4.60, 3.20),   # 1 B joelho
    (3.25, 4.60, 3.20),   # 2 C joelho
    (3.25, 5.92, 3.20),   # 3 D joelho (desce, atravessa a laje, embutido na alvenaria)
    (3.25, 5.92, 1.23),   # 4 E entrada do registro (por cima)
    (3.25, 5.92, 1.07),   # 5 G saída do registro (por baixo)
    (3.25, 5.92, 0.95),   # 6 H joelho
    (3.50, 5.92, 0.95),   # 7 I joelho
    (3.50, 5.92, 2.15),   # 8 J joelho (trecho que sobe, janela de corte)
    (3.70, 5.92, 2.15),   # 9 K joelho atrás do braço
    (3.70, 5.85, 2.15),   # 10 W saída na parede (conexão)
    (3.70, 5.55, 2.10),   # 11 L entrada do chuveiro
]
_JOELHOS = (1, 2, 3, 6, 7, 8, 9)
PVC_RO, PVC_RI = 0.016, 0.0135       # Ø externo 32 mm (soldável 25 mm real = 0,0125; 32 mm lê melhor em tela)
JATO_X, JATO_Z = 3.70, 1.60          # centro das gotas no vidro

AZUL_MARINHO = ((0.006, 0.016, 0.075), (0.011, 0.024, 0.10))
_ctx = {"raiz": None}


# ---------------------------------------------------------------- materiais
class NM:
    """Pequeno construtor de materiais por nós."""

    def __init__(self, nome):
        self.m = bpy.data.materials.new(nome)
        self.m.use_nodes = True
        self.nt = self.m.node_tree
        self.b = self.nt.nodes["Principled BSDF"]

    def n(self, tipo, **kw):
        nd = self.nt.nodes.new(tipo)
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def l(self, a, b):
        self.nt.links.new(a, b)

    def inp(self, nome, val):
        if nome in self.b.inputs:
            s = self.b.inputs[nome]
            if isinstance(val, (tuple, list)) and len(val) == 3 and s.type == "RGBA":
                val = (*val, 1)
            s.default_value = val

    def set(self, cor=None, rough=None, metal=None, coat=None, coat_r=None, spec=None, alpha=None, emis=None,
            emis_cor=None, sheen=None, ior=None):
        if cor is not None:
            self.inp("Base Color", cor)
        if rough is not None:
            self.inp("Roughness", rough)
        if metal is not None:
            self.inp("Metallic", metal)
        if coat is not None:
            self.inp("Coat Weight", coat)
        if coat_r is not None:
            self.inp("Coat Roughness", coat_r)
        if spec is not None:
            self.inp("Specular IOR Level", spec)
        if alpha is not None:
            self.inp("Alpha", alpha)
        if emis is not None:
            self.inp("Emission Strength", emis)
            self.inp("Emission Color", emis_cor or cor or (1, 1, 1))
        if sheen is not None:
            self.inp("Sheen Weight", sheen)
        if ior is not None:
            self.inp("IOR", ior)
        return self

    def blended(self):
        for attr, val in (("surface_render_method", "BLENDED"), ("use_transparency_overlap", True),
                          ("use_transparent_shadow", True), ("use_backface_culling", False)):
            try:
                setattr(self.m, attr, val)
            except Exception:
                pass
        return self

    def ruido(self, escala=8.0, detalhe=4.0, rug=0.5, coords=None):
        t = self.n("ShaderNodeTexNoise")
        t.inputs["Scale"].default_value = escala
        t.inputs["Detail"].default_value = detalhe
        t.inputs["Roughness"].default_value = rug
        if coords is not None:
            self.l(coords, t.inputs["Vector"])
        return t

    def faixa(self, valor_out, a0, a1, b0, b1, clamp=True):
        mr = self.n("ShaderNodeMapRange")
        mr.clamp = clamp
        mr.inputs["From Min"].default_value = a0
        mr.inputs["From Max"].default_value = a1
        mr.inputs["To Min"].default_value = b0
        mr.inputs["To Max"].default_value = b1
        self.l(valor_out, mr.inputs["Value"])
        return mr.outputs["Result"]

    def coord(self, tipo="Object"):
        tc = self.n("ShaderNodeTexCoord")
        return tc.outputs[tipo]

    def bump(self, altura, forca=0.3, dist=0.01):
        bp = self.n("ShaderNodeBump")
        bp.inputs["Strength"].default_value = forca
        bp.inputs["Distance"].default_value = dist
        self.l(altura, bp.inputs["Height"])
        self.l(bp.outputs["Normal"], self.b.inputs["Normal"])
        return bp

    def mistura(self, a, b, fator):
        mx = self.n("ShaderNodeMix", data_type="RGBA")
        sa = next(i for i in mx.inputs if i.name == "A" and i.type == "RGBA")
        sb = next(i for i in mx.inputs if i.name == "B" and i.type == "RGBA")
        self.l(fator, mx.inputs[0])
        if isinstance(a, tuple):
            sa.default_value = (*a, 1)
        else:
            self.l(a, sa)
        if isinstance(b, tuple):
            sb.default_value = (*b, 1)
        else:
            self.l(b, sb)
        return next(o for o in mx.outputs if o.type == "RGBA")


def mat_simples(nome, cor, rough=0.4, metal=0.0, coat=0.0, alpha=1.0, emis=0.0, sheen=0.0, var=0.0):
    m = NM(nome).set(cor=cor, rough=rough, metal=metal, coat=coat, sheen=sheen)
    if emis:
        m.set(emis=emis, emis_cor=cor)
    if alpha < 1.0:
        m.set(alpha=alpha).blended()
    if var:     # variação suave de rugosidade/cor (peça nunca fica "de plástico uniforme")
        t = m.ruido(30.0, 5.0)
        m.l(m.faixa(t.outputs["Fac"], 0.35, 0.65, max(rough - var, 0.02), rough + var), m.b.inputs["Roughness"])
    return m.m


def mat_cromo(nome="cromo"):
    m = NM(nome).set(cor=(0.92, 0.93, 0.95), rough=0.05, metal=1.0, coat=0.0)
    t = m.ruido(60.0, 3.0, coords=m.coord("Object"))
    m.l(m.faixa(t.outputs["Fac"], 0.3, 0.7, 0.025, 0.11), m.b.inputs["Roughness"])
    return m.m


def mat_aluminio(nome="aluminio"):
    m = NM(nome).set(cor=(0.74, 0.76, 0.79), rough=0.34, metal=1.0)
    mp = m.n("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (2.0, 90.0, 2.0)
    m.l(m.coord("Object"), mp.inputs["Vector"])
    t = m.ruido(30.0, 2.0)
    m.l(mp.outputs["Vector"], t.inputs["Vector"])
    m.l(m.faixa(t.outputs["Fac"], 0.3, 0.7, 0.22, 0.46), m.b.inputs["Roughness"])
    return m.m


def mat_louca(nome="louca", cor=(0.87, 0.89, 0.90)):
    m = NM(nome).set(cor=cor, rough=0.12, coat=0.55, coat_r=0.04, spec=0.6)
    t = m.ruido(14.0, 4.0, coords=m.coord("Object"))
    m.l(m.faixa(t.outputs["Fac"], 0.3, 0.7, 0.07, 0.2), m.b.inputs["Roughness"])
    return m.m


def mat_pedra(nome="pedra", cor=(0.80, 0.79, 0.76), veio=(0.32, 0.32, 0.35)):
    """Granito/mármore claro com veios: Noise + Wave distorcido -> rampa."""
    m = NM(nome).set(rough=0.1, coat=0.4, coat_r=0.06, spec=0.5)
    co = m.coord("Object")
    w = m.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="DIAGONAL", wave_profile="SIN")
    w.inputs["Scale"].default_value = 6.0
    w.inputs["Distortion"].default_value = 7.0
    w.inputs["Detail"].default_value = 5.0
    w.inputs["Detail Scale"].default_value = 1.6
    m.l(co, w.inputs["Vector"])
    v = m.faixa(w.outputs["Color"], 0.64, 0.68, 0.7, 0.0)           # veios finos
    gr = m.ruido(55.0, 6.0, coords=co)                                # grão
    cor_base = m.mistura(cor, (cor[0] * 0.78, cor[1] * 0.78, cor[2] * 0.8), m.faixa(gr.outputs["Fac"], 0.35, 0.65, 0, 1))
    cor_final = m.mistura(veio, cor_base, v)
    m.l(cor_final, m.b.inputs["Base Color"])
    m.l(m.faixa(gr.outputs["Fac"], 0.3, 0.7, 0.06, 0.2), m.b.inputs["Roughness"])
    return m.m


def mat_madeira(nome="madeira", cor=(0.50, 0.33, 0.18), escuro=(0.28, 0.16, 0.08), eixo_veio="y"):
    m = NM(nome).set(rough=0.42, coat=0.15, coat_r=0.3)
    mp = m.n("ShaderNodeMapping")
    esc = {"x": (1, 9, 9), "y": (9, 1, 9), "z": (9, 9, 1)}[eixo_veio]
    mp.inputs["Scale"].default_value = esc
    m.l(m.coord("Object"), mp.inputs["Vector"])
    w = m.n("ShaderNodeTexWave", wave_type="RINGS", rings_direction="SPHERICAL", wave_profile="SAW")
    w.inputs["Scale"].default_value = 11.0
    w.inputs["Distortion"].default_value = 3.0
    w.inputs["Detail"].default_value = 3.0
    m.l(mp.outputs["Vector"], w.inputs["Vector"])
    m.l(m.mistura(escuro, cor, m.faixa(w.outputs["Color"], 0.0, 1.0, 0.0, 1.0)), m.b.inputs["Base Color"])
    m.bump(w.outputs["Color"], 0.08, 0.01)
    return m.m


def mat_azulejo(nome, eixos="xz", tam=(0.30, 0.30), c1=AZUL_MARINHO[0], c2=AZUL_MARINHO[1], rejunte=(0.66, 0.64, 0.58),
                larg_rej=0.0035, rough=0.07, coat=0.5, sujeira=0.4, offset=0.0):
    """Azulejo/piso por coordenadas de MUNDO (juntas alinham entre peças), rejunte claro com sujeira."""
    m = NM(nome).set(cor=c1, rough=rough, coat=coat, coat_r=0.03, spec=0.6)
    pos = m.n("ShaderNodeNewGeometry").outputs["Position"]
    sep = m.n("ShaderNodeSeparateXYZ")
    m.l(pos, sep.inputs["Vector"])
    cb = m.n("ShaderNodeCombineXYZ")
    m.l(sep.outputs[eixos[0].upper()], cb.inputs["X"])
    m.l(sep.outputs[eixos[1].upper()], cb.inputs["Y"])
    br = m.n("ShaderNodeTexBrick", offset=offset, offset_frequency=2, squash=1.0, squash_frequency=2)
    br.inputs["Brick Width"].default_value = tam[0]
    br.inputs["Row Height"].default_value = tam[1]
    br.inputs["Mortar Size"].default_value = larg_rej
    br.inputs["Mortar Smooth"].default_value = 0.12
    br.inputs["Bias"].default_value = 0.0
    br.inputs["Color1"].default_value = (*c1, 1)
    br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*rejunte, 1)
    m.l(cb.outputs["Vector"], br.inputs["Vector"])
    # sujeira: manchas escuras multiplicadas (mais visível no rejunte claro) + escorrido
    sj = m.ruido(38.0, 6.0, coords=pos)
    sj2 = m.ruido(5.0, 3.0, coords=pos)
    mancha = m.faixa(sj.outputs["Fac"], 0.42, 0.72, 0.0, 1.0)
    grande = m.faixa(sj2.outputs["Fac"], 0.4, 0.7, 0.0, 1.0)
    k = m.n("ShaderNodeMath", operation="MULTIPLY")
    k.inputs[1].default_value = sujeira
    m.l(mancha, k.inputs[0])
    k2 = m.n("ShaderNodeMath", operation="MULTIPLY")
    m.l(k.outputs[0], k2.inputs[0])
    m.l(grande, k2.inputs[1])
    cor_suja = m.mistura(br.outputs["Color"], (0.10, 0.09, 0.07), k2.outputs[0])
    m.l(cor_suja, m.b.inputs["Base Color"])
    rr = m.n("ShaderNodeMix", data_type="FLOAT")
    rr.inputs["A"].default_value = 0.75     # rejunte áspero
    rr.inputs["B"].default_value = rough
    m.l(br.outputs["Factor"], rr.inputs["Factor"])
    m.l(rr.outputs["Result"], m.b.inputs["Roughness"])
    m.bump(br.outputs["Factor"], 0.35, 0.002)
    return m.m


def mat_vidro(nome="vidro", fosco=False):
    """Vidro do box. Claro: gotas (Voronoi) perto do jato, filetes verticais e faixas limpas; fosco: translúcido leitoso."""
    m = NM(nome).set(cor=(0.82, 0.93, 0.90), rough=0.03, spec=0.8, ior=1.45)
    if fosco:
        m.set(cor=(0.88, 0.92, 0.92))
        t = m.ruido(14.0, 4.0, coords=m.coord("Object"))
        m.l(m.faixa(t.outputs["Fac"], 0.3, 0.7, 0.42, 0.55), m.b.inputs["Alpha"])
        m.l(m.faixa(t.outputs["Fac"], 0.3, 0.7, 0.38, 0.55), m.b.inputs["Roughness"])
        m.set(cor=(0.55, 0.62, 0.62))
        return m.blended().m
    pos = m.n("ShaderNodeNewGeometry").outputs["Position"]

    def vor(escala_xyz, a, b):
        mp = m.n("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = escala_xyz
        m.l(pos, mp.inputs["Vector"])
        vo = m.n("ShaderNodeTexVoronoi", feature="F1")
        vo.inputs["Scale"].default_value = 1.0
        m.l(mp.outputs["Vector"], vo.inputs["Vector"])
        return m.faixa(vo.outputs["Distance"], a, b, 1.0, 0.0)

    gotas = vor((58, 58, 58), 0.11, 0.27)
    filete = vor((46, 2, 5.5), 0.07, 0.17)          # trilhas verticais
    # densidade: concentrada perto do jato + manchas de ruído + faixas limpas
    d = m.n("ShaderNodeVectorMath", operation="SUBTRACT")
    d.inputs[1].default_value = (JATO_X, 0, JATO_Z)
    m.l(pos, d.inputs[0])
    es = m.n("ShaderNodeVectorMath", operation="MULTIPLY")
    es.inputs[1].default_value = (1.0, 0.0, 0.75)
    m.l(d.outputs[0], es.inputs[0])
    ln = m.n("ShaderNodeVectorMath", operation="LENGTH")
    m.l(es.outputs[0], ln.inputs[0])
    perto = m.faixa(ln.outputs["Value"], 0.10, 0.80, 1.0, 0.0)
    nz = m.ruido(5.0, 3.0, coords=pos)
    patch = m.faixa(nz.outputs["Fac"], 0.42, 0.62, 0.0, 1.0)
    w = m.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", wave_profile="SIN")
    w.inputs["Scale"].default_value = 4.0
    w.inputs["Distortion"].default_value = 4.0
    m.l(pos, w.inputs["Vector"])
    limpo = m.faixa(w.outputs["Color"], 0.38, 0.62, 0.0, 1.0)      # 0 = faixa limpa
    dens = m.n("ShaderNodeMath", operation="ADD")
    m.l(perto, dens.inputs[0])
    pm = m.n("ShaderNodeMath", operation="MULTIPLY")
    pm.inputs[1].default_value = 0.35
    m.l(patch, pm.inputs[0])
    m.l(pm.outputs[0], dens.inputs[1])
    dd = m.n("ShaderNodeMath", operation="MULTIPLY")
    m.l(dens.outputs[0], dd.inputs[0])
    m.l(limpo, dd.inputs[1])
    mx = m.n("ShaderNodeMath", operation="MAXIMUM")
    g1 = m.n("ShaderNodeMath", operation="MULTIPLY")
    m.l(gotas, g1.inputs[0])
    m.l(dd.outputs[0], g1.inputs[1])
    g2 = m.n("ShaderNodeMath", operation="MULTIPLY")
    g2.inputs[1].default_value = 0.7
    m.l(filete, g2.inputs[0])
    g3 = m.n("ShaderNodeMath", operation="MULTIPLY")
    m.l(g2.outputs[0], g3.inputs[0])
    m.l(dd.outputs[0], g3.inputs[1])
    m.l(g1.outputs[0], mx.inputs[0])
    m.l(g3.outputs[0], mx.inputs[1])
    al = m.n("ShaderNodeMath", operation="MULTIPLY_ADD")
    al.inputs[1].default_value = 0.35
    al.inputs[2].default_value = 0.04
    m.l(mx.outputs[0], al.inputs[0])
    m.l(al.outputs[0], m.b.inputs["Alpha"])
    m.bump(mx.outputs[0], 0.7, 0.003)
    return m.blended().m


def mat_toalha(nome="toalha", cor=(0.10, 0.40, 0.44)):
    m = NM(nome).set(cor=cor, rough=0.95, sheen=0.6)
    co = m.coord("Object")
    t = m.ruido(260.0, 2.0, coords=co)
    m.bump(t.outputs["Fac"], 0.5, 0.004)
    w = m.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="Z", wave_profile="SIN")
    w.inputs["Scale"].default_value = 3.0
    w.inputs["Distortion"].default_value = 0.0
    m.l(co, w.inputs["Vector"])
    listra = m.faixa(w.outputs["Color"], 0.8, 0.9, 0.0, 1.0)
    m.l(m.mistura(cor, (0.80, 0.80, 0.76), listra), m.b.inputs["Base Color"])
    return m.m


def mat_tapete(nome="tapete", cor=(0.84, 0.80, 0.68)):
    m = NM(nome).set(cor=cor, rough=1.0, sheen=0.5)
    co = m.coord("Object")
    w = m.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", wave_profile="SAW")
    w.inputs["Scale"].default_value = 10.0
    w.inputs["Distortion"].default_value = 0.6
    m.l(co, w.inputs["Vector"])
    m.l(m.mistura((0.55, 0.60, 0.62), cor, m.faixa(w.outputs["Color"], 0.55, 0.7, 1.0, 0.0)), m.b.inputs["Base Color"])
    t = m.ruido(170.0, 3.0, coords=co)
    m.bump(t.outputs["Fac"], 0.8, 0.004)
    return m.m


def mat_cesto(nome="cesto"):
    m = NM(nome).set(rough=0.7)
    uv = m.n("ShaderNodeUVMap")
    mp = m.n("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.0, 1.0, 1.0)
    m.l(uv.outputs["UV"], mp.inputs["Vector"])
    br = m.n("ShaderNodeTexBrick", offset=0.5, offset_frequency=2, squash=1.0, squash_frequency=2)
    br.inputs["Brick Width"].default_value = 0.075
    br.inputs["Row Height"].default_value = 0.05
    br.inputs["Mortar Size"].default_value = 0.006
    br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Color1"].default_value = (0.50, 0.32, 0.15, 1)
    br.inputs["Color2"].default_value = (0.66, 0.45, 0.22, 1)
    br.inputs["Mortar"].default_value = (0.07, 0.04, 0.02, 1)
    m.l(mp.outputs["Vector"], br.inputs["Vector"])
    m.l(br.outputs["Color"], m.b.inputs["Base Color"])
    m.bump(br.outputs["Color"], 1.0, 0.012)
    return m.m


def mat_pvc(nome="pvc_marrom"):
    m = NM(nome).set(cor=(0.36, 0.165, 0.06), rough=0.3, coat=0.25, coat_r=0.2)
    t = m.ruido(14.0, 3.0, coords=m.coord("Object"))
    m.l(m.mistura((0.30, 0.13, 0.045), (0.42, 0.20, 0.075), m.faixa(t.outputs["Fac"], 0.3, 0.7, 0, 1)), m.b.inputs["Base Color"])
    return m.m


def mat_agua_tubo(nome="agua_tubo"):
    return NM(nome).set(cor=(0.30, 0.62, 1.0), rough=0.04, alpha=0.6, emis=0.5, emis_cor=(0.25, 0.55, 1.0), ior=1.33).blended().m


def mat_pulso(nome="pulso_azul"):
    return NM(nome).set(cor=(0.3, 0.7, 1.0), rough=0.2, emis=9.0, emis_cor=(0.25, 0.65, 1.0), alpha=0.9).blended().m


def mat_polietileno(nome="polietileno_azul"):
    m = NM(nome).set(cor=(0.025, 0.22, 0.62), rough=0.38, coat=0.1, sheen=0.2, spec=0.5)
    t = m.ruido(6.0, 5.0, coords=m.coord("Object"))
    m.l(m.mistura((0.02, 0.17, 0.52), (0.035, 0.26, 0.70), m.faixa(t.outputs["Fac"], 0.3, 0.7, 0, 1)), m.b.inputs["Base Color"])
    m.l(m.faixa(t.outputs["Fac"], 0.3, 0.7, 0.3, 0.5), m.b.inputs["Roughness"])
    return m.m


# ---------------------------------------------------------------- geometria
def _suave(o, bevel=0.0, seg=3):
    if bevel:
        mb = o.modifiers.new("bevel", "BEVEL")
        mb.width = bevel
        mb.segments = seg
        mb.limit_method = "ANGLE"
        mb.angle_limit = math.radians(35)
        for p in o.data.polygons:
            p.use_smooth = True
        try:
            mw = o.modifiers.new("normais", "WEIGHTED_NORMAL")
            mw.keep_sharp = True
        except Exception:
            pass
    else:
        for p in o.data.polygons:
            p.use_smooth = True


def _reg(o, nome, mat=None, pai=None):
    raiz = _ctx["raiz"]
    o.name = f"{raiz.name}.{nome}"
    o["peca"] = nome
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for mm in mat:
                o.data.materials.append(mm)
        else:
            o.data.materials.append(mat)
    o.parent = pai or raiz
    if pai is not None:
        o.matrix_parent_inverse = pai.matrix_world.inverted()
    return o


def _objeto(bm, nome, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    me.update()
    o = bpy.data.objects.new(nome, me)
    bpy.context.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    return o


def caixa(nome, tam, loc, mat, bevel=0.0, pai=None, rot=(0, 0, 0), seg=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=tam, verts=bm.verts)
    o = _objeto(bm, nome, loc, rot)
    _suave(o, min(bevel, min(tam) * 0.45) if bevel else 0.0, seg)
    return _reg(o, nome, mat, pai)


def caixa_ab(nome, a, b, mat, bevel=0.0, pai=None):
    """Caixa entre dois cantos opostos (mundo)."""
    lo = [min(a[i], b[i]) for i in range(3)]
    hi = [max(a[i], b[i]) for i in range(3)]
    return caixa(nome, [hi[i] - lo[i] for i in range(3)], [(hi[i] + lo[i]) / 2 for i in range(3)], mat, bevel, pai)


_ROT_EIXO = {"z": (0, 0, 0), "x": (0, math.pi / 2, 0), "y": (-math.pi / 2, 0, 0)}


def cil(nome, raio, alt, loc, mat, eixo="z", seg=32, bevel=0.0, raio2=None, pai=None, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=raio,
                          radius2=raio if raio2 is None else raio2, depth=alt)
    o = _objeto(bm, nome, loc, rot if rot is not None else _ROT_EIXO[eixo])
    _suave(o, bevel, 2)
    return _reg(o, nome, mat, pai)


def cil_entre(nome, p0, p1, raio, mat, seg=20, bevel=0.0, pai=None):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    up = "X" if abs(d.normalized().y) > 0.99 else "Y"
    q = d.to_track_quat("Z", up)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=raio, radius2=raio, depth=d.length)
    o = _objeto(bm, nome, (p0 + p1) / 2)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = q
    _suave(o, bevel, 2)
    return _reg(o, nome, mat, pai)


def esfera(nome, raio, loc, mat, esc=(1, 1, 1), seg=24, pai=None, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(8, seg // 2), radius=raio)
    bmesh.ops.scale(bm, vec=esc, verts=bm.verts)
    o = _objeto(bm, nome, loc, rot)
    _suave(o)
    return _reg(o, nome, mat, pai)


def lathe(nome, perfil, loc, mat, seg=48, esc=(1, 1, 1), rot=(0, 0, 0), bevel=0.0, pai=None, desloca=(0, 0, 0)):
    """Torno: perfil [(raio, z), ...] girado em z. Gera UV (u = ângulo, v = ordem do perfil)."""
    bm = bmesh.new()
    n = len(perfil)
    aneis = []
    for j in range(seg):
        a = 2 * math.pi * j / seg
        ca, sa = math.cos(a), math.sin(a)
        ring, cache = [], {}
        for k, (r, z) in enumerate(perfil):
            if r < 1e-7:
                if z not in cache:
                    cache[z] = bm.verts.new((0, 0, z))
                ring.append(cache[z])
            else:
                ring.append(bm.verts.new((r * ca, r * sa, z)))
        aneis.append(ring)
    uvl = bm.loops.layers.uv.new("UVMap")
    for j in range(seg):
        j2 = (j + 1) % seg
        for k in range(n - 1):
            vs = [aneis[j][k], aneis[j2][k], aneis[j2][k + 1], aneis[j][k + 1]]
            uvs = [(j / seg, k / (n - 1)), ((j + 1) / seg, k / (n - 1)), ((j + 1) / seg, (k + 1) / (n - 1)), (j / seg, (k + 1) / (n - 1))]
            vu, uu, seen = [], [], set()
            for v, uv in zip(vs, uvs):
                if v.index in seen and False:
                    continue
                vu.append(v)
                uu.append(uv)
            # remove verts duplicados consecutivos (r = 0)
            vv, uq = [], []
            for i2, v in enumerate(vu):
                if vv and vv[-1] is v:
                    continue
                vv.append(v)
                uq.append(uu[i2])
            if len(vv) > 1 and vv[0] is vv[-1]:
                vv.pop()
                uq.pop()
            if len(vv) < 3 or len(set(id(x) for x in vv)) < len(vv):
                continue
            try:
                f = bm.faces.new(vv)
            except ValueError:
                continue
            for lo, uv in zip(f.loops, uq):
                lo[uvl].uv = uv
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if esc != (1, 1, 1) or desloca != (0, 0, 0):
        bmesh.ops.transform(bm, matrix=Matrix.Translation(desloca) @ Matrix.Diagonal((*esc, 1)), verts=bm.verts)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _objeto(bm, nome, loc, rot)
    _suave(o, bevel, 2)
    return _reg(o, nome, mat, pai)


def toro(nome, R, r, loc, mat, eixo="z", seg=40, pai=None, esc=(1, 1, 1)):
    perfil = [(R + r * math.cos(2 * math.pi * i / 14), r * math.sin(2 * math.pi * i / 14)) for i in range(15)]
    return lathe(nome, perfil, loc, mat, seg=seg, rot=_ROT_EIXO[eixo], pai=pai, esc=esc)


def prisma(nome, pts, z0, z1, mat, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, pai=None):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z0)) for x, y in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    vt = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=vt)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _objeto(bm, nome, loc, rot)
    _suave(o, bevel, 2)
    return _reg(o, nome, mat, pai)


def curva(nome, pts, raio, mat, pai=None, res=4):
    cd = bpy.data.curves.new(nome, "CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = raio
    cd.bevel_resolution = res
    cd.use_fill_caps = True
    sp = cd.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, (x, y, z) in zip(sp.points, pts):
        p.co = (x, y, z, 1)
    o = bpy.data.objects.new(nome, cd)
    bpy.context.collection.objects.link(o)
    cd.materials.append(mat)
    return _reg(o, nome, None, pai)


def vazio(nome, loc=(0, 0, 0), pai=None):
    o = bpy.data.objects.new(nome, None)
    o.empty_display_type = "PLAIN_AXES"
    o.empty_display_size = 0.1
    bpy.context.collection.objects.link(o)
    o.location = loc
    return _reg(o, nome, None, pai)


def _nova_raiz(nome, local):
    o = bpy.data.objects.new(nome, None)
    o.empty_display_type = "PLAIN_AXES"
    o.empty_display_size = 0.3
    bpy.context.collection.objects.link(o)
    o.location = local
    _ctx["raiz"] = o
    return o


# ---------------------------------------------------------------- banheiro
def construir_banheiro(local=(0, 0, 0), nome="Banheiro", chuveiro_provisorio=False):
    """Interior mobiliado. Coordenadas ABSOLUTAS do contrato (a raiz fica em `local`, normalmente (0,0,0))."""
    R = _nova_raiz(nome, local)
    R["tipo"] = "banheiro_ep004"
    cromo, alu = mat_cromo(), mat_aluminio()
    louca = mat_louca()
    pedra = mat_pedra()
    branco = mat_simples("plastico_branco", (0.85, 0.86, 0.86), 0.35, coat=0.2, var=0.08)

    # ---------- revestimentos e piso
    azul = lambda eixos, nm: mat_azulejo(nm, eixos, (0.30, 0.30), *AZUL_MARINHO, rough=0.06, coat=0.6, sujeira=0.5)
    claro = lambda eixos, nm: mat_azulejo(nm, eixos, (0.30, 0.45), (0.86, 0.83, 0.76), (0.89, 0.86, 0.80),
                                          rejunte=(0.62, 0.60, 0.55), rough=0.14, coat=0.3, larg_rej=0.003)
    piso_c = mat_azulejo("piso_claro", "xy", (0.45, 0.45), (0.66, 0.64, 0.60), (0.70, 0.68, 0.63), rejunte=(0.40, 0.38, 0.34),
                         rough=0.22, coat=0.25, larg_rej=0.004, sujeira=0.35)
    piso_box = mat_azulejo("piso_box", "xy", (0.10, 0.10), (0.010, 0.022, 0.085), (0.016, 0.03, 0.11), rejunte=(0.40, 0.40, 0.38),
                           rough=0.1, coat=0.5, larg_rej=0.003, sujeira=0.9)
    caixa_ab("piso", (X0, Y0, -0.02), (X1, 4.90, 0.0), piso_c)
    caixa_ab("piso_box", (X0, 4.90, -0.02), (X1, Y1, 0.0), piso_box)
    caixa_ab("soleira", (X0, 4.86, 0.0), (X1, 4.94, 0.018), mat_pedra("soleira", (0.55, 0.55, 0.54)), 0.004)

    e = 0.010
    ZH = 1.50                      # altura do revestimento claro fora do box
    ZTOP = ZT
    # fora do box: parede esquerda (x=2,60), direita (x=4,85, abaixo da janela), frente (y=2,40) dos dois lados da porta
    caixa_ab("revest_claro_esq", (X0, Y0, 0), (X0 + e, 4.90, ZH), claro("yz", "claro_yz"))
    caixa_ab("revest_claro_dir", (X1 - e, Y0, 0), (X1, 4.90, ZH), claro("yz", "claro_yz_d"))
    caixa_ab("revest_claro_frente_a", (X0, Y0, 0), (PORTA["x"][0], Y0 + e, ZH), claro("xz", "claro_xz_a"))
    caixa_ab("revest_claro_frente_b", (PORTA["x"][1], Y0, 0), (X1, Y0 + e, ZH), claro("xz", "claro_xz_b"))
    fr = mat_simples("friso", (0.14, 0.15, 0.20), 0.25, coat=0.4)
    for nm, a, b in (("friso_esq", (X0, Y0, ZH), (X0 + e * 1.4, 4.90, ZH + 0.025)),
                     ("friso_dir", (X1 - e * 1.4, Y0, ZH), (X1, 4.90, ZH + 0.025)),
                     ("friso_fa", (X0, Y0, ZH), (PORTA["x"][0], Y0 + e * 1.4, ZH + 0.025)),
                     ("friso_fb", (PORTA["x"][1], Y0, ZH), (X1, Y0 + e * 1.4, ZH + 0.025))):
        caixa_ab(nm, a, b, fr, 0.002)

    # box: azulejo azul-marinho do piso ao teto
    caixa_ab("azulejo_esq", (X0, 4.90, 0), (X0 + e, Y1, ZTOP), azul("yz", "azul_yz_e"))
    caixa_ab("azulejo_dir", (X1 - e, 4.90, 0), (X1, Y1, ZTOP), azul("yz", "azul_yz_d"))
    yf = Y1 - e
    nx0, nx1 = NICHO[0] - NICHO_L / 2, NICHO[0] + NICHO_L / 2
    nz0, nz1 = NICHO[2] - NICHO_A / 2, NICHO[2] + NICHO_A / 2
    FX0, FX1 = 3.00, 3.80          # faixa da parede hidráulica (movível)
    azf = azul("xz", "azul_xz")
    caixa_ab("azulejo_fundo_esq", (X0, yf, 0), (FX0, Y1, ZTOP), azf)
    fa = caixa_ab("azulejo_faixa_hidraulica", (FX0, yf, 0), (FX1, Y1, ZTOP), azf)
    caixa_ab("azulejo_fundo_c1", (FX1, yf, 0), (X1, Y1, nz0), azf)
    caixa_ab("azulejo_fundo_c2", (FX1, yf, nz1), (X1, Y1, ZTOP), azf)
    caixa_ab("azulejo_fundo_c3", (FX1, yf, nz0), (nx0, Y1, nz1), azf)
    caixa_ab("azulejo_fundo_c4", (nx1, yf, nz0), (X1, Y1, nz1), azf)
    # nicho embutido (forro de azulejo; a parede da CASA precisa ter o vão: RECORTES_PAREDE)
    yb = Y1 + NICHO_P
    caixa_ab("nicho_fundo", (nx0, yb - e, nz0), (nx1, yb, nz1), azul("xz", "azul_nicho_f"))
    caixa_ab("nicho_base", (nx0, Y1, nz0), (nx1, yb, nz0 + e), azul("xy", "azul_nicho_b"))
    caixa_ab("nicho_topo", (nx0, Y1, nz1 - e), (nx1, yb, nz1), azul("xy", "azul_nicho_t"))
    caixa_ab("nicho_lado_e", (nx0, Y1, nz0), (nx0 + e, yb, nz1), azul("yz", "azul_nicho_e"))
    caixa_ab("nicho_lado_d", (nx1 - e, Y1, nz0), (nx1, yb, nz1), azul("yz", "azul_nicho_d"))
    # moldura de alumínio do nicho
    for nm, a, b in (("nicho_mold_b", (nx0 - 0.012, Y1 - 0.016, nz0 - 0.012), (nx1 + 0.012, Y1 - 0.004, nz0)),
                     ("nicho_mold_t", (nx0 - 0.012, Y1 - 0.016, nz1), (nx1 + 0.012, Y1 - 0.004, nz1 + 0.012)),
                     ("nicho_mold_e", (nx0 - 0.012, Y1 - 0.016, nz0), (nx0, Y1 - 0.004, nz1)),
                     ("nicho_mold_d", (nx1, Y1 - 0.016, nz0), (nx1 + 0.012, Y1 - 0.004, nz1))):
        caixa_ab(nm, a, b, alu, 0.002)

    # conteúdo do nicho: dois frascos de alturas diferentes, saboneteira com sabonete gasto
    zb = nz0 + e
    yfr = Y1 + 0.045
    f1 = mat_simples("frasco_a", (0.04, 0.38, 0.40), 0.30, coat=0.3, var=0.05)
    f2 = mat_simples("frasco_b", (0.88, 0.80, 0.70), 0.35, coat=0.2, var=0.05)
    tampa = mat_simples("tampa_frasco", (0.90, 0.90, 0.88), 0.28, coat=0.3)
    rotulo = mat_simples("rotulo", (0.93, 0.92, 0.88), 0.5)
    lathe("frasco_alto", [(0, 0), (0.026, 0), (0.031, 0.01), (0.032, 0.14), (0.027, 0.18), (0.014, 0.195), (0.014, 0.205), (0, 0.205)],
          (4.12, yfr, zb), f1, esc=(1.12, 0.78, 1), bevel=0.0015)
    lathe("frasco_alto_tampa", [(0, 0.2), (0.0155, 0.2), (0.0155, 0.226), (0.012, 0.232), (0, 0.232)], (4.12, yfr, zb), tampa, esc=(1.12, 0.78, 1))
    caixa("frasco_alto_rotulo", (0.05, 0.001, 0.07), (4.12, yfr - 0.0258, zb + 0.09), rotulo)
    lathe("frasco_baixo", [(0, 0), (0.029, 0), (0.034, 0.01), (0.035, 0.09), (0.031, 0.12), (0.016, 0.132), (0, 0.132)],
          (4.225, yfr, zb), f2, esc=(1.05, 0.8, 1), bevel=0.0015)
    lathe("frasco_baixo_tampa", [(0, 0.128), (0.0175, 0.128), (0.0175, 0.152), (0.014, 0.158), (0, 0.158)], (4.225, yfr, zb), tampa, esc=(1.05, 0.8, 1))
    caixa("frasco_baixo_rotulo", (0.055, 0.001, 0.05), (4.225, yfr - 0.0282, zb + 0.06), rotulo)
    # saboneteira (louça) + sabonete gasto
    lathe("saboneteira", [(0, 0), (0.062, 0.0), (0.066, 0.008), (0.066, 0.016), (0.056, 0.016), (0.056, 0.01), (0, 0.01)],
          (4.43, yfr + 0.005, zb), louca, esc=(1.0, 0.72, 1))
    msab = NM("sabonete").set(cor=(0.88, 0.62, 0.62), rough=0.28, coat=0.4)
    msab.inp("Subsurface Weight", 0.3)
    nzs = msab.ruido(60.0, 5.0, coords=msab.coord("Object"))
    msab.bump(nzs.outputs["Fac"], 0.5, 0.002)
    so = esfera("sabonete_gasto", 0.04, (4.43, yfr + 0.005, zb + 0.020), msab.m, esc=(1.1, 0.72, 0.28))
    # esponja pendurada (gancho, cordão, bucha)
    caixa("gancho_base", (0.03, 0.006, 0.03), (4.72, Y1 - e - 0.003, 1.78), cromo, 0.002)
    cil_entre("gancho", (4.72, Y1 - e - 0.006, 1.78), (4.72, Y1 - e - 0.035, 1.78), 0.004, cromo)
    cil_entre("gancho_ponta", (4.72, Y1 - e - 0.035, 1.78), (4.72, Y1 - e - 0.035, 1.755), 0.004, cromo)
    cil_entre("esponja_cordao", (4.72, Y1 - e - 0.035, 1.76), (4.72, Y1 - e - 0.035, 1.64), 0.0022, mat_simples("cordao", (0.1, 0.1, 0.1), 0.6))
    mes = NM("esponja").set(cor=(0.85, 0.72, 0.18), rough=0.9)
    v = mes.n("ShaderNodeTexVoronoi")
    v.inputs["Scale"].default_value = 90
    mes.l(mes.coord("Object"), v.inputs["Vector"])
    mes.bump(v.outputs["Distance"], 1.0, 0.004)
    mes.l(mes.mistura((0.62, 0.50, 0.08), (0.92, 0.80, 0.25), mes.faixa(v.outputs["Distance"], 0.1, 0.5, 0, 1)), mes.b.inputs["Base Color"])
    esp = esfera("esponja", 0.055, (4.72, Y1 - e - 0.04, 1.58), mes.m, esc=(0.6, 0.38, 1.0), seg=20)

    # ralo no piso do box
    cil("ralo_corpo", 0.062, 0.006, (RALO[0], RALO[1], 0.002), cromo, seg=48, bevel=0.0015)
    for k in range(10):
        a = 2 * math.pi * k / 10
        caixa("ralo_fenda", (0.03, 0.005, 0.004), (RALO[0] + 0.03 * math.cos(a), RALO[1] + 0.03 * math.sin(a), 0.0055),
              mat_simples("ralo_fundo", (0.01, 0.01, 0.012), 0.8), rot=(0, 0, a))
    cil("ralo_centro", 0.012, 0.0065, (RALO[0], RALO[1], 0.0035), cromo, seg=24)

    # ---------- box de vidro
    vi_claro = mat_vidro("vidro_claro")
    vi_fosco = mat_vidro("vidro_fosco", fosco=True)
    YG, YF = 4.895, 4.935
    ZBX, ZTX = 0.04, 1.99
    # trilho inferior, guia superior, perfis na parede
    caixa_ab("box_trilho_base", (X0, 4.875, 0.018), (X1, 4.955, 0.032), alu, 0.003)
    for k, yy in enumerate((4.885, 4.915, 4.945)):
        caixa_ab(f"box_trilho_nervura{k}", (X0, yy - 0.004, 0.032), (X1, yy + 0.004, 0.052), alu, 0.002)
    caixa_ab("box_guia_sup", (X0, 4.875, ZTX), (X1, 4.955, ZTX + 0.04), alu, 0.004)
    caixa_ab("box_perfil_esq", (X0, 4.875, 0.018), (X0 + 0.022, 4.955, ZTX + 0.04), alu, 0.003)
    caixa_ab("box_perfil_dir", (X1 - 0.022, 4.875, 0.018), (X1, 4.955, ZTX + 0.04), alu, 0.003)
    # painel fixo (direita)
    caixa_ab("box_vidro_fixo_baixo", (3.40, YF - 0.004, ZBX + 0.01), (X1 - 0.022, YF + 0.004, 0.90), vi_fosco)
    caixa_ab("box_vidro_fixo_alto", (3.40, YF - 0.004, 0.90), (X1 - 0.022, YF + 0.004, ZTX), vi_claro)
    caixa_ab("box_perfil_fixo", (3.385, YF - 0.012, ZBX), (3.405, YF + 0.012, ZTX), alu, 0.002)
    # porta de correr (esquerda), na frente do fixo
    DX0, DX1 = X0 + 0.022, 3.42
    caixa_ab("box_porta_vidro_baixo", (DX0 + 0.03, YG - 0.004, ZBX + 0.035), (DX1 - 0.03, YG + 0.004, 0.90), vi_fosco)
    caixa_ab("box_porta_vidro_alto", (DX0 + 0.03, YG - 0.004, 0.90), (DX1 - 0.03, YG + 0.004, ZTX - 0.035), vi_claro)
    for nm, a, b in (("box_porta_moldura_sup", (DX0, YG - 0.011, ZTX - 0.035), (DX1, YG + 0.011, ZTX)),
                     ("box_porta_moldura_inf", (DX0, YG - 0.011, ZBX), (DX1, YG + 0.011, ZBX + 0.06)),
                     ("box_porta_moldura_e", (DX0, YG - 0.011, ZBX), (DX0 + 0.03, YG + 0.011, ZTX)),
                     ("box_porta_moldura_d", (DX1 - 0.03, YG - 0.011, ZBX), (DX1, YG + 0.011, ZTX))):
        caixa_ab(nm, a, b, alu, 0.0025)
    for xr in (DX0 + 0.06, DX1 - 0.06):                                   # roldanas no topo
        cil("box_roldana", 0.014, 0.008, (xr, YG, ZTX + 0.012), mat_simples("roldana", (0.05, 0.05, 0.05), 0.5), eixo="y", seg=20)
    # puxador (barra vertical afastada do vidro)
    for zz in (1.00, 1.38):
        cil_entre("box_puxador_poste", (DX1 - 0.02, YG - 0.011, zz), (DX1 - 0.02, YG - 0.04, zz), 0.0055, cromo)
    cil_entre("box_puxador", (DX1 - 0.02, YG - 0.04, 0.94), (DX1 - 0.02, YG - 0.04, 1.44), 0.0085, cromo)

    # ---------- bancada, cuba, torneira, espelho, gabinete
    CX0, CX1, CY0, CY1, ZC = X0, 3.12, 3.00, 4.20, 0.85
    madeira = mat_madeira("madeira_gabinete")
    caixa_ab("gabinete_corpo", (CX0, CY0, 0.10), (CX1 - 0.02, CY1, 0.60), madeira, 0.004)
    caixa_ab("gabinete_rodape", (CX0, CY0 + 0.01, 0), (CX1 - 0.07, CY1 - 0.01, 0.10), mat_simples("rodape_escuro", (0.08, 0.07, 0.07), 0.6))
    ym = (CY0 + CY1) / 2
    for k, (ya, yb2) in enumerate(((CY0 + 0.012, ym - 0.003), (ym + 0.003, CY1 - 0.012))):
        caixa_ab(f"gabinete_porta{k}", (CX1 - 0.03, ya, 0.115), (CX1, yb2, ZC - 0.05), madeira, 0.004)
        yh = yb2 - 0.04 if k == 0 else ya + 0.04
        for zz in (0.58, 0.74):
            cil_entre(f"gabinete_puxador_poste{k}", (CX1, yh, zz), (CX1 + 0.025, yh, zz), 0.004, cromo)
        cil_entre(f"gabinete_puxador{k}", (CX1 + 0.025, yh, 0.55), (CX1 + 0.025, yh, 0.77), 0.0075, cromo)
    # tampo de pedra com recorte da cuba (boolean)
    tam = caixa_ab("bancada", (CX0, CY0 - 0.015, ZC - 0.035), (CX1 + 0.015, CY1 + 0.015, ZC), pedra, 0.004)
    cx, cy = 2.86, 3.60
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=1.0, radius2=1.0, depth=0.2)
    bmesh.ops.scale(bm, vec=(0.19, 0.225, 1), verts=bm.verts)
    cutter = _objeto(bm, "corte_cuba", (cx, cy, ZC))
    _reg(cutter, "corte_cuba")
    cutter.hide_render = True
    cutter.hide_viewport = True
    bo = tam.modifiers.new("cuba", "BOOLEAN")
    bo.operation = "DIFFERENCE"
    bo.object = cutter
    bo.solver = "EXACT"
    tam.modifiers.move(len(tam.modifiers) - 1, 0)
    # cuba embutida (louça), com borda, fundo e ralo
    lathe("cuba", [(0.195, ZC + 0.0), (0.205, ZC - 0.003), (0.205, ZC - 0.012), (0.19, ZC - 0.018), (0.17, ZC - 0.08), (0.10, ZC - 0.14),
                   (0.0, ZC - 0.15), (0.0, ZC - 0.148), (0.095, ZC - 0.138), (0.162, ZC - 0.078), (0.182, ZC - 0.013), (0.185, ZC)],
          (cx, cy, 0), louca, esc=(0.97, 1.16, 1), seg=48)
    cil("cuba_ralo", 0.022, 0.004, (cx, cy, ZC - 0.146), cromo, seg=24)
    # torneira (misturador de bancada com bico arqueado e alavanca)
    tx, ty = X0 + 0.085, cy
    cil("torneira_base", 0.028, 0.045, (tx, ty, ZC + 0.0225), cromo, seg=32, bevel=0.003)
    pts = [(tx, ty, ZC + 0.04), (tx, ty, ZC + 0.14)]
    for a in range(0, 100, 10):
        pts.append((tx + 0.075 * (1 - math.cos(math.radians(a))), ty, ZC + 0.14 + 0.045 * math.sin(math.radians(a))))
    pts.append((tx + 0.15, ty, ZC + 0.10))
    curva("torneira_bico", pts, 0.0095, cromo)
    cil_entre("torneira_alavanca", (tx, ty, ZC + 0.095), (tx - 0.01, ty + 0.075, ZC + 0.115), 0.0065, cromo)
    esfera("torneira_alavanca_ponta", 0.0085, (tx - 0.01, ty + 0.075, ZC + 0.115), cromo)
    # espelho com moldura fina
    espelho_m = NM("espelho").set(cor=(0.88, 0.92, 0.93), rough=0.012, metal=1.0).m
    caixa_ab("espelho", (X0 + 0.004, 3.10, 1.12), (X0 + 0.012, 4.10, 2.05), espelho_m)
    for nm, a, b in (("espelho_mold_b", (X0, 3.085, 1.10), (X0 + 0.018, 4.115, 1.12)),
                     ("espelho_mold_t", (X0, 3.085, 2.05), (X0 + 0.018, 4.115, 2.07)),
                     ("espelho_mold_n", (X0, 3.085, 1.12), (X0 + 0.018, 3.10, 2.05)),
                     ("espelho_mold_s", (X0, 4.10, 1.12), (X0 + 0.018, 4.115, 2.05))):
        caixa_ab(nm, a, b, alu, 0.002)

    # objetos sobre a pedra
    verde = mat_simples("sabonete_liq", (0.72, 0.84, 0.50), 0.18, coat=0.5, var=0.04)
    lathe("sabonete_liquido", [(0, 0), (0.034, 0), (0.038, 0.01), (0.038, 0.13), (0.03, 0.17), (0.014, 0.185), (0.014, 0.19), (0, 0.19)],
          (3.00, 3.18, ZC), verde, bevel=0.001)
    cil("sabonete_valvula_colar", 0.0175, 0.014, (3.00, 3.18, ZC + 0.197), cromo, seg=24)
    cil("sabonete_valvula_haste", 0.0075, 0.04, (3.00, 3.18, ZC + 0.224), mat_simples("valvula", (0.9, 0.9, 0.88), 0.3, coat=0.2), seg=16)
    curva("sabonete_valvula_bico", [(3.00, 3.18, ZC + 0.244), (3.016, 3.18, ZC + 0.248), (3.04, 3.18, ZC + 0.244), (3.047, 3.18, ZC + 0.236)],
          0.0075, mat_simples("valvula", (0.9, 0.9, 0.88), 0.3, coat=0.2))
    copo = mat_simples("copo", (0.55, 0.80, 0.92), 0.12, coat=0.4, alpha=0.88)
    lathe("copo", [(0, 0), (0.034, 0), (0.037, 0.004), (0.043, 0.098), (0.040, 0.098), (0.034, 0.012), (0, 0.012)], (2.93, 4.08, ZC), copo, bevel=0.001)
    for k, (cc, dx, dy, ang) in enumerate((((0.86, 0.08, 0.10), -0.008, 0.004, 12), ((0.08, 0.50, 0.62), 0.012, -0.006, -9))):
        cab = mat_simples(f"escova_cabo{k}", cc, 0.35, coat=0.3)
        base = Vector((2.93 + dx, 4.08 + dy, ZC + 0.01))
        d = Vector((math.sin(math.radians(ang)) * 0.4, math.cos(math.radians(ang + 40)) * 0.16, 1.0)).normalized()
        topo = base + d * 0.19
        cil_entre(f"escova_cabo{k}", base, topo, 0.0065, cab)
        cil_entre(f"escova_pescoco{k}", topo, topo + d * 0.03, 0.0045, cab)
        cil_entre(f"escova_cerdas{k}", topo + d * 0.028, topo + d * 0.07, 0.0085, mat_simples("cerdas", (0.9, 0.92, 0.9), 0.9), seg=12)
    # tubo de pasta amassado (deitado)
    mtp = NM("tubo_pasta").set(cor=(0.88, 0.90, 0.92), rough=0.4, coat=0.2)
    wv = mtp.n("ShaderNodeTexWave", wave_type="BANDS", bands_direction="Z", wave_profile="SAW")
    wv.inputs["Scale"].default_value = 6.0
    mtp.l(mtp.coord("Object"), wv.inputs["Vector"])
    mtp.l(mtp.mistura((0.85, 0.1, 0.1), (0.88, 0.90, 0.92), mtp.faixa(wv.outputs["Color"], 0.4, 0.5, 1, 0)), mtp.b.inputs["Base Color"])
    ptp = [(0, -0.075), (0.019, -0.072), (0.021, -0.05), (0.024, 0.02), (0.020, 0.07), (0.012, 0.09), (0.0, 0.092)]
    lathe("tubo_pasta", [(r, z) for r, z in ptp], (3.03, 3.86, ZC + 0.012), mtp.m, esc=(1.7, 0.5, 1), rot=(math.pi / 2, 0, math.radians(8)), seg=28)
    caixa("tubo_pasta_crimpe", (0.044, 0.003, 0.016), (3.03 + 0.012, 3.86 - 0.078 + 0.0, ZC + 0.014), mat_simples("crimpe", (0.8, 0.82, 0.84), 0.4), rot=(0, 0, math.radians(8)))
    cil("tubo_pasta_tampa", 0.014, 0.022, (3.03 - 0.0, 3.86 + 0.095, ZC + 0.012), mat_simples("tampa_pasta", (0.1, 0.4, 0.8), 0.3, coat=0.3),
        eixo="y", seg=20)

    # cesto de roupa trançado
    cest = mat_cesto()
    lathe("cesto", [(0.0, 0.0), (0.165, 0.0), (0.172, 0.01), (0.19, 0.30), (0.20, 0.52), (0.195, 0.54), (0.185, 0.52), (0.176, 0.30), (0.152, 0.02), (0, 0.02)],
          (2.88, 4.52, 0.0), cest, seg=48, bevel=0.0)
    toro("cesto_aro", 0.198, 0.011, (2.88, 4.52, 0.535), mat_simples("cesto_aro", (0.45, 0.30, 0.14), 0.6), seg=48)
    for sgn in (-1, 1):
        curva(f"cesto_alca{sgn}", [(2.88, 4.52 + sgn * 0.20, 0.50), (2.88, 4.52 + sgn * 0.235, 0.50), (2.88, 4.52 + sgn * 0.245, 0.47),
                                   (2.88, 4.52 + sgn * 0.235, 0.44), (2.88, 4.52 + sgn * 0.19, 0.43)], 0.008, mat_simples("cesto_alca", (0.42, 0.28, 0.13), 0.7))

    # toalha de rosto em aro, na parede esquerda perto da bancada
    ay, az = 2.82, 1.22
    cil("aro_base", 0.026, 0.008, (X0 + 0.004, ay, az), cromo, eixo="x", seg=24)
    toro("aro_toalheiro", 0.095, 0.0065, (X0 + 0.11, ay, az + 0.0), cromo, eixo="y", seg=48)
    cil_entre("aro_suporte", (X0 + 0.008, ay, az), (X0 + 0.017, ay, az), 0.006, cromo)
    mto = mat_toalha()
    bm = bmesh.new()
    nu, nv = 14, 22
    wd, ht = 0.30, 0.52
    g = [[None] * (nv + 1) for _ in range(nu + 1)]
    for i in range(nu + 1):
        for j in range(nv + 1):
            u, v = i / nu - 0.5, j / nv                      # v = 0 topo (no aro), 1 ponta
            w = wd * (0.22 + 0.78 * min(1.0, v * 3.0))        # franzido no aro, abre embaixo
            yy = ay + u * w
            zz = az + 0.095 - v * ht
            dx = 0.012 * math.sin(u * 14 + v * 3) * min(1.0, v * 2) + 0.016 * (1 - v) * math.cos(u * 9) * (v < 0.5)
            g[i][j] = bm.verts.new((X0 + 0.115 + dx + 0.012 * math.sin(v * 7 + u * 5), yy, zz))
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uvl = bm.loops.layers.uv.new("UVMap")
    to = _objeto(bm, "toalha")
    sol = to.modifiers.new("espessura", "SOLIDIFY")
    sol.thickness = 0.012
    _suave(to)
    _reg(to, "toalha", mto)

    # ---------- vaso sanitário, papeleira, lixeira de pedal
    bx, by = 4.40, 3.55
    caixa_ab("vaso_pedestal", (4.50, by - 0.12, 0), (4.80, by + 0.12, 0.30), louca, 0.01)
    lathe("vaso_bacia", [(0.0, 0.14), (0.10, 0.14), (0.16, 0.19), (0.205, 0.30), (0.215, 0.405), (0.15, 0.405), (0.15, 0.37),
                         (0.12, 0.23), (0.0, 0.20)], (bx, by, 0), louca, esc=(1.32, 1.0, 1), seg=56)
    lathe("vaso_assento", [(0.14, 0.405), (0.222, 0.405), (0.222, 0.425), (0.14, 0.425), (0.14, 0.405)], (bx, by, 0),
          mat_simples("assento", (0.90, 0.90, 0.88), 0.2, coat=0.4), esc=(1.32, 1.0, 1), seg=56, bevel=0.002)
    lathe("vaso_agua", [(0, 0.255), (0.115, 0.255)], (bx, by, 0), NM("vaso_agua").set(cor=(0.3, 0.45, 0.5), rough=0.03, alpha=0.5).blended().m,
          esc=(1.32, 1.0, 1), seg=40)
    lathe("vaso_tampa", [(0, 0.0), (0.222, 0.0), (0.222, 0.016), (0, 0.016)], (4.565, by, 0.41), mat_simples("tampa_vaso", (0.90, 0.90, 0.88), 0.2, coat=0.4),
          esc=(1.32, 1.0, 1), desloca=(-0.215 * 1.32 + 0.0, 0, 0.0), rot=(0, math.radians(100), 0), seg=56, bevel=0.002)
    caixa_ab("vaso_caixa_acoplada", (4.55, by - 0.19, 0.40), (X1 - 0.005, by + 0.19, 0.80), louca, 0.012)
    caixa_ab("vaso_caixa_tampa", (4.53, by - 0.20, 0.80), (X1 - 0.005, by + 0.20, 0.825), louca, 0.01)
    cil("vaso_botao", 0.022, 0.012, (4.70, by, 0.831), cromo, seg=24, bevel=0.002)
    # papeleira + rolo
    px, py, pz = X1, 3.12, 0.78
    caixa("papeleira_base", (0.008, 0.07, 0.07), (px - 0.004, py, pz), cromo, 0.003)
    for sg in (-1, 1):
        cil_entre("papeleira_braco", (px - 0.008, py + sg * 0.062, pz), (px - 0.075, py + sg * 0.062, pz), 0.005, cromo)
    cil_entre("papeleira_eixo", (px - 0.075, py - 0.064, pz), (px - 0.075, py + 0.064, pz), 0.0042, cromo)
    mpa = NM("papel").set(cor=(0.95, 0.95, 0.93), rough=0.9)
    mpa.bump(mpa.ruido(300.0, 2.0, coords=mpa.coord("Object")).outputs["Fac"], 0.2, 0.002)
    cil("papel_rolo", 0.056, 0.105, (px - 0.075, py, pz), mpa.m, eixo="y", seg=36)
    cil("papel_tubo", 0.018, 0.108, (px - 0.075, py, pz), mat_simples("papelao", (0.6, 0.5, 0.35), 0.8), eixo="y", seg=20)
    caixa("papel_folha", (0.002, 0.095, 0.17), (px - 0.075 - 0.057, py, pz - 0.085), mpa.m, rot=(0, math.radians(-4), 0))
    # lixeira de pedal
    lx, ly = 4.60, 2.82
    lixo_m = mat_simples("lixeira", (0.90, 0.90, 0.88), 0.3, coat=0.3, var=0.05)
    lathe("lixeira_corpo", [(0, 0.0), (0.095, 0.0), (0.1, 0.01), (0.115, 0.27), (0.115, 0.30), (0, 0.30)], (lx, ly, 0.0), lixo_m, seg=40, bevel=0.002)
    lathe("lixeira_tampa", [(0, 0.0), (0.12, 0.0), (0.122, 0.012), (0.1, 0.045), (0.05, 0.062), (0, 0.065)], (lx, ly, 0.30), cromo, seg=40)
    caixa("lixeira_pedal", (0.07, 0.035, 0.012), (lx - 0.075, ly - 0.10, 0.02), mat_simples("pedal", (0.1, 0.1, 0.1), 0.5), 0.003, rot=(0, 0, math.radians(35)))
    cil_entre("lixeira_haste", (lx - 0.1, ly - 0.08, 0.03), (lx - 0.07, ly - 0.07, 0.27), 0.004, cromo)

    # tapete de algodão, ponta dobrada
    tap = mat_tapete()
    tx0, tx1, ty0, ty1 = 3.15, 4.15, 4.28, 4.78
    d = 0.17      # lado do canto dobrado
    pts_t = [(tx0, ty0), (tx1 - d, ty0), (tx1, ty0 + d), (tx1, ty1), (tx0, ty1)]
    prisma("tapete", pts_t, 0.0, 0.014, tap, bevel=0.003)
    # canto dobrado: triângulo refletido sobre a linha de dobra, levemente levantado
    prisma("tapete_ponta_dobrada", [(tx1 - d, ty0), (tx1, ty0 + d), (tx1 - d, ty0 + d)], 0.014, 0.027, tap, bevel=0.003)

    # ---------- braço do chuveiro e conexão na parede
    wx, wy, wz = BRACO_PAREDE
    caixa("braco_canopla_base", (0.07, 0.008, 0.07), (wx, wy - e - 0.002, wz), cromo, 0.003)
    cil("braco_canopla", 0.024, 0.014, (wx, wy - e - 0.012, wz), cromo, eixo="y", seg=32, bevel=0.003, raio2=0.033)
    cil_entre("braco_tubo", (wx, wy - e - 0.01, wz), JATO, 0.0105, cromo)
    cil_entre("braco_porca", (JATO[0], JATO[1] + 0.03, JATO[2] + 0.0018), (JATO[0], JATO[1] + 0.008, JATO[2] + 0.0004), 0.0165, cromo, seg=6)
    if chuveiro_provisorio:
        cil("chuveiro_provisorio", 0.095, 0.13, (JATO[0], JATO[1] - 0.095, JATO[2] - 0.065), mat_simples("chuveiro_prov", (0.92, 0.93, 0.95), 0.3, coat=0.3),
            seg=40, bevel=0.015)

    # ---------- registro cromado (corpo metálico embutido atrás do azulejo, cruzeta/volante, canopla)
    rx, ry, rz = REGISTRO_C
    reg = vazio("registro", (rx, ry, rz))
    reg["pega"] = list(PEGA_REGISTRO)
    bpy.context.view_layer.update()
    latao = mat_simples("latao", (0.72, 0.53, 0.20), 0.3, metal=1.0, var=0.08)
    cil("registro_corpo", 0.028, 0.17, (rx, 5.92, rz), latao, bevel=0.003, seg=32, pai=reg)
    cil("registro_capuz", 0.021, 0.095, (rx, 5.92 - 0.045, rz), latao, eixo="y", seg=24, pai=reg)
    cil("registro_porca_sup", 0.0235, 0.016, (rx, 5.92, 1.245), latao, seg=6, pai=reg)
    cil("registro_porca_inf", 0.0235, 0.016, (rx, 5.92, 1.055), latao, seg=6, pai=reg)
    cil("registro_canopla", 0.034, 0.022, (rx, ry - e - 0.011, rz), cromo, eixo="y", seg=48, bevel=0.003, raio2=0.043, pai=reg)
    cil("registro_canopla_base", 0.052, 0.004, (rx, ry - e - 0.002, rz), cromo, eixo="y", seg=48, pai=reg)
    cil_entre("registro_haste", (rx, ry - e - 0.02, rz), (rx, 5.78, rz), 0.0085, cromo, pai=reg)
    vol = vazio("registro_volante", (0, 5.782 - ry, 0), pai=reg)
    bpy.context.view_layer.update()
    cil("registro_cubo", 0.016, 0.02, (rx, 5.775, rz), cromo, eixo="y", seg=32, bevel=0.002, pai=vol)
    cil("registro_cubo_tampa", 0.0095, 0.006, (rx, 5.7645, rz), mat_simples("tampa_reg", (0.8, 0.1, 0.1), 0.3, coat=0.4), eixo="y", seg=24, pai=vol)
    for k in range(4):
        a = k * math.pi / 2
        p1 = (rx + 0.03 * math.cos(a), 5.775, rz + 0.03 * math.sin(a))
        cil_entre("registro_braco", (rx, 5.775, rz), p1, 0.0075, cromo, seg=16, pai=vol)
        esfera("registro_ponta", 0.0135, (rx + 0.035 * math.cos(a), 5.775, rz + 0.035 * math.sin(a)), cromo, pai=vol)
    R["registro"] = reg.name
    R["faixa_azulejo"] = fa.name
    return R


def registro(c):
    return bpy.data.objects[c["registro"]]


def ponto_pega(r=None):
    """Ponto de pega da mão (mundo) na cruzeta."""
    if r is not None:
        return r.matrix_world @ Vector((0, PEGA_REGISTRO[1] - REGISTRO_C[1], 0))
    return Vector(PEGA_REGISTRO)


def _key(o, prop, frame, idx=-1):
    if frame is not None:
        o.keyframe_insert(prop, index=idx, frame=frame)


def gira_registro(r, graus, frame=None):
    """Gira o volante (cruzeta) em torno do eixo y da haste. Com frame= também insere keyframe."""
    vol = next(o for o in r.children if o.get("peca") == "registro_volante")
    vol.rotation_euler[1] = math.radians(graus)
    _key(vol, "rotation_euler", frame, 1)


def separar_faixa_azulejo(c, v, frame=None, dist=0.8):
    """Afasta a faixa de azulejo da parede hidráulica (v 0..1) ao longo de +y (dist<0: para o box). Opcional; a CASA
    também separa a alvenaria; use o mesmo v para as duas se quiser que se movam juntas."""
    o = bpy.data.objects[c["faixa_azulejo"]]
    if "y0" not in o:
        o["y0"] = o.location.y
    o.location.y = o["y0"] + dist * v
    _key(o, "location", frame, 1)


# ---------------------------------------------------------------- hidráulica
def caminho_agua(c=None):
    """Pontos do mundo (mathutils.Vector) do percurso: saída da caixa -> entrada do chuveiro (UM caminho)."""
    off = Vector(c.location) if c is not None else Vector((0, 0, 0))
    return [Vector(p) + off for p in _CAM]


def caminho_info(c=None):
    pts = caminho_agua(c)
    acc = [0.0]
    for i in range(1, len(pts)):
        acc.append(acc[-1] + (pts[i] - pts[i - 1]).length)
    return dict(pontos=pts, dist=acc, comprimento=acc[-1], idx_registro_entrada=4, idx_registro_saida=5,
                dist_registro_entrada=acc[4], dist_registro_saida=acc[5], idx_joelhos=list(_JOELHOS),
                idx_saida_caixa=0, idx_entrada_chuveiro=len(pts) - 1, idx_trecho_corte=(7, 8))


def _ponto_em(pts, s):
    acc = 0.0
    for i in range(len(pts) - 1):
        L = (pts[i + 1] - pts[i]).length
        if acc + L >= s or i == len(pts) - 2:
            t = min(max((s - acc) / L, 0.0), 1.0) if L else 0.0
            return pts[i].lerp(pts[i + 1], t), (pts[i + 1] - pts[i]).normalized()
        acc += L
    return pts[-1], Vector((0, 0, 1))


def construir_hidraulica(local=(0, 0, 0), nome="Hidraulica", incluir_base=False):
    """Caixa-d'água azul tampada (500 L), flange na saída lateral inferior e UM percurso de PVC marrom."""
    R = _nova_raiz(nome, local)
    R["tipo"] = "hidraulica_ep004"
    pol = mat_polietileno()
    pvc = mat_pvc()
    R["mat_pvc"] = pvc.name
    cromo = mat_cromo("cromo_h")
    # ---- caixa
    cx, cy, zb = 3.70, 3.40, 3.10
    perfil = [(0.0, 0.0), (0.56, 0.0), (0.585, 0.02), (0.592, 0.30), (0.60, 0.45), (0.596, 0.70), (0.605, 0.745), (0.60, 0.75), (0.56, 0.75),
              (0.56, 0.735), (0.585, 0.72), (0.0, 0.72)]
    lathe("caixa_corpo", perfil, (cx, cy, zb), pol, seg=72)
    for k, zz in enumerate((0.14, 0.33, 0.52)):
        toro(f"caixa_nervura{k}", 0.592 + 0.003 * k, 0.014, (cx, cy, zb + zz), pol, seg=72)
    lathe("caixa_tampa", [(0.0, 0.745), (0.52, 0.745), (0.60, 0.758), (0.605, 0.775), (0.55, 0.795), (0.3, 0.805), (0.0, 0.808)],
          (cx, cy, zb), mat_polietileno("polietileno_tampa"), seg=72)
    toro("caixa_tampa_aro", 0.6, 0.012, (cx, cy, zb + 0.78), pol, seg=72)
    cil("caixa_tampa_cabo", 0.10, 0.03, (cx, cy, zb + 0.82), pol, seg=32, bevel=0.01)
    for k in range(4):                                  # tampa rosqueada com nervuras
        a = k * math.pi / 2
        caixa("caixa_tampa_fecho", (0.05, 0.012, 0.012), (cx + 0.55 * math.cos(a), cy + 0.55 * math.sin(a), zb + 0.785), pol, 0.003, rot=(0, 0, a))
    # ---- flange atravessando a parede (saída lateral inferior voltada para +y)
    fa = Vector((cx, cy + 0.60, zb + 0.10))
    preto = mat_simples("borracha_vedacao", (0.02, 0.02, 0.02), 0.7)
    azul_f = mat_simples("flange_azul", (0.02, 0.18, 0.55), 0.35, coat=0.2)
    cil_entre("flange_anel_externo", fa + Vector((0, -0.004, 0)), fa + Vector((0, 0.010, 0)), 0.048, azul_f, seg=24, bevel=0.003)
    cil_entre("flange_vedacao", fa + Vector((0, -0.008, 0)), fa + Vector((0, -0.002, 0)), 0.042, preto, seg=24)
    cil_entre("flange_porca", fa + Vector((0, 0.010, 0)), fa + Vector((0, 0.030, 0)), 0.035, mat_simples("flange_porca", (0.65, 0.5, 0.2), 0.3, metal=1.0), seg=6, bevel=0.002)
    cil_entre("flange_nipel", fa + Vector((0, 0.026, 0)), fa + Vector((0, 0.065, 0)), 0.0235, pvc, seg=20)
    # ---- percurso de PVC
    pts = [Vector(p) for p in _CAM]
    # registro: ponto E (indice 4) a G (5) é o corpo metálico (feito no banheiro); aqui só os tubos
    for i in range(len(pts) - 2):
        if i == 4:
            continue
        a, b = pts[i], pts[i + 1]
        if i == 3:
            b = b + Vector((0, 0, 0.03))         # termina na rosca do registro
        if i == 5:
            a = a - Vector((0, 0, 0.03))
        if i == 7:
            continue                               # trecho que sobe: casca com janela de corte (abaixo)
        cil_entre(f"pvc_{i}", a, b, PVC_RO, pvc, seg=20)
        cil_entre(f"agua_{i}", a, b, PVC_RI * 0.96, mat_agua_tubo(), seg=14)
    # trecho que sobe (I->J): casca oca + agua + janela de corte (boolean)
    I, J = pts[7], pts[8]
    L = (J - I).length
    shell = lathe("pvc_7", [(PVC_RO, 0), (PVC_RO, L), (PVC_RI, L), (PVC_RI, 0), (PVC_RO, 0)], (I.x, I.y, I.z), pvc, seg=24)
    cil_entre("agua_7", I, J, PVC_RI * 0.97, mat_agua_tubo(), seg=20)
    cutter = caixa("pvc_corte_janela", (0.06, 0.04, 0.40), (I.x, I.y - 0.02, 1.62), mat_simples("cortador", (1, 0, 0), 0.5), 0.0)
    cutter.hide_render = True
    cutter.hide_viewport = True
    bo = shell.modifiers.new("janela", "BOOLEAN")
    bo.operation = "DIFFERENCE"
    bo.object = cutter
    bo.solver = "EXACT"
    bo.show_render = False
    bo.show_viewport = False
    R["tubo_corte_mod"] = shell.name
    R["tubo_corte_obj"] = cutter.name
    cutter.scale.z = 0.001
    # ---- joelhos com bolsa
    for i in _JOELHOS:
        P = pts[i]
        d0 = (pts[i - 1] - P).normalized()
        d1 = (pts[i + 1] - P).normalized()
        esfera(f"joelho_{i}", 0.0235, P, pvc, seg=20)
        for k, dd in enumerate((d0, d1)):
            ln = 0.042
            cil_entre(f"joelho_{i}_bolsa{k}", P + dd * 0.004, P + dd * ln, 0.0225, pvc, seg=20)
            cil_entre(f"joelho_{i}_borda{k}", P + dd * (ln - 0.006), P + dd * (ln + 0.002), 0.0238, pvc, seg=20, bevel=0.002)
    # união rosqueada atrás do braço (saída da parede) e adaptador no registro
    latao = mat_simples("latao_h", (0.72, 0.53, 0.20), 0.3, metal=1.0, var=0.06)
    cil_entre("adaptador_parede", pts[10] + Vector((0, 0.03, 0)), pts[10] + Vector((0, -0.012, 0)), 0.0155, latao, seg=24)
    cil_entre("adaptador_registro_sup", pts[4] + Vector((0, 0, 0.045)), pts[4] + Vector((0, 0, 0.0)), 0.02, latao, seg=24)
    cil_entre("adaptador_registro_inf", pts[5] + Vector((0, 0, -0.045)), pts[5] + Vector((0, 0, 0.0)), 0.02, latao, seg=24)
    if incluir_base:
        caixa_ab("base_elevada_provisoria", (cx - 0.75, cy - 0.75, 2.80), (cx + 0.75, cy + 0.75, zb), mat_simples("base_prov", (0.6, 0.58, 0.55), 0.9))
    return R


def tubo_corte(c, v, frame=None):
    """Abre a janela de corte (v 0..1) no trecho que sobe (x 3,50, z 1,42-1,82): mostra o tubo cheio de água."""
    cut = bpy.data.objects[c["tubo_corte_obj"]]
    shell = bpy.data.objects[c["tubo_corte_mod"]]
    mod = shell.modifiers["janela"]
    ativo = v > 0.002
    mod.show_render = ativo
    mod.show_viewport = ativo
    cut.scale.z = max(v, 0.001)
    _key(cut, "scale", frame, 2)
    if frame is not None:
        mod.keyframe_insert("show_render", frame=frame)
        mod.keyframe_insert("show_viewport", frame=frame)


def pvc_translucido(c, v, frame=None):
    """v 0 = PVC opaco, 1 = translúcido (dá para ver a água em todo o percurso)."""
    m = bpy.data.materials[c["mat_pvc"]]
    s = m.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
    s.default_value = 1.0 - 0.85 * v
    if frame is not None:
        s.keyframe_insert("default_value", frame=frame)
    try:
        m.surface_render_method = "BLENDED" if v > 0 else "DITHERED"
    except Exception:
        pass


def pulso(c, t0, t1, raio=None, comprimento=0.10):
    """Pulso azul discreto que anda da caixa ao chuveiro (t0..t1 em segundos; fps da cena), passando por dentro do tubo."""
    sc = bpy.context.scene
    fps = sc.render.fps / sc.render.fps_base
    f0, f1 = int(round(t0 * fps)), int(round(t1 * fps))
    pts = caminho_agua(c)
    total = caminho_info(c)["comprimento"]
    r = raio or PVC_RI * 0.85
    old = _ctx["raiz"]
    _ctx["raiz"] = c
    o = esfera("pulso", r, pts[0], mat_pulso(), esc=(1, 1, comprimento / (2 * r)), seg=16)
    _ctx["raiz"] = old
    o.rotation_mode = "QUATERNION"
    prefs = bpy.context.preferences.edit
    ant = prefs.keyframe_new_interpolation_type
    prefs.keyframe_new_interpolation_type = "LINEAR"
    try:
        for f in range(f0, f1 + 1):
            s = total * (f - f0) / max(f1 - f0, 1)
            p, d = _ponto_em(pts, s)
            o.location = p
            o.rotation_quaternion = d.to_track_quat("Z", "X" if abs(d.y) > 0.99 else "Y")
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_quaternion", frame=f)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f0 - 1)
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=f0)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=f1 + 1)
    finally:
        prefs.keyframe_new_interpolation_type = ant
    return o


# ---------------------------------------------------------------- luz do sol pela janela
def luz_sol_janela(elevacao=50.0, desvio_y=8.0, energia=4.5, ceu=True, preenchimento=True, forca_ceu=0.25, forca_fill=18.0):
    """Sol vindo de +x (atravessa a janela basculante). Com a janela a 1,60-2,20 m e sala de 2,25 m, elevacao de 35 graus
    faz o retangulo cair na parede/bancada; com ~50 graus ele cai no piso (x ~3,0-3,5). `desvio_y` (graus) puxa o sol
    para -y (o retangulo desloca para a porta, longe do box). Retorna (sol, luz_de_preenchimento ou None)."""
    el, dv = math.radians(elevacao), math.radians(desvio_y)
    d = Vector((-math.cos(el) * math.cos(dv), -math.cos(el) * math.sin(dv), -math.sin(el)))     # direção em que a luz VIAJA
    ld = bpy.data.lights.new("sol_janela", "SUN")
    ld.energy = energia
    ld.angle = math.radians(0.6)
    ld.color = (1.0, 0.95, 0.86)
    so = bpy.data.objects.new("sol_janela", ld)
    bpy.context.collection.objects.link(so)
    so.rotation_mode = "QUATERNION"
    so.rotation_quaternion = d.to_track_quat("-Z", "Y")
    so.location = (6.5, 4.1, 3.5)
    fill = None
    if ceu:
        sc = bpy.context.scene
        w = bpy.data.worlds.new("ceu")
        sc.world = w
        w.use_nodes = True
        nt = w.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        sk = nt.nodes.new("ShaderNodeTexSky")
        try:
            sk.sky_type = "MULTIPLE_SCATTERING"
        except Exception:
            pass
        sk.sun_disc = False
        sk.sun_elevation = el
        sk.sun_rotation = math.radians(90)
        bg = nt.nodes.new("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = forca_ceu
        out = nt.nodes.new("ShaderNodeOutputWorld")
        nt.links.new(sk.outputs[0], bg.inputs["Color"])
        nt.links.new(bg.outputs[0], out.inputs["Surface"])
    if preenchimento:      # recuperação de luz refletida do piso/teto (barato, suave, fria)
        la = bpy.data.lights.new("preenchimento_banheiro", "AREA")
        la.shape = "RECTANGLE"
        la.size, la.size_y = 1.6, 2.4
        la.energy = forca_fill
        la.color = (0.82, 0.90, 1.0)
        fill = bpy.data.objects.new("preenchimento_banheiro", la)
        bpy.context.collection.objects.link(fill)
        fill.location = (3.7, 4.0, 2.65)
        fill.rotation_euler = (0, 0, 0)
    return so, fill
