"""EP015 - utilidades comuns das cenas: mundo(), nova_cena(), camera, bloom, enfeites e bonecos.

Uso (dentro do Blender, via cenas_3d.py):
    import comum as cm
    cm.nova_cena("tarde", res=(540, 960))        # limpa a cena, liga render + bloom (arco_3d.preparar_cena) + ceu
    m = cm.mundo(["sala"])                        # constroi so o que a cena precisa (sala, garagem, bairro, corredor)
    cm.camera((x, y, z), (alvo), lente, dof=(dist, f_stop))

Nao edita os modulos de base (cenario_3d, tomada_plugue_3d, arco_3d, solda_3d): tudo que faltava
(enfeites para perto da camera, cabo do ventilador, bonecos agachados) foi contornado aqui.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

_AQUI = os.path.dirname(os.path.abspath(__file__))
_FERR = os.path.normpath(os.path.join(_AQUI, "..", "..", "ferramentas"))
for _p in (_AQUI, _FERR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import arco_3d as ac  # noqa: E402
import boneco_3d as bn  # noqa: E402
import cenario_3d as cn  # noqa: E402
import solda_3d as sd  # noqa: E402
import tomada_plugue_3d as tomada  # noqa: E402

PI = math.pi
TOMADA = cn.TOMADA


# ------------------------------------------------------------------ cena
def nova_cena(modo="tarde", res=(540, 960), rascunho=True, glare=True, bloom=0.45, exposicao=None):
    """Cena vazia com render EEVEE, bloom pelo compositor e mundo ('tarde' | 'noite' | 'escuro')."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ac._REG.clear()
    ac._MALHAS.clear()
    ac.preparar_cena(res=res, glare=glare)       # engine + AgX + glare
    cn.configurar(rascunho=rascunho)             # GI/raytracing do casa_brasileira (sobrescreve o look)
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    if modo == "escuro":
        w = bpy.data.worlds.new("escuro")
        w.use_nodes = True
        bg = w.node_tree.nodes["Background"]
        bg.inputs["Color"].default_value = (0.012, 0.010, 0.022, 1)
        bg.inputs["Strength"].default_value = 1.0
        sc.world = w
        sc.view_settings.exposure = 0.0
    else:
        cn.ambiente(modo)
    if exposicao is not None:
        sc.view_settings.exposure = exposicao
    ng = bpy.data.node_groups.get("comp_arco")
    if ng is not None:
        for n in ng.nodes:
            if n.bl_idname == "CompositorNodeGlare":
                n.inputs["Strength"].default_value = bloom
    return sc


def mundo(quais, **kw):
    """Constroi os cenarios pedidos (cada um na sua origem do contrato). Devolve dict nome -> raiz."""
    m = {}
    for q in quais:
        if q == "sala":
            m["sala"] = cn.construir_sala()
        elif q == "garagem":
            m["garagem"] = cn.construir_garagem()
        elif q == "bairro":
            m["bairro"] = cn.construir_bairro(**kw)
        elif q == "corredor":
            m["corredor"] = cn.construir_corredor()
    return m


def camera(loc, alvo, lente=40.0, dof=None, roll=0.0):
    """Camera de cena (retrato). dof=(distancia_foco, f_stop) liga profundidade de campo."""
    co = ac.camera(loc, alvo, lente)
    if roll:
        co.rotation_euler.rotate_axis("Z", roll)
    co.data.clip_start = 0.01
    if dof:
        co.data.dof.use_dof = True
        co.data.dof.focus_distance = dof[0]
        co.data.dof.aperture_fstop = dof[1]
    return co


def render(caminho, frame=None):
    sc = bpy.context.scene
    if frame is not None:
        sc.frame_set(int(frame))
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    sc.render.filepath = caminho
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    print("render:", caminho)


