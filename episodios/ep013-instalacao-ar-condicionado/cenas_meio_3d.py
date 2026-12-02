"""Planos de conexão, ligação elétrica, erro e teste do dreno do EP013."""
import math

import bpy
from mathutils import Vector

from boneco_3d import expressao, piscar, pose
from cena_comum_3d import animar, cilindro, corte, mundo, movimento_camera, q, visivel
from ferramental_3d import construir_flange
from teste_visual import banco_trabalho, bloco, haste, maleta, material, personagem

CAMISA = (0.044, 0.26, 0.35)
PAREDE = [
    (0.11, -0.29, 2.12),
    (0.15, -0.13, 2.08),
    (0.18, 0.13, 2.05),
    (0.26, 0.23, 2.03),
]
DRENO = [*PAREDE, (0.44, 0.23, 1.88), (0.79, 0.28, 1.57), (0.98, 0.35, 1.37)]
DRENO_ERRADO = [*PAREDE[:2], (0.36, -0.24, 1.99), (0.49, -0.22, 2.22), (0.76, -0.16, 1.92)]


def _colecao(nome, objetos):
    """Agrupa objetos preservando suas posições de criação."""
    grupo = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(grupo)
    for objeto in objetos:
        objeto.parent = grupo
    return grupo


def _entre(objeto, a, b):
    if a > 1:
        visivel(objeto, 1, False)
        visivel(objeto, a, True)
    if b > a:
        visivel(objeto, b, False)


def _gotas(nome, pontos, raio, mat, inicio, fim, quantidade=6):
    """Percorre o trajeto na ordem física, com uma gota atrás da outra."""
    pontos = [Vector(p) for p in pontos]
    distancias = [(b - a).length for a, b in zip(pontos, pontos[1:])]
    total = sum(distancias)
    atraso = max(2, (fim - inicio) // (quantidade + 6))
    duracao = max(10, fim - inicio - atraso * (quantidade - 1))
    for i in range(quantidade):
        t = inicio + i * atraso
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=raio, location=pontos[0])
        gota = bpy.context.object
        gota.name = f"{nome} {i + 1}"
        gota.data.materials.append(mat)
        for poligono in gota.data.polygons:
            poligono.use_smooth = True
        chaves = [(t, pontos[0])]
        percurso = 0.0
        for ponto, dist in zip(pontos[1:], distancias):
            percurso += dist
            chaves.append((t + round(duracao * percurso / total), ponto))
        animar(gota, "location", chaves)
        _entre(gota, t, t + duracao + 1)


def _cortador(centro, cabo, metal):
    x, y, z = centro
    aro = haste("Braço em C do cortador", [
        (x, y + .02, z + .09), (x, y - .07, z + .09), (x, y - .10, z + .02),
        (x, y - .09, z - .055), (x, y - .045, z - .075), (x, y + .025, z - .075),
    ], .018, metal)
    disco = cilindro("Disco cortante", (x - .012, y - .044, z + .045),
                     (x + .012, y - .044, z + .045), .026, metal, 24)
    manopla = cilindro("Parafuso e manopla", (x, y + .025, z + .09),
                      (x, y + .125, z + .09), .022, cabo, 16)
    return _colecao("Cortador de tubos", [aro, disco, manopla])


def _chave(nome, centro, comprimento, cabo, metal):
    x, y, z = centro
    garfo = haste(f"Boca {nome}", [
        (x, y + .054, z - .030), (x, y + .069, z + .010),
        (x, y + .028, z + .057), (x, y - .031, z + .057), (x, y - .063, z + .026),
    ], .014, metal)
    haste_chave = cilindro(nome, (x, y + .012, z + .056), (x, y + .015, z + comprimento), .014, metal, 16)
    pega = cilindro(f"Empunhadura {nome}", (x, y + .015, z + comprimento * .70),
                    (x, y + .015, z + comprimento), .023, cabo, 16)
    return _colecao(nome, [garfo, haste_chave, pega])


