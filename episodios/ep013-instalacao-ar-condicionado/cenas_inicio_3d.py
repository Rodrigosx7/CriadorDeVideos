"""Chegada, suportes e passagem do EP013, no cenário compartilhado."""

import math

import bpy
from mathutils import Matrix, Vector

from boneco_3d import piscar
from cena_comum_3d import (
    animar, cilindro, corte, movimento_camera, mundo, q, visivel,
)
from teste_visual import bloco, haste, maleta, material, nivel, personagem


CAMISA = (0.044, 0.26, 0.35)
LARANJA = (0.51, 0.13, 0.07)
PELE_MORADOR = (0.40, 0.22, 0.14)
FURO = Vector((0.16, 0.0, 2.092))


def grupo(nome, objetos=()):
    raiz = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(raiz)
    for objeto in objetos:
        objeto.parent = raiz
    return raiz


def novos(antes):
    return [obj for obj in bpy.context.scene.objects if obj not in antes]


def deslocar(obj, origem, destino, inicio, fim):
    animar(obj, "location", [(inicio, origem), (fim, destino)])


def mostrar(obj, frame):
    if frame > 1:
        visivel(obj, 1, False)
    visivel(obj, frame, True)


def retirar(obj, frame):
    visivel(obj, 1, True)
    visivel(obj, frame, False)


def mirar_mao(boneco, lado, instantes):
    ombro = boneco["ombro"][lado]
    cotovelo = boneco["cotovelo"][lado]
    ombro.rotation_mode = "QUATERNION"
    cotovelo.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    for frame, alvo in instantes:
        local = ombro.parent.matrix_world.inverted() @ Vector(alvo)
        ombro.rotation_quaternion = (local - ombro.location).to_track_quat("-Z", "Y")
        ombro.keyframe_insert(data_path="rotation_quaternion", frame=frame)


def escada(x=0.36, y=-0.40):
    metal = material("Escada de alumínio", (0.23, 0.26, 0.28), 0.56)
    for dy, z in ((0, 0.835), (-0.23, 0.60), (-0.41, 0.36), (-0.59, 0.14)):
        bloco("Degrau antiderrapante", (x, y + dy, z), (0.56, 0.25, 0.05), metal)
    for dx in (-0.265, 0.265):
        haste("Longarina da escada", [(x + dx, y - 0.75, 0.03),
              (x + dx, y - 0.03, 0.854)], 0.020, metal)
        haste("Apoio traseiro da escada", [(x + dx, y + 0.15, 0.03),
              (x + dx, y + 0.03, 0.854)], 0.019, metal)


def maleta_aberta(local, inicio):
    antes = set(bpy.context.scene.objects)
    maleta(local)
    caixa = grupo("Maleta e fechos", novos(antes))
    superior = [o for o in caixa.children if "Tampa" in o.name or "Alça" in o.name]
    x, y, z = local
    articulacao = grupo("Articulação da maleta")
    articulacao.location = (x, y + 0.11, z + 0.20)
    for obj in superior:
        obj.location -= articulacao.location
        obj.parent = articulacao
    animar(articulacao, "rotation_euler", [(inicio, (0, 0, 0)), (inicio + 17, (-1.18, 0, 0))])


def trecho_visivel(nome, pontos, raio, mat, inicio, fim):
    linha = haste(nome, pontos, raio, mat)
    animar(linha.data, "bevel_factor_end", [(1, 0.0), (inicio, 0.0), (fim, 1.0)])
    return linha


def furadeira(nome, local, serra=False):
    carcaça = material("Polímero da furadeira", (0.084, 0.34, 0.39))
    borracha = material("Empunhadura", (0.034, 0.048, 0.055))
    metal = material("Aço da broca", (0.36, 0.38, 0.40), 0.74)
    corpo = [
        bloco("Motor da furadeira", (0, -0.17, 0), (0.117, 0.21, 0.121), carcaça),
        bloco("Punho emborrachado", (0, -0.22, -0.10), (0.063, 0.085, 0.17), borracha, 0.012),
        bloco("Bateria da furadeira", (0, -0.24, -0.178), (0.106, 0.117, 0.054), carcaça),
        cilindro("Mandril", (0, -0.088, 0), (0, -0.038, 0), 0.036, borracha, 18),
        cilindro("Broca piloto" if serra else "Broca para alvenaria",
                 (0, -0.041, 0), (0, 0.058, 0), 0.0055, metal, 16),
    ]
    if serra:
        corpo.append(cilindro("Copo da serra", (0, -0.043, 0), (0, -0.003, 0), 0.0325, metal, 32))
        for i in range(12):
            tir = i * math.tau / 12
            corpo.append(bloco("Dente da serra-copo", (0.03 * math.cos(tir), 0, 0.03 * math.sin(tir)),
                               (0.008, 0.010, 0.008), metal, 0.001))
    raiz = grupo(nome, corpo)
    raiz.location = local
    return raiz


