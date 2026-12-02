"""Alternador didático do EP014. O eixo de montagem é X, a câmera vê de −Y."""

import math

import bpy
from mathutils import Vector


EIXO = (0.04, 0.0, 0.34)
_EXPLOSAO = {
    "carcaca": (0.045, 0, 0),
    "rotor": (0.385, 0, 0),
    "estator": (0.70, 0, 0),
    "tampa": (0.87, 0, 0),
    "avr": (0.78, 0.02, 0.18),
    "escovas": (0.79, -0.035, 0.10),
    "chicote": (0.45, -0.23, 0.13),
}


def _material(nome, cor, metal=0.0, rugosidade=0.38, emissao=0.0, fundido=False):
    nome = f"EP014 Alternador | {nome}"
    material = bpy.data.materials.get(nome)
    if material is None:
        material = bpy.data.materials.new(nome)
        material.diffuse_color = (*cor, 1)
        material.use_nodes = True
        arvore = material.node_tree
        shader = arvore.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*cor, 1)
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = rugosidade
        shader.inputs["Emission Color"].default_value = (*cor, 1)
        shader.inputs["Emission Strength"].default_value = emissao
        if fundido:
            ruido = arvore.nodes.new("ShaderNodeTexNoise")
            ruido.inputs["Scale"].default_value = 220.0
            ruido.inputs["Detail"].default_value = 2.0
            relevo = arvore.nodes.new("ShaderNodeBump")
            relevo.inputs["Strength"].default_value = 0.18
            relevo.inputs["Distance"].default_value = 0.0003
            arvore.links.new(ruido.outputs["Fac"], relevo.inputs["Height"])
            arvore.links.new(relevo.outputs["Normal"], shader.inputs["Normal"])
    return material


def _objeto(nome, dados, grupo, material=None):
    objeto = bpy.data.objects.new(nome, dados)
    bpy.context.collection.objects.link(objeto)
    objeto.parent = grupo
    if material is not None:
        dados.materials.append(material)
    return objeto


def _grupo(nome, pai=None, local=(0, 0, 0)):
    objeto = _objeto(nome, None, pai)
    objeto.empty_display_size = 0.07
    objeto.location = local
    return objeto


def _malha(nome, vertices, faces, material, grupo, bevel=0.0):
    malha = bpy.data.meshes.new(nome)
    malha.from_pydata(vertices, [], faces)
    malha.update()
    objeto = _objeto(nome, malha, grupo, material)
    if bevel:
        modificador = objeto.modifiers.new("Arredondamento do metal", "BEVEL")
        modificador.width = bevel
        modificador.segments = 2
        objeto.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return objeto


def _caixa(nome, centro, dimensoes, material, grupo, bevel=0.0015):
    dx, dy, dz = [medida / 2 for medida in dimensoes]
    vertices = [(-dx, -dy, -dz), (dx, -dy, -dz), (dx, dy, -dz), (-dx, dy, -dz),
                (-dx, -dy, dz), (dx, -dy, dz), (dx, dy, dz), (-dx, dy, dz)]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    objeto = _malha(nome, vertices, faces, material, grupo, bevel)
    objeto.location = centro
    return objeto


def _duto(nome, linhas, raio, material, grupo, ciclico=False, suave=True):
    curva = bpy.data.curves.new(nome, "CURVE")
    curva.dimensions = "3D"
    curva.resolution_u = 12
    curva.bevel_depth = raio
    curva.bevel_resolution = 3
    curva.use_fill_caps = not ciclico
    for linha in linhas:
        spline = curva.splines.new("BEZIER" if suave else "POLY")
        if suave:
            spline.bezier_points.add(len(linha) - 1)
            for ponto, origem in zip(spline.bezier_points, linha):
                ponto.co = origem
                ponto.handle_left_type = ponto.handle_right_type = "AUTO"
        else:
            spline.points.add(len(linha) - 1)
            for ponto, origem in zip(spline.points, linha):
                ponto.co = (*origem, 1)
        spline.use_cyclic_u = ciclico
    return _objeto(nome, curva, grupo, material)


def _polar(x, raio, angulo):
    return x, raio * math.sin(angulo), raio * math.cos(angulo)


