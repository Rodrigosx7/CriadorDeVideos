"""Quintal aberto do EP014. Unidade Blender em metros, frente em -Y."""

import math
import random
from collections import defaultdict

import bpy
from mathutils import Vector


def _material(nome, cor, rugosidade=0.62, metal=0):
    material = bpy.data.materials.new(f"EP014 {nome}")
    material.diffuse_color = (*cor, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*cor, 1)
    shader.inputs["Roughness"].default_value = rugosidade
    shader.inputs["Metallic"].default_value = metal
    return material


def _textura(material, escala, relevo, contraste, alongamento=(1, 1, 1)):
    rede = material.node_tree
    shader = rede.nodes.get("Principled BSDF")
    coord = rede.nodes.new("ShaderNodeTexCoord")
    eixo = rede.nodes.new("ShaderNodeVectorMath")
    eixo.operation = 'MULTIPLY'
    eixo.inputs[1].default_value = alongamento
    ruido = rede.nodes.new("ShaderNodeTexNoise")
    ruido.inputs["Scale"].default_value = escala
    ruido.inputs["Detail"].default_value = 3.0
    cores = rede.nodes.new("ShaderNodeValToRGB")
    cor = tuple(shader.inputs["Base Color"].default_value[:3])
    for ponta, fator in zip(cores.color_ramp.elements, (1 - contraste, 1 + contraste)):
        ponta.color = (*(valor * fator for valor in cor), 1)
    normal = rede.nodes.new("ShaderNodeBump")
    normal.inputs["Strength"].default_value = .31
    normal.inputs["Distance"].default_value = relevo
    rede.links.new(coord.outputs["Object"], eixo.inputs[0])
    rede.links.new(eixo.outputs["Vector"], ruido.inputs["Vector"])
    rede.links.new(ruido.outputs["Fac"], cores.inputs["Fac"])
    rede.links.new(cores.outputs["Color"], shader.inputs["Base Color"])
    rede.links.new(ruido.outputs["Fac"], normal.inputs["Height"])
    rede.links.new(normal.outputs["Normal"], shader.inputs["Normal"])


def _paleta():
    cores = {
        "reboco": (.48, .38, .27), "creme": (.66, .58, .43),
        "azul": (.12, .25, .32), "verde": (.14, .28, .20),
        "telha": (.43, .17, .091), "telha_clara": (.53, .23, .114),
        "telha_escura": (.30, .11, .072), "madeira": (.32, .16, .077),
        "madeira_clara": (.53, .32, .16), "ferro": (.047, .062, .073),
        "zinco": (.33, .39, .43), "concreto": (.30, .34, .35),
        "rejunte": (.135, .155, .160), "rua": (.055, .071, .091),
        "borracha": (.021, .031, .036), "terra": (.12, .079, .047),
        "grama": (.12, .21, .12), "folha": (.11, .27, .13),
        "broto": (.24, .39, .15), "petroleo": (.042, .25, .29),
        "amarelo": (.80, .44, .095), "goiaba": (.64, .162, .10),
        "escuro": (.018, .022, .034), "vidro_escuro": (.035, .064, .094),
        "giz": (.72, .68, .54), "lavanda": (.41, .40, .57),
        "tijolo": (.30, .15, .10), "azulejo": (.37, .55, .56),
    }
    materiais = {nome: _material(nome, cor) for nome, cor in cores.items()}
    materiais["metal"] = _material("metal acetinado", (.40, .46, .50), .28, .65)
    for nome in ('concreto', 'reboco', 'tijolo', 'rua', 'terra'):
        _textura(materiais[nome], 15, .009, .23)
    for nome in ('madeira', 'madeira_clara'):
        _textura(materiais[nome], 8, .007, .31, (.22, 4, 3))
    return materiais


def _biselar(objeto, largura):
    canto = objeto.modifiers.new("Cantos arredondados", "BEVEL")
    canto.width = largura
    canto.segments = 2
    normais = objeto.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    normais.keep_sharp = True


