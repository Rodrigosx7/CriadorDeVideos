"""Estanqueidade, evacuação e partida do split do EP013."""
import math
import random

import bpy
from mathutils import Vector

from aparelho_3d import PORTA_SERVICO
from cena_comum_3d import animar, cilindro, corte, movimento_camera, mundo, q, visivel
from ferramental_3d import construir_vacuo
from teste_visual import abertura_valvulas, banco_trabalho, bloco, haste, maleta, material, personagem


CAMISA = (0.044, 0.26, 0.35)
MORADOR = (0.51, 0.13, 0.07)
GAS = Vector((0.583, 0.570, 1.045))


def _grupo(nome, local):
    obj = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(obj)
    obj.location = local
    bpy.context.view_layer.update()
    return obj


def _anexar(obj, grupo):
    bpy.context.view_layer.update()
    mat = obj.matrix_world.copy()
    obj.parent = grupo
    obj.matrix_world = mat


def _esfera(nome, local, raio, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=raio, location=local)
    obj = bpy.context.object
    obj.name = nome
    obj.data.materials.append(mat)
    for poligono in obj.data.polygons:
        poligono.use_smooth = True
    return obj


def _texto(nome, conteudo, pos, tamanho, mat, externo=True):
    curva = bpy.data.curves.new(nome, "FONT")
    curva.body = conteudo
    curva.align_x = "CENTER"
    curva.align_y = "CENTER"
    curva.size = tamanho
    curva.materials.append(mat)
    obj = bpy.data.objects.new(nome, curva)
    bpy.context.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (math.pi / 2, 0, math.pi if externo else 0)
    return obj


def _emissao(nome, cor, intensidade):
    mat = material(nome, cor)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Emission Color"].default_value = (*cor, 1)
    shader.inputs["Emission Strength"].default_value = intensidade
    return mat


def _camera_animada(cena, quadro, final, de, para, alvo, lente):
    obj = corte(cena, quadro, de, alvo, lente)
    movimento_camera(obj, quadro, de, alvo)
    movimento_camera(obj, max(quadro + 1, final), para, alvo)
    return obj


def _nivel_bolhas():
    mat = material("Filme azul translúcido das bolhas", (0.17, 0.54, 0.74), .12)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Transmission Weight"].default_value = .32
    shader.inputs["Coat Weight"].default_value = .7
    shader.inputs["Roughness"].default_value = .16
    return mat