def _setores(nome, trechos, material, grupo, bevel=0.0):
    vertices = []
    faces = []
    for inicio, fim, segmentos, perfil in trechos:
        fechado = math.isclose(fim - inicio, math.tau)
        passos = segmentos if fechado else segmentos + 1
        offset = len(vertices)
        tamanho = len(perfil)
        for passo in range(passos):
            angulo = inicio + (fim - inicio) * passo / segmentos
            vertices.extend(_polar(x, r, angulo) for x, r in perfil)
        for passo in range(segmentos):
            a = offset + passo * tamanho
            b = offset + ((passo + 1) % passos) * tamanho
            for lado in range(tamanho):
                seguinte = (lado + 1) % tamanho
                faces.append((a + lado, b + lado, b + seguinte, a + seguinte))
        if not fechado:
            faces.append(tuple(offset + n for n in range(tamanho)))
            ultimo = offset + (passos - 1) * tamanho
            faces.append(tuple(ultimo + n for n in reversed(range(tamanho))))
    return _malha(nome, vertices, faces, material, grupo, bevel)


def _perfil(x0, x1, interno, externo):
    return [(x0, interno), (x1, interno), (x1, externo), (x0, externo)]


def _anel(nome, x0, x1, interno, externo, material, grupo, lados=72, bevel=0.001):
    return _setores(nome, [(0, math.tau, lados, _perfil(x0, x1, interno, externo))], material, grupo, bevel)


def _pino(nome, a, b, raio, material, grupo, lados=24):
    a, b = Vector(a), Vector(b)
    eixo = b - a
    eixo_x = eixo.to_track_quat("Z", "Y")
    vertices = []
    for ponto in (a, b):
        for n in range(lados):
            t = math.tau * n / lados
            vertices.append(ponto + eixo_x @ Vector((raio * math.cos(t), raio * math.sin(t), 0)))
    faces = [(n, (n + 1) % lados, lados + (n + 1) % lados, lados + n) for n in range(lados)]
    faces.extend((tuple(reversed(range(lados))), tuple(range(lados, 2 * lados))))
    return _malha(nome, vertices, faces, material, grupo, 0.0008)


