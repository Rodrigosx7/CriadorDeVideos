"""Quarto e corredor lateral do EP013, em metros no espaço do Blender."""

import math
import random

import bpy


def _material(nome, cor, rugosidade=0.6, metal=0.0):
    nome = f"EP013.Cenário.{nome}"
    material = bpy.data.materials.get(nome)
    if material is None:
        material = bpy.data.materials.new(nome)
        material.diffuse_color = (*cor, 1.0)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*cor, 1.0)
        shader.inputs["Roughness"].default_value = rugosidade
        shader.inputs["Metallic"].default_value = metal
    return material


def _acabar(objeto, nome, material, bisel=0.0, suavizar=False):
    objeto.name = f"EP013.Cenário.{nome}"
    objeto.data.materials.append(material)
    if bisel:
        modifier = objeto.modifiers.new("Cantos arredondados", "BEVEL")
        modifier.width = bisel
        modifier.segments = 3
    if suavizar:
        for poligono in objeto.data.polygons:
            poligono.use_smooth = True
    if bisel:
        modifier = objeto.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
        modifier.keep_sharp = True
    return objeto


def _caixa(nome, posicao, medidas, material, bisel=0.008):
    bpy.ops.mesh.primitive_cube_add(size=1, location=posicao)
    objeto = bpy.context.object
    for vertice in objeto.data.vertices:
        for eixo, medida in enumerate(medidas):
            vertice.co[eixo] *= medida
    return _acabar(objeto, nome, material, bisel)


def _cone(nome, posicao, raio_base, raio_topo, altura, material, vertices=24):
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=raio_base, radius2=raio_topo,
        depth=altura, location=posicao,
    )
    return _acabar(bpy.context.object, nome, material, 0.002, True)


def _elipse(nome, posicao, raios, material):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=16, ring_count=8, radius=1, location=posicao,
    )
    objeto = bpy.context.object
    for vertice in objeto.data.vertices:
        for eixo, raio in enumerate(raios):
            vertice.co[eixo] *= raio
    return _acabar(objeto, nome, material, suavizar=True)


def _materiais():
    return {
        "areia": _material("reboco areia", (0.78, 0.63, 0.49)),
        "terracota": _material("terracota fosca", (0.58, 0.29, 0.18)),
        "travertino": _material("cimento claro", (0.52, 0.46, 0.39)),
        "rejunte": _material("rejunte", (0.19, 0.16, 0.13)),
        "madeira": _material("freijó", (0.48, 0.26, 0.13)),
        "madeira_escura": _material("nogueira", (0.24, 0.12, 0.071)),
        "creme": _material("linho cru", (0.84, 0.73, 0.56), 0.8),
        "branco": _material("branco morno", (0.91, 0.86, 0.77)),
        "verde": _material("verde sálvia", (0.23, 0.42, 0.31)),
        "folha": _material("folha manjericão", (0.14, 0.30, 0.11)),
        "folha_luz": _material("folha nova", (0.32, 0.53, 0.19)),
        "vidro": _material("vidro azul", (0.19, 0.39, 0.48), 0.23, 0.12),
        "ferro": _material("metal grafite", (0.075, 0.090, 0.086), 0.4, 0.3),
        "latão": _material("latão", (0.45, 0.28, 0.10), 0.35, 0.55),
        "amarelo": _material("amarelo ferramenta", (0.79, 0.49, 0.09)),
        "tela": _material("tela desligada", (0.022, 0.032, 0.040), 0.22),
        "terra": _material("substrato", (0.16, 0.087, 0.049)),
    }


def _paredes(m):
    parede = _caixa("Parede divisória", (0, 0, 1.5), (3.20, 0.15, 3), m["areia"])
    _caixa("Parede lateral do quarto", (-2.60, -2.0, 1.5), (0.14, 4, 3), m["areia"])
    _caixa("Trecho direito da divisória", (2.10, 0, 1.5), (1, 0.15, 3), m["areia"])
    _caixa("Peitoril de alvenaria", (-2.08, 0, 0.58), (0.96, 0.15, 1.16), m["areia"])
    _caixa("Verga", (-2.08, 0, 2.75), (0.96, 0.15, 0.50), m["areia"])
    _caixa("Ombreira esquerda", (-2.55, 0, 1.83), (0.10, 0.15, 1.34), m["areia"])
    _caixa("Rodapé", (0, -0.086, 0.053), (5.2, 0.025, 0.106), m["branco"])
    _caixa("Faixa externa", (0, 0.086, 0.25), (5.2, 0.026, 0.49), m["terracota"])
    _caixa("Muro baixo lateral", (-2.60, 1.55, 0.58), (0.16, 3.10, 1.15), m["travertino"])
    _caixa("Capeamento do muro", (-2.60, 1.55, 1.17), (0.21, 3.10, 0.075), m["areia"])
    _caixa("Viga beiral", (0, 0.18, 3.03), (5.25, 0.38, 0.14), m["madeira_escura"])
    return parede