def cena_s4(tempo):
    cena, _, aparelho = mundo(interna=False)
    banco_trabalho()
    maleta((-.38, .94, .70))
    cobre = material("Cobre da preparação", (.70, .252, .11), .65)
    aco = material("Aço das ferramentas", (.41, .45, .50), .78)
    cabo = material("Empunhadura vermelha", (.54, .045, .018))
    pecas = construir_flange((.19, 1.02, 1.16))
    tecnico = personagem("Refrigerista da bancada", (1.15, 1.15, 0), (.21, 1.02), CAMISA, "aponta", "pensativo")
    piscar(tecnico, q(tempo, "evaporadora", .66))

    remover = q(tempo, "rebarbas", .14)
    colocar_porca = q(tempo, "porca", .22)
    abrir = q(tempo, "flangeador", .33)
    revelar = q(tempo, "cone", .41)
    apertar = q(tempo, "torquímetro", .72)
    vedar = q(tempo, "veda", .90)
    interno = q(tempo, "unidades", .5)
    tube_bruto = cilindro("Cobre reto antes de flangeamento", (-.29, 1.02, 1.16), (.02, 1.02, 1.16), .043, cobre)
    retalho = cilindro("Pedaço a cortar", (.02, 1.02, 1.16), (.13, 1.02, 1.16), .043, cobre)
    _entre(retalho, 1, revelar)
    _entre(tube_bruto, 1, revelar)
    _entre(pecas["raiz"], revelar, tempo["n"] + 1)

    cortador = _cortador((.02, 1.02, 1.16), cabo, aco)
    # Rotação em torno do próprio eixo do cano, sem órbita em torno da origem da cena.
    pivote = bpy.data.objects.new("Eixo do cortador", None)
    bpy.context.collection.objects.link(pivote)
    pivote.location = (.02, 1.02, 1.16)
    bpy.context.view_layer.update()
    cortador.parent = pivote
    cortador.matrix_parent_inverse = pivote.matrix_world.inverted()
    animar(pivote, "rotation_euler", [(1, (0, 0, 0)), (max(3, remover - 5), (math.tau * 1.3, 0, 0))])
    _entre(pivote, 1, remover)
    animar(retalho, "location", [(max(1, remover - 10), retalho.location.copy()),
                                (remover + 7, retalho.location + Vector((.09, .02, -.15)))])

    escareador = _colecao("Escareador", [
        cilindro("Ponta do escareador", (.018, 1.02, 1.16), (.117, 1.02, 1.16), .018, aco, 12),
        cilindro("Cabo do escareador", (.12, 1.02, 1.16), (.231, 1.02, 1.16), .032, cabo, 16),
    ])
    _entre(escareador, remover, colocar_porca)
    animar(escareador, "location", [(remover, (.065, 0, 0)), (remover + 8, (-.028, 0, 0)),
                                  (max(remover + 9, colocar_porca - 1), (.025, 0, 0))])

    porca_solteira = cilindro("Porca passa pelo cobre antes de flangeamento", (.05, 1.02, 1.16),
                              (.115, 1.02, 1.16), .068, aco, 6)
    _entre(porca_solteira, colocar_porca, abrir)
    animar(porca_solteira, "location", [(colocar_porca, porca_solteira.location.copy()),
                                      (max(colocar_porca + 1, abrir - 3), porca_solteira.location + Vector((-.12, 0, 0)))])
    placa = bloco("Mordente do flangeador", (-.074, 1.018, 1.155), (.065, .18, .12), aco, .008)
    parafuso = _colecao("Fuso do flangeador", [
        cilindro("Fuso", (.0, 1.02, 1.16), (.20, 1.02, 1.16), .019, aco, 20),
        cilindro("Manípulo transversal", (.18, .96, 1.16), (.18, 1.08, 1.16), .013, cabo, 16),
    ])
    _entre(placa, abrir, revelar)
    _entre(parafuso, abrir, revelar)
    animar(parafuso, "location", [(abrir, (.045, 0, 0)), (max(abrir + 1, revelar - 2), (-.035, 0, 0))])
    animar(parafuso, "rotation_euler", [(abrir, (0, 0, 0)), (max(abrir + 1, revelar - 2), (math.tau, 0, 0))])

    animar(pecas["porca"], "location", [(revelar, (-.119, 0, 0)),
                                      (apertar, (-.089, 0, 0)), (vedar, (-.018, 0, 0))])
    animar(pecas["porca"], "rotation_euler", [(apertar, (0, 0, 0)), (vedar, (math.tau * .62, 0, 0))])
    animar(pecas["tubo"], "location", [(revelar, (-.32, 0, 0)), (apertar, (-.14, 0, 0)), (vedar, (.020, 0, 0))])
    fixa = _chave("Chave de apoio", (.38, 1.02, 1.16), .30, cabo, aco)
    torquimetro = _chave("Torquímetro", (.16, 1.02, 1.16), .47, cabo, aco)
    _entre(fixa, apertar, max(apertar + 1, vedar + 8))
    _entre(torquimetro, apertar, max(apertar + 1, vedar + 8))
    pivo_chave = bpy.data.objects.new("Eixo do torquímetro", None)
    bpy.context.collection.objects.link(pivo_chave)
    pivo_chave.location = (.16, 1.02, 1.16)
    bpy.context.view_layer.update()
    torquimetro.parent = pivo_chave
    torquimetro.matrix_parent_inverse = pivo_chave.matrix_world.inverted()
    animar(pivo_chave, "rotation_euler", [(apertar, (-.16, 0, 0)), (vedar, (.88, 0, 0))])

    cam = corte(cena, 1, (1.16, 2.92, 1.67), (.07, 1.02, 1.02), 43)
    movimento_camera(cam, max(2, remover - 1), (.97, 2.64, 1.59), (.07, 1.02, 1.05))
    corte(cena, remover, (.71, 2.39, 1.54), (.07, 1.02, 1.08), 53)
    corte(cena, revelar, (1.23, 2.94, 1.59), (.25, 1.04, 1.10), 38)
    corte(cena, apertar, (.61, 2.27, 1.42), (.25, 1.02, 1.05), 55)
    if interno > revelar and interno < apertar:
        segundo = construir_flange((.02, -.25, 2.01))
        segundo["raiz"].scale = (.27, .27, .27)
        segundo["tubo"].location.x = .018
        segundo["porca"].location.x = -.018
        corte(cena, interno, (.60, -1.46, 2.32), (.02, -.23, 1.98), 75)
    return cena


