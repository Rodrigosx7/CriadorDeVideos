"""Ferramental procedural de climatização para o EP013."""

import math

import bpy
from mathutils import Vector


def _material(nome, cor, metal=0, rugosidade=.32, emissao=0):
    material = bpy.data.materials.get(nome)
    if material:
        return material
    material = bpy.data.materials.new(nome)
    material.diffuse_color = (*cor, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*cor, 1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rugosidade
    shader.inputs["Emission Color"].default_value = (*cor, 1)
    shader.inputs["Emission Strength"].default_value = emissao
    return material


def _raiz(nome, posicao, pai=None):
    objeto = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(objeto)
    objeto.parent = pai
    objeto.location = posicao
    return objeto


def _acabar(objeto, nome, pai, material, raio=0):
    objeto.name = nome
    objeto.parent = pai
    objeto.data.materials.append(material)
    if raio:
        chanfro = objeto.modifiers.new("Arestas arredondadas", "BEVEL")
        chanfro.width = raio
        chanfro.segments = 3
        objeto.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return objeto


def _caixa(nome, posicao, dimensoes, pai, material, raio=.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=posicao)
    objeto = bpy.context.object
    objeto.dimensions = dimensoes
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _acabar(objeto, nome, pai, material, raio)


def _cilindro(nome, posicao, raio, altura, pai, material, eixo="Z", vertices=48):
    angulos = {"X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0), "Z": (0, 0, 0)}
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=raio, depth=altura, location=posicao, rotation=angulos[eixo]
    )
    return _acabar(bpy.context.object, nome, pai, material, min(raio * .1, .003))


def _curva(nome, pontos, raio, pai, material, suave=True):
    curva = bpy.data.curves.new(nome, "CURVE")
    curva.dimensions = "3D"
    curva.resolution_u = 20
    curva.bevel_depth = raio
    curva.bevel_resolution = 4
    curva.use_fill_caps = True
    if suave:
        spline = curva.splines.new("BEZIER")
        spline.bezier_points.add(len(pontos) - 1)
        for ponto, coordenada in zip(spline.bezier_points, pontos):
            ponto.co = coordenada
            ponto.handle_left_type = "AUTO"
            ponto.handle_right_type = "AUTO"
    else:
        spline = curva.splines.new("POLY")
        spline.points.add(len(pontos) - 1)
        for ponto, coordenada in zip(spline.points, pontos):
            ponto.co = (*coordenada, 1)
    objeto = bpy.data.objects.new(nome, curva)
    bpy.context.collection.objects.link(objeto)
    return _acabar(objeto, nome, pai, material)


def _perfil_axial(nome, perfil, pai, material, faces_laterais=72, chanfro=.001):
    """Fecha um perfil tubular ao redor do eixo X mantendo o furo geométrico."""
    vertices = []
    for i in range(faces_laterais):
        t = math.tau * i / faces_laterais + math.pi / 6
        vertices.extend((x, raio * math.cos(t), raio * math.sin(t)) for x, raio in perfil)
    n = len(perfil)
    faces = []
    for setor in range(faces_laterais):
        atual = setor * n
        seguinte = ((setor + 1) % faces_laterais) * n
        for j in range(n):
            proximo = (j + 1) % n
            faces.append((atual + j, seguinte + j, seguinte + proximo, atual + proximo))
    malha = bpy.data.meshes.new(nome)
    malha.from_pydata(vertices, [], faces)
    malha.update()
    objeto = bpy.data.objects.new(nome, malha)
    bpy.context.collection.objects.link(objeto)
    return _acabar(objeto, nome, pai, material, chanfro)


def _porca_vazada(pai, material):
    intervalos = ((-.052, .068), (-.042, .079), (.042, .079), (.052, .068))
    n = 72
    vertices = []
    for camada, (x, raio) in enumerate((*intervalos, (.052, .052), (-.052, .044))):
        for i in range(n):
            angulo = math.tau * i / n + math.pi / 6
            if camada < len(intervalos):
                setor = math.tau / 6
                delta = (angulo - math.pi / 6) % setor - setor / 2
                raio_local = raio * math.cos(setor / 2) / math.cos(delta)
            else:
                raio_local = raio
            vertices.append((x, raio_local * math.cos(angulo), raio_local * math.sin(angulo)))
    faces = []
    for camada in range(6):
        atual = camada * n
        seguinte = ((camada + 1) % 6) * n
        for i in range(n):
            vizinho = (i + 1) % n
            faces.append((atual + i, atual + vizinho, seguinte + vizinho, seguinte + i))
    malha = bpy.data.meshes.new("Porca sextavada com furo circular")
    malha.from_pydata(vertices, [], faces)
    malha.update()
    objeto = bpy.data.objects.new("Porca sextavada vazada", malha)
    bpy.context.collection.objects.link(objeto)
    return _acabar(objeto, objeto.name, pai, material, .0008)


def construir_flange(centro):
    """Peças alinhadas no eixo X: tubo flangeado, porca e corpo com assento."""
    raiz = _raiz("Vista explodida · conexão flangeada", centro)
    cobre = _material("Ferramental · cobre acetinado", (.69, .245, .103), .58, .29)
    latao = _material("Ferramental · latão", (.59, .42, .166), .65, .34)
    usinado = _material("Ferramental · latão usinado", (.61, .46, .25), .65, .23)
    borracha = _material("Ferramental · isolamento", (.023, .030, .034), 0, .69)

    tubo = _raiz("Tubo e flange", (-.32, 0, 0), raiz)
    _perfil_axial(
        "Tubo de cobre e flange de 45 graus",
        [(-.18, .044), (.005, .044), (.040, .079), (.044, .074), (.011, .038), (-.18, .038)],
        tubo, cobre,
    )
    _perfil_axial(
        "Camisa de isolamento recuada",
        [(-.174, .064), (-.097, .064), (-.097, .045), (-.174, .045)],
        tubo, borracha,
    )

    porca = _raiz("Porca de união", (-.119, 0, 0), raiz)
    # A porca maior desliza sobre o tubo e prende a boca do flange ao assento.
    porca.scale = (1.15, 1.25, 1.25)
    _porca_vazada(porca, latao)
    for i in range(5):
        x = -.014 + i * .012
        _perfil_axial(
            f"Canal interno da porca {i + 1}",
            [(x, .050), (x + .003, .047), (x + .006, .051)],
            porca, usinado, chanfro=0,
        )

    assento = _raiz("Corpo de latão com assento", (.213, 0, 0), raiz)
    _perfil_axial(
        "Bocal cônico macho",
        [
            (-.150, .041), (-.122, .070), (-.105, .071), (.010, .071),
            (.016, .083), (.099, .083), (.108, .060), (.165, .060), (.184, .052),
            (.184, .035), (-.150, .035),
        ],
        assento,
        usinado,
    )
    for i in range(8):
        x = -.096 + i * .013
        _perfil_axial(
            f"Rosca externa {i + 1}",
            [(x, .070), (x + .003, .077), (x + .008, .077), (x + .010, .070)],
            assento, latao, chanfro=.0003
        )
    _perfil_axial(
        "Sextavado de apoio da chave",
        [(.025, .080), (.034, .098), (.086, .098), (.094, .081), (.094, .071), (.025, .071)],
        assento, latao, faces_laterais=6, chanfro=.002,
    )
    return {"raiz": raiz, "tubo": tubo, "porca": porca, "assento": assento}


def _escrita(nome, texto, posicao, tamanho, pai, material):
    curva = bpy.data.curves.new(nome, "FONT")
    curva.body = texto
    curva.align_x = "CENTER"
    curva.align_y = "CENTER"
    curva.size = tamanho
    objeto = bpy.data.objects.new(nome, curva)
    bpy.context.collection.objects.link(objeto)
    objeto.location = posicao
    objeto.rotation_euler = (math.pi / 2, 0, math.pi)
    return _acabar(objeto, nome, pai, material)


def construir_vacuo(origem, porta):
    """Origem no piso sob a bomba. A porta é a conexão no conjunto externo."""
    origem = Vector(origem)
    ponta = Vector(porta) - origem
    raiz = _raiz("Ferramental de vácuo", origem)
    bomba = _raiz("Bomba portátil de vácuo", (0, 0, 0), raiz)
    amarelo = _material("Ferramental · carcaça ocre", (.94, .58, .023), 0, .35)
    escuro = _material("Ferramental · ABS grafite", (.023, .032, .040), 0, .47)
    metal = _material("Ferramental · aço", (.41, .46, .48), .73, .33)
    latao = _material("Ferramental · latão", (.59, .42, .166), .65, .34)
    mangueira = _material("Ferramental · mangueira azul", (.05, .21, .53), 0, .40)
    visivel = _material("Ferramental · LCD aceso", (.61, .86, .84), 0, .40, .18)
    caractere = _material("Ferramental · texto LCD", (.014, .042, .036), 0, .54)
    claro = _material("Ferramental · impressão", (.69, .75, .76), 0, .44)
    oleo = _material("Ferramental · óleo âmbar", (.71, .38, .054), .06, .23)

    _caixa("Bandeja do chassi", (0, 0, .035), (.424, .211, .039), bomba, escuro, .012)
    for x in (-.165, .165):
        for y in (-.066, .066):
            _caixa("Pé antivibração", (x, y, .012), (.055, .043, .024), bomba, escuro, .008)
    _caixa("Corpo da bomba", (0, 0, .137), (.356, .190, .171), bomba, amarelo, .018)
    _caixa("Máscara dianteira", (-.015, .099, .14), (.293, .022, .148), bomba, escuro, .007)
    _caixa("Coluna de proteção lateral", (-.167, .084, .14), (.032, .051, .172), bomba, amarelo, .007)
    _caixa("Coluna de proteção lateral", (.147, .084, .14), (.032, .051, .172), bomba, amarelo, .007)
    _caixa("Tampa do motor", (-.065, 0, .229), (.195, .166, .027), bomba, escuro, .009)
    _caixa("Tampa da câmara de óleo", (.105, 0, .229), (.120, .166, .027), bomba, amarelo, .009)
    for x in (-.134, -.112, -.090, -.068, -.046):
        _caixa("Alívio de ventilação do motor", (x, .111, .147), (.011, .005, .057), bomba, metal, .001)
    for x in (-.13, .103):
        for z in (.093, .192):
            _cilindro("Parafuso da máscara", (x, .112, z), .004, .005, bomba, metal, "Y")
    _cilindro("Aro do visor de óleo", (.054, .113, .145), .023, .012, bomba, metal, "Y")
    _cilindro("Óleo no visor", (.054, .120, .145), .017, .004, bomba, oleo, "Y")
    _caixa("Traço de nível do óleo", (.054, .123, .145), (.020, .001, .003), bomba, claro, .0004)
    _caixa("Tecla liga-desliga", (.105, .112, .116), (.019, .006, .023), bomba, metal, .002)
    _escrita("Inscrição da bomba", "BOMBA DE VÁCUO", (-.008, .114, .075), .015, bomba, claro)
    _curva(
        "Alça rígida com cantos arredondados",
        [(-.140, .012, .234), (-.133, .012, .295), (-.102, .012, .315),
         (.027, .012, .315), (.057, .012, .293), (.065, .012, .236)],
        .015, bomba, escuro,
    )
    _cilindro("Tampa de abastecimento", (.122, -.047, .254), .020, .030, bomba, escuro, vertices=24)
    _cilindro("Entrada da bomba", (.124, .044, .258), .014, .043, bomba, latao, vertices=20)
    _cilindro("Adaptador sextavado", (.124, .044, .276), .017, .013, bomba, latao, vertices=6)

    uniao = Vector((.292, .066, .105))
    for eixo in ("X", "Z"):
        _cilindro("Corpo metálico do T de medição", uniao, .012, .067, raiz, latao, eixo, vertices=12)
    _cilindro("Saída para o vacuômetro", uniao + Vector((0, 0, .047)), .013, .032, raiz, latao, vertices=6)
    _curva(
        "Mangueira entre a bomba e a conexão T",
        [(.124, .044, .280), (.153, .077, .303), (.213, .091, .274),
         (.229, .086, .143), uniao + Vector((-.035, 0, 0))],
        .007, raiz, mangueira,
    )
    
    _curva(
        "Mangueira entre a porta de serviço e a conexão T",
        [uniao + Vector((.035, 0, 0)), (.40, .17, .11), (.39, .30, .19),
         (ponta.x + .22, ponta.y + .42, max(.14, ponta.z * .62)),
         (ponta.x + .15, ponta.y + .19, ponta.z - .046), (ponta.x + .055, ponta.y + .025, ponta.z), ponta],
        .007, raiz, mangueira,
    )
    adaptador = _cilindro("Terminal da porta de serviço", ponta, .011, .027, raiz, latao, vertices=6)
    tangente = Vector((.055, .025, 0))
    adaptador.rotation_euler = tangente.to_track_quat("Z", "Y").to_euler()

    medidor = _raiz("Vacuômetro digital", uniao + Vector((0, 0, .065)), raiz)
    _cilindro("Corpo roliço do vacuômetro", (0, 0, .072), .039, .145, medidor, escuro)
    _cilindro("Proteção superior amarela", (0, 0, .139), .041, .023, medidor, amarelo)
    _cilindro("Proteção inferior amarela", (0, 0, .009), .041, .021, medidor, amarelo)
    _caixa("Aro do visor do vacuômetro", (0, .034, .092), (.060, .017, .062), medidor, escuro, .007)
    _caixa("Visor do vacuômetro", (0, .044, .095), (.052, .008, .041), medidor, visivel, .003)
    leitura = _escrita("Leitura em mícrons", "480", (0, .050, .100), .025, medidor, caractere)
    _escrita("Unidade do vacuômetro", "MICRONS", (0, .050, .084), .007, medidor, caractere)
    for x in (-.011, .011):
        _cilindro("Tecla do vacuômetro", (x, .038, .050), .006, .005, medidor, amarelo, "Y")
    return {
        "raiz": raiz,
        "bomba": bomba,
        "visor": origem + uniao + Vector((0, .049, .161)),
        "leitura": leitura,
        "engate": Vector(porta),
    }