def _torneiras_teste():
    pos = Vector((0.98, 1.13, .27))
    verde = material("Cilindro industrial cinza-esverdeado", (.12, .20, .19), .42)
    aco = material("Aço escovado do carrinho", (.36, .42, .46), .64)
    latao = material("Latão do regulador", (.63, .38, .14), .71)
    grafite = material("Borracha da mangueira", (.08, .18, .25))
    claro = material("Mostrador branco", (.78, .85, .78))
    escuro = material("Pneus e ponteiro", (.018, .037, .044))
    laranja = material("Ponteiro e volante", (.92, .23, .037))
    base = pos - Vector((0, 0, .16))
    topo = pos + Vector((0, 0, .44))
    bloco("Base do carrinho", (pos.x, pos.y, .085), (.35, .30, .045), aco)
    for dx in (-.16, .16):
        centro = pos + Vector((dx, -.012, -.20))
        cilindro("Roda do carrinho", centro - Vector((.027, 0, 0)), centro + Vector((.027, 0, 0)), .060, escuro)
    haste("Alça tubular do carrinho", [
        (pos.x - .125, pos.y - .105, .12), (pos.x - .125, pos.y - .105, .78),
        (pos.x + .125, pos.y - .105, .78), (pos.x + .125, pos.y - .105, .12),
    ], .016, aco)
    cilindro("Cilindro lacrado de nitrogênio", base, topo, .097, verde, 64)
    topo_curvo = _esfera("Ombro curvo do cilindro", topo, .097, verde)
    topo_curvo.scale.z = .56
    cilindro("Pescoço do cilindro", topo + Vector((0, 0, .03)), topo + Vector((0, 0, .092)), .032, latao)
    bloco("Cinta de imobilização do cilindro", (pos.x, pos.y+.086, .46), (.21, .034, .048), escuro)
    bloco("Cartela do cilindro", (pos.x, pos.y + .096, .51), (.15, .008, .105), claro)
    _texto("Identificação Nitrogênio", "N2", (pos.x, pos.y + .101, .51), .067, escuro)

    centro = Vector((pos.x - .025, pos.y + .03, .85))
    cilindro("Corpo do regulador", centro - Vector((.067, 0, 0)), centro + Vector((.068, 0, 0)), .043, latao)
    cilindro("Volante da válvula do cilindro", topo + Vector((0, 0, .115)), topo + Vector((0, 0, .133)), .043, laranja)
    ponteiros = []
    for dx in (-.078, .078):
        face = centro + Vector((dx, .064, .074))
        cilindro("Caixa circular do manômetro", face - Vector((0, .028, 0)), face, .061, escuro, 48)
        cilindro("Face clara do manômetro", face, face + Vector((0, .003, 0)), .050, claro, 48)
        for i in range(9):
            angulo = math.radians(24 + i * 18)
            marca = bloco("Traço do mostrador", (
                face.x + .043 * math.cos(angulo), face.y + .004,
                face.z + .043 * math.sin(angulo)
            ), (.007, .002, .002), escuro, .0004)
            marca.rotation_euler.y = -angulo
        eixo = _grupo("Eixo do ponteiro", face + Vector((0, .007, 0)))
        ponteiro = bloco("Ponteiro do manômetro", (face.x, face.y + .007, face.z + .017),
                         (.005, .002, .035), laranja, .001)
        _anexar(ponteiro, eixo)
        ponteiros.append(eixo)

    saida = centro + Vector((-.095, .025, -.018))
    porta = Vector(PORTA_SERVICO)
    trajeto = [
        saida, Vector((.73, 1.18, .69)), Vector((.64, 1.34, .64)),
        Vector((.58, 1.27, .78)), Vector((.64, .91, .93)), Vector((.69, .64, 1.02)), porta,
    ]
    haste("Mangueira da linha de teste", trajeto, .009, grafite)
    return centro, ponteiros, trajeto