def _pisos(m):
    rng = random.Random(13)
    quarto = _caixa("Contrapiso do quarto", (0, -2, -0.073), (5.2, 4, 0.14), m["madeira"])
    corredor = _caixa("Contrapiso do corredor", (0, 1.50, -0.078), (5.2, 3, 0.14), m["rejunte"])
    tabuas = [
        _material(f"assoalho {i}", (0.41 + i * 0.024, 0.23 + i * 0.015, 0.105 + i * 0.011))
        for i in range(5)
    ]
    for i in range(24):
        x = -2.60 + (i + 0.5) * (5.2 / 24)
        for j in range(3):
            if i % 2:
                limites = (0, 1.3, 2.65, 4)
            else:
                limites = (0, 0.85, 2.45, 4)
            a, b = limites[j:j + 2]
            _caixa("Tábua", (x, -(a + b) / 2, -0.014), (0.211, b - a - 0.008, 0.025), rng.choice(tabuas), 0.001)
    lajotas = [
        _material(f"lajota {i}", (0.58 + i * 0.027, 0.50 + i * 0.023, 0.40 + i * 0.023))
        for i in range(4)
    ]
    for i in range(10):
        for j in range(6):
            x = -2.6 + (i + 0.5) * 0.52
            y = (j + 0.5) * 0.50
            _caixa("Piso frio", (x, y, -0.015), (0.509, 0.489, 0.025), rng.choice(lajotas), 0.002)
    return quarto, corredor


def _janela(m):
    x = -2.08
    _caixa("Vidro da janela", (x, 0.011, 1.82), (0.82, 0.030, 1.32), m["vidro"], 0.004)
    for xx in (-2.51, -2.08, -1.64):
        _caixa("Travessa vertical da janela", (xx, -0.004, 1.82), (0.045, 0.13, 1.34), m["madeira_escura"])
    for z in (1.17, 1.75, 2.47):
        _caixa("Travessa horizontal da janela", (x, -0.004, z), (0.90, 0.13, 0.045), m["madeira_escura"])
    _caixa("Pingadeira da janela", (x, 0.002, 1.14), (1.02, 0.28, 0.045), m["branco"])
    varao = _cone("Varão da cortina", (x, -0.23, 2.60), 0.022, 0.022, 1.12, m["latão"])
    varao.rotation_euler.y = math.pi / 2
    for lado in (-1, 1):
        centro = x + 0.38 * lado
        for i in range(6):
            molde = (i - 2.5) * 0.044
            y = -0.24 + 0.02 * math.cos(i * 1.3)
            _caixa("Prega da cortina", (centro + molde, y, 1.87), (0.063, 0.039, 1.35), m["creme"], 0.017)
        _caixa("Amarra da cortina", (centro, -0.267, 1.56), (0.24, 0.025, 0.035), m["verde"])


def _cama(m):
    x, y = -1.84, -1.62
    for dx in (-0.49, 0.49):
        for dy in (-0.88, 0.88):
            _caixa("Pé da cama", (x + dx, y + dy, 0.12), (0.075, 0.075, 0.24), m["madeira_escura"])
    _caixa("Estrado", (x, y, 0.28), (1.21, 2.08, 0.20), m["madeira"])
    _caixa("Cabeceira", (x, -0.55, 0.62), (1.24, 0.08, 0.85), m["madeira"], 0.03)
    for i in range(8):
        _caixa("Friso de madeira", (x - 0.5 + i * 0.143, -0.596, 0.64), (0.029, 0.024, 0.72), m["madeira_escura"])
    _caixa("Colchão", (x, y, 0.44), (1.15, 2.0, 0.225), m["creme"], 0.055)
    _caixa("Colcha", (x, y - 0.26, 0.57), (1.16, 1.48, 0.09), m["verde"], 0.04)
    for k in range(9):
        _caixa("Costura da colcha", (x, y - 0.92 + k * 0.16, 0.617), (1.08, 0.009, 0.006), m["folha_luz"], 0.003)
    _caixa("Travesseiro", (x, y + 0.65, 0.60), (0.77, 0.40, 0.18), m["branco"], 0.073)
    _caixa("Almofada", (x + 0.11, y + 0.44, 0.63), (0.40, 0.26, 0.12), m["terracota"], 0.045)
    _caixa("Tapete", (-1.09, -2.12, 0.008), (0.54, 1.32, 0.018), m["terracota"], 0.011)
    for k in range(10):
        _caixa("Trama do tapete", (-1.09, -2.67 + k * 0.12, 0.018), (0.49, 0.012, 0.006), m["creme"], 0.003)