class _Mundo:
    def __init__(self):
        self.m = _paleta()
        self.rng = random.Random(14)
        self.colecao = bpy.data.collections.new("EP014 · Quintal e bairro")
        bpy.context.scene.collection.children.link(self.colecao)
        self.raiz = self.objeto("Quintal aberto")

    def objeto(self, nome, malha=None, centro=(0, 0, 0), pai=None):
        obj = bpy.data.objects.new(nome, malha)
        self.colecao.objects.link(obj)
        if hasattr(self, "raiz"):
            obj.parent = pai if pai is not None else self.raiz
        obj.location = centro
        return obj

    def malha(self, nome, verts, faces, centro, cor, pai=None, bisel=0, suave=False):
        dados = bpy.data.meshes.new(nome)
        dados.from_pydata(verts, [], faces)
        dados.update()
        dados.materials.append(self.m[cor])
        obj = self.objeto(nome, dados, centro, pai)
        if suave:
            for face in dados.polygons:
                face.use_smooth = len(face.vertices) == 4
        if bisel:
            _biselar(obj, bisel)
        return obj

    def caixa(self, nome, centro, medidas, cor, bisel=.012, pai=None):
        x, y, z = (v / 2 for v in medidas)
        verts = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
                 (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
        faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
                 (2, 3, 7, 6), (3, 0, 4, 7)]
        return self.malha(nome, verts, faces, centro, cor, pai, bisel)

    def tubo(self, nome, a, b, raio, cor, topo=None, pai=None, lados=14):
        a, b = Vector(a), Vector(b)
        comprimento = (b - a).length
        topo = raio if topo is None else topo
        verts = [(r * math.cos(i * math.tau / lados), r * math.sin(i * math.tau / lados), z)
                 for r, z in ((raio, -comprimento / 2), (topo, comprimento / 2))
                 for i in range(lados)]
        faces = [tuple(reversed(range(lados))), tuple(range(lados, 2 * lados))]
        faces.extend((i, (i + 1) % lados, (i + 1) % lados + lados, i + lados) for i in range(lados))
        obj = self.malha(nome, verts, faces, (a + b) / 2, cor, pai, suave=True)
        obj.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler()
        return obj

    def curva(self, nome, pontos, raio, cor, fechar=False, pai=None):
        dados = bpy.data.curves.new(nome, "CURVE")
        dados.dimensions = '3D'
        dados.bevel_depth = raio
        dados.bevel_resolution = 2
        dados.use_fill_caps = True
        dados.materials.append(self.m[cor])
        spline = dados.splines.new('POLY')
        spline.points.add(len(pontos) - 1)
        for ponto, posicao in zip(spline.points, pontos):
            ponto.co = (*posicao, 1)
        spline.use_cyclic_u = fechar
        return self.objeto(nome, dados, pai=pai)

    def elipse(self, nome, centro, medidas, cor, pai=None):
        lados, aneis = 12, 6
        sx, sy, sz = medidas
        verts = [(0, 0, sz)]
        for anel in range(1, aneis):
            t = math.pi * anel / aneis
            verts.extend((sx * math.sin(t) * math.cos(i * math.tau / lados),
                          sy * math.sin(t) * math.sin(i * math.tau / lados), sz * math.cos(t))
                         for i in range(lados))
        verts.append((0, 0, -sz))
        faces = [(0, 1 + i, 1 + (i + 1) % lados) for i in range(lados)]
        for anel in range(aneis - 2):
            ini = 1 + anel * lados
            faces.extend((ini + i, ini + lados + i, ini + lados + (i + 1) % lados,
                          ini + (i + 1) % lados) for i in range(lados))
        ini = 1 + (aneis - 2) * lados
        faces.extend((len(verts) - 1, ini + (i + 1) % lados, ini + i) for i in range(lados))
        obj = self.malha(nome, verts, faces, centro, cor, pai, suave=True)
        for face in obj.data.polygons:
            face.use_smooth = True
        return obj


def _abertura(w, x, y, largura, base, altura, porta=False):
    nome = "Porta" if porta else "Janela"
    w.caixa(f"{nome} · vão escuro", (x, y + .08, base + altura / 2),
            (largura, .05, altura), 'escuro')
    for dx in (-largura / 2, largura / 2):
        w.caixa(f"{nome} · batente", (x + dx, y - .025, base + altura / 2),
                (.065, .15, altura + .075), 'madeira')
    for z in (base, base + altura):
        w.caixa(f"{nome} · travessa", (x, y - .028, z),
                (largura + .16, .195, .075), 'madeira')
    if porta:
        w.caixa("Porta de madeira recuada", (x + .22, y + .03, base + altura / 2),
                (.49, .077, altura - .075), 'madeira')
        for dz in (.46, 1.44):
            w.caixa("Painel almofadado", (x + .22, y - .018, base + dz),
                    (.39, .024, .70), 'madeira_clara')
        w.elipse("Maçaneta", (x + .034, y - .07, base + .99), (.041, .035, .031), 'metal')
    else:
        for dx in (-largura / 4, largura / 4):
            w.caixa("Vidro com reflexo de céu", (x + dx, y - .018, base + altura / 2),
                    (largura / 2 - .046, .025, altura - .081), 'vidro_escuro')
        w.caixa("Montante central", (x, y - .058, base + altura / 2),
                (.045, .08, altura), 'madeira_clara')
        w.caixa("Peitoril", (x, y - .066, base - .032), (largura + .20, .29, .047), 'creme')
        for i in range(1, 6):
            xx = x - largura / 2 + largura * i / 6
            w.tubo("Grade da janela", (xx, y - .12, base), (xx, y - .12, base + altura), .012, 'ferro')