def _calha(caminho, mat, nome, raio=.026):
    return haste(nome, caminho, raio, mat)


def _caixa_eletrica():
    grafite = material("Quadro elétrico grafite", (.12, .14, .15))
    metal = material("Borne", (.69, .58, .42), .67)
    branco = material("Caixa isolante", (.76, .78, .76))
    bloco("Caixa de interligação", (.029, -.338, 2.123), (.255, .029, .14), grafite, .006)
    bloco("Bornes numerados", (.026, -.361, 2.117), (.224, .024, .067), branco, .006)
    for i in range(5):
        x = -.061 + .043 * i
        cilindro("Parafuso do borne", (x, -.385, 2.121), (x, -.361, 2.121), .010, metal, 12)
        bloco("Divisor do borne", (x + .019, -.381, 2.125), (.006, .019, .063), branco, .002)
    tampa = bloco("Tampa protetora dos bornes", (.028, -.405, 2.124), (.255, .025, .14), branco, .009)
    tampa.location.z += .17
    return tampa


def _preto_e_branco(cena, inicio, fim):
    """Desatura a imagem inteira do erro até o fim da rebobinagem."""
    compositor = bpy.data.node_groups.new("Erro do dreno em preto e branco", "CompositorNodeTree")
    compositor.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    entrada = compositor.nodes.new("CompositorNodeRLayers")
    cor = compositor.nodes.new("CompositorNodeHueSat")
    saida = compositor.nodes.new("NodeGroupOutput")
    compositor.links.new(entrada.outputs["Image"], cor.inputs["Image"])
    compositor.links.new(cor.outputs["Image"], saida.inputs["Image"])
    saturacao = cor.inputs["Saturation"]
    for frame, valor in ((1, 1.0), (max(1, inicio - 1), 1.0), (inicio, 0.0), (fim - 1, 0.0), (fim, 1.0)):
        saturacao.default_value = valor
        saturacao.keyframe_insert(data_path="default_value", frame=frame)
    cena.compositing_node_group = compositor


def _rebobinar(camera, inicio, fim):
    """Mostra o símbolo de retorno junto à margem do plano da gota."""
    mat = bpy.data.materials.new("Ícone luminoso de rebobinagem")
    mat.use_nodes = True
    nos = mat.node_tree.nodes
    shader = nos.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (.91, .93, .88, 1.0)
    shader.inputs["Emission Color"].default_value = (.91, .93, .88, 1.0)
    shader.inputs["Emission Strength"].default_value = .75
    malha = bpy.data.meshes.new("Duas setas para trás")
    pontos = []
    for x in (-.022, .006):
        pontos.extend(((x + .021, -.014, 0), (x + .021, .014, 0), (x - .006, 0, 0)))
    malha.from_pydata(pontos, [], [(0, 1, 2), (3, 4, 5)])
    malha.update()
    objeto = bpy.data.objects.new("Rebobinar", malha)
    bpy.context.collection.objects.link(objeto)
    objeto.parent = camera
    objeto.location = (-.071, .117, -.75)
    objeto.data.materials.append(mat)
    _entre(objeto, inicio, fim)
    animar(objeto, "location", [(inicio, (-.065, .117, -.75)),
                               (inicio + 5, (-.075, .117, -.75)),
                               (fim - 1, (-.087, .117, -.75))])


