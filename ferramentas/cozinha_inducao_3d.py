"""Cozinha brasileira do ep007, em metros no referencial do cooktop."""

from math import cos, pi, sin

import bpy
from mathutils import Vector


def _material(nome, cor, rough=0.5, metal=0.0, textura=None):
    material = bpy.data.materials.new("Cozinha · " + nome)
    material.diffuse_color = (*cor, 1.0)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    surface = nodes.get("Principled BSDF")
    surface.inputs["Base Color"].default_value = (*cor, 1.0)
    surface.inputs["Roughness"].default_value = rough
    surface.inputs["Metallic"].default_value = metal
    if textura is None:
        return material

    cor_escura, escala, grain = textura
    links = material.node_tree.links
    coordinates = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeVectorMath")
    mapping.operation = "MULTIPLY"
    mapping.inputs[1].default_value = grain
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = escala
    noise.inputs["Detail"].default_value = 2.5
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.20
    ramp.color_ramp.elements[0].color = (*cor_escura, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (*cor, 1.0)
    links.new(coordinates.outputs["Object"], mapping.inputs[0])
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(ramp.outputs["Color"], surface.inputs["Base Color"])
    return material


def _mesh(grupo, nome, vertices, faces, material):
    mesh = bpy.data.meshes.new(nome)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    item = bpy.data.objects.new(nome, mesh)
    grupo.objects.link(item)
    item.data.materials.append(material)
    return item


def _caixa(grupo, nome, loc, dim, material, bevel=0.009):
    x, y, z = (d / 2 for d in dim)
    vertices = [
        (-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
        (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z),
    ]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
             (2, 3, 7, 6), (3, 0, 4, 7)]
    item = _mesh(grupo, nome, vertices, faces, material)
    item.location = loc
    if bevel:
        modifier = item.modifiers.new("Quinas arredondadas", "BEVEL")
        modifier.width = min(bevel, min(dim) / 3)
        modifier.segments = 3
        normal = item.modifiers.new("Normais de acabamento", "WEIGHTED_NORMAL")
        normal.keep_sharp = True
    return item


def _perfil(grupo, nome, loc, perfil, material, passos=24):
    """Gira pares (raio, altura) ao redor de Z, formando objetos de louça."""
    vertices = [
        (raio * cos(2 * pi * i / passos), raio * sin(2 * pi * i / passos), z)
        for raio, z in perfil for i in range(passos)
    ]
    faces = [
        (j * passos + i, j * passos + (i + 1) % passos,
         (j + 1) * passos + (i + 1) % passos, (j + 1) * passos + i)
        for j in range(len(perfil) - 1) for i in range(passos)
    ]
    item = _mesh(grupo, nome, vertices, faces, material)
    item.location = loc
    for polygon in item.data.polygons:
        polygon.use_smooth = True
    return item


def _curva(grupo, nome, pontos, raio, material):
    curva = bpy.data.curves.new(nome, type="CURVE")
    curva.dimensions = "3D"
    curva.resolution_u = 9
    curva.bevel_depth = raio
    curva.bevel_resolution = 3
    spline = curva.splines.new("BEZIER")
    spline.bezier_points.add(len(pontos) - 1)
    for vertice, co in zip(spline.bezier_points, pontos):
        vertice.co = co
        vertice.handle_left_type = "AUTO"
        vertice.handle_right_type = "AUTO"
    item = bpy.data.objects.new(nome, curva)
    grupo.objects.link(item)
    item.data.materials.append(material)
    return item


def _folha(grupo, nome, origem, direcao, largura, material):
    base = Vector(origem)
    ponta = base + Vector(direcao)
    eixo = ponta - base
    lateral = Vector((-eixo.y, eixo.x, 0)).normalized() * largura
    meio = base.lerp(ponta, 0.48)
    centro = meio + Vector((0, 0, largura * 0.33))
    item = _mesh(grupo, nome, [base, meio + lateral, ponta, meio - lateral, centro],
                 [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], material)
    espessura = item.modifiers.new("Espessura da folha", "SOLIDIFY")
    espessura.thickness = 0.001 if largura < 0.025 else 0.004
    return item


def _vaso(grupo, nome, x, y, z, raio, terracota, terra, verdes, escala=1.0):
    borda = raio * 0.82
    altura = raio * 1.47
    _perfil(grupo, nome, (x, y, z),
            [(0.0001, 0), (raio * 0.70, 0), (borda, altura * 0.80),
             (raio, altura * 0.82), (raio, altura), (borda, altura),
             (borda, altura * 0.78), (0.0001, altura * 0.78)], terracota)
    _perfil(grupo, nome + " · terra", (x, y, z + altura * 0.80),
            [(borda * 0.95, 0), (0.0001, 0)], terra)
    for i in range(13):
        angulo = i * 2.398
        comprimento = raio * (1.10 + 0.36 * (i % 4)) * escala
        base = (x + cos(angulo) * raio * 0.18, y + sin(angulo) * raio * 0.18,
                z + altura * (0.86 + 0.14 * (i % 3)))
        direcao = (comprimento * cos(angulo), comprimento * sin(angulo),
                   raio * (1.18 + 0.39 * (i % 3)) * escala)
        _folha(grupo, nome + " · folha", base, direcao, raio * 0.28 * escala,
               verdes[i % len(verdes)])


def _prato(grupo, nome, x, y, z, raio, material):
    return _perfil(grupo, nome, (x, y, z),
                   [(0.0001, 0.003), (raio * 0.67, 0.003), (raio, 0.020),
                    (raio, 0.024), (raio * 0.66, 0.011), (0.0001, 0.011)],
                   material)


def _copo(grupo, nome, x, y, z, material, raio=0.048, altura=0.105):
    return _perfil(grupo, nome, (x, y, z),
                   [(0.0001, 0), (raio * 0.74, 0), (raio, altura),
                    (raio * 0.88, altura), (raio * 0.65, 0.009), (0.0001, 0.009)],
                   material)


def _bancada(grupo, materiais):
    madeira, pedra, verde, metal, tecido, ceramica, terra, terracota, verdes = materiais
    caixa = lambda n, p, d, m, b=0.009: _caixa(grupo, n, p, d, m, b)
    caixa("Península · tampo de quartzo", (0, -0.025, 0.898), (2.32, 0.72, 0.044), pedra, 0.016)
    caixa("Península · corpo", (0, -0.03, 0.465), (2.18, 0.62, 0.83), verde, 0.018)
    caixa("Península · rodapé recuado", (0, -0.01, 0.06), (2.08, 0.48, 0.12), madeira)
    for i in range(16):
        x = -1.02 + i * 0.136
        caixa("Península · frente ripada", (x, -0.348, 0.465), (0.104, 0.022, 0.79), madeira)
    for x in (-0.79, -0.26, 0.26, 0.79):
        caixa("Península · porta posterior", (x, 0.29, 0.465), (0.50, 0.019, 0.73), verde)
        caixa("Península · puxador traseiro", (x, 0.309, 0.75), (0.12, 0.016, 0.013), metal)

    tabua = caixa("Tábua de madeira", (0.59, 0.075, 0.937), (0.38, 0.24, 0.027), madeira, 0.019)
    tabua.rotation_euler.z = -0.12
    pano = caixa("Pano dobrado", (0.85, -0.16, 0.934), (0.23, 0.18, 0.025), tecido)
    pano.rotation_euler.z = 0.16
    for i in range(3):
        caixa("Pano · costura", (0.78 + i * 0.017, -0.166, 0.948), (0.006, 0.149, 0.002), ceramica, 0)
    _prato(grupo, "Pires de preparo", 0.58, 0.08, 0.95, 0.082, ceramica)
    _copo(grupo, "Saleiro", 0.83, 0.12, 0.92, ceramica, raio=0.030, altura=0.067)
    _perfil(grupo, "Saleiro · tampa", (0.83, 0.12, 0.987),
            [(0.0001, 0), (0.032, 0), (0.028, 0.011), (0.0001, 0.013)], madeira)
    _vaso(grupo, "Ervas na bancada", -0.91, 0.085, 0.92, 0.074, terracota, terra, verdes)


def _fundo(grupo, parede, azulejos, madeira, verde, pedra, metal, branco, azul, terracota, terra, verdes):
    caixa = lambda n, p, d, m, b=0.009: _caixa(grupo, n, p, d, m, b)
    y = 2.78
    caixa("Parede · peitoril", (0, y, 0.71), (5.25, 0.15, 1.42), parede, 0)
    caixa("Parede · verga", (0, y, 2.675), (5.25, 0.15, 0.55), parede, 0)
    caixa("Parede · trecho esquerdo", (-1.91, y, 1.91), (1.43, 0.15, 0.99), parede, 0)
    caixa("Parede · trecho direito", (1.645, y, 1.91), (1.96, 0.15, 0.99), parede, 0)
    caixa("Parede lateral esquerda", (-2.55, 0.85, 1.48), (0.13, 3.9, 2.96), parede, 0)
    caixa("Parede lateral direita", (2.55, 0.94, 1.48), (0.13, 3.7, 2.96), parede, 0)
    for row in range(4):
        for col in range(19):
            x = -2.38 + (col + (row % 2) * 0.48) * 0.20
            caixa("Azulejo esmaltado", (x, 2.694, 0.989 + row * 0.102),
                 (0.192, 0.012, 0.094), azulejos[(row * 3 + col) % len(azulejos)], 0.002)
    caixa("Janela · peitoril de pedra", (-0.265, 2.72, 1.419), (1.94, 0.24, 0.043), pedra)
    for x in (-1.20, -0.60, 0.055, 0.665):
        caixa("Janela · montante", (x, 2.75, 1.91), (0.043, 0.12, 1.02), madeira)
    for z in (1.45, 1.925, 2.39):
        caixa("Janela · travessa", (-0.265, 2.75, z), (1.90, 0.11, 0.043), madeira)
    _vaso(grupo, "Hortelã no peitoril", -0.93, 2.63, 1.445, 0.061, terracota, terra, verdes, 0.86)
    _vaso(grupo, "Manjericão no peitoril", -0.66, 2.63, 1.445, 0.044, azul, terra, verdes)

    caixa("Balcão da pia · corpo", (-1.14, 2.435, 0.405), (2.03, 0.50, 0.69), verde)
    for x, largura in ((-1.91, 0.47), (-0.705, 1.26)):
        caixa("Balcão da pia · apoio lateral", (x, 2.435, 0.80), (largura, 0.50, 0.11), verde)
    caixa("Balcão da pia · rodapé", (-1.14, 2.454, 0.075), (1.94, 0.43, 0.14), madeira)
    for x in (-1.88, -1.39, -0.90, -0.41):
        caixa("Balcão da pia · porta", (x, 2.173, 0.48), (0.475, 0.026, 0.73), verde)
        caixa("Balcão da pia · puxador", (x, 2.150, 0.747), (0.12, 0.017, 0.014), metal)
    for x, largura in ((-1.91, 0.47), (-0.705, 1.26)):
        caixa("Pia · bancada lateral", (x, 2.426, 0.885), (largura, 0.55, 0.067), pedra)
    for py, profundidade in ((2.209, 0.116), (2.639, 0.12)):
        caixa("Pia · borda de bancada", (-1.456, py, 0.885), (0.465, profundidade, 0.067), pedra)
    caixa("Pia · fundo de inox", (-1.456, 2.433, 0.761), (0.409, 0.313, 0.022), metal)
    for x in (-1.677, -1.235):
        caixa("Pia · lado de inox", (x, 2.433, 0.823), (0.025, 0.343, 0.132), metal)
    for py in (2.267, 2.599):
        caixa("Pia · lado de inox", (-1.456, py, 0.823), (0.423, 0.023, 0.132), metal)
    _curva(grupo, "Torneira curva", [(-1.49, 2.66, 0.922), (-1.49, 2.659, 1.118),
                                     (-1.49, 2.50, 1.167), (-1.49, 2.43, 1.06)], 0.013, metal)
    _curva(grupo, "Torneira · registro", [(-1.49, 2.65, 0.973), (-1.42, 2.65, 0.973),
                                         (-1.395, 2.65, 1.017)], 0.009, metal)
    caixa("Escorredor · base", (-0.90, 2.402, 0.944), (0.41, 0.29, 0.038), branco)
    for i in range(6):
        x = -1.055 + i * 0.061
        _curva(grupo, "Escorredor · haste", [(x, 2.285, 0.969), (x, 2.315, 1.077),
                                            (x, 2.49, 1.077), (x, 2.515, 0.969)], 0.006, metal)
    for i in range(4):
        item = _prato(grupo, "Prato no escorredor", -1.01 + i * 0.064, 2.402, 1.064, 0.097,
                      branco if i % 2 else azul)
        item.rotation_euler.y = 1.22
    _copo(grupo, "Copo secando", -0.59, 2.33, 0.92, azul, raio=0.036, altura=0.082)
    caixa("Prateleira de louça", (-1.77, 2.61, 1.62), (0.85, 0.32, 0.042), madeira)
    for i, x in enumerate((-2.05, -1.81, -1.59)):
        _copo(grupo, "Pote na prateleira", x, 2.58, 1.642, (branco, terracota, azul)[i],
              raio=0.059, altura=0.12 + i * 0.028)


def _jantar(grupo, madeira, verde, pedra, metal, branco, azul, tecido, terracota, terra, verdes):
    caixa = lambda n, p, d, m, b=0.009: _caixa(grupo, n, p, d, m, b)
    caixa("Geladeira · gabinete", (1.68, 2.428, 0.938), (0.68, 0.61, 1.85), branco, 0.048)
    caixa("Geladeira · porta superior", (1.68, 2.102, 1.495), (0.667, 0.083, 0.715), azul, 0.035)
    caixa("Geladeira · porta inferior", (1.68, 2.102, 0.577), (0.667, 0.083, 1.095), azul, 0.038)
    for z in (0.98, 1.42):
        caixa("Geladeira · puxador", (1.42, 2.044, z), (0.031, 0.062, 0.225), metal, 0.012)
    for i, cor in enumerate((branco, terracota, verde)):
        papel = caixa("Geladeira · recado", (1.66 + i * 0.068, 2.055, 1.62 - i * 0.031),
                     (0.054, 0.005, 0.072), branco, 0.001)
        papel.rotation_euler.y = (i - 1) * 0.19
        caixa("Geladeira · ímã", (1.66 + i * 0.068, 2.051, 1.654 - i * 0.031),
             (0.028, 0.009, 0.027), cor, 0.006)
    caixa("Mesa · tampo", (1.46, 1.49, 0.751), (0.79, 0.92, 0.052), madeira, 0.027)
    for x in (1.135, 1.785):
        for y in (1.11, 1.87):
            caixa("Mesa · pé", (x, y, 0.362), (0.071, 0.071, 0.724), madeira, 0.012)
    caixa("Mesa · caminho", (1.46, 1.49, 0.781), (0.23, 0.87, 0.011), tecido)
    for x, y in ((1.235, 1.35), (1.68, 1.63)):
        _prato(grupo, "Mesa · prato servido", x, y, 0.782, 0.098, branco)
        _copo(grupo, "Mesa · copo", x, y + 0.15, 0.782, azul, raio=0.036, altura=0.083)
    _vaso(grupo, "Mesa · vaso", 1.46, 1.47, 0.789, 0.061, terracota, terra, verdes, 0.82)
    for x, y in ((1.93, 1.48), (1.45, 0.84)):
        caixa("Cadeira · assento", (x, y, 0.45), (0.40, 0.40, 0.059), verde)
        for ox in (-0.15, 0.15):
            for oy in (-0.14, 0.14):
                caixa("Cadeira · pé", (x + ox, y + oy, 0.211), (0.048, 0.048, 0.423), madeira)
        caixa("Cadeira · encosto", (x, y - 0.164, 0.675), (0.37, 0.050, 0.31), verde, 0.018)
    caixa("Aparador · tampo", (1.94, 0.05, 0.89), (0.53, 0.34, 0.047), pedra)
    for x in (1.72, 2.15):
        caixa("Aparador · apoio", (x, 0.05, 0.43), (0.043, 0.33, 0.87), madeira)
    _perfil(grupo, "Aparador · tigela", (1.97, 0.06, 0.914),
            [(0.0001, 0), (0.056, 0), (0.095, 0.047), (0.091, 0.050),
             (0.052, 0.010), (0.0001, 0.010)], terracota)


def _quintal(grupo, parede, madeira, metal, terracota, verde, verdes, terra, branco, azul, tecido):
    caixa = lambda n, p, d, m, b=0.009: _caixa(grupo, n, p, d, m, b)
    caixa("Varanda · piso", (0, 3.55, -0.10), (5.2, 1.49, 0.18), terracota)
    caixa("Quintal · gramado", (0, 5.97, -0.19), (8.1, 5.17, 0.14), verdes[1], 0)
    caixa("Quintal · muro do fundo", (0, 6.38, 0.63), (8.2, 0.14, 1.44), parede)
    for x in (-2.32, 2.32):
        caixa("Varanda · pilar", (x, 4.15, 1.41), (0.17, 0.17, 2.90), madeira)
    for x in (-1.6, 1.5):
        caixa("Quintal · poste de varal", (x, 4.83, 0.96), (0.04, 0.04, 2.04), metal)
    _curva(grupo, "Quintal · corda do varal",
           [(-1.6, 4.83, 1.98), (0, 4.83, 1.89), (1.50, 4.83, 1.98)], 0.008, metal)
    for x, cor, h in ((-0.86, azul, 0.51), (-0.29, branco, 0.42), (0.33, tecido, 0.58)):
        metade = 0.21
        vertices = [(x + (i / 8 - 0.5) * 2 * metade,
                     4.828 + sin(i * pi / 2) * 0.028 * j,
                     1.91 - j * h + cos(i * 0.83) * 0.023 * j)
                    for j in (0, 1) for i in range(9)]
        faces = [(i, i + 1, i + 10, i + 9) for i in range(8)]
        roupa = _mesh(grupo, "Varal · roupa", vertices, faces, cor)
        espessura = roupa.modifiers.new("Espessura de tecido", "SOLIDIFY")
        espessura.thickness = 0.003
        for offset in (-0.15, 0.15):
            caixa("Varal · prendedor", (x + offset, 4.827, 1.924), (0.024, 0.027, 0.073), madeira)
    for x, y, raio in ((-1.10, 4.02, 0.19), (0.88, 4.02, 0.23), (1.76, 5.65, 0.40)):
        _vaso(grupo, "Quintal · folhagem", x, y, -0.04, raio, terracota, terra, verdes, 1.20)
    for i in range(5):
        caixa("Quintal · piso de passagem", (0.58 + i * 0.17, 4.42 + i * 0.30, -0.11),
             (0.27, 0.30, 0.025), parede)


def construir_cozinha():
    """Cria o mesmo cenário para todos os enquadramentos e retorna sua coleção."""
    grupo = bpy.data.collections.new("EP007 · Cozinha e varanda")
    bpy.context.scene.collection.children.link(grupo)
    madeira = _material("Freijó", (0.55, 0.31, 0.14), 0.50,
                        textura=((0.24, 0.12, 0.058), 7.0, (2.5, 1.4, 0.20)))
    pedra = _material("Quartzo creme", (0.79, 0.72, 0.60), 0.42,
                      textura=((0.59, 0.52, 0.44), 31, (3, 3, 2)))
    verde = _material("Armário verde sálvia", (0.18, 0.34, 0.29), 0.52)
    parede = _material("Parede de cal", (0.73, 0.67, 0.54), 0.85,
                        textura=((0.65, 0.58, 0.46), 2.8, (1, 1, 1)))
    metal = _material("Inox e ferragens", (0.56, 0.62, 0.65), 0.31, 0.73)
    branco = _material("Louça marfim", (0.85, 0.78, 0.60), 0.23)
    azul = _material("Esmalte verde azulado", (0.096, 0.31, 0.36), 0.33)
    tecido = _material("Linho coral", (0.68, 0.24, 0.13), 0.86,
                        textura=((0.56, 0.18, 0.105), 48, (2.5, 2.5, 1)))
    terracota = _material("Cerâmica terracota", (0.54, 0.20, 0.10), 0.63)
    terra = _material("Terra no vaso", (0.13, 0.071, 0.031), 0.96)
    verdes = tuple(_material(f"Folhagem {i}", cor, 0.59) for i, cor in enumerate(
        ((0.06, 0.24, 0.10), (0.13, 0.33, 0.12), (0.24, 0.41, 0.105))
    ))
    azulejos = tuple(_material(f"Azulejo pérola {i}", cor, 0.28) for i, cor in enumerate(
        ((0.74, 0.77, 0.64), (0.67, 0.72, 0.62), (0.76, 0.80, 0.70))
    ))
    piso = _material("Piso de cimento queimado", (0.37, 0.29, 0.215), 0.70,
                     textura=((0.29, 0.235, 0.175), 6.5, (1, 1, 1)))
    _caixa(grupo, "Laje da cozinha", (0, 0.82, -0.068), (5.2, 4.06, 0.127), piso, 0)
    for i in range(8):
        for j in range(6):
            _caixa(grupo, "Piso · placa de cimento", (-2.275 + i * 0.65, -0.96 + j * 0.65, -0.007),
                   (0.642, 0.642, 0.014), piso, 0)
    _bancada(grupo, (madeira, pedra, verde, metal, tecido, branco, terra, terracota, verdes))
    _fundo(grupo, parede, azulejos, madeira, verde, pedra, metal, branco, azul, terracota, terra, verdes)
    _jantar(grupo, madeira, verde, pedra, metal, branco, azul, tecido, terracota, terra, verdes)
    _quintal(grupo, parede, madeira, metal, terracota, verde, verdes, terra, branco, azul, tecido)
    return grupo
