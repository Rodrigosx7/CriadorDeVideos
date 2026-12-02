"""Unidades do split e suas fixações no mundo do episódio 013."""

import math
from functools import lru_cache

import bpy
from mathutils import Vector


PORTA_SERVICO = (0.615, 0.570, 1.070)


@lru_cache(maxsize=None)
def _material(nome, cor, metalico=0.0, rugosidade=0.36):
    material = bpy.data.materials.new(f"Split | {nome}")
    material.diffuse_color = (*cor, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*cor, 1)
    shader.inputs["Metallic"].default_value = metalico
    shader.inputs["Roughness"].default_value = rugosidade
    return material


def _grupo(nome):
    objeto = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(objeto)
    return objeto


def _aplicar(objeto, nome, material, grupo):
    objeto.name = nome
    objeto.data.materials.append(material)
    objeto.parent = grupo
    return objeto


def _bevel(objeto, raio):
    bordas = objeto.modifiers.new("Cantos arredondados", "BEVEL")
    bordas.width = raio
    bordas.segments = 3
    objeto.modifiers.new("Normais do acabamento", "WEIGHTED_NORMAL")


def _caixa(nome, centro, dim, material, grupo, raio=0.002):
    dx, dy, dz = (lado / 2 for lado in dim)
    vertices = [
        (-dx, -dy, -dz), (dx, -dy, -dz), (dx, dy, -dz), (-dx, dy, -dz),
        (-dx, -dy, dz), (dx, -dy, dz), (dx, dy, dz), (-dx, dy, dz),
    ]
    faces = [
        (3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4),
        (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    mesh = bpy.data.meshes.new(nome)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    objeto = bpy.data.objects.new(nome, mesh)
    bpy.context.collection.objects.link(objeto)
    objeto.location = centro
    objeto = _aplicar(objeto, nome, material, grupo)
    _bevel(objeto, raio)
    return objeto


def _cilindro(nome, a, b, raio, material, grupo, lados=32):
    a, b = Vector(a), Vector(b)
    eixo = b - a
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=lados, radius=raio, depth=eixo.length, location=(a + b) / 2
    )
    objeto = bpy.context.object
    objeto.rotation_euler = eixo.to_track_quat("Z", "Y").to_euler()
    return _aplicar(objeto, nome, material, grupo)


def _anel(nome, centro, raio, espessura, material, grupo):
    bpy.ops.mesh.primitive_torus_add(
        major_segments=80, minor_segments=8, major_radius=raio,
        minor_radius=espessura, location=centro, rotation=(math.pi / 2, 0, 0),
    )
    return _aplicar(bpy.context.object, nome, material, grupo)


def _barra(nome, a, b, largura, profundidade, material, grupo):
    a, b = Vector(a), Vector(b)
    eixo = b - a
    objeto = _caixa(nome, (a + b) / 2, (largura, profundidade, eixo.length), material, grupo)
    objeto.rotation_euler = eixo.to_track_quat("Z", "X").to_euler()
    return objeto


def _placa_interna():
    grupo = _grupo("Fixação da evaporadora")
    zincado = _material("chapa zincada", (0.46, 0.51, 0.52), 0.76)
    aco = _material("aço dos fixadores", (0.26, 0.29, 0.31), 0.81)
    _caixa("Travessa da placa", (-0.30, -0.130, 2.27), (0.749, 0.012, 0.055), zincado, grupo)
    for x in (-0.59, -0.30, -0.01):
        _caixa("Orelha estampada", (x, -0.130, 2.27), (0.086, 0.012, 0.205), zincado, grupo)
        _caixa("Gancho de encaixe", (x, -0.147, 2.368), (0.062, 0.033, 0.021), zincado, grupo)
        for z in (2.201, 2.324):
            _cilindro("Cabeça de fixação interna", (x, -0.138, z), (x, -0.150, z), 0.009, aco, grupo, 12)
            _caixa("Fenda Phillips horizontal", (x, -0.151, z), (0.011, 0.0012, 0.0023), zincado, grupo, 0.0005)
            _caixa("Fenda Phillips vertical", (x, -0.151, z), (0.0023, 0.0012, 0.011), zincado, grupo, 0.0005)
    return grupo


def _evaporadora():
    grupo = _grupo("Evaporadora")
    branco = _material("plástico branco acetinado", (0.91, 0.92, 0.89), 0.02, 0.28)
    frente = _material("painel branco", (0.95, 0.95, 0.92), 0.03, 0.25)
    escuro = _material("polímero interno", (0.036, 0.049, 0.053), 0, 0.51)
    grafite = _material("arremate cinza", (0.34, 0.39, 0.39), 0.12)
    led = _material("visor de operação", (0.11, 0.61, 0.46), 0.1, 0.25)
    _caixa("Carcaça traseira da evaporadora", (-0.30, -0.209, 2.251), (0.837, 0.159, 0.308), branco, grupo, 0.033)
    _caixa("Painel frontal liso", (-0.30, -0.286, 2.281), (0.825, 0.072, 0.226), frente, grupo, 0.028)
    _caixa("Boca escura da descarga", (-0.30, -0.285, 2.160), (0.775, 0.117, 0.061), escuro, grupo, 0.022)
    for n in range(11):
        x = -0.64 + n * 0.068
        _caixa("Defletor interno", (x, -0.307, 2.156), (0.0035, 0.072, 0.048), grafite, grupo, 0.001)
    aleta = _caixa("Aleta horizontal móvel", (-0.30, -0.318, 2.129), (0.754, 0.087, 0.009), branco, grupo, 0.004)
    aleta.rotation_euler.x = math.radians(24)
    for n in range(20):
        x = -0.662 + n * 0.038
        _caixa("Vão da entrada superior", (x, -0.202, 2.405), (0.021, 0.054, 0.0013), grafite, grupo, 0.0005)
    _caixa("Janela de operação", (0.018, -0.323, 2.236), (0.025, 0.003, 0.011), grafite, grupo, 0.003)
    _caixa("LED de operação", (0.018, -0.325, 2.236), (0.009, 0.002, 0.0025), led, grupo, 0.001)
    return grupo, aleta


def _suportes_externos():
    grupo = _grupo("Suportes de parede da condensadora")
    metal = _material("pintura eletrostática dos suportes", (0.28, 0.32, 0.33), 0.44, 0.40)
    aco = _material("aço dos fixadores", (0.26, 0.29, 0.31), 0.81)
    borracha = _material("calço de borracha", (0.028, 0.036, 0.037), 0, 0.66)
    for x in (-0.028, 0.428):
        _caixa("Cantoneira vertical", (x, 0.136, 0.715), (0.063, 0.030, 0.298), metal, grupo)
        _caixa("Braço horizontal da cantoneira", (x, 0.408, 0.830), (0.063, 0.571, 0.027), metal, grupo)
        _barra("Travessa diagonal da cantoneira", (x, 0.147, 0.597), (x, 0.611, 0.815), 0.036, 0.026, metal, grupo)
        for z in (0.621, 0.783):
            _cilindro("Cabeça do chumbador", (x, 0.149, z), (x, 0.167, z), 0.015, aco, grupo, 6)
        for y in (0.479, 0.623):
            _caixa("Calço antivibração", (x, y, 0.855), (0.062, 0.058, 0.027), borracha, grupo, 0.005)
            _cilindro("Parafuso vertical do pé", (x, y, 0.848), (x, y, 0.896), 0.0075, aco, grupo, 6)
    return grupo


def _ventoinha(centro_x, y, centro_z, gabinete):
    grupo = _grupo("Rotação da ventoinha")
    grupo.parent = gabinete
    grupo.location = (centro_x, y, centro_z)
    plastico = _material("pás de grafite", (0.093, 0.117, 0.121), 0.06, 0.31)
    _cilindro("Cubo da hélice", (0, -0.010, 0), (0, 0.013, 0), 0.039, plastico, grupo)
    for n in range(5):
        angulo = n * math.tau / 5
        perfil = [(0.025, 0), (0.054, -0.031), (0.136, -0.019), (0.166, 0.013), (0.139, 0.052), (0.077, 0.032)]
        vertices = [
            (r * math.cos(angulo) - t * math.sin(angulo), t * 0.25,
             r * math.sin(angulo) + t * math.cos(angulo))
            for r, t in perfil
        ]
        mesh = bpy.data.meshes.new("Pá axial")
        mesh.from_pydata(vertices, [], [tuple(range(len(vertices)))])
        mesh.update()
        objeto = bpy.data.objects.new("Pá axial", mesh)
        bpy.context.collection.objects.link(objeto)
        _aplicar(objeto, "Pá axial", plastico, grupo)
        espessura = objeto.modifiers.new("Espessura moldada", "SOLIDIFY")
        espessura.thickness = 0.004
        _bevel(objeto, 0.0015)
    return grupo


def _valvulas(gabinete):
    grupo = _grupo("Conjunto de válvulas de serviço")
    grupo.parent = gabinete
    latao = _material("latão escovado", (0.53, 0.31, 0.105), 0.72, 0.28)
    cobre = _material("cobre", (0.64, 0.23, 0.092), 0.72, 0.24)
    aco = _material("aço dos fixadores", (0.26, 0.29, 0.31), 0.81)
    _caixa("Placa de fixação das válvulas", (0.559, 0.566, 1.083), (0.014, 0.146, 0.167), aco, grupo)
    tampas = []
    for funcao, y, z, raio in (("gás", 0.570, 1.070, 0.013), ("líquido", 0.597, 1.128, 0.010)):
        _cilindro(f"Corpo da válvula de {funcao}", (0.563, y, z), (0.592, y, z), raio, latao, grupo, 6)
        _cilindro(f"Saída de cobre de {funcao}", (0.583, y, z + 0.002), (0.583, y, z - 0.044), raio * 0.55, cobre, grupo)
        _cilindro(f"Porca flare de {funcao}", (0.583, y, z - 0.025), (0.583, y, z - 0.011), raio, latao, grupo, 6)
        tampa = _cilindro(f"Tampa da haste de {funcao}", (0.582, y, z + 0.006), (0.582, y, z + 0.026), raio, latao, grupo, 6)
        tampas.append(tampa)
    porta = _cilindro("Porta roscada de serviço da linha de gás", (0.591, 0.570, 1.070), PORTA_SERVICO, 0.009, latao, grupo)
    for n in range(6):
        x = 0.596 + n * 0.0034
        _cilindro("Crista da rosca da porta de serviço", (x, 0.570, 1.070), (x + 0.0009, 0.570, 1.070), 0.0101, latao, grupo)
    return porta, tampas


def _condensadora():
    grupo = _grupo("Condensadora")
    branco = _material("gabinete metálico claro", (0.80, 0.83, 0.80), 0.24, 0.44)
    escuro = _material("interior da grade", (0.031, 0.045, 0.048), 0, 0.57)
    grade = _material("grade frontal", (0.49, 0.55, 0.53), 0.22, 0.45)
    _caixa("Gabinete da unidade externa", (0.20, 0.554, 1.130), (0.717, 0.218, 0.495), branco, grupo, 0.019)
    _caixa("Faixa frontal de serviço", (0.455, 0.671, 1.128), (0.181, 0.014, 0.445), branco, grupo, 0.012)
    for x in (-0.028, 0.428):
        _caixa("Pé dobrado", (x, 0.550, 0.880), (0.055, 0.214, 0.018), branco, grupo, 0.005)
    for n in range(9):
        z = 0.972 + n * 0.033
        _caixa("Veneziana lateral estampada", (0.555, 0.490, z), (0.008, 0.070, 0.008), grade, grupo, 0.003)
    x, z = 0.092, 1.133
    _cilindro("Fundo da abertura da ventoinha", (x, 0.666, z), (x, 0.670, z), 0.192, escuro, grupo, 96)
    rotor = _ventoinha(x, 0.681, z, grupo)
    for raio in (0.042, 0.064, 0.085, 0.107, 0.129, 0.151, 0.173, 0.193):
        _anel("Anel da grade frontal", (x, 0.694, z), raio, 0.0023, grade, grupo)
    for n in range(12):
        angulo = n * math.tau / 12
        ponta_x = math.cos(angulo)
        ponta_z = math.sin(angulo)
        _cilindro(
            "Raio da grade frontal", (x + 0.035 * ponta_x, 0.695, z + 0.035 * ponta_z),
            (x + 0.193 * ponta_x, 0.695, z + 0.193 * ponta_z), 0.0020, grade, grupo, 8,
        )
    _cilindro("Ponto central fixo da grade", (x, 0.691, z), (x, 0.701, z), 0.036, grade, grupo)
    porta, tampas = _valvulas(grupo)
    return grupo, rotor, porta, tampas


def construir_aparelho(montado=True):
    """Cria o split nas posições do cenário, retornando as peças animáveis."""
    placa = _placa_interna()
    evaporadora, aleta = _evaporadora() if montado else (None, None)
    suportes = _suportes_externos()
    condensadora, ventoinha, porta, tampas = _condensadora()
    return {
        "placa": placa,
        "evaporadora": evaporadora,
        "aleta": aleta,
        "condensadora": condensadora,
        "suporte_externo": suportes,
        "ventoinha": ventoinha,
        "porta_servico": porta,
        "tampas_valvulas": tampas,
    }