def cena_s1(tempo):
    cena, _, aparelho = mundo(interna=True, montado=False)
    retirar(aparelho["placa"], 1)
    retirar(aparelho["condensadora"], 1)
    retirar(aparelho["suporte_externo"], 1)
    n = tempo["n"]
    chegada = q(tempo, "chega", 0.16)
    decide = q(tempo, "decide", 0.40)
    medicao = q(tempo, "mede", 0.55)
    exterior = q(tempo, "fora", 0.75)
    tecnico = personagem("Refrigerista no quarto", (0.40, -1.48, 0), (-0.3, 0), CAMISA, "neutro")
    morador = personagem("Morador", (-0.65, -1.03, 0), (-0.3, 0), LARANJA, "queixo", "pensativo", PELE_MORADOR)
    deslocar(tecnico["raiz"], (0.40, -1.48, 0), (0.41, -0.68, 0), chegada - 12, decide - 8)
    for j in range(6):
        f = chegada - 9 + j * 12
        animar(tecnico["raiz"], "delta_location", [(f, (0, 0, 0)), (f + 6, (0, 0, .035)), (f + 12, (0, 0, 0))])
    piscar(tecnico, decide + 19)
    piscar(morador, chegada + 13)
    cena.frame_set(decide)
    mirar_mao(tecnico, "D", [(decide, (-.15, -.16, 1.84)), (medicao, (.13, -.12, 1.65))])
    maleta_aberta((0.98, -0.89, 0.02), decide)
    amarelo = material("Fita amarela da trena", (0.90, 0.64, 0.055))
    preto = material("Traços da trena", (0.035, 0.058, 0.064))
    bloco_trena = bloco("Carretel da trena", (-0.41, -0.22, 2.106), (.105, .075, .092), amarelo, .02)
    mostrar(bloco_trena, medicao)
    trecho_visivel("Trena entre local da unidade e passagem", [(-0.42, -.174, 2.11), (.17, -.174, 2.11)],
                   .012, amarelo, medicao, medicao + 27)
    for j in range(12):
        risco = bloco("Traço da trena", (-.385 + j*.046, -.188, 2.11), (.002, .004, .014), preto, .0005)
        mostrar(risco, medicao + 3 + 2*j)
    for x, z in [(-.58, 2.27), (-.30, 2.27), (-.01, 2.27), (.16, 2.092)]:
        marca = cilindro("Marca de lápis", (x, -.081, z), (x, -.091, z), .017, preto, 12)
        mostrar(marca, decide + 12)
    lado_fora = personagem("Refrigerista no corredor", (0.89, 0.92, 0), (.22, .12), CAMISA,
                           "aponta", "pensativo")
    piscar(lado_fora, exterior + 16)
    claro = material("Trajeto de ar livre", (0.18, 0.74, 0.72))
    for j in range(3):
        x = -0.09 + j*.19
        trecho_visivel("Sentido do ar", [(x, .33, 1.07), (x, .92, 1.07), (x, 1.38, 1.07)],
                       .0115, claro, exterior + 20 + j*5, exterior + 46 + j*5)
    c = corte(cena, 1, (0.08, -3.93, 2.06), (-.10, -.70, 1.43), 26)
    movimento_camera(c, decide - 1, (-.30, -3.64, 2.01), (0.0, -.61, 1.50))
    c = corte(cena, decide, (.82, -2.90, 2.32), (-.09, -.49, 1.64), 31)
    movimento_camera(c, medicao - 1, (.82, -2.43, 2.30), (-.23, -.26, 1.75))
    corte(cena, medicao, (.31, -1.57, 2.44), (-.16, -.15, 2.11), 46)
    c = corte(cena, exterior, (1.77, 2.69, 2.44), (.36, .38, 1.36), 30)
    movimento_camera(c, n, (1.52, 2.62, 2.25), (.34, .40, 1.32))
    cena.frame_set(1)
    return cena