def _carcaca(grupo, tampa, materiais):
    visiveis = []
    secoes = []
    aco, fundido, escuro = (materiais[n] for n in ("aco", "fundido", "escuro"))
    for lado, (inicio, fim) in enumerate(((0, math.pi), (math.pi, math.tau))):
        casquilho = [(.046, .208), (.399, .208), (.399, .217), (.388, .223),
                     (.060, .223), (.046, .218)]
        suporte = [(.388, .188), (.466, .179), (.491, .147), (.511, .149),
                   (.496, .184), (.449, .211), (.407, .228), (.388, .227)]
        parede = _setores("Camisa cilíndrica de aço estampado", [(inicio, fim, 40, casquilho)], fundido, grupo, 0.002)
        perfil_rim = [(.492, .145), (.498, .135), (.523, .131), (.535, .139), (.529, .155), (.506, .161)]
        aro = _setores("Aro estampado da tampa traseira", [(inicio, fim, 40, perfil_rim)], escuro, tampa, 0.002)
        nervuras = []
        aletas = []
        parafusos = []
        for n in range(12):
            ang = inicio + (fim - inicio) * (n + 0.5) / 12
            nervuras.append((ang - 0.035, ang + 0.035, 3, suporte))
            perfil = _perfil(.093, .359, .220, .229 if n % 3 == 1 else .226)
            aletas.append((ang - 0.030, ang + 0.030, 2, perfil))
            if n % 3 == 1:
                parafusos.append(_pino("Parafuso da tampa ventilada", _polar(.502, .147, ang),
                                       _polar(.540, .147, ang), .0090, aco, tampa, 6))
        respiradouros = _setores("Nervuras e aberturas radiais de ventilação", nervuras, fundido, tampa, 0.0025)
        relevos = _setores("Relevos estampados da camisa", aletas, fundido, grupo, 0.001)
        ressaltos = _setores("Abas de fixação da camisa", [
            (inicio, fim, 40, _perfil(.043, .060, .197, .229)),
            (inicio, fim, 40, _perfil(.376, .397, .199, .228)),
        ], fundido, grupo, 0.0018)
        if lado == 1:
            visiveis.extend((parede, aro, respiradouros, relevos, ressaltos, *parafusos))
        else:
            for t in (inicio, fim):
                secoes.extend((
                    _setores("Borda usinada do corte da camisa", [(t, t + .018, 2, casquilho)], aco, grupo),
                    _setores("Borda seccionada do aro da tampa", [(t, t + .018, 2, perfil_rim)], aco, tampa),
                ))
    area_tela = []
    for n in range(27):
        a = math.tau * n / 27
        area_tela.append((a - .050, a + .050, 3, [(.507, .052), (.525, .052), (.531, .128), (.515, .141)]))
    visiveis.append(_setores("Grade radial da tampa traseira", area_tela, escuro, tampa, .002))
    visiveis.append(_anel("Anel estrutural traseiro", .511, .538, .039, .070, fundido, tampa, bevel=.002))
    _anel("Alojamento traseiro do rolamento", .480, .508, .024, .057, fundido, tampa)
    _anel("Pista exterior do rolamento selado", .479, .499, .019, .037, aco, tampa)
    _anel("Vedação preta do rolamento", .499, .501, .019, .035, escuro, tampa)
    vedacao = _caixa("Passa-fios de borracha", (.381, -.172, .146), (.036, .030, .016), escuro, grupo, .005)
    vedacao.rotation_euler.x = .84
    visiveis.append(vedacao)
    for y in (-.125, .125):
        _caixa("Sapata fundida do alternador", (.226, y, -.227), (.124, .066, .025), fundido, grupo, .004)
        _caixa("Coxim de borracha do alternador", (.226, y, -.252), (.097, .064, .029), escuro, grupo, .007)
        _pino("Prisioneiro do coxim", (.226, y, -.230), (.226, y, -.209), .013, aco, grupo, 6)
    return visiveis, secoes