def _casa(w, x, frente, largura, fundo, cor, perto=False):
    meio = frente + fundo / 2
    beiral = 2.64 if perto else 2.42
    cumeeira = beiral + .76
    esquerda, direita = x - largura / 2, x + largura / 2
    w.caixa("Radier da casa", (x, meio, .047), (largura + .14, fundo + .13, .12), 'concreto')
    w.caixa("Casa · parede dos fundos", (x, frente + fundo, beiral / 2), (largura, .18, beiral), cor)
    for xx in (esquerda + .1, direita - .1):
        w.caixa("Casa · empena lateral", (xx, meio, beiral / 2), (.19, fundo, beiral), cor)
        w.malha("Fechamento da empena", [(0, -fundo / 2, 0), (0, fundo / 2, 0), (0, 0, .76)],
                [(0, 1, 2), (2, 1, 0)], (xx, meio, beiral), cor)
    aberturas = [(-largura * .29, 1.17, 1.02, .99, False),
                 (-.07, .90, .10, 2.00, True),
                 (largura * .29, 1.25, 1.02, .99, False)]
    previa = esquerda
    for dx, tamanho, base, altura, porta in aberturas:
        a, b = x + dx - tamanho / 2, x + dx + tamanho / 2
        w.caixa("Casa · pano de fachada", ((previa + a) / 2, frente, beiral / 2),
                (a - previa, .18, beiral), cor)
        w.caixa("Casa · sob abertura", (x + dx, frente, base / 2), (tamanho, .18, base), cor)
        topo = base + altura
        w.caixa("Casa · sobre abertura", (x + dx, frente, (beiral + topo) / 2),
                (tamanho, .18, beiral - topo), cor)
        _abertura(w, x + dx, frente - .105, tamanho, base, altura, porta)
        previa = b
    w.caixa("Casa · último pano de fachada", ((previa + direita) / 2, frente, beiral / 2),
            (direita - previa, .18, beiral), cor)
    w.caixa("Rodapé externo", (x, frente - .105, .048), (largura, .04, .096), 'tijolo')
    w.caixa("Degrau da entrada", (x - .07, frente - .28, .072), (1.23, .44, .15), 'concreto')

    # Duas águas com coberturas individuais e friso de cumeeira.
    vao = fundo / 2 + .30
    subida = cumeeira - beiral
    for lado in (-1, 1):
        tab = w.caixa("Prancha sob telhas", (x, meio + lado * vao / 2, beiral + subida / 2),
                      (largura + .67, math.hypot(vao, subida), .13), 'telha_escura')
        tab.rotation_euler.x = -lado * math.atan2(subida, vao)
        w.caixa("Tabeira do telhado", (x, meio + lado * vao, beiral - .027),
                (largura + .68, .07, .16), 'madeira')
        for i in range(int((largura + .60) / .19)):
            xx = esquerda - .28 + i * .19
            for j in range(5 if perto else 1):
                total = 5 if perto else 1
                a, b = vao * j / total, vao * (j + 1) / total
                w.tubo("Canal de telha",
                       (xx, meio + lado * a, cumeeira - subida * a / vao + .065),
                       (xx, meio + lado * b, cumeeira - subida * b / vao + .055),
                       .071, w.rng.choice(('telha', 'telha_clara', 'telha_escura')), .060, lados=8)
    w.tubo("Cumeeira colonial", (esquerda - .36, meio, cumeeira + .093),
           (direita + .36, meio, cumeeira + .093), .098, 'telha', lados=12)

    if perto:
        w.caixa("Coluna do medidor", (direita - .37, frente - .13, 1.37), (.31, .14, .46), 'zinco')
        w.caixa("Janela do medidor", (direita - .37, frente - .212, 1.42), (.20, .026, .16), 'vidro_escuro')
        w.tubo("Eletroduto da entrada residencial", (direita - .37, frente - .15, 1.57),
               (direita - .37, frente - .15, 2.72), .019, 'ferro')
        w.tubo("Descida da calha", (esquerda + .19, frente - .24, .18),
               (esquerda + .19, frente - .24, 2.60), .048, 'zinco')
        w.caixa("Calha do beiral", (x, frente - .39, beiral + .011),
                (largura + .60, .13, .105), 'zinco')