def _mesa(m):
    x, y = 1.96, -0.58
    _caixa("Tampo da mesa", (x, y, 0.76), (1.12, 0.61, 0.06), m["madeira"], 0.025)
    for dx in (-0.50, 0.50):
        for dy in (-0.24, 0.24):
            _caixa("Pé da mesa", (x + dx, y + dy, 0.36), (0.067, 0.067, 0.73), m["madeira_escura"])
    _caixa("Gaveta", (x, y - 0.04, 0.65), (1.04, 0.55, 0.15), m["madeira"])
    _caixa("Puxador", (x, y - 0.33, 0.65), (0.12, 0.04, 0.028), m["latão"])
    for i, cor in enumerate(("terracota", "verde", "azul")):
        material = m.get(cor, m["vidro"])
        _caixa("Livro", (x + 0.28, y, 0.81 + 0.041 * i), (0.24 - 0.02 * i, 0.18, 0.037), material)
    _caixa("Caderno", (x - 0.24, y - 0.14, 0.815), (0.22, 0.15, 0.025), m["branco"])
    lapis = _cone("Lápis", (x - 0.25, y - 0.12, 0.833), 0.007, 0.007, 0.19, m["amarelo"], 8)
    lapis.rotation_euler.y = math.pi / 2
    _cone("Base do abajur", (x - 0.35, y + 0.13, 0.82), 0.09, 0.08, 0.04, m["terracota"])
    _cone("Haste do abajur", (x - 0.35, y + 0.13, 0.97), 0.016, 0.016, 0.28, m["latão"])
    _cone("Cúpula do abajur", (x - 0.35, y + 0.13, 1.13), 0.13, 0.09, 0.20, m["creme"])
    _caixa("Moldura", (x, -0.115, 1.85), (0.42, 0.055, 0.52), m["madeira_escura"])
    _caixa("Passe-partout", (x, -0.145, 1.85), (0.36, 0.007, 0.46), m["creme"])
    _caixa("Gravura geométrica", (x, -0.151, 1.85), (0.25, 0.004, 0.33), m["verde"])
    _caixa("Gravura terracota", (x + 0.034, -0.156, 1.89), (0.12, 0.004, 0.12), m["terracota"])


def _vaso(nome, x, y, escala, m, cor):
    _cone(f"{nome} vaso", (x, y, 0.13 * escala), 0.12 * escala, 0.18 * escala, 0.26 * escala, cor)
    _cone(f"{nome} substrato", (x, y, 0.257 * escala), 0.156 * escala, 0.156 * escala, 0.015 * escala, m["terra"])
    for i in range(9):
        a = i * math.tau / 9
        altura = (0.40 + (i % 4) * 0.055) * escala
        raio = (0.11 + (i % 3) * 0.035) * escala
        folha = _elipse(
            f"{nome} folhagem", (x + raio * math.cos(a), y + raio * math.sin(a), altura),
            (0.051 * escala, 0.105 * escala, 0.020 * escala), m["folha" if i % 3 else "folha_luz"],
        )
        folha.rotation_euler = (0.48 + i % 3 * 0.2, 0.0, a - math.pi / 2)


def _corredor(m):
    for i in range(3):
        _vaso("Planta da fachada", -2.13, 0.64 + i * 0.63, 0.95 - i * 0.17, m, m["terracota"])
    _vaso("Planta alta", 2.32, 0.68, 1.55, m, m["verde"])
    _vaso("Planta pequena", 2.24, 1.27, 0.78, m, m["terracota"])
    x, y = 1.59, 1.65
    _caixa("Caixa de ferramentas", (x, y, 0.105), (0.36, 0.24, 0.19), m["ferro"], 0.027)
    _caixa("Tampa da caixa", (x, y, 0.209), (0.37, 0.24, 0.043), m["amarelo"], 0.011)
    _caixa("Alça da caixa", (x, y, 0.243), (0.14, 0.063, 0.033), m["ferro"], 0.012)
    for dx in (-0.10, 0.10):
        _caixa("Fecho da caixa", (x + dx, y + 0.123, 0.184), (0.042, 0.015, 0.055), m["latão"])
    for i in range(5):
        _caixa("Grade lateral", (-2.60, 1.43 + i * 0.27, 1.48), (0.025, 0.024, 0.55), m["ferro"])
    _caixa("Travessão da grade", (-2.60, 1.97, 1.75), (0.036, 1.16, 0.039), m["ferro"])


def construir_cenario():
    """Cria o cenário sem alterar câmera, luzes ou parâmetros de render."""
    materiais = _materiais()
    parede = _paredes(materiais)
    quarto, corredor = _pisos(materiais)
    _janela(materiais)
    _cama(materiais)
    _mesa(materiais)
    _corredor(materiais)
    return {"parede": parede, "chao_quarto": quarto, "chao_corredor": corredor}