def _estator(grupo, materiais):
    aco, lamina, cobre = (materiais[n] for n in ("aco", "lamina", "cobre"))
    dianteiros = []
    for metade, (inicio, fim) in enumerate(((0, math.pi), (math.pi, math.tau))):
        pilha = []
        for n in range(42):
            x = .104 + n * .00575
            pilha.append((inicio, fim, 34, _perfil(x, x + .00545, .192, .208)))
        nucleo = _setores("Chapas empilhadas do estator", pilha, lamina, grupo, .0002)
        colares = _setores("Anéis de pressão do estator", [
            (inicio, fim, 34, _perfil(.095, .103, .189, .208)),
            (inicio, fim, 34, _perfil(.346, .355, .189, .208)),
        ], aco, grupo, .0008)
        dentes = []
        fendas = []
        voltas = []
        cordoes = []
        for n in range(12):
            theta = inicio + (fim - inicio) * (n + 0.5) / 12
            dentes.append((theta - .054, theta + .054, 3, _perfil(.105, .346, .165, .194)))
            fendas.append((theta - .108, theta + .108, 4, _perfil(.108, .343, .185, .192)))
            if n % 2:
                continue
            for fio in range(12):
                r = .174 + (fio // 4) * .0031
                d = .056 + (fio % 4) * .013
                avancar = (fio % 4) * .003
                voltas.append([_polar(x, raio, theta + da) for x, raio, da in (
                    (.102, r, -d), (.348, r, -d), (.370 + avancar, r + .007, -d * .70),
                    (.378 + avancar, r + .011, 0), (.370 + avancar, r + .007, d * .70),
                    (.348, r, d), (.102, r, d), (.081 - avancar, r + .007, d * .70),
                    (.074 - avancar, r + .011, 0), (.081 - avancar, r + .007, -d * .70),
                )])
            for x in (.083, .368):
                cordoes.append([_polar(x + dx, r, theta) for dx, r in (
                    (-.005, .176), (.005, .178), (.010, .196), (-.012, .194),
                )])
        polos = _setores("Dentes ferromagnéticos e entreferro", dentes, lamina, grupo, .0007)
        isolacao = _setores("Calços isolantes das ranhuras", fendas, materiais["fibra"], grupo, .0008)
        fios = _duto("Enrolamento fixo de cobre esmaltado", voltas, .00138, cobre, grupo, True)
        lacos = _duto("Amarrações das cabeças das bobinas", cordoes, .0015, materiais["fibra"], grupo, True)
        if metade:
            dianteiros.extend((nucleo, colares, polos, isolacao, fios, lacos))
    return dianteiros


def _rotor(miolo, aneis, campo, materiais):
    aco, lamina, cobre, escuro = (materiais[n] for n in ("aco", "lamina", "cobre", "escuro"))
    _pino("Eixo inteiriço de transmissão", (.017, 0, 0), (.522, 0, 0), .018, aco, miolo, 40)
    _anel("Cubo do eixo", .092, .368, .018, .052, lamina, miolo)
    _anel("Bucha fenólica dos anéis", .382, .475, .018, .030, escuro, aneis)
    for x in (.411, .450):
        _anel("Pista condutora do anel coletor", x - .010, x + .010, .028, .035,
              materiais["bronze"], aneis, bevel=.0012)
        _anel("Rastro de contato da escova", x - .004, x + .004, .0347, .0352, cobre, aneis, bevel=0)
    _pino("Parafuso central do rotor", (.520, 0, 0), (.545, 0, 0), .020, aco, miolo, 6)
    for polo in (1, -1):
        _caixa("Núcleo do polo saliente", (.231, 0, polo * .079), (.206, .084, .074), lamina, miolo, .006)
        espiras = []
        for n in range(22):
            z = polo * (.055 + (n % 11) * .0062)
            camada = n // 11
            x0, x1 = .111 - camada * .0034, .352 + camada * .0034
            y = .055 + camada * .0034
            espiras.append([(x0, -y + .009, z), (x0 + .011, -y, z), (x1 - .011, -y, z),
                            (x1, -y + .009, z), (x1, y - .009, z), (x1 - .011, y, z),
                            (x0 + .011, y, z), (x0, y - .009, z)])
        _duto("Espiras móveis da bobina de campo", espiras, .0022, cobre, miolo, True)
        for z in (.050, .123):
            _caixa("Flange saliente do carretel de campo", (.231, 0, polo * z),
                   (.252, .127, .007), materiais["fibra"], miolo, .003)
        angulo = 0 if polo == 1 else math.pi
        sapatas = [(angulo - .44, angulo + .44, 20, _perfil(.115, .345, .121, .149))]
        _setores("Sapata laminada do polo N" if polo == 1 else "Sapata laminada do polo S", sapatas, aco, miolo, .002)
        ranhuras = []
        for n in range(23):
            x = .123 + n * .0095
            ranhuras.append((angulo - .402, angulo + .402, 14, _perfil(x, x + .00075, .146, .150)))
        _setores("Lâminas das sapatas polares", ranhuras, lamina, miolo)
        for x in (.139, .321):
            _pino("Rebite da sapata polar", (x, 0, polo * .147), (x, 0, polo * .152), .0076, aco, miolo, 12)
    _duto("Fios da bobina até os anéis", [
        [(.336, .017, .073), (.368, .027, .051), (.387, .023, .024), (.407, .018, .019)],
        [(.336, -.017, -.073), (.370, -.028, -.054), (.391, -.017, -.017), (.447, -.018, -.019)],
    ], .0034, materiais["fibra"], miolo)
    linhas = []
    for x, abertura in ((.139, .178), (.197, .192), (.255, .205), (.313, .183)):
        for lado in (-1, 1):
            linhas.append([(x + math.sin(t) * .017, lado * abertura * math.sin(t), .146 * math.cos(t))
                           for t in [math.pi * n / 22 for n in range(23)]])
    _duto("Arcos violetas do campo magnético", linhas, .0018, materiais["campo"], campo, suave=False)
    for linha in linhas:
        centro = Vector(linha[11])
        direcao = (Vector(linha[12]) - centro).normalized()
        lateral = direcao.cross(Vector((1, 0, 0))).normalized()
        _duto("Sentido do campo magnético", [[
            centro - direcao * .009 + lateral * .005, centro, centro - direcao * .009 - lateral * .005,
        ]], .0018, materiais["campo"], campo, suave=False)


def _regulacao(avr, escovas, chicote, materiais):
    aco, escuro, placa, fibra = (materiais[n] for n in ("aco", "escuro", "placa", "fibra"))
    _caixa("Base parafusada do AVR", (.425, -.069, .174), (.106, .106, .016), aco, avr, .005)
    _caixa("Corpo encapsulado do regulador de tensão", (.421, -.069, .183), (.080, .098, .020), escuro, avr, .005)
    _caixa("Circuito impresso do AVR", (.421, -.069, .195), (.073, .090, .003), placa, avr)
    _caixa("Dissipador do regulador", (.416, -.078, .202), (.040, .026, .008), aco, avr)
    for n in range(6):
        _caixa("Aleta de dissipação do AVR", (.401 + n * .006, -.078, .210), (.0024, .026, .014), aco, avr)
    for n in range(2):
        x, y = .407 + n * .018, -.043 + n * .003
        _pino("Capacitor eletrolítico", (x, y, .197), (x, y, .221 - n * .008), .008 - n * .001, escuro, avr)
        _pino("Cabeça estampada do capacitor", (x, y, .221 - n * .008), (x, y, .222 - n * .008),
              .0067 - n * .001, aco, avr)
    for n in range(4):
        _caixa("Componente SMD do AVR", (.405 + n * .010, -.104, .198), (.006, .0034, .004), escuro, avr)
        _caixa("Trilha aparente de cobre", (.405 + n * .010, -.096, .197), (.0018, .009, .0005), materiais["bronze"], avr)
    for x in (.384, .469):
        _pino("Cabeça sextavada do AVR", (x, -.068, .180), (x, -.068, .189), .005, aco, avr, 6)
    _caixa("Conector elétrico do AVR", (.451, -.088, .199), (.015, .026, .012), fibra, avr, .0015)
    _caixa("Corpo do porta-escovas fixo", (.431, -.049, 0), (.064, .026, .032), escuro, escovas, .003)
    _caixa("Ponte isolante do porta-escovas", (.431, -.064, 0), (.077, .009, .025), fibra, escovas, .002)
    _duto("Suporte preso ao alojamento traseiro", [[
        (.461, -.066, .010), (.481, -.072, .054), (.492, -.104, .102),
    ]], .0053, aco, escovas)
    _pino("Parafuso do porta-escovas", (.486, -.103, .102), (.503, -.103, .102), .007, aco, escovas, 6)
    for x in (.411, .450):
        _caixa("Escova de grafite em contato com o anel", (x, -.037, 0), (.015, .010, .014), materiais["lamina"], escovas)
        _pino("Contato elétrico da escova", (x, -.066, 0), (x, -.070, 0), .004, materiais["bronze"], escovas)
    for n, cor in enumerate(("exc_positivo", "exc_negativo")):
        d = n * .012
        _duto("Condutor de excitação entre AVR e escova", [[
            (.451, -.091 + d, .207), (.479 + d, -.118, .175), (.479 + d, -.132, .100),
            (.452 + d, -.128, .046), (.411 + n * .039, -.083, .013), (.411 + n * .039, -.069, 0),
        ]], .0042, materiais[cor], chicote)
    for n, cor in enumerate(("saida_fase", "saida_retorno")):
        d = n * .012
        _duto("Condutor de saída fixado ao estator", [[
            (.340, -.142 + d, .121), (.374 + d, -.158 + d, .127), (.381 + d, -.179, .158),
            (.353 + d, -.230, .196), (.316 + d, -.270, .202), (.301 + d, -.354, .201),
        ]], .0054, materiais[cor], chicote)
    _caixa("Conector do chicote de saída", (.306, -.350, .200), (.037, .029, .021), escuro, chicote, .004)


def construir_alternador(modo="externo"):
    """Devolve as raízes animáveis do conjunto, com Z do eixo em 0,34 m."""
    materiais = {
        "aco": _material("aço usinado", (.43, .48, .54), .86, .26),
        "fundido": _material("alumínio granulado", (.36, .39, .44), .77, .33, fundido=True),
        "escuro": _material("grafite da tampa e isolação", (.030, .040, .049), .32, .41),
        "lamina": _material("aço elétrico laminado", (.17, .215, .255), .78, .33),
        "cobre": _material("cobre envernizado", (.71, .255, .069), .61, .27),
        "bronze": _material("bronze dos anéis coletores", (.66, .41, .143), .78, .25),
        "fibra": _material("isolante fenólico", (.30, .112, .037), .07, .44),
        "placa": _material("placa verde-escura", (.024, .157, .100), .10, .35),
        "exc_positivo": _material("isolação da excitação vermelha", (.53, .055, .030)),
        "exc_negativo": _material("isolação da excitação violeta", (.15, .052, .37)),
        "saida_fase": _material("isolação de saída âmbar", (.82, .40, .014)),
        "saida_retorno": _material("isolação de retorno marfim", (.89, .82, .68)),
        "campo": _material("campo violeta didático", (.44, .085, 1), emissao=3.0),
    }
    raiz = _grupo("Alternador do gerador", local=(0, 0, EIXO[2]))
    conjunto = {"raiz": raiz}
    for chave in _EXPLOSAO:
        conjunto[chave] = _grupo(chave.capitalize() + " do alternador", raiz)
    conjunto["rotor"].location.x = EIXO[0]
    miolo = _grupo("Geometria solidária ao eixo", conjunto["rotor"], (-EIXO[0], 0, 0))
    conjunto["aneis"] = _grupo("Anéis coletores", miolo)
    conjunto["campo"] = _grupo("Campo do rotor", miolo)
    dianteiros, secoes = _carcaca(conjunto["carcaca"], conjunto["tampa"], materiais)
    conjunto["_frente"] = dianteiros + _estator(conjunto["estator"], materiais)
    conjunto["_secoes"] = secoes
    _rotor(miolo, conjunto["aneis"], conjunto["campo"], materiais)
    _regulacao(conjunto["avr"], conjunto["escovas"], conjunto["chicote"], materiais)
    conjunto["_posicoes"] = {chave: conjunto[chave].location.copy() for chave in _EXPLOSAO}
    definir_modo(conjunto, modo)
    animar_alternador(conjunto, None, 0, campo=0.0)
    return conjunto


def _visibilidade(objetos, ocultar, frame):
    for objeto in objetos:
        objeto.hide_render = ocultar
        objeto.hide_viewport = ocultar
        if frame is not None:
            objeto.keyframe_insert(data_path="hide_render", frame=frame)
            objeto.keyframe_insert(data_path="hide_viewport", frame=frame)


def definir_modo(alternador, modo, frame=None):
    """Abre a metade −Y para o corte ou separa as peças completas."""
    if modo not in ("externo", "corte", "explodido"):
        raise ValueError(f"Modo de alternador desconhecido: {modo}")
    _visibilidade(alternador["_frente"], modo == "corte", frame)
    _visibilidade(alternador["_secoes"], modo != "corte", frame)
    explodir_alternador(alternador, float(modo == "explodido"), frame)


def explodir_alternador(alternador, valor, frame=None):
    """Desliza os subconjuntos pelo eixo, a partir das posições de montagem."""
    for chave, vetor in _EXPLOSAO.items():
        objeto = alternador[chave]
        objeto.location = alternador["_posicoes"][chave] + Vector(vetor) * valor
        if frame is not None:
            objeto.keyframe_insert(data_path="location", frame=frame)


def animar_alternador(alternador, frame, angulo, campo=1.0):
    """Chaveia o giro em radianos e a intensidade didática do campo (0 a 1)."""
    rotor = alternador["rotor"]
    rotor.rotation_euler.x = angulo
    if frame is not None:
        rotor.keyframe_insert(data_path="rotation_euler", index=0, frame=frame)
    linhas = alternador["campo"].children
    _visibilidade(linhas, campo <= 0 and frame is None, None)
    for linha in linhas:
        linha.data.bevel_depth = .0018 * max(0.0, min(1.0, campo))
        if frame is not None:
            linha.data.keyframe_insert(data_path="bevel_depth", frame=frame)