def _movimento_gas(trajeto, ini, fim, mat, nome, quantia=9, tamanho=.009):
    for i in range(quantia):
        primeira = ini + i * max(2, (fim - ini) // (quantia * 3))
        ultima = primeira + max(12, (fim - ini) * 2 // 3)
        bola = _esfera(nome, trajeto[0], tamanho, mat)
        visivel(bola, 1, False)
        visivel(bola, primeira, True)
        visivel(bola, ultima, False)
        chaves = []
        for j, pos in enumerate(trajeto):
            frame = primeira + round((ultima - primeira - 1) * j / (len(trajeto) - 1))
            chaves.append((frame, pos))
        animar(bola, "location", chaves)


def _chave(pos, tamanho, mat):
    x, y, z = pos
    cabo = haste("Chave fixa em uso", [(x, y, z), (x + tamanho*.85, y + tamanho*.13, z + tamanho*.15)],
                 tamanho*.064, mat)
    arco = [(x + tamanho*.12*math.cos(math.radians(i)), y,
             z + tamanho*.12*math.sin(math.radians(i))) for i in range(38, 324, 12)]
    boca = haste("Boca aberta da chave", arco, tamanho*.045, mat)
    grupo = _grupo("Giro da chave na união", pos)
    _anexar(cabo, grupo)
    _anexar(boca, grupo)
    return grupo


def cena_s7(tempo):
    cena, _, aparelho = mundo(interna=False, montado=True)
    n = tempo["n"]
    inicio_pressao = q(tempo, "pressuriza", .16)
    inicio_bolhas = q(tempo, "bolhas", .35)
    ajuste = q(tempo, "corrige", .58)
    reteste = q(tempo, "repete", .69)
    fim = q(tempo, "retira", .88)

    maleta((-.40, .94, .0))
    tecnico = personagem("Refrigerista", (1.44, .62, 0), (0.54, .54, 1.09), CAMISA, "aponta", "pensativo")
    animar(tecnico["cabeca"], "rotation_euler", [
        (1, (.03, -.05, 0)), (inicio_bolhas, (-.06, -.07, .08)),
        (ajuste, (.03, .06, -.03)), (reteste, (0, 0, 0)),
    ])

    centro, ponteiros, trajeto = _torneiras_teste()
    for ponteiro, aumento in zip(ponteiros, (1.15, .78)):
        animar(ponteiro, "rotation_euler", [
            (1, (0, -1.0, 0)), (inicio_pressao, (0, -1.0, 0)),
            (inicio_bolhas - 6, (0, aumento, 0)), (ajuste - 13, (0, aumento, 0)),
            (ajuste - 3, (0, -1.0, 0)), (reteste, (0, -1.0, 0)),
            (min(reteste + 22, fim - 8), (0, aumento, 0)), (fim, (0, aumento, 0)),
            (min(n, fim + 13), (0, -1.0, 0)),
        ])
    claro = _emissao("Partículas claras de nitrogênio", (.22, .68, .88), 1.1)
    _movimento_gas(trajeto, inicio_pressao, inicio_bolhas - 3, claro, "Nitrogênio no ensaio")
    azul = _nivel_bolhas()
    filme = _esfera("Líquido detector sobre a rosca", GAS + Vector((.009, .012, -.003)), .018, azul)
    filme.scale = (1, 1, .28)
    visivel(filme, 1, False)
    visivel(filme, inicio_bolhas - 8, True)
    visivel(filme, ajuste - 10, False)
    sorte = random.Random(13)
    for i in range(15):
        cria = inicio_bolhas + i * 3
        queda = min(cria + sorte.randrange(18, 30), ajuste - 6)
        if queda <= cria:
            break
        pos = GAS + Vector((.007 + sorte.random()*.022, .018 + sorte.random()*.013, .003))
        bola = _esfera("Bolha da fuga localizada", pos, sorte.uniform(.004, .009), azul)
        visivel(bola, 1, False)
        visivel(bola, cria, True)
        visivel(bola, queda, False)
        animar(bola, "location", [(cria, pos), (queda, pos + Vector((.011, .023, .043)))])
        animar(bola, "scale", [(cria, (.28,)*3), (queda - 1, (1.23,)*3)])

    aco = material("Aço fosco da chave", (.32, .36, .39), .8)
    reparo = _chave(GAS + Vector((0, .007, 0)), .13, aco)
    visivel(reparo, 1, False)
    visivel(reparo, ajuste, True)
    visivel(reparo, reteste, False)
    animar(reparo, "rotation_euler", [(ajuste, (0, -.45, 0)), (reteste - 2, (0, .33, 0))])
    alvo = Vector((.64, .83, .97))
    _camera_animada(cena, 1, inicio_pressao, (1.83, 2.51, 1.50), (1.68, 2.46, 1.43), alvo, 41)
    corte(cena, inicio_pressao, (1.05, 1.61, 1.14), centro + Vector((0, .055, .055)), 58)
    corte(cena, inicio_bolhas, (.99, 1.19, 1.22), GAS + Vector((.013, .008, -.028)), 105)
    corte(cena, ajuste, (1.13, 1.26, 1.32), GAS + Vector((.028, .008, -.043)), 76)
    _camera_animada(cena, reteste, n, (1.63, 2.20, 1.35), (1.76, 2.30, 1.42), alvo, 47)
    return cena


def _trocar_leitura(obj, inicio, meio, final):
    textos = ("----", "1800", "790", "480")
    quadros = (1, inicio, meio, final)
    for i, (valor, frame) in enumerate(zip(textos, quadros)):
        leitura = obj if i == 0 else obj.copy()
        if i:
            leitura.animation_data_clear()
            leitura.data = obj.data.copy()
            bpy.context.collection.objects.link(leitura)
        leitura.data.body = valor
        visivel(leitura, 1, i == 0)
        visivel(leitura, frame, True)
        if i < len(quadros) - 1:
            visivel(leitura, quadros[i+1], False)


def _corte_cobre(origem):
    cobre = material("Cobre em corte longitudinal", (.64, .245, .096), .58)
    borda = material("Borda usinada do cobre", (.91, .51, .27), .61)
    origem = Vector(origem)
    extensao, raio = .63, .127
    pontos = []
    for x in (-extensao / 2, extensao / 2):
        for r in (raio, raio - .020):
            for i in range(25):
                angulo = math.pi * i / 24
                pontos.append(origem + Vector((x, -r * math.sin(angulo), r * math.cos(angulo))))
    faces = []
    for i in range(24):
        faces.extend(((i, 50+i, 51+i, i+1), (25+i, 26+i, 76+i, 75+i),
                      (i, i+1, 26+i, 25+i), (50+i, 75+i, 76+i, 51+i)))
    faces.extend(((0, 25, 75, 50), (24, 74, 99, 49)))
    mesh = bpy.data.meshes.new("Meia casca longitudinal do tubo")
    mesh.from_pydata(pontos, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("Linha de cobre em corte ilustrativo", mesh)
    bpy.context.collection.objects.link(obj)
    mesh.materials.append(cobre)
    mesh.materials.append(borda)
    for face in mesh.polygons:
        face.material_index = 0 if face.index < 96 and face.index % 4 < 2 else 1
        face.use_smooth = face.index < 96 and face.index % 4 < 2
    return obj


def cena_s8(tempo):
    cena, _, aparelho = mundo(interna=False, montado=True)
    n = tempo["n"]
    partida = q(tempo, "bomba", .25)
    corte_tubo = q(tempo, "pressão", .40)
    evapora = q(tempo, "evapora", .54)
    leitura = q(tempo, "vacuômetro", .81)

    banco_trabalho()
    maleta((-.31, .97, .7))
    tecnico = personagem("Refrigerista", (1.45, .67, 0), (.88, 1.0, 1.0), CAMISA, "queixo", "pensativo")
    animar(tecnico["cabeca"], "rotation_euler", [(1, (.04, 0, 0)), (partida, (.14, -.02, .04)),
                                               (leitura, (.12, -.08, .03))])
    ferramentas = construir_vacuo((.66, 1.0, .70), PORTA_SERVICO)
    _trocar_leitura(ferramentas["leitura"], partida, evapora, leitura - 1)

    origem = Vector((.48, 1.04, 1.31))
    tubo = _corte_cobre(origem)
    visivel(tubo, 1, False)
    visivel(tubo, corte_tubo, True)
    visivel(tubo, leitura, False)
    vapor = _emissao("Vapor ilustrado em azul claro", (.41, .71, .84), 1.0)
    agua = material("Umidade líquida em azul", (.022, .24, .69), .25)
    rng = random.Random(31)
    for i in range(7):
        pos = origem + Vector((-.24 + i * .069, -.023, rng.uniform(-.048, .072)))
        gota = _esfera("Gotícula residual", pos, rng.uniform(.012, .022), agua)
        visivel(gota, 1, False)
        visivel(gota, corte_tubo, True)
        ini = evapora + i * 2
        fim = min(leitura - 2, ini + 10)
        animar(gota, "scale", [(corte_tubo, (1,)*3), (ini, (1,)*3), (fim, (.03,)*3)])
        visivel(gota, fim, False)
    _movimento_gas([origem + Vector((dx, -.038, .024)) for dx in (-.28, -.12, .08, .24, .40)],
                   corte_tubo + 4, leitura - 2, vapor, "Ar e vapor em evacuação", 7, .018)

    _camera_animada(cena, 1, corte_tubo - 1, (2.24, 2.78, 1.68), (1.91, 2.48, 1.53), (.74, .87, .81), 49)
    _camera_animada(cena, corte_tubo, leitura - 1, (1.00, 2.45, 1.60), (.95, 2.40, 1.55), (.49, 1.04, 1.26), 38)
    visor = ferramentas["visor"]
    corte(cena, leitura, visor + Vector((.10, .54, .12)), visor + Vector((0, 0, -.025)), 62)
    return cena


def _isoladores(unioes, inicio):
    borracha = material("Isolamento fechado", (.034, .052, .063))
    for x, y, z in unioes:
        revestimento = cilindro("Capa de isolamento da união", (x, y, z - .09), (x, y, z - .02), .021, borracha)
        visivel(revestimento, 1, False)
        visivel(revestimento, inicio, True)


def _termometro(local, valor, mat, lcd, texto):
    x, y, z = local
    corpo = bloco("Termômetro digital", local, (.115, .045, .16), mat, .013)
    visor = bloco("Visor do termômetro", (x, y - .024, z + .022), (.086, .009, .056), lcd, .008)
    medida = _texto("Leitura do termômetro", valor, (x, y - .030, z + .023), .029, texto, externo=False)
    sonda = haste("Sonda do termômetro", [(x, y, z + .070), (x, y, z + .165)], .004, mat)
    grupo = _grupo("Conjunto termômetro e sonda", local)
    for obj in (corpo, visor, medida, sonda):
        _anexar(obj, grupo)
    return grupo


def cena_s9(tempo):
    cena, _, aparelho = mundo(interna=False, montado=True)
    n = tempo["n"]
    abre = q(tempo, "abre", .06)
    fluido = q(tempo, "refrigerante", .17)
    fuga = q(tempo, "fuga", .26)
    fechar = q(tempo, "isolamento", .33)
    liga = q(tempo, "Liga", .43)
    mede = q(tempo, "temperatura", .56)
    pronto = q(tempo, "Pronto", .68)
    comenta = q(tempo, "Comenta", .96)

    abertura_valvulas(aparelho)
    chave = bpy.data.objects.get("Chave Allen")
    if chave:
        eixo = _grupo("Rotação em câmera lenta da chave Allen", (.582, .597, 1.143))
        _anexar(chave, eixo)
        troca = abre + max(4, (fluido - abre) // 2)
        superior, inferior = (.582, .597, 1.143), (.582, .570, 1.085)
        animar(eixo, "location", [(1, superior), (troca - 4, superior),
                                  (troca - 2, (.62, .62, 1.15)), (troca + 3, inferior),
                                  (fluido - 1, inferior)])
        animar(eixo, "rotation_euler", [(1, (0, 0, -.65)), (abre, (0, 0, -.65)),
                                       (troca - 4, (0, 0, .82)), (troca + 3, (0, 0, -.65)),
                                       (fluido - 1, (0, 0, .82))])
        visivel(eixo, fluido, False)
    for i, tampa in enumerate(aparelho["tampas_valvulas"]):
        pos = tampa.location.copy()
        deslocada = pos + Vector((.023 + i*.008, .022, .036))
        animar(tampa, "location", [(1, pos), (abre, pos), (fluido-2, deslocada), (fuga, deslocada),
                                    (max(fuga+1, fechar-4), pos - Vector((.048+i*.01,.041,.034)))])
    unioes = [(.583, .570, 1.070), (.583, .597, 1.128)]
    _isoladores(unioes, fechar)
    for obj in bpy.data.objects:
        if obj.name.startswith("Haste de acionamento"):
            visivel(obj, fechar, False)
    azul = _emissao("Refrigerante ilustrado", (.21, .82, .61), 1.45)
    trajeto = [Vector(p) for p in ((.585, .571, 1.07), (.595, .578, .99), (.607, .607, .93),
                                  (.653, .68, .88), (.62, .55, .82))]
    _movimento_gas(trajeto, fluido, fuga - 2, azul, "Fluxo ilustrado do refrigerante", 9, .008)
    detector = material("Corpo do detector eletrônico", (.12, .16, .18))
    lcd_det = _emissao("Indicador do detector", (.23, .84, .42), .85)
    pos_det = (.76, .68, 1.00)
    deteccao = _grupo("Conjunto de detector de vazamento", pos_det)
    for obj in (
        bloco("Detector de vazamento", pos_det, (.071, .044, .128), detector, .009),
        _esfera("Indicador verde do detector", (.76, .707, 1.037), .010, lcd_det),
        haste("Sonda flexível do detector", [(.76,.68,1.06),(.75,.68,1.08),(.64,.61,1.07),(.60,.605,1.043)], .006, detector),
    ):
        _anexar(obj, deteccao)
    visivel(deteccao, 1, False)
    visivel(deteccao, fuga, True)
    visivel(deteccao, fechar, False)

    tecnico = personagem("Refrigerista", (.64, -.66, 0), (-.20, -.20, 2.09), CAMISA, "aponta", "feliz")
    morador = personagem("Morador", (-.84, -1.16, 0), (-.31, -.25, 2.15), MORADOR, "neutro",
                         "feliz", (.40, .22, .14))
    ombro = morador["ombro"]["D"]
    animar(ombro, "rotation_euler", [(liga, (0, -.16, 0)), (pronto, (-.59, -.25, .2)),
                                    (comenta, (-1.35, -.36, .24)), (n, (-.8, -.33, .05))])
    animar(morador["cabeca"], "rotation_euler", [(liga, (.06, 0, 0)), (pronto, (-.12,.04,.03)),
                                               (comenta, (0,-.12,0))])
    controle = material("Plástico do controle e dos termômetros", (.12, .19, .23))
    claro = material("LCD do termômetro", (.57,.77,.72))
    preto = material("Dígitos do termômetro", (.008,.014,.02))
    comando = bloco("Controle remoto do split", (.67, -.91, 1.02), (.052,.034,.106), controle)
    tecla = bloco("Tecla de ligar", (.67, -.932, 1.044), (.017,.007,.017), claro, .003)
    controle_raiz = _grupo("Controle remoto acionado", comando.location)
    _anexar(comando, controle_raiz)
    _anexar(tecla, controle_raiz)
    animar(controle_raiz, "rotation_euler", [(liga-5,(-.3,0,0)),(liga+6,(-.48,0,0)),(mede,(0,0,0))])
    visivel(controle_raiz, mede, False)

    aleta = aparelho.get("aleta")
    if aleta:
        animar(aleta, "rotation_euler", [(1,(0,0,0)),(liga,(0,0,0)),
                                         (liga+15,(math.radians(-24),0,0))])
    ventoinha = aparelho.get("ventoinha")
    if ventoinha:
        animar(ventoinha, "rotation_euler", [(1,(0,0,0)),(liga,(0,0,0)),
                                            (n,(0,math.tau * 25,0))])
    for local, valor in [((-.59,-.34,2.47),"26°"), ((.02,-.35,2.02),"15°")]:
        medidor = _termometro(local, valor, controle, claro, preto)
        visivel(medidor, 1, False)
        visivel(medidor, mede, True)
        visivel(medidor, pronto, False)

    vento = _emissao("Ar frio em cor ilustrativa", (.20,.66,.94), .6)
    for i in range(15):
        x = -.65 + (i % 5) * .14
        pt = Vector((x, -.29, 2.16))
        final = Vector((x - .08, -1.25, 1.76))
        bola = _esfera("Partícula do ar na saída", pt, .013, vento)
        visivel(bola, 1, False)
        for j in range(3):
            a = liga + 8 + i * 3 + j * 55
            b = min(a + 30,n)
            if b <= a:
                break
            visivel(bola, a, True)
            visivel(bola, b, False)
            animar(bola, "location", [(a, pt), (b, final)])

    _camera_animada(cena, 1, fluido-1, (1.10, 1.11, 1.29), (1.03, 1.05, 1.25), (.60,.59,1.076), 69)
    corte(cena, fluido, (1.23, 1.42, 1.14), (.60,.59,1.00), 54)
    corte(cena, fuga, (1.15, 1.13, 1.20), (.61,.60,1.02), 59)
    corte(cena, liga, (.53, -2.02, 1.79), (.13,-.40,1.79), 51)
    corte(cena, mede, (-.24, -1.93, 2.18), (-.29, -.24, 2.22), 39)
    _camera_animada(cena, pronto, n, (-.53,-3.65,2.07), (-.53,-3.74,2.08), (-.17,-.37,1.53), 26)
    return cena