def _terreno(w):
    w.caixa("Solo do bairro", (0, 0, -.175), (56, 51, .32), 'grama', 0)
    w.caixa("Piso seco do quintal", (-.18, 1.57, -.065), (8.80, 8.58, .13), 'concreto')
    for i in range(1, 9):
        w.caixa("Junta de concretagem", (-4.58 + i * .98, 1.57, .001), (.015, 8.58, .003), 'rejunte', 0)
    for i in range(1, 8):
        w.caixa("Junta de concretagem", (-.18, -2.72 + i * 1.07, .001), (8.80, .014, .003), 'rejunte', 0)
    w.caixa("Área permeável antes da fachada", (-.72, 6.00, -.06), (7.75, .39, .14), 'grama')
    w.caixa("Caminho para a entrada", (-4.31, 6.18, -.047), (1.28, 1.15, .12), 'concreto')
    for lado in (-1, 1):
        xx = -0.18 + lado * 4.51
        w.caixa("Muro lateral do quintal", (xx, 1.65, .64), (.16, 8.75, 1.28), 'reboco')
        w.caixa("Pingadeira do muro", (xx, 1.65, 1.305), (.23, 8.75, .072), 'creme')
        for y in (-2.45, -.40, 1.65, 3.70, 5.75):
            w.caixa("Pilar do muro", (xx, y, .70), (.25, .23, 1.40), 'creme')

    for x, largura in ((-4.04, 1.30), (1.34, 5.98)):
        w.caixa("Mureta da frente", (x, -2.70, .37), (largura, .18, .74), 'reboco')
        w.caixa("Coroamento da frente", (x, -2.70, .75), (largura + .06, .23, .07), 'creme')
    for x in (-3.38, -1.64):
        w.caixa("Pilar do portão", (x, -2.70, .66), (.22, .27, 1.32), 'creme')
        w.caixa("Capitel do portão", (x, -2.70, 1.32), (.29, .34, .07), 'zinco')
    for z in (.12, .63, 1.14):
        w.tubo("Travessa do portão vazado", (-3.37, -2.73, z), (-1.65, -2.73, z), .021, 'ferro')
    for i in range(13):
        xx = -3.31 + i * .132
        w.tubo("Barra do portão vazado", (xx, -2.73, .12), (xx, -2.73, 1.19), .014, 'ferro')
    w.caixa("Caixa de correio", (-3.88, -2.84, .89), (.36, .21, .19), 'azul')
    w.caixa("Rasgo da caixa de correio", (-3.88, -2.952, .908), (.26, .012, .023), 'escuro')
    w.caixa("Asfalto", (0, -6.57, -.105), (56, 6.02, .15), 'rua')
    for y in (-3.16, -9.98):
        w.caixa("Passeio", (0, y, -.06), (56, .86, .18), 'concreto')
        for i in range(-23, 24):
            w.caixa("Junta da calçada", (i * 1.17, y, .031), (.012, .84, .004), 'rejunte', 0)
    for i in range(-10, 11):
        w.caixa("Faixa desbotada no asfalto", (i * 2.72, -6.45, -.028),
                (1.05, .07, .005), 'giz', .001)


def _vaso(w, x, y, escala=1, base=0):
    w.tubo("Vaso de barro", (x, y, base + .02), (x, y, base + .29 * escala),
           .145 * escala, 'telha', topo=.207 * escala, lados=18)
    w.tubo("Borda do vaso", (x, y, base + .27 * escala), (x, y, base + .312 * escala),
           .214 * escala, 'telha_clara', topo=.211 * escala, lados=18)
    w.tubo("Terra do vaso", (x, y, base + .309 * escala), (x, y, base + .316 * escala),
           .186 * escala, 'terra')
    for i in range(12):
        t = i * 2.399
        r = w.rng.uniform(.06, .22) * escala
        z = base + w.rng.uniform(.39, .73) * escala
        a = (x, y, base + .31 * escala)
        b = (x + math.cos(t) * r, y + math.sin(t) * r, z)
        w.tubo("Haste vegetal", a, b, .008 * escala, 'folha', lados=6)
        folha = w.elipse("Folha do vaso", b, (.067 * escala, .032 * escala, .113 * escala),
                         'folha' if i % 2 else 'broto')
        folha.rotation_euler = (Vector(b) - Vector(a)).to_track_quat('Z', 'Y').to_euler()


def _arvore(w, x, y, escala):
    w.tubo("Tronco", (x, y, 0), (x + .11, y, 2.65 * escala), .16 * escala, 'madeira', .073 * escala)
    for i in range(8):
        ang = i * 2.399
        raio = w.rng.uniform(.43, 1.18) * escala
        ponta = (x + math.cos(ang) * raio, y + math.sin(ang) * raio, w.rng.uniform(2.08, 3.36) * escala)
        w.tubo("Galho", (x, y, 1.47 * escala), ponta, .057 * escala, 'madeira', .021 * escala, lados=9)
        w.elipse("Copa", ponta, (raio * .85 + .36, raio * .72 + .42, .70 * escala), w.rng.choice(('folha', 'broto', 'grama')))


