"""Sala do EP009, com luz de noite visível pela janela e móveis procedurais."""

from math import cos, pi, sin
from random import Random

import bpy
from mathutils import Vector


def _mat(nome, rgb, brilho=0.0):
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = .52
    shader.inputs["Emission Color"].default_value = (*rgb, 1)
    shader.inputs["Emission Strength"].default_value = brilho
    return mat


def _usar(obj, nome, material):
    obj.name = nome
    obj.data.materials.append(material)
    return obj


def _caixa(nome, pos, dim, mat, raio=.03):
    bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
    obj = bpy.context.object
    obj.dimensions = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if raio:
        bevel = obj.modifiers.new("Bordas", "BEVEL")
        bevel.width = raio
        bevel.segments = 3
        obj.modifiers.new("Normais", "WEIGHTED_NORMAL")
    return _usar(obj, nome, mat)


def _oval(nome, pos, escala, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=pos)
    obj = bpy.context.object
    obj.scale = escala
    for face in obj.data.polygons:
        face.use_smooth = True
    return _usar(obj, nome, mat)


def _tubo(nome, inicio, fim, raio, mat, raio_final=None):
    eixo = Vector(fim) - Vector(inicio)
    bpy.ops.mesh.primitive_cone_add(
        vertices=16, radius1=raio, radius2=raio if raio_final is None else raio_final,
        depth=eixo.length, location=Vector(inicio) + eixo / 2,
    )
    obj = bpy.context.object
    obj.rotation_euler = eixo.to_track_quat("Z", "Y").to_euler()
    return _usar(obj, nome, mat)