def cena_s2(tempo):
    cena, _, aparelho = mundo(interna=True, montado=False)
    n = tempo["n"]
    furos = q(tempo, "marca", .13)
    bolha = q(tempo, "bolha", .22)
    fura = q(tempo, "Fura", .30)
    buchas = q(tempo, "buchas", .36)
    aperto = q(tempo, "parafusa", .41)
    fora = q(tempo, "fora", .48)
    ajuda = q(tempo, "ajuda", .68)
    unidades = q(tempo, "apoia", .73)
    pes = q(tempo, "pés", .91)

    escada()
    tecnico = personagem("Refrigerista na escada", (.36, -.40, .86), (-.23, -.12), CAMISA,
                         "neutro", "pensativo")
    mirar_mao(tecnico, "D", [(1, (-.23, -.22, 2.12)), (furos, (-.01, -.20, 2.16)),
                            (fura, (-.30, -.24, 2.20)), (aperto, (-.32, -.19, 2.22))])
    piscar(tecnico, bolha + 5)
    placa = aparelho["placa"]
    deslocar(placa, (0, -.22, 0), (0, 0, 0), 1, furos - 4)
    prendedores = [o for o in placa.children if "Cabeça" in o.name or "Fenda" in o.name]
    for j, obj in enumerate(prendedores):
        mostrar(obj, aperto + (j // 3) * 4)

    antes = set(cena.objects)
    nivel((-.30, -.176, 2.40))
    pecas_nivel = novos(antes)
    pivot = grupo("Nível alinhado à placa")
    pivot.location = (-.30, -.171, 2.40)
    for objeto in pecas_nivel:
        objeto.location -= pivot.location
        objeto.parent = pivot
    bolha_obj = next(o for o in pecas_nivel if o.name.startswith("Bolha central"))
    centro_bolha = bolha_obj.location.copy()
    animar(bolha_obj, "location", [(furos, centro_bolha + Vector((-.019, 0, 0))),
                                    (bolha + 13, centro_bolha)])
    animar(pivot, "rotation_euler", [(furos, (0, .077, 0)), (bolha + 13, (0, 0, 0))])
    visivel(pivot, 1, False)
    visivel(pivot, furos, True)
    visivel(pivot, fura, False)

    laranja = material("Buchas de alvenaria", (.68, .19, .045))
    grafite = material("Marca do furo", (.125, .104, .092))
    for j, x in enumerate((-.59, -.30, -.01)):
        marca = cilindro("Ponto marcado", (x, -.075, 2.201), (x, -.093, 2.201), .013, grafite)
        mostrar(marca, furos + j * 8)
        bucha = cilindro("Bucha de fixação", (x, -.100, 2.201), (x, -.171, 2.201), .009, laranja, 20)
        insere = buchas + 3*j
        mostrar(bucha, insere)
        deslocar(bucha, bucha.location.copy(), bucha.location + Vector((0, .069, 0)), insere, insere + 9)
    broca = furadeira("Furadeira para as buchas", (-.30, -.26, 2.201))
    mostrar(broca, fura)
    visivel(broca, buchas, False)
    animar(broca, "location", [(fura, (-.30, -.249, 2.201)),
                               (fura + 11, (-.30, -.143, 2.201)),
                               (buchas - 1, (-.30, -.247, 2.201))])

    suporte = aparelho["suporte_externo"]
    montagens = ([], [])
    chumbadores, pes_externos, calcos = [], [], []
    for obj in list(suporte.children):
        x = obj.location.x
        grupo_lado = 0 if x < .20 else 1
        if "chumbador" in obj.name.lower():
            chumbadores.append(obj)
        elif "Parafuso vertical" in obj.name:
            pes_externos.append(obj)
        elif "Calço" in obj.name:
            calcos.append(obj)
        else:
            montagens[grupo_lado].append(obj)
    for j, membros in enumerate(montagens):
        ra = grupo("Cantoneira em montagem", membros)
        marca = fora + 5 + 12*j
        mostrar(ra, marca)
        deslocar(ra, (0, .29, .04), (0, 0, 0), marca, marca + 17)
    for j, obj in enumerate(chumbadores):
        comeca = fora + 21 + j*6
        mostra = obj.location.copy()
        mostrar(obj, comeca)
        deslocar(obj, mostra + Vector((0, .13, 0)), mostra, comeca, comeca + 13)
    for j, obj in enumerate(calcos):
        mostrar(obj, ajuda + 4*j)
    for j, obj in enumerate(pes_externos):
        inicia = pes + 2*j
        pos = obj.location.copy()
        mostrar(obj, inicia)
        deslocar(obj, pos + Vector((0, 0, .057)), pos, inicia, inicia + 12)
    condensadora = aparelho["condensadora"]
    mostrar(condensadora, ajuda)
    deslocar(condensadora, (0, .12, .43), (0, 0, 0), ajuda, unidades + 22)
    refrigerista = personagem("Refrigerista da montagem externa", (-.61, .78, 0),
                                (.16, .35), CAMISA, "neutro", "pensativo")
    ajudante = personagem("Ajudante", (.93, .78, 0), (.19, .35), (.31, .24, .05), "neutro")
    mostrar(ajudante["raiz"], ajuda)
    mirar_mao(refrigerista, "D", [(fora, (-.025, .191, .78)), (ajuda, (-.14, .74, 1.42)),
                                  (unidades + 16, (-.145, .69, 1.04)), (pes, (-.024, .61, .89))])
    mirar_mao(ajudante, "E", [(ajuda, (.59, .74, 1.42)), (unidades + 16, (.57, .69, 1.04)),
                              (pes, (.45, .62, .91))])
    maleta((.92, 1.43, .02))

    corte(cena, 1, (-.61, -2.46, 2.39), (-.18, -.23, 2.02), 34)
    corte(cena, furos, (-.49, -1.32, 2.48), (-.25, -.15, 2.25), 57)
    corte(cena, bolha, (-.33, -.88, 2.51), (-.30, -.174, 2.402), 74)
    corte(cena, fura, (-.64, -1.42, 2.47), (-.30, -.14, 2.22), 65)
    corte(cena, aperto, (-.90, -1.63, 2.49), (-.25, -.15, 2.24), 53)
    c = corte(cena, fora, (-.82, 2.00, 1.28), (.20, .33, .87), 34)
    movimento_camera(c, ajuda - 1, (-.55, 1.71, 1.19), (.17, .31, .82))
    corte(cena, ajuda, (1.17, 2.97, 1.61), (.15, .59, 1.05), 30)
    corte(cena, pes, (-.15, 1.44, 1.09), (.16, .60, .89), 56)
    cena.frame_set(1)
    return cena


def passagem_real(parede, mat):
    a = FURO + Vector((0, -.09, .011))
    b = FURO + Vector((0, .09, -.011))
    cortador = cilindro("Corte real da passagem", a, b, .0325, mat, 48)
    modificador = parede.modifiers.new("Passagem de 65 mm", "BOOLEAN")
    modificador.operation = "DIFFERENCE"
    modificador.object = cortador
    modificador.solver = "EXACT"
    bpy.ops.object.select_all(action="DESELECT")
    parede.select_set(True)
    bpy.context.view_layer.objects.active = parede
    bpy.ops.object.modifier_apply(modifier=modificador.name)
    cortador.hide_render = True
    parede.select_set(False)


def translucidez(parede, entrada, retorno):
    material_xraio = parede.data.materials[0].copy()
    parede.data.materials[0] = material_xraio
    material_xraio.surface_render_method = "DITHERED"
    alpha = material_xraio.node_tree.nodes.get("Principled BSDF").inputs["Alpha"]
    for f, valor in ((1, 1.0), (entrada-5, 1.0), (entrada+16, .16), (retorno-3, .16), (retorno+9, 1.0)):
        alpha.default_value = valor
        alpha.keyframe_insert("default_value", frame=max(1, f))


def cena_s3(tempo):
    cena, ambiente, aparelho = mundo(interna=True, montado=True)
    n = tempo["n"]
    abre = q(tempo, "abre", .19)
    medida = q(tempo, "sessenta", .23)
    passam = q(tempo, "passam", .40)
    pendura = q(tempo, "pendura", .71)
    afasta = q(tempo, "afastada", .91)

    escada(.66)
    tecnico = personagem("Refrigerista da passagem", (.66, -.43, .86), tuple(FURO), CAMISA,
                         "neutro", "pensativo")
    mirar_mao(tecnico, "D", [(1, (.17, -.37, 1.98)), (abre, (.17, -.37, 1.95)),
                            (medida, (.17, -.25, 1.96)), (pendura, (.025, -.39, 2.17)),
                            (afasta, (.025, -.34, 2.12))])
    piscar(tecnico, abre - 13)
    # Nos macros, o ator está fora do enquadramento. Retorna no plano de encaixe.
    visivel(tecnico["raiz"], 1, True)
    visivel(tecnico["raiz"], abre, False)
    visivel(tecnico["raiz"], pendura, True)

    parede = ambiente["parede"]
    tampa_mat = parede.data.materials[0]
    passagem_real(parede, tampa_mat)
    tampa = cilindro("Trecho intacto de alvenaria", FURO + Vector((0, -.078, .009)),
                      FURO + Vector((0, .078, -.009)), .0322, tampa_mat, 48)
    retirar(tampa, medida)
    translucidez(parede, passam, pendura)
    serra = furadeira("Furadeira com serra-copo de 65 mm", FURO + Vector((0, -.26, 0)), serra=True)
    serra.rotation_euler.x = -.12
    animar(serra, "location", [
        (1, FURO + Vector((0, -.30, .01))),
        (abre, FURO + Vector((0, -.27, .01))),
        (medida, FURO + Vector((0, -.09, .01))),
        (passam - 8, FURO + Vector((0, -.26, .035))),
    ])
    visivel(serra, passam - 5, False)

    for nome, cor, raio, off_x, off_z, palavra, fracao in [
        ("Linha fina de cobre", (.89, .39, .16), .0032, -.012, .012, "fino", .50),
        ("Linha grossa de cobre", (.62, .23, .09), .0048, 0, .005, "grosso", .53),
        ("Cabo de interligação", (.075, .14, .26), .0041, .011, .010, "cabo", .57),
        ("Mangueira de dreno", (.11, .61, .62), .0065, -.011, -.013, "mangueira", .65),
    ]:
        mat = material(nome, cor, .55 if "cobre" in nome else .04)
        pontos = [
            (-.12, -.23, 2.115 + off_z),
            (.08 + off_x, -.13, 2.106 + off_z),
            (.16 + off_x, 0, 2.092 + off_z),
            (.19 + off_x, .15, 2.069 + off_z),
            (.24 + off_x, .25, 1.982 + off_z),
            (.44 + off_x, .31, 1.744 + off_z),
        ]
        comeco = q(tempo, palavra, fracao)
        trecho_visivel(nome, pontos, raio, mat, comeco, min(pendura-2, comeco+24))

    evaporadora = aparelho["evaporadora"]
    mostrar(evaporadora, pendura)
    ajustar = min(afasta - 5, pendura + 35)
    eixo = Vector((-.30, -.143, 2.365))
    angulo = -.14
    base = eixo - Matrix.Rotation(angulo, 3, "X") @ eixo
    deslocar(evaporadora, (0, -.29, .135), (0, 0, 0), pendura, ajustar)
    animar(evaporadora, "location", [(ajustar, (0, 0, 0)), (afasta+17, base)])
    animar(evaporadora, "rotation_euler", [(ajustar, (0, 0, 0)), (afasta+17, (angulo, 0, 0))])

    c = corte(cena, 1, (.82, -2.91, 2.43), (.12, -.39, 1.93), 36)
    movimento_camera(c, abre - 1, (.71, -2.70, 2.41), (.11, -.32, 1.99))
    c = corte(cena, abre, (-.51, -1.19, 2.35), (.17, -.15, 2.09), 63)
    movimento_camera(c, passam-1, (-.46, -1.10, 2.33), (.165, -.12, 2.080))
    c = corte(cena, passam, (-.51, -1.16, 2.69), (.18, .06, 2.071), 53)
    movimento_camera(c, pendura-1, (-.43, -1.09, 2.71), (.20, .07, 2.043))
    c = corte(cena, pendura, (-.93, -2.29, 2.55), (-.24, -.18, 2.17), 40)
    movimento_camera(c, n, (-.80, -2.05, 2.43), (-.23, -.19, 2.17))
    cena.frame_set(1)
    return cena