def luz_ponto(nome, loc, energia, cor=(1, 1, 1), raio=0.1):
    ld = bpy.data.lights.new(nome, "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = energia, cor, raio
    o = bpy.data.objects.new(nome, ld)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return o


def luz_area(nome, loc, alvo, energia, tam, cor=(1, 1, 1)):
    return ac._luz_area(loc, alvo, energia, tam, cor)


# ------------------------------------------------------------------ enfeites (para perto da camera)
def _W(nome, semente=5):
    return cn.W(nome, (0, 0, 0), semente)


def enfeites_sala():
    """Brinquedos, almofadas, revistas, caixa e sapatos no chao da sala, na area visivel pela camera."""
    w = _W("EP15 Enfeites sala")
    caixa, cil, esfera = cn.caixa, cn.cil, cn.esfera
    verm = w.m("e vermelho", (0.80, 0.12, 0.10), rug=.4, verniz=.3)
    azul = w.m("e azul", (0.10, 0.30, 0.75), rug=.4, verniz=.3)
    amar = w.m("e amarelo", (0.95, 0.75, 0.10), rug=.4, verniz=.3)
    verde = w.m("e verde", (0.15, 0.60, 0.25), rug=.4, verniz=.3)
    rosa = w.m("e rosa", (0.85, 0.40, 0.55), rug=.5)
    papel = w.m("e papelao", (0.58, 0.42, 0.24), rug=.9, ruido=.5)
    preto = w.m("e preto", (0.02, 0.02, 0.025), rug=.4)
    branco = w.m("e branco", (0.9, 0.9, 0.88), rug=.5)
    almof_a = cn.cb.mat_tecido("EP15 almofada chao a", (0.12, 0.40, 0.45), (0.09, 0.32, 0.38), sheen=.2)
    almof_b = cn.cb.mat_tecido("EP15 almofada chao b", (0.78, 0.30, 0.18), (0.66, 0.24, 0.14), sheen=.2)
    # almofadas no chao (grandes, perto da camera)
    caixa(w, "Almofada chao 1", (-1.35, -0.55, .09), (.55, .55, .17), almof_a, .07, rot=(0, 0, .35))
    caixa(w, "Almofada chao 2", (-0.95, -0.15, .08), (.5, .5, .15), almof_b, .07, rot=(0, 0, -.25))
    # blocos de montar espalhados
    for i, (x, y, cor, rz) in enumerate([(-0.3, -0.85, verm, .3), (-0.12, -0.95, azul, -.2), (0.1, -0.8, amar, .6),
                                          (-0.05, -0.7, verde, .1), (0.55, -0.55, verm, .9), (0.7, -0.4, azul, .2)]):
        caixa(w, f"Bloco {i}", (x, y, .03), (.07, .07, .06), cor, .006, rot=(0, 0, rz))
    caixa(w, "Bloco empilhado", (-0.3, -0.85, .09), (.07, .07, .06), amar, .006, rot=(0, 0, .5))
    # bola
    esfera(w, "Bola", (1.05, -0.45, .11), (.11, .11, .11), rosa, seg=16)
    esfera(w, "Bola listra", (1.05, -0.45, .11), (.112, .112, .02), branco, seg=16)
    # carrinho de brinquedo
    caixa(w, "Carrinho corpo", (0.35, -1.05, .045), (.18, .08, .05), verm, .015, rot=(0, 0, .5))
    caixa(w, "Carrinho cabine", (0.37, -1.04, .085), (.09, .07, .04), azul, .012, rot=(0, 0, .5))
    for dx, dy in ((-.06, .035), (.06, .035), (-.06, -.035), (.06, -.035)):
        c, s = math.cos(.5), math.sin(.5)
        cil(w, "Roda", (0.35 + dx * c - dy * s, -1.05 + dx * s + dy * c, .02), (0.35 + dx * c - dy * s, -1.05 + dx * s + dy * c + .0, .02 + .001), .022, preto, n=10)
    # revistas
    for i, (x, y, cor, rz) in enumerate([(-0.55, -1.15, verm, .4), (-0.5, -1.12, azul, .1), (1.45, -0.2, verde, -.5)]):
        caixa(w, f"Revista {i}", (x, y, .005 + .006 * i), (.21, .28, .008), cor, .002, rot=(0, 0, rz))
    # caixa de papelao aberta com coisas
    caixa(w, "Caixa de papelao", (1.85, -0.15, .17), (.45, .38, .34), papel, .012, rot=(0, 0, .18))
    caixa(w, "Aba caixa", (1.78, -0.29, .34), (.45, .02, .22), papel, .004, rot=(.5, 0, .18))
    # chinelos
    for i, (x, y, rz) in enumerate([(0.05, 0.55, .2), (.22, .6, -.1)]):
        caixa(w, f"Chinelo {i}", (x, y, .012), (.10, .26, .025), azul, .01, rot=(0, 0, rz))
        caixa(w, f"Tira {i}", (x, y + .02, .035), (.09, .05, .015), branco, .006, rot=(0, 0, rz))
    # puxador de cesto e pilha de livros no chao
    for i in range(3):
        caixa(w, f"Livro chao {i}", (1.1, 0.35, .02 + .035 * i), (.2, .15, .03), (verde, amar, rosa)[i], .004, rot=(0, 0, .15 * i))
    return w


def cabo_ventilador(sala, plugue_pull=0.0, fan_dx=0.0):
    """Cabo do plugue ate a saida do cabo do ventilador (o plugue tem cabo curto que termina pendurado)."""
    w = _W("EP15 Cabo ventilador")
    a = Vector((0.66, 1.80 - 0.08 * plugue_pull, 0.05))
    b = Vector((1.55 + fan_dx, 1.42, 0.03))
    pts = [a] + cn.catenaria(a + Vector((0.05, -.05, 0)), b, 0.0, 8) + [b]
    cn.cabo(w, "Cabo ventilador", pts, 0.0035, w.m("cabo preto v", (0.02, 0.02, 0.025), rug=.4))


def enfeites_garagem():
    w = _W("EP15 Enfeites garagem")
    caixa, cil, esfera = cn.caixa, cn.cil, cn.esfera
    verm = w.m("g vermelho", (0.70, 0.08, 0.06), rug=.4, metal=.2, verniz=.3)
    amar = w.m("g amarelo", (0.9, 0.7, 0.1), rug=.45, verniz=.3)
    azul = w.m("g azul", (0.10, 0.25, 0.60), rug=.4, verniz=.3)
    papel = w.m("g papelao", (0.58, 0.42, 0.24), rug=.9, ruido=.5)
    aco = w.m("g aco", (0.55, 0.57, 0.60), rug=.35, metal=1.0)
    preto = w.m("g preto", (0.02, 0.02, 0.025), rug=.5)
    mad = w.m("g madeira", (0.55, 0.38, 0.2), rug=.8, ruido=.5)
    # tambor azul, caixa de ferramentas aberta, pneus, tabuas, latas e cones na frente da bancada
    cil(w, "Tambor", (7.45, 0.12, 0), (7.45, 0.12, .62), .26, azul, n=18)
    cil(w, "Tambor aro", (7.45, 0.12, .5), (7.45, 0.12, .52), .27, aco, n=18)
    caixa(w, "Caixa de ferramentas", (8.3, 0.0, .17), (.5, .22, .3), verm, .02, rot=(0, 0, -.2))
    caixa(w, "Tampa aberta", (8.3, 0.1, .38), (.5, .03, .22), verm, .01, rot=(.45, 0, -.2))
    for i, c in enumerate((aco, amar, aco)):
        cil(w, "Chave no chao", (8.55 + .1 * i, -0.15, .015), (8.42 + .1 * i, 0.0, .015), .012, c, n=6)
    for i in range(3):
        caixa(w, f"Tabua {i}", (7.7 + .02 * i, -0.05 + .15 * i, .03 + .045 * i), (.9, .12, .04), mad, .004, rot=(0, 0, .05 * i - .05))
    for i, (x, y) in enumerate(((8.1, 0.05), (8.3, 0.15))):
        cil(w, f"Lata {i}", (x, y, 0), (x, y, .20), .07, (amar, verm)[i], n=14)
    caixa(w, "Caixa papelao g", (9.65, -0.2, .22), (.5, .4, .42), papel, .012, rot=(0, 0, .3))
    caixa(w, "Caixa papelao g2", (8.0, -0.45, .1), (.3, .3, .2), papel, .01, rot=(0, 0, -.2))
    # luvas e eletrodos no chao
    caixa(w, "Pacote eletrodos", (8.75, -0.35, .03), (.28, .08, .05), amar, .005, rot=(0, 0, .15))
    return w


# ------------------------------------------------------------------ bonecos
def boneco(nome, local, rotz=0.0, **kw):
    b = bn.construir_boneco(nome, local=local, **kw)
    b["raiz"].rotation_euler = (0, 0, rotz)
    return b


def inclinar(b, graus, lateral=0.0):
    """Curva o tronco (dobra na cintura). graus>0 para frente (-y local)."""
    b["tronco"].rotation_euler = (math.radians(graus), math.radians(lateral), 0)


def braco(b, lado, rx, ry, crx=0.0, cry=0.0):
    """Define o braco direto em graus: ombro (rx, ry) e cotovelo (rx, ry)."""
    b["ombro"][lado].rotation_euler = (math.radians(rx), math.radians(ry), 0)
    b["cotovelo"][lado].rotation_euler = (math.radians(crx), math.radians(cry), 0)


def olhar(b, gz=0.0, gx=0.0):
    """Gira a cabeca (graus) em torno de z (olhar para o lado) e x (cima/baixo)."""
    b["cabeca"].rotation_euler = (math.radians(gx), 0, math.radians(gz))


def cara_para_camera(b, yaw=0.0, pitch=0.0):
    """Gira a cabeca para que o rosto fique voltado para a camera (-y do mundo), nao importa como o tronco
    esta virado/dobrado. yaw/pitch (graus) desviam o olhar (yaw>0 olha para +x da tela; pitch>0 olha para cima)."""
    from mathutils import Euler, Matrix
    bpy.context.view_layer.update()
    rr = b["raiz"].rotation_euler.to_matrix()
    rt = b["tronco"].rotation_euler.to_matrix()
    des = Euler((math.radians(pitch), 0, math.radians(-yaw)), "XYZ").to_matrix()
    h = (rr @ rt).inverted() @ des
    b["cabeca"].rotation_euler = h.to_euler()


def alcancar(b, lado, alvo, cotovelo=0.0):
    """Aponta o braco `lado` ('D'|'E') do ombro ate o ponto `alvo` (mundo). Devolve (distancia, alcance)."""
    bpy.context.view_layer.update()
    ombro = b["ombro"][lado]
    p0 = ombro.matrix_world.translation.copy()
    d_mundo = (Vector(alvo) - p0)
    dist = d_mundo.length
    rr = b["raiz"].rotation_euler.to_matrix()
    rt = b["tronco"].rotation_euler.to_matrix()
    d_loc = (rr @ rt).inverted() @ d_mundo.normalized()
    q = Vector((0, 0, -1)).rotation_difference(d_loc)
    ombro.rotation_euler = q.to_euler()
    b["cotovelo"][lado].rotation_euler = (math.radians(cotovelo), 0, 0)
    return dist, 0.51


# --- Tempos por palavra (lidos do áudio; re-renderize se a voz mudar) ---
import sys as _sys, os as _os
_RAIZ = _os.path.abspath(_os.path.join(_os.path.dirname(__file__), "..", ".."))
_sys.path.insert(0, _os.path.join(_RAIZ, "ferramentas"))
import tempos_episodio as _te
_T = None
def tempos():
    global _T
    if _T is None:
        _T = _te.carregar_tempos(_os.path.dirname(_os.path.abspath(__file__)))
    return _T
def _tp_tempo(sid, palavra, ocorrencia=0, padrao=0):
    """Quadro (relativo à cena, 1-based no Blender somar 1) em que a palavra começa."""
    return _te.quadro_da_palavra(tempos(), sid, palavra, ocorrencia, padrao)
def n_quadros(sid):
    return tempos()[sid]["n"] if isinstance(tempos(), dict) and sid in tempos() else None


class _TP:
    """comum.tp(sid, palavra) = quadro da palavra; comum.tp.<func> = módulo tomada_plugue_3d (compatibilidade)."""
    def __call__(self, *a, **k):
        return _tp_tempo(*a, **k)
    def __getattr__(self, nome):
        return getattr(tomada, nome)
tp = _TP()