def construir_sala():
    """Cria o cenário no mundo, mantendo a frente da mesa livre."""
    rng = Random(9)
    madeira = _mat("Nogueira", (.22, .10, .058))
    piso = [_mat("Tábua", cor) for cor in [
        (.29, .155, .09), (.24, .12, .072), (.32, .18, .105),
    ]]
    parede = _mat("Verde névoa", (.17, .24, .24))
    claro = _mat("Linho cru", (.62, .49, .35))
    escuro = _mat("Ferragem", (.044, .054, .067))
    azul = _mat("Estofado petróleo", (.046, .14, .17))
    tapete = _mat("Tapete vinho", (.24, .079, .093))
    terracota = _mat("Terracota", (.46, .16, .082))
    verdes = [_mat("Folhagem", cor) for cor in [( .065, .27, .14), (.16, .34, .14)]]
    chuva = _mat("Reflexo da chuva", (.12, .40, .60), .27)

    for i in range(20):
        for j in range(4):
            x = i * .4 - 3.8
            y = j * 2.15 - 4.4 + (i % 2) * .42
            _caixa("Assoalho", (x, y, -.055), (.397, 2.147, .11), rng.choice(piso), .004)
    _caixa("Parede do fundo", (0, 3.77, 1.85), (8, .16, 3.7), parede, 0)
    _caixa("Parede lateral", (-3.83, .28, 1.85), (.14, 7, 3.7), parede, 0)
    _caixa("Rodapé", (0, 3.65, .075), (7.64, .045, .15), claro)
    _caixa("Tapete", (0, .62, .018), (3.45, 2.9, .034), tapete, .022)
    for x in (-1.55, -1.45, 1.45, 1.55):
        _caixa("Faixa do tapete", (x, .62, .036), (.023, 2.75, .005), claro, 0)

    vidro = _mat("Azul da rua", (.035, .14, .27), .65)
    fora = _mat("Prédios em silhueta", (.018, .048, .112), .45)
    janela = _mat("Luzes da vizinhança", (.53, .31, .14), 1.6)
    _caixa("Janela à noite", (-.18, 3.66, 2.39), (2.5, .03, 1.64), vidro)
    for i in range(8):
        x = -1.30 + i * .32
        altura = rng.uniform(.3, .72)
        _caixa("Prédio distante", (x, 3.625, 1.61 + altura / 2), (.24, .02, altura), fora, .003)
        for k in range(2):
            _caixa("Janela distante", (x - .046 + k * .092, 3.61, 1.71 + .19 * k),
                   (.044, .008, .057), janela if rng.random() > .45 else vidro, .003)
    for k in range(37):
        x = rng.uniform(-1.34, 1.04)
        z = rng.uniform(1.7, 3.14)
        fim = (x + .031, 3.59, z - rng.uniform(.04, .12))
        _tubo("Risco de chuva", (x, 3.59, z), fim, .003, chuva)
    for x in (-1.43, -.18, 1.07):
        _caixa("Montante da janela", (x, 3.56, 2.39), (.065, .12, 1.73), claro)
    for z in (1.55, 2.38, 3.23):
        _caixa("Travessa da janela", (-.18, 3.56, z), (2.57, .12, .067), claro)
    _caixa("Peitoril", (-.18, 3.49, 1.53), (2.7, .27, .075), madeira)
    for lado in (-1, 1):
        for i in range(7):
            x = -.18 + lado * (1.27 + .049 * i)
            _caixa("Dobra de cortina", (x, 3.40 - .017 * (i % 2), 2.36),
                   (.073, .11, 1.84), claro)

    _caixa("Base do sofá", (-1.52, 2.64, .29), (2.43, .88, .34), azul, .12)
    _caixa("Encosto do sofá", (-1.52, 3.01, .68), (2.42, .22, .73), azul, .095)
    for x in (-2.56, -.48):
        _caixa("Braço do sofá", (x, 2.65, .61), (.26, .83, .37), azul, .089)
    for x in (-2.24, -1.52, -.80):
        _caixa("Assento", (x, 2.55, .49), (.70, .62, .18), azul, .075)
    for x, mat in ((-2.21, terracota), (-.86, claro)):
        almofada = _caixa("Almofada", (x, 2.78, .77), (.37, .16, .35), mat, .074)
        almofada.rotation_euler.y = .15 if x < -1 else -.2
    for i in range(4):
        _caixa("Manta dobrada", (-2.49 + i * .055, 2.45, .803),
               (.075, .47, .029), claro, .012)

    for x in (.02, 1.52):
        for y in (.95, 1.53):
            _tubo("Pé da mesa", (x, y, .03), (x, y, .59), .048, madeira)
    _caixa("Tampo da mesa", (.77, 1.25, .60), (1.76, .86, .08), madeira, .055)
    _caixa("Tabuleiro", (.73, 1.22, .655), (.64, .64, .03), claro)
    for i in range(6):
        for j in range(6):
            if (i + j) % 2:
                _caixa("Casa do jogo", (.48 + i * .10, .97 + j * .10, .674),
                       (.099, .099, .005), escuro, 0)
    for i in range(9):
        x = .48 + (i % 5) * .1
        y = (.97, 1.47)[i // 5]
        _tubo("Peça do jogo", (x, y, .677), (x, y, .716), .034,
              terracota if i // 5 else claro, .025)

    for x in (2.57, 3.43):
        _caixa("Lateral da estante", (x, 3.31, 1.24), (.085, .45, 2.4), madeira)
    for z in (.2, .68, 1.17, 1.66, 2.15, 2.43):
        _caixa("Prateleira", (3, 3.31, z), (.94, .46, .085), madeira)
    for z in (.25, 1.22, 1.71):
        for i in range(7):
            altura = rng.uniform(.18, .34)
            _caixa("Livro", (2.68 + .105 * i, 3.24, z + altura / 2),
                   (.082, .23, altura), rng.choice((claro, azul, tapete, terracota)), .014)

    _tubo("Base da luminária", (1.93, 2.38, .015), (1.93, 2.38, .067), .23, madeira, .21)
    _tubo("Haste da luminária", (1.93, 2.38, .065), (1.93, 2.38, 1.77), .027, escuro)
    _tubo("Cúpula da luminária", (1.93, 2.38, 1.58), (1.93, 2.38, 1.91), .25, claro, .18)
    _oval("Lâmpada do abajur", (1.93, 2.38, 1.596), (.064, .064, .085), claro)

    centro = Vector((-2.92, 2.5, .33))
    _tubo("Vaso da samambaia", (*centro.xy, .012), centro, .16, terracota, .23)
    for i in range(13):
        a = i * 2 * pi / 13
        direcao = Vector((cos(a), sin(a), 0))
        ponta = centro + direcao * rng.uniform(.30, .49) + Vector((0, 0, rng.uniform(.25, .48)))
        _tubo("Haste da samambaia", centro, ponta, .008, verdes[i % 2])
        lateral = Vector((-direcao.y, direcao.x, .12))
        for j in range(1, 7):
            base = centro.lerp(ponta, j / 7)
            for sinal in (-1, 1):
                local = base + lateral * sinal * (.075 - j * .007)
                folha = _oval("Folíolo", local, (.11 - j * .008, .024, .012), verdes[i % 2])
                folha.rotation_euler.z = a + sinal * .9

    pelagem = _mat("Gato - pelagem", (.31, .17, .094))
    focinho = _mat("Gato - focinho", (.61, .41, .26))
    olho = _mat("Gato - olhos", (.37, .58, .16), .14)
    x, y, z = .42, 3.417, 1.568
    _oval("Gato deitado", (x, y, z + .084), (.21, .085, .081), pelagem)
    _oval("Cabeça do gato", (x - .153, y - .04, z + .128), (.086, .075, .08), pelagem)
    for lado in (-1, 1):
        ex = x - .153 + lado * .049
        _tubo("Orelha do gato", (ex, y - .052, z + .177),
              (ex + lado * .017, y - .049, z + .251), .033, pelagem, .003)
        _oval("Olho do gato", (ex, y - .106, z + .14), (.017, .006, .014), olho)
    _oval("Focinho do gato", (x - .153, y - .113, z + .109), (.027, .014, .017), focinho)
    _tubo("Cauda do gato", (x + .14, y, z + .08), (x + .26, y - .031, z + .063), .027, pelagem, .022)
    _tubo("Ponta da cauda", (x + .26, y - .031, z + .063), (x + .33, y - .075, z + .101), .022, pelagem, .013)

    _tubo("Caneca de cerâmica", (1.36, 1.40, .642), (1.36, 1.40, .774), .061, terracota, .073)
    _tubo("Café", (1.36, 1.40, .773), (1.36, 1.40, .775), .059, madeira)
    bpy.ops.mesh.primitive_torus_add(
        major_segments=24, minor_segments=8, location=(1.438, 1.40, .71),
        rotation=(pi / 2, 0, 0), major_radius=.038, minor_radius=.011,
    )
    _usar(bpy.context.object, "Alça da caneca", terracota)