def _bancada(w):
    x, y = 2.20, 1.68
    for dx in (-.71, .71):
        for dy in (-.24, .24):
            w.caixa("Pé quadrado da bancada", (x + dx, y + dy, .44), (.066, .068, .88), 'ferro')
    for dz in (.19, .76):
        w.caixa("Travessa da bancada", (x, y + .24, dz), (1.47, .05, .06), 'ferro')
    for j in range(4):
        for z in (.22, .88):
            w.caixa("Ripa da bancada", (x, y - .26 + j * .175, z),
                    (1.66, .166, .057 if z > .8 else .037), 'madeira_clara' if j % 2 else 'madeira')
    w.caixa("Maleta de ferramentas", (x + .38, y + .03, .988), (.42, .31, .149), 'petroleo', .025)
    w.caixa("Tampa da maleta", (x + .38, y + .03, 1.066), (.435, .323, .032), 'azul')
    w.curva("Alça da maleta", [(x + .27, y + .03, 1.075), (x + .28, y + .03, 1.144),
                              (x + .48, y + .03, 1.144), (x + .49, y + .03, 1.075)], .016, 'ferro')
    for dd in (.24, .51):
        w.caixa("Fecho da maleta", (x + dd, y - .138, 1.026), (.06, .023, .067), 'metal')
    for i in range(3):
        xx = x - .55 + i * .089
        w.tubo("Haste de ferramenta", (xx, y - .03, .929), (xx + .03, y + .145, .929), .011, 'metal')
        w.tubo("Cabo de ferramenta", (xx - .025, y - .14, .929), (xx, y - .027, .929),
               .018, 'amarelo' if i == 1 else 'goiaba')
    w.caixa("Caixa da prateleira", (x -.36, y, .342), (.53, .39, .20), 'azul')
    _vaso(w, 3.20, 1.56, .78)
    for i in range(4):
        w.caixa("Ripa do banco baixo", (-2.83, 2.55 + i * .078, .375), (1.44, .072, .047), 'madeira_clara')
    for xx in (-3.32, -2.29):
        for yy in (2.56, 2.76):
            w.caixa("Pé do banco baixo", (xx, yy, .185), (.070, .068, .37), 'ferro')
    for xx, yy, escala in ((-3.83, 1.57, .75), (-3.62, 5.56, 1.08), (3.78, 5.57, .88)):
        _vaso(w, xx, yy, escala)

    for xx in (-4.00, 3.89):
        w.caixa("Terra do canteiro", (xx, 4.0, .076), (.69, 2.33, .16), 'terra')
        for borda in (-.37, .37):
            w.caixa("Pinho do canteiro", (xx + borda, 4.0, .085), (.065, 2.45, .17), 'tijolo')
        for borda in (-1.20, 1.20):
            w.caixa("Travessa do canteiro", (xx, 4.0 + borda, .085), (.76, .059, .17), 'tijolo')
        for i in range(12):
            py = 2.95 + i * .18
            px = xx + w.rng.uniform(-.22, .22)
            folha = w.elipse("Forração do canteiro", (px, py, .22), (.17, .10, .14),
                             'folha' if i % 2 else 'broto')
            folha.rotation_euler.z = w.rng.random() * math.tau


def _circular(raio, eixo_y=0, centro_x=0, centro_z=0, passos=48):
    return [(centro_x + raio * math.cos(t * math.tau / passos), eixo_y,
             centro_z + raio * math.sin(t * math.tau / passos)) for t in range(passos)]