def cena_s5(tempo):
    cena, _, aparelho = mundo()
    tecnico = personagem("Refrigerista do dreno", (.81, -.68, 0), (.18, -.19), CAMISA, "aponta", "pensativo")
    morador = personagem("Morador diante do gotejamento", (-.77, -1.26, 0), (.48, -.28),
                         (.51, .13, .07), "neutro", "neutro", (.40, .22, .14))
    maleta((.97, -.60, 0))
    aqua = material("Água azul do dreno", (.010, .40, .82), .13)
    cinza = material("Mangueira em erro · cinza", (.36, .37, .38))
    azul = material("Dreno corrugado correto", (.12, .46, .56))
    cinza_escura = material("Bandeja de dreno", (.18, .22, .23))
    tampa = _caixa_eletrica()
    coloca_cabo = q(tempo, "conecta", .1)
    terra = q(tempo, "terra", .25)
    fecha = q(tempo, "fecha", .34)
    dreno = q(tempo, "mangueira", .44)
    erro = q(tempo, "subir", .59)
    pinga = q(tempo, "pingar", .68)
    volta = q(tempo, "Rebobina", .73)
    analogia = q(tempo, "quintal", .82)
    fim_reverse = min(volta + 18, analogia - 1)
    fim = tempo["n"]
    quadro = bloco("Disjuntor exclusivo desligado", (.65, -.108, 1.64), (.17, .071, .23), cinza_escura, .012)
    bloco("Alavanca embaixo · desligado", (.65, -.157, 1.599), (.086, .079, .039), cinza, .007)
    for i, (cor, nome) in enumerate([((.30, .21, .14), "Alimentação"), ((.61, .10, .08), "Interligação A"),
                                    ((.07, .23, .6), "Interligação B"), ((.14, .63, .24), "Terra")]):
        x = -.062 + i * .043
        fio = haste(nome, [(x, -.403, 2.11), (x, -.418, 2.073), (x+.025, -.424, 2.021)], .008, material(nome, cor))
        entra = terra if i == 3 else coloca_cabo + 3 * i
        animar(fio, "location", [(1, (0, 0, -.050)), (entra, (0, 0, -.05)), (entra + 12, (0, 0, 0))])
        _entre(fio, entra, fecha + 12)
    _entre(tampa, max(1, coloca_cabo), dreno)
    animar(tampa, "location", [(1, tampa.location.copy()), (fecha, tampa.location.copy()),
                               (fecha + 14, tampa.location - Vector((0, 0, .17)))])
    bandeja = bloco("Bandeja cinza da unidade interna", (-.08, -.29, 2.081), (.42, .13, .033), cinza_escura, .006)
    _entre(bandeja, dreno, fim + 1)
    mangueira_curta = _calha(DRENO[:2], azul, "Entrada encaixada na bandeja")
    _entre(mangueira_curta, dreno, erro)
    errado = _calha(DRENO_ERRADO, cinza, "Mangueira elevada, corte em preto e branco")
    _entre(errado, erro, fim_reverse)
    certo = _calha(DRENO, azul, "Dreno com caimento contínuo")
    _entre(certo, fim_reverse, fim + 1)
    _gotas("Gota que sobe e retorna", [DRENO_ERRADO[0], DRENO_ERRADO[2], (.43, -.24, 2.15),
            DRENO_ERRADO[2], (.36, -.27, 1.86)], .018, aqua, max(erro, pinga - 10), max(pinga + 8, volta), 2)
    _gotas("Gotas rebobinadas", [(.36, -.27, 1.86), DRENO_ERRADO[2], DRENO_ERRADO[0]], .014, aqua,
           volta, fim_reverse - 1, 1)
    expressao(morador, "surpreso", pinga + 3)
    pose(morador, "queixo", pinga + 4)
    expressao(morador, "feliz", fim_reverse + 1)
    _gotas("Fluxo no dreno corrigido", DRENO, .015, aqua, fim_reverse + 3, max(fim_reverse + 19, analogia), 4)

    # Comparação simultânea das duas mangueiras do quintal, com o mesmo ponto de entrada.
    for caminho, nome, mat in [
        ([(-.25, 1.77, .64), (-.08, 1.78, .48), (.17, 1.77, .63), (.43, 1.78, .29)], "Mangueira alta do quintal", cinza),
        ([(-.25, 2.08, .64), (-.08, 2.08, .49), (.17, 2.08, .39), (.43, 2.08, .22)], "Mangueira com caimento no quintal", azul),
    ]:
        caminho_agua = caminho if mat == azul else caminho[:2]
        _calha(caminho, mat, nome, .031)
        _gotas(nome, caminho_agua, .019, aqua, analogia + 6, fim, 5)
    coluna = material("Poste da torneira", (.27, .31, .31))
    bloco("Poste de jardim", (-.36, 1.92, .34), (.12, .12, .68), coluna, .008)
    haste("Torneira de jardim", [(-.36, 1.92, .67), (-.25, 1.92, .67), (-.25, 1.92, .62)], .026, coluna)
    bloco("Alavanca da torneira", (-.32, 1.92, .698), (.11, .025, .015), coluna, .005)

    corte(cena, 1, (.36, -.81, 1.82), (.65, -.15, 1.59), 54)
    corte(cena, coloca_cabo, (.63, -1.40, 2.29), (.03, -.34, 2.063), 74)
    corte(cena, dreno, (1.23, -2.70, 2.42), (.28, -.25, 1.99), 46)
    cam_erro = corte(cena, erro, (.54, -2.12, 2.22), (.29, -.24, 1.90), 47)
    _preto_e_branco(cena, erro, fim_reverse)
    _rebobinar(cam_erro, volta, fim_reverse)
    corte(cena, fim_reverse, (1.38, 2.37, 2.34), (.53, .25, 1.72), 64)
    corte(cena, analogia, (1.26, 3.57, 1.77), (.12, 1.89, .38), 53)
    return cena