def _bicicleta(w):
    origem = (-2.06, 1.48, .37)
    raiz = w.objeto("Bicicleta", centro=origem)
    tras, frente = (-.49, 0, -.064), (.52, 0, -.091)
    selim, topo, base, pedivela = (-.14, 0, .397), (.33, 0, .408), (.42, 0, .213), (0, 0, 0)
    for i, (a, b) in enumerate(((tras, selim), (tras, pedivela), (pedivela, selim),
                                (selim, topo), (topo, base), (pedivela, base))):
        w.tubo("Tubo soldado do quadro", a, b, .023 if i < 2 else .032, 'petroleo', pai=raiz)
    for dy in (-.046, .046):
        w.tubo("Garfo dianteiro", (.52, dy, -.091), (.40, dy, .261), .018, 'ferro', pai=raiz)
    w.tubo("Canote do selim", selim, (-.158, 0, .445), .018, 'metal', pai=raiz)
    w.caixa("Selim estofado", (-.157, 0, .457), (.19, .133, .052), 'borracha', .04, raiz)
    w.tubo("Mesa da direção", topo, (.312, 0, .50), .022, 'metal', pai=raiz)
    w.curva("Guidão", [(.313, -.22, .49), (.372, -.10, .475), (.342, 0, .50),
                       (.372, .10, .475), (.313, .22, .49)], .015, 'metal', pai=raiz)
    for a, b in ((-.245, -.152), (.152, .245)):
        w.tubo("Manopla", (.325, a, .486), (.325, b, .486), .029, 'borracha', pai=raiz)
    w.curva("Conduíte do freio", [(.325, -.16, .49), (.54, -.079, .46), (.56, -.025, .29),
                                 (.485, -.008, .20)], .006, 'borracha', pai=raiz)
    rodas = []
    for centro in (tras, frente):
        roda = w.objeto("Roda com cubo e raios", centro=centro, pai=raiz)
        rodas.append(roda)
        w.curva("Pneu", _circular(.25), .029, 'borracha', True, roda)
        w.curva("Aro metálico", _circular(.229), .011, 'metal', True, roda)
        w.tubo("Cubo da roda", (0, -.05, 0), (0, .05, 0), .030, 'metal', pai=roda)
        for i, (xx, _, zz) in enumerate(_circular(.225, passos=16)):
            w.tubo("Raio de aço", (0, -.019 if i % 2 else .019, 0), (xx, 0, zz),
                   .0035, 'metal', pai=roda, lados=6)
        w.caixa("Refletor de roda", (.16, -.012, .10), (.056, .011, .025), 'amarelo', .005, roda)
    w.tubo("Pinhão da roda traseira", (0, -.077, 0), (0, -.066, 0), .047, 'metal', pai=rodas[0])
    w.curva("Corrente da bicicleta", [(tras[0], -.072, tras[2] + .046), (-.056, -.072, .072),
                                  (.056, -.072, .072), (.071, -.072, -.012), (-.045, -.072, -.084),
                                  (tras[0], -.072, tras[2] - .046)], .008, 'ferro', True, raiz)
    # Apoio de treino simples mantém a roda traseira acima do piso no close do pedal.
    for lado in (-1, 1):
        pe = (-.49, lado * .234, -.342)
        w.tubo("Pé do apoio de treino", (-.75, pe[1], pe[2]), (-.26, pe[1], pe[2]),
               .026, 'ferro', pai=raiz)
        w.tubo("Suporte da roda traseira", pe, (-.49, lado * .091, tras[2]),
               .022, 'zinco', pai=raiz)
    w.tubo("Rolete do apoio de treino", (-.49, -.181, -.353), (-.49, .181, -.353),
           .016, 'zinco', pai=raiz)
    giro = w.objeto("Eixo do pedivela", centro=pedivela, pai=raiz)
    w.tubo("Coroa", (0, -.081, 0), (0, -.063, 0), .075, 'metal', pai=giro)
    for lado in (-1, 1):
        yy = lado * .119
        xx = lado * -.110
        w.tubo("Braço da manivela", (0, yy, 0), (xx, yy, 0), .014, 'metal', pai=giro)
        w.tubo("Eixo do pedal", (xx, yy, 0), (xx, yy + lado * .069, 0), .013, 'metal', pai=giro)
        pedal = w.objeto("Pivô do pedal", centro=(xx, yy + lado * .075, 0), pai=giro)
        w.caixa("Pedal de borracha", (0, 0, 0), (.073, .080, .029), 'borracha', .008, pedal)
        w.caixa("Refletor do pedal", (lado * .039, 0, .002), (.014, .069, .017), 'amarelo', .004, pedal)
    w.tubo("Bomba · cilindro", (-3.11, 1.91, .04), (-3.11, 1.91, .57), .035, 'goiaba')
    w.tubo("Bomba · haste", (-3.11, 1.91, .57), (-3.11, 1.91, .73), .010, 'metal')
    w.tubo("Bomba · alça", (-3.23, 1.91, .73), (-2.99, 1.91, .73), .024, 'borracha')
    w.caixa("Bomba · base", (-3.11, 1.91, .035), (.24, .17, .07), 'ferro')
    return {'raiz': raiz, 'pedivela': giro, 'rodas': rodas, 'selim': (-2.22, 1.48, .85),
            'pivo': origem, 'pedais': [obj for obj in giro.children if obj.name.startswith("Pivô do pedal")]}