def _copo():
    fosco = material("Copo branco medidor", (.80, .86, .91))
    aro = material("Interior do copo", (.36, .52, .63))
    agua = material("Água no copo de teste", (.023, .37, .82))
    x, y, z = (-.04, -.63, 2.52)
    aneis = [(z + .01, .057), (z + .10, .075)]
    vertices = [
        (x + raio * math.cos(i * math.tau / 32), y + raio * math.sin(i * math.tau / 32), altura)
        for altura, raio in aneis for i in range(32)
    ]
    faces = [(i, (i+1) % 32, 32+(i+1) % 32, 32+i) for i in range(32)]
    mesh = bpy.data.meshes.new("Copo aberto")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    objeto = bpy.data.objects.new("Copo aberto para teste", mesh)
    bpy.context.collection.objects.link(objeto)
    mesh.materials.append(fosco)
    mesh.materials.append(aro)
    espessura = objeto.modifiers.new("Parede fina do copo", "SOLIDIFY")
    espessura.thickness = .004
    espessura.material_offset = 1
    fundo = cilindro("Base do copo", (x, y, z), (x, y, z + .016), .057, fosco, 32)
    nivel = cilindro("Água azul no copo", (x, y, z + .022), (x, y, z + .073), .061, agua, 32)
    grupo = _colecao("Copo de água para ensaio de drenagem", [objeto, fundo, nivel])
    grupo.location = (x, y, z)
    grupo.rotation_euler.x = 0
    bpy.context.view_layer.update()
    for obj in grupo.children:
        obj.matrix_parent_inverse = grupo.matrix_world.inverted()
    return grupo