def _lampada(w, indice, centro):
    x, y, z = centro
    w.tubo("Base pesada da luminária", (x, y + .07, .009), (x, y + .07, .055),
           .113, 'ferro', topo=.10, lados=20)
    w.tubo("Haste da luminária", (x, y + .07, .055), (x, y + .07, z + .12), .021, 'zinco')
    w.curva("Pescoço da luminária", [(x, y + .07, z + .09), (x, y + .07, z + .16),
                                     (x, y + .03, z + .20), (x, y, z + .20),
                                     (x, y, z + .14)], .024, 'ferro')
    w.tubo("Cúpula esmaltada", (x, y, z + .011), (x, y, z + .149), .124,
           'petroleo' if indice == 1 else 'goiaba', topo=.044, lados=24)
    w.tubo("Borda da cúpula", (x, y, z + .007), (x, y, z + .023), .129, 'ferro', topo=.128, lados=24)
    nome = f"vidro da lâmpada {indice}"
    w.m[nome] = _material(nome, (.39, .34, .24), .27)
    bulbo = w.elipse(f"Lâmpada {indice} · difusor", (x, y, z), (.077, .077, .066), nome)
    shader = w.m[nome].node_tree.nodes.get("Principled BSDF")
    emissao = shader.inputs["Emission Strength"]
    shader.inputs["Emission Color"].default_value = (1, .57, .23, 1)
    emissao.default_value = 0
    dados = bpy.data.lights.new(f"Lâmpada {indice} · luz quente", 'POINT')
    dados.color = (1, .56, .25)
    dados.shadow_soft_size = .17
    dados.energy = 0
    luz = w.objeto(dados.name, dados, (x, y - .035, z - .079))
    w.caixa("Abraçadeira de fixação", (x, y -.002, z - .30), (.071, .177, .062), 'zinco', .010)
    chave = w.caixa("Interruptor em caixa isolante", (x, y - .079, z - .30),
                   (.106, .064, .135), 'ferro', .014)
    tecla = w.caixa("Tecla do interruptor", (x, y - .119, z - .30),
                   (.052, .021, .075), 'giz', .009)
    junção = (.705, -.535, .025)
    if indice == 1:
        pontos = [(.247, -.469, .48), (.248, -.53, .465), (.299, -.62, .37), (.439, -.66, .032),
                  (.57, -.63, .012), junção, (.79, -.34, .012), (.91, -.22, .012),
                  (x, y + .07, .018), (x, y + .07, z - .31), (x, y + .04, z + .17)]
        w.caixa("Derivação isolada das luminárias", junção, (.114, .072, .044), 'ferro', .012)
    else:
        pontos = [junção, (.85, -.52, .011), (1.09, -.47, .012), (1.29, -.23, .012),
                  (x, y + .07, .018), (x, y + .07, z - .31),
                  (x, y + .04, z + .17)]
    cabo = w.curva(f"Cabo da luminária {indice}", pontos, .012, 'borracha')
    return {'bulbo': bulbo, 'luz': luz, 'emissao': emissao, 'chave': chave,
            'interruptor': tecla, 'cabo': cabo, 'centro': centro, 'trajeto': pontos}


def _bairro(w):
    # O trecho aberto à direita da casa fica alinhado à descarga do gerador.
    _casa(w, -4.24, 6.56, 5.18, 3.26, 'reboco', perto=True)
    for x, y, largura, fundo, cor in ((-9.85, 3.94, 4.85, 3.38, 'verde'), (7.7, 4.93, 5.0, 3.58, 'azul'),
                                       (-16.0, 5.54, 5.08, 3.2, 'lavanda'), (14.3, 2.3, 5.05, 3.4, 'creme'),
                                       (-5.35, -14.08, 4.74, 3.15, 'azul'), (1.12, -13.32, 4.85, 3.05, 'verde'),
                                       (7.27, -14.08, 5.05, 3.2, 'lavanda'), (13.98, -12.75, 4.85, 3.4, 'reboco')):
        casa_inv = y < -10
        existentes = set(w.colecao.objects) if casa_inv else None
        _casa(w, x, y, largura, fundo, cor)
        if casa_inv:
            pivot = w.objeto("Casa do outro lado da rua", centro=(x, y, 0))
            for obj in set(w.colecao.objects).difference(existentes, {pivot}):
                obj.parent = pivot
                obj.location.x -= x
                obj.location.y -= y
            pivot.rotation_euler.z = math.pi
    for x, y, e in ((-5.02, 4.75, 1.10), (4.99, 3.45, 1.0), (-7.53, -2.17, .94),
                    (6.5, -2.22, .89), (9.1, 9.8, 1.24), (-7.0, 10.0, 1.18),
                    (-11.1, -10.65, 1.06), (4.72, -10.77, .88)):
        _arvore(w, x, y, e)
    for x in (-11.0, 5.65, 17.3):
        y = -3.04
        w.tubo("Poste de concreto", (x, y, -.05), (x, y, 4.75), .093, 'concreto', topo=.066)
        w.curva("Braço do poste", [(x, y, 4.03), (x, y - .20, 4.21), (x, y - .68, 4.27),
                                  (x, y - 1.0, 4.25)], .034, 'zinco')
        w.elipse("Luminária pública apagada", (x, y - 1.0, 4.23), (.13, .23, .066), 'ferro')
        w.elipse("Difusor apagado", (x, y - 1.04, 4.184), (.099, .17, .022), 'vidro_escuro')
        w.caixa("Cruzeta do poste", (x, y, 4.61), (.03, .67, .067), 'zinco')
    for dy in (-.27, .0, .25):
        w.curva("Fio aéreo com flecha", [(-11 + .472 * i, -3.04 + dy,
                 4.68 - .30 * math.sin(math.pi * i / 35)) for i in range(36)], .009, 'ferro')
    for i in range(24):
        x = -20 + i * 1.75
        y = 13.8 + w.rng.uniform(-.9, .9)
        h = w.rng.uniform(1.5, 3.3)
        w.caixa("Casario distante", (x, y, h / 2), (1.68, 1.65, h), w.rng.choice(('azul', 'lavanda', 'verde')))
    for i in range(6):
        w.elipse("Nuvem baixa no céu do bairro", (-12 + i * 4.35, 16 + i % 2, 5.7 + i * .20),
                 (2.2 + i % 3, 1.15, .15 + i % 2 * .11), 'azul')


def construir_cenario():
    """Cria o cenário e devolve os elementos que podem receber animação."""
    w = _Mundo()
    _terreno(w)
    _bairro(w)
    _bancada(w)
    estaticos = tuple(obj for obj in w.colecao.objects if obj.type == 'MESH')
    return {'raiz': w.raiz, 'colecao': w.colecao, '_estaticos': estaticos, 'bicicleta': _bicicleta(w),
            'lampada_1': _lampada(w, 1, (.97, .10, .94)),
            'lampada_2': _lampada(w, 2, (1.43, .28, 1.13))}


def compactar_cenario(cenario):
    """Agrupa malhas estáticas locais e devolve a redução na contagem de objetos."""
    estaticos = cenario.pop('_estaticos', ())
    if not estaticos:
        return 0

    # Atualiza a hierarquia das fachadas invertidas antes de ler as transformações.
    bpy.context.view_layer.update()
    raiz = cenario['raiz']
    inversa = raiz.matrix_world.inverted()
    grupos = defaultdict(list)
    tamanho_celula = 5.0
    for obj in estaticos:
        material, = obj.data.materials
        # As texturas procedurais do piso, do reboco e da madeira usam a origem de cada objeto.
        if any(no.type == 'TEX_COORD' for no in material.node_tree.nodes):
            continue
        if obj.animation_data or max(obj.dimensions) > tamanho_celula:
            continue
        transformacao = inversa @ obj.matrix_world
        x, y, _ = transformacao.translation
        celula = (math.floor(x / tamanho_celula), math.floor(y / tamanho_celula))
        bisel = obj.modifiers[0].width if obj.modifiers else 0
        grupos[(material, bisel, celula)].append((obj, transformacao))

    reducao = 0
    for (material, bisel, celula), grupo in grupos.items():
        if len(grupo) < 3:
            continue
        centro = Vector((celula[0] * tamanho_celula, celula[1] * tamanho_celula, 0))
        vertices, faces, suaves = [], [], []
        for obj, transformacao in grupo:
            deslocamento = len(vertices)
            transformacao.translation -= centro
            vertices.extend(transformacao @ v.co for v in obj.data.vertices)
            for face in obj.data.polygons:
                faces.append(tuple(deslocamento + i for i in face.vertices))
                suaves.append(face.use_smooth)

        nome = f"Quintal · {material.name.removeprefix('EP014 ')} · {celula[0]},{celula[1]}"
        malha = bpy.data.meshes.new(nome)
        malha.from_pydata(vertices, [], faces)
        malha.polygons.foreach_set('use_smooth', suaves)
        malha.materials.append(material)
        malha.update()
        unido = bpy.data.objects.new(nome, malha)
        cenario['colecao'].objects.link(unido)
        unido.parent = raiz
        unido.location = centro
        if bisel:
            _biselar(unido, bisel)
        for obj, _ in grupo:
            malha_antiga = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if malha_antiga.users == 0:
                bpy.data.meshes.remove(malha_antiga)
        reducao += len(grupo) - 1
    return reducao


def estado_lampada(cenario, indice, acesa, frame=None):
    lampada = cenario[f'lampada_{indice}']
    estado = max(0.0, min(1.0, float(acesa)))
    lampada['luz'].data.energy = estado * 82
    lampada['emissao'].default_value = estado * 5.8
    lampada['interruptor'].rotation_euler.x = -.19 + estado * .38
    if frame is not None:
        lampada['luz'].data.keyframe_insert(data_path='energy', frame=frame)
        lampada['emissao'].keyframe_insert(data_path='default_value', frame=frame)
        lampada['interruptor'].keyframe_insert(data_path='rotation_euler', frame=frame, index=0)


def animar_bicicleta(cenario, angulo, frame=None):
    """Gira a manivela em radianos. Os pedais mantêm a face horizontal."""
    bike = cenario['bicicleta']
    for obj, valor in [(bike['pedivela'], angulo),
                       (bike['rodas'][0], angulo * (.075 / .047)),
                       *((pedal, -angulo) for pedal in bike['pedais'])]:
        obj.rotation_euler.y = valor
        if frame is not None:
            obj.keyframe_insert(data_path='rotation_euler', frame=frame, index=1)