def cena_s6(tempo):
    cena, _, aparelho = mundo()
    tecnico = personagem("Refrigerista do teste", (.93, -.75, .56), (-.20, -.22), CAMISA, "aponta", "pensativo")
    maleta((1.26, -.48, 0))
    agua = material("Água do teste de drenagem", (.012, .42, .86), .1)
    cinza = material("Vedante silicone", (.74, .75, .73))
    azul = material("Mangueira de dreno", (.16, .42, .54))
    escuro = material("Selos de acabamento", (.23, .27, .26))
    metal = material("Parafuso da base", (.56, .61, .64), .76)
    cobre = material("Conexões à espera do teste de estanqueidade", (.65, .22, .09), .68)
    vedar = q(tempo, "veda", .09)
    encaixar = q(tempo, "encaixa", .19)
    parafusar = q(tempo, "parafusos", .29)
    copo = q(tempo, "copo", .48)
    verte = q(tempo, "água", .52)
    flui = q(tempo, "cai", .65)
    sai = q(tempo, "fora", .90)
    fim = tempo["n"]
    bloco("Banco de instalação · degrau superior", (.93, -.75, .53), (.57, .45, .06), escuro)
    bloco("Banco de instalação · degrau inferior", (.93, -.95, .24), (.54, .37, .06), escuro)
    for x in (.69, 1.17):
        bloco("Pé do banco", (x, -.76, .26), (.031, .31, .52), escuro, .009)

    veda = cilindro("Vedação do furo", (.18, -.152, 2.08), (.18, -.103, 2.08), .065, cinza, 30)
    animar(veda, "scale", [(1, (.05, .05, .05)), (vedar, (.08, .08, .08)), (vedar + 12, (1, 1, 1))])
    tubo = _calha(DRENO, azul, "Mangueira instalada, fundo do trajeto")
    _entre(tubo, max(1, encaixar), fim + 1)
    for x, z in [(.54, 1.14), (.60, 1.09)]:
        haste("Tubulação de cobre com união visível", [(.18, .15, 2.05), (.37, .27, 1.78),
              (x + .09, .47, 1.46), (x, .57, z)], .012, cobre)
    aparelho["evaporadora"].location.y = -.105
    animar(aparelho["evaporadora"], "location", [(1, (0, -.105, 0)), (encaixar, (0, -.105, 0)),
                                              (encaixar + 24, (0, 0, 0))])
    for i, x in enumerate((-.59, -.05)):
        p = cilindro("Parafuso da base final", (x, -.35, 2.106), (x, -.29, 2.106), .010, metal, 12)
        f = parafusar + i * 6
        animar(p, "location", [(1, p.location + Vector((0, -.07, 0))), (f, p.location + Vector((0, -.07, 0))),
                              (f + 11, p.location.copy())])
        animar(p, "rotation_euler", [(f, p.rotation_euler.copy()), (f + 11, (p.rotation_euler.x, p.rotation_euler.y + math.tau, p.rotation_euler.z))])
        _entre(p, f - 1, fim + 1)

    filtro_cor = material("Malha escura do filtro", (.22, .26, .24))
    filtro = bloco("Filtro removível do evaporador", (-.29, -.315, 2.423), (.69, .057, .019), filtro_cor, .004)
    animar(filtro, "location", [(1, filtro.location.copy()), (max(1, copo - 14), filtro.location.copy()),
                              (copo + 8, filtro.location + Vector((-.29, -.16, .084))),
                              (max(copo + 9, sai - 8), filtro.location + Vector((-.29, -.16, .084))),
                              (min(fim, sai + 6), filtro.location.copy())])
    recipiente = _copo()
    _entre(recipiente, copo, max(verte + 12, flui))
    animar(recipiente, "rotation_euler", [(copo, (0, 0, 0)), (verte, (-1.44, 0, 0)),
                                        (max(verte + 10, flui - 2), (-1.58, 0, 0))])
    _gotas("Água do copo para a bandeja", [(-.04, -.535, 2.52), (-.04, -.43, 2.43),
            (-.02, -.30, 2.31), (.09, -.28, 2.12)], .014, agua, verte + 1, max(verte + 17, flui), 5)
    _gotas("Água que atravessa o dreno ensaiado", [*DRENO, (.99, .35, 1.16), (1.00, .35, .93)],
           .030, agua, flui, max(flui + 21, fim), 6)
    expressao(tecnico, "feliz", min(fim, sai))

    corte(cena, 1, (.62, -2.64, 2.37), (.15, -.24, 1.98), 48)
    corte(cena, parafusar, (.14, -1.68, 2.21), (-.17, -.31, 2.074), 63)
    corte(cena, copo, (.29, -1.83, 2.90), (-.08, -.35, 2.32), 54)
    cam = corte(cena, flui, (1.60, 1.30, 2.60), (.34, .20, 1.89), 43)
    movimento_camera(cam, min(fim, sai - 1), (1.60, 1.64, 2.01), (.93, .33, 1.38))
    corte(cena, sai, (1.87, 1.86, 1.80), (.97, .35, 1.17), 54)
    return cena
