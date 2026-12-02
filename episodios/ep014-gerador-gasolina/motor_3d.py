"""Motor inclinado de um cilindro para o gerador aberto do EP014.

Coordenadas em metros no espaço da máquina. A saída coaxial é +X e o
lado aberto do corte é -Y. Ângulo zero significa PMS antes da admissão.
"""

from math import cos, pi, sin, sqrt, tau

import bpy
from mathutils import Vector


EIXO = Vector((1, 0, 0))
CENTRO = Vector((-.285, 0, .34))
CURSO = Vector((0, .36, sqrt(1 - .36**2)))
FUNDO = CURSO.cross(EIXO)
RAIO_MANIVELA = .047
ENTRE_PINOS = .154
BOCA = Vector((-.534, -.125, .404))
DIRECAO_CORDA = Vector((-.16, -.96, .22)).normalized()
BORBOLETA = Vector((-.466, -.114, .532))
SAIDA_ESCAPE = Vector((-.054, .307, .511))


def _p(altura, x=0, fundo=0):
    return CENTRO + altura * CURSO + x * EIXO + fundo * FUNDO


def _material(nome, cor, metal=0, rug=.36, textura=0, brilho=0):
    nome = f"EP014 motor · {nome}"
    existente = bpy.data.materials.get(nome)
    if existente:
        return existente
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = (*cor, 1)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    liga = mat.node_tree.links.new
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*cor, 1)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rug
    bsdf.inputs["Emission Color"].default_value = (*cor, 1)
    bsdf.inputs["Emission Strength"].default_value = brilho
    info = nodes.new("ShaderNodeObjectInfo")
    liga(info.outputs["Alpha"], bsdf.inputs["Alpha"])
    if textura:
        coord = nodes.new("ShaderNodeTexCoord")
        ruido = nodes.new("ShaderNodeTexNoise")
        ruido.inputs["Scale"].default_value = 76
        ruido.inputs["Roughness"].default_value = .71
        liga(coord.outputs["Generated"], ruido.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = .25
        bump.inputs["Distance"].default_value = textura
        liga(ruido.outputs["Fac"], bump.inputs["Height"])
        liga(bump.outputs["Normal"], bsdf.inputs["Normal"])
        rampa = nodes.new("ShaderNodeMath")
        rampa.operation = "MULTIPLY_ADD"
        rampa.inputs[1].default_value = .17
        rampa.inputs[2].default_value = rug - .08
        liga(ruido.outputs["Fac"], rampa.inputs[0])
        liga(rampa.outputs[0], bsdf.inputs["Roughness"])
    return mat


def _empty(nome, pai=None, local=(0, 0, 0)):
    obj = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    obj.location = local
    obj.empty_display_size = .035
    return obj


def _mesh(nome, pontos, faces, mat, pai):
    malha = bpy.data.meshes.new(nome)
    malha.from_pydata(pontos, [], faces)
    malha.update()
    obj = bpy.data.objects.new(nome, malha)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    malha.materials.append(mat)
    return obj


def _chamfro(obj, largura, segmentos=3):
    if largura:
        bevel = obj.modifiers.new("Raios usinados", "BEVEL")
        bevel.width = largura
        bevel.segments = segmentos
        weighted = obj.modifiers.new("Normais de superfície", "WEIGHTED_NORMAL")
        weighted.keep_sharp = True
    return obj


def _cubo(nome, local, dimensoes, mat, pai, bevel=.004):
    wx, wy, wz = (d / 2 for d in dimensoes)
    x, y, z = local
    pontos = [(x + i*wx, y + j*wy, z + k*wz)
              for i, j, k in [(-1,-1,-1), (1,-1,-1), (1,1,-1), (-1,1,-1),
                              (-1,-1,1), (1,-1,1), (1,1,1), (-1,1,1)]]
    faces = [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    return _chamfro(_mesh(nome, pontos, faces, mat, pai), bevel)


def _anel(nome, local, eixo, radial, largura, raio, furo, mat, pai,
          inicio=0, arco=tau, segmentos=60, bevel=.001, aspecto=1):
    """Seção anular real, com duas faces fechando cada corte radial."""
    local, eixo, radial = Vector(local), Vector(eixo), Vector(radial)
    outro = eixo.cross(radial).normalized()
    inteiro = abs(arco - tau) < 1e-6
    total = segmentos if inteiro else segmentos + 1
    pontos = []
    for i in range(total):
        angulo = inicio + arco * i / segmentos
        direcao = cos(angulo)*radial + sin(angulo)*outro*aspecto
        pontos.extend(local + eixo*z + direcao*r for z, r in
                      [(-largura/2, raio), (largura/2, raio),
                       (largura/2, furo), (-largura/2, furo)])
    faces = []
    for i in range(segmentos):
        atual, proximo = i*4, ((i+1) % total)*4
        faces.extend((atual+j, proximo+j, proximo+(j+1)%4, atual+(j+1)%4)
                     for j in range(4))
    if not inteiro:
        final = segmentos * 4
        faces.extend([(0,1,2,3), (final+3, final+2, final+1, final)])
    obj = _mesh(nome, pontos, faces, mat, pai)
    for face in obj.data.polygons:
        face.use_smooth = face.index < segmentos*4 and face.index % 2 == 0
    return _chamfro(obj, bevel)


def _cil(nome, ini, fim, raio, mat, pai, bevel=.001, lados=48, r_final=None):
    ini, fim = Vector(ini), Vector(fim)
    eixo = (fim-ini).normalized()
    radial = eixo.cross((0, 0, 1)) if abs(eixo.z) < .9 else eixo.cross((0, 1, 0))
    radial.normalize()
    outro = eixo.cross(radial)
    pontos = [centro + r*(cos(i*tau/lados)*radial + sin(i*tau/lados)*outro)
              for centro, r in [(ini, raio), (fim, raio if r_final is None else r_final)]
              for i in range(lados)]
    faces = [tuple(reversed(range(lados))), tuple(range(lados, lados*2))]
    faces += [(i, (i+1)%lados, (i+1)%lados+lados, i+lados) for i in range(lados)]
    obj = _mesh(nome, pontos, faces, mat, pai)
    if lados > 8:
        for face in obj.data.polygons[2:]:
            face.use_smooth = True
    return _chamfro(obj, bevel)


def _mangueira(nome, pontos, raio, mat, pai, modo="BEZIER"):
    data = bpy.data.curves.new(nome, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 12
    data.bevel_resolution = 3
    data.bevel_depth = raio
    data.use_fill_caps = True
    spline = data.splines.new(modo)
    if modo == "BEZIER":
        spline.bezier_points.add(len(pontos)-1)
        for ponto, pos in zip(spline.bezier_points, pontos):
            ponto.co = pos
            ponto.handle_left_type = ponto.handle_right_type = "AUTO"
    else:
        spline.points.add(len(pontos)-1)
        for ponto, pos in zip(spline.points, pontos):
            ponto.co = (*pos, 1)
    obj = bpy.data.objects.new(nome, data)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    data.materials.append(mat)
    return obj


def _parafuso(nome, local, eixo, mat, pai, raio=.010):
    local, eixo = Vector(local), Vector(eixo)
    _cil(nome + " | arruela", local-eixo*.003, local, raio*1.27, mat, pai)
    return _cil(nome, local, local+eixo*.008, raio, mat, pai, lados=6)


def _estampa(nome, legenda, local, tamanho, mat, pai):
    curva = bpy.data.curves.new(nome, "FONT")
    curva.body = legenda
    curva.size = tamanho
    curva.align_x = "CENTER"
    curva.extrude = .00035
    obj = bpy.data.objects.new(nome, curva)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    obj.location = local
    obj.rotation_euler = (pi/2, 0, 0)
    curva.materials.append(mat)


def _carter(bloco, frente, fundido, usinado, ferro, borracha):
    for pai, inicio in [(bloco, 0), (frente, pi)]:
        # A abertura superior conecta o cárter à camisa e dá passagem à biela.
        abertura = .71
        inicio_corpo = inicio if pai == bloco else inicio + abertura
        _anel("Cárter de alumínio", (-.305,0,.34), EIXO, (0,0,-1), .278,
              .157, .126, fundido, pai, inicio_corpo, pi-abertura, 32, .002)
        for local, esp, raio, furo, mat, nome in [
            ((-.438, 0, .34), .020, .161, .047, fundido, "Tampa do cárter"),
            ((-.155, 0, .34), .025, .151, .046, usinado, "Flange do alternador"),
            ((-.166, 0, .34), .028, .069, .037, ferro, "Mancal do eixo"),
        ]:
            _anel(nome, local, EIXO, (0,0,-1), esp, raio, furo, mat, pai,
                  inicio, pi, 32, .002)
        for i in range(5):
            x = -.412 + i*.055
            _anel("Nervura do cárter", (x,0,.34), EIXO, (0,0,-1),
                  .011, .163, .152, fundido, pai, inicio_corpo, pi-abertura, 24, .002)
    for x in (-.44, -.17):
        for y in (-.105, .105):
            _cubo("Coxim de borracha", (x,y,.118), (.063,.062,.057), borracha, bloco, .008)
            _cubo("Base do bloco", (x,y,.151), (.130,.075,.036), fundido, bloco, .006)
            _parafuso("Parafuso do pé", (x,y,.17), (0,0,1), ferro, bloco)
    _cil("Bujão de óleo", (-.22,-.153,.231), (-.22,-.176,.231), .018, ferro, bloco, lados=8)


def _cilindro(bloco, frente, fundido, usinado, ferro, corte):
    for pai, inicio in [(bloco, 0), (frente, pi)]:
        _anel("Camisa de ferro do cilindro", _p(.19), CURSO, EIXO, .145,
              .099, .091, ferro, pai, inicio, pi, 36)
        _anel("Fundição do cilindro", _p(.19), CURSO, EIXO, .149,
              .118, .099, fundido, pai, inicio, pi, 36)
        for i in range(9):
            _anel("Aleta de arrefecimento do cilindro", _p(.128+i*.015), CURSO, EIXO,
                  .006, .143 - (.003 if i < 2 else 0), .114, fundido, pai, inicio, pi, 36)
        _anel("Junta do cabeçote", _p(.266), CURSO, EIXO,
              .0035, .139, .091, ferro, pai, inicio, pi, 36)
        for i in range(4):
            _anel("Aleta do cabeçote", _p(.280+i*.012), CURSO, EIXO, .007,
                  .148-i*.004, .100, fundido, pai, inicio, pi, 36)
        _anel("Câmara de combustão", _p(.278), CURSO, EIXO, .024,
              .116, .091, usinado, pai, inicio, pi, 36)
        _anel("Tampa de válvulas", _p(.324), CURSO, EIXO, .025,
              .127, .037, usinado, pai, inicio, pi, 36, .002)
        for x in (-.117, .117):
            fundo = .043 if pai == bloco else -.043
            _cil("Prisioneiro do cabeçote", _p(.252,x,fundo), _p(.324,x,fundo),
                 .008, ferro, pai, lados=8)
            _parafuso("Porca do cabeçote", _p(.338,x,fundo), CURSO, ferro, pai)
    for lado in (-1,1):
        _mangueira("Face usinada da camisa em corte",
                   [_p(.119,lado*.098), _p(.266,lado*.098)], .0017, corte, bloco, "POLY")


def _partida(externo, vermelho, escuro, ferro, clara, puxador, corda):
    _cil("Ventoinha do volante", (-.474,0,.34), (-.435,0,.34), .141, ferro, externo)
    _cil("Carenagem da partida", (-.518,0,.34), (-.464,0,.34), .163,
         vermelho, externo, .015, r_final=.175)
    _cil("Calota do retrátil", (-.528,0,.34), (-.506,0,.34), .106,
         vermelho, externo, .009)
    _anel("Rebaixo circular do retrátil", (-.527,0,.34), EIXO, (0,1,0),
          .004, .101, .094, escuro, externo)
    for i in range(18):
        a = i*tau/18
        p = Vector((-.519, cos(a)*.128, .34+sin(a)*.128))
        tangente = Vector((0, -sin(a), cos(a)))
        _mangueira("Fenda de ventilação da partida",
                   [p-.016*tangente, p+.016*tangente], .0035, escuro, externo, "POLY")
    for i in range(4):
        a = .40+i*tau/4
        _parafuso("Parafuso da partida", (-.518,.147*cos(a),.34+.147*sin(a)),
                  (-1,0,0), ferro, externo, .007)
    _cil("Ilhós da corda", BOCA-DIRECAO_CORDA*.015, BOCA, .015, escuro, externo)
    _cubo("Puxador retrátil", (0,-.012,0), (.091,.023,.026), escuro, puxador, .010)
    _cubo("Núcleo do puxador", (0,.002,0), (.033,.029,.027), escuro, puxador, .010)
    for i in range(7):
        _cubo("Friso da empunhadura", ((i-3)*.009,-.023,0), (.002,.002,.017), ferro, puxador, .0005)
    _cil("Corda trançada", (0,0,0), (0,0,1), .0027, clara, corda, .0004, lados=12)


def _admissao(carburador, filtro, borboleta, braco, haste, mola, metal, claro, escuro, latao, filtro_mat):
    eixo = Vector((0,1,0))
    centro = BORBOLETA.copy()
    _anel("Corpo fundido do carburador", centro, eixo, (1,0,0), .088,
          .043, .0285, metal, carburador, 0, 1.5*pi, 48, .003)
    _anel("Bocal do venturi", centro + .035*eixo, eixo, (1,0,0), .015,
          .039, .024, claro, carburador)
    for y in (-.160,-.071):
        _anel("Flange da admissão", (centro.x,y,centro.z), eixo, (1,0,0),
              .012, .050, .029, metal, carburador, aspecto=.87)
        _anel("Borda usinada da admissão", (centro.x,y-.008,centro.z), eixo,
              (1,0,0), .008, .039, .029, claro, carburador)
        for x in (-.043,.043):
            _parafuso("Porca da admissão", (centro.x+x,y-.008,centro.z+.014),
                      (0,-1,0), claro, carburador, .0055)
    _cil("Cuba do carburador", (centro.x,centro.y,.438), (centro.x,centro.y,.506),
         .037, metal, carburador, .006, r_final=.042)
    _parafuso("Dreno da cuba", (centro.x,centro.y,.436), (0,0,-1), latao, carburador, .007)
    _cubo("Carcaça do filtro de ar", (centro.x,-.232,.529), (.202,.122,.176), filtro_mat, filtro, .017)
    _cubo("Tampa removível do filtro", (centro.x,-.293,.529), (.189,.024,.158), escuro, filtro, .012)
    for i in range(6):
        _cubo("Ranhura de entrada de ar", (centro.x,-.305,.483+i*.018),
              (.127,.003,.007), filtro_mat, filtro, .002)
    _estampa("Inscrição do filtro", "OHV", (centro.x,-.309,.572), .021, claro, filtro)
    for x in (-.079,.079):
        _parafuso("Parafuso da tampa do filtro", (centro.x+x,-.306,.532),
                  (0,-1,0), metal, filtro, .007)

    _mangueira("Coletor curto de admissão", [(centro.x,-.064,centro.z),
              (-.441,-.009,.548), (-.397,.031,.563), _p(.282,-.051,-.035)],
              .022, metal, carburador)
    _mangueira("Mangueira de alimentação", [(-.443,.005,.692), (-.479,-.044,.652),
              (-.498,-.088,.609), (centro.x-.019,centro.y,.581)], .007, escuro, carburador)
    _cil("Espigão de combustível", (centro.x-.019,centro.y,.561),
         (centro.x-.019,centro.y,.586), .0095, latao, carburador)
    _cil("Disco da borboleta", (0,-.0018,0), (0,.0018,0), .026,
         latao, borboleta, .0008)
    _cil("Eixo da borboleta", (0,0,-.034), (0,0,.065), .0035, claro, borboleta)
    for x in (-.010,.010):
        _parafuso("Fixação da borboleta", (x,-.002,0), (0,-1,0), claro, borboleta, .0022)
    _cubo("Alavanca da borboleta", (.018,0,0), (.052,.014,.007), latao, braco, .003)
    _parafuso("Eixo do governador", (0,0,.007), (0,0,1), claro, braco, .006)
    _cil("Haste do governador", (0,0,0), (0,0,1), .0027, claro, haste, .0004, lados=16)
    pontos = [(.0062*cos(i*tau/12), .0062*sin(i*tau/12), i/96) for i in range(97)]
    _mangueira("Mola do governador", pontos, .00125, claro, mola, "POLY")


def _escape(pai, metal, escuro, claro):
    entrada = _p(.281,.057,.067)
    caminho = [entrada, (-.184,.178,.562), (-.148,.226,.551), (-.111,.239,.520)]
    _mangueira("Coletor de escape", caminho, .029, metal, pai)
    _cubo("Junta do coletor de escape", entrada, (.078,.055,.065), claro, pai, .008)
    _cubo("Abafador", (-.069,.224,.516), (.124,.180,.137), escuro, pai, .016)
    _cubo("Protetor térmico do abafador", (-.069,.134,.525), (.134,.013,.142), metal, pai, .009)
    for i in range(6):
        _cubo("Fenda do protetor térmico", (-.069,.127,.483+i*.016),
              (.076,.003,.005), escuro, pai, .0015)
    _anel("Bocal de saída dos gases", SAIDA_ESCAPE, (0,1,0), EIXO,
          .056, .028, .020, metal, pai, bevel=.002)
    _anel("Aro da descarga", SAIDA_ESCAPE + Vector((0,.027,0)), (0,1,0), EIXO,
          .006, .030, .020, claro, pai)


def _mecanismo(pistao, biela, eixo, chapa, usinado, ferro):
    _cil("Saia do pistão", (0,0,-.013), (0,0,.035), .0875, usinado, pistao, .0035)
    _cil("Coroa do pistão", (0,0,.029), (0,0,.044), .0895, chapa, pistao)
    for z in (.021,.029,.037):
        _anel("Anel do pistão", (0,0,z), (0,0,1), EIXO, .0037,
              .0902, .087, ferro, pistao, bevel=.0004)
    _cil("Pino transversal do pistão", (-.091,0,0), (.091,0,0), .020, ferro, pistao, .002)
    for lado in (-1,1):
        _cil("Tampão do pino", (lado*.091,0,0), (lado*.094,0,0),
             .016, chapa, pistao, .001)
    _anel("Olhal maior da biela", (0,0,0), EIXO, (0,1,0), .033, .048, .026, chapa, biela, bevel=.002)
    _anel("Olhal menor da biela", (0,0,ENTRE_PINOS), EIXO, (0,1,0),
          .029, .031, .020, chapa, biela, bevel=.0017)
    _cil("Corpo da biela", (0,0,.037), (0,0,.136), .022, chapa, biela, .002, r_final=.016)
    _cubo("Nervura central da biela", (0,-.014,.085), (.015,.020,.084), usinado, biela, .003)
    off = RAIO_MANIVELA * CURSO
    _cil("Eixo para a partida", (-.161,0,0), (-.063,0,0), .033, ferro, eixo, .003)
    _cil("Eixo de saída para o rotor", (.061,0,0), (.310,0,0), .035, ferro, eixo, .004)
    _cil("Moente excêntrico", off - .070*EIXO, off + .070*EIXO,
         .025, usinado, eixo)
    for x in (-.066,.066):
        _cil("Braço do virabrequim", off+(x-.013)*EIXO, off+(x+.013)*EIXO,
             .035, ferro, eixo)
        _cil("Contrapeso do virabrequim",
             -.025*CURSO+(x-.017)*EIXO, -.025*CURSO+(x+.017)*EIXO, .075,
             ferro, eixo, .004)
        _anel("Colar do eixo", (x*1.27,0,0), EIXO, (0,1,0),
              .014, .046, .030, usinado, eixo)


def _valvula(pai, ferro, metal, sede):
    _cil("Disco da válvula", (0,0,-.004), (0,0,.005), .027, metal, pai, .002)
    _cil("Haste da válvula", (0,0,.003), (0,0,.074), .0055, ferro, pai)
    _cil("Prato superior da válvula", (0,0,.063), (0,0,.068), .014, sede, pai)


def _mola_valvula(pai, local, mat):
    arame = [Vector((.013*cos(i*tau/12), .013*sin(i*tau/12), i*.00082))
             for i in range(65)]
    obj = _mangueira("Mola de retorno", arame, .002, mat, pai, "POLY")
    obj.rotation_quaternion = CURSO.to_track_quat("Z","Y")
    obj.rotation_mode = "QUATERNION"
    obj.location = local
    return obj


def _ignicao(vela, faisca, claro, metal, escuro, quente, plasma):
    _cil("Eletrodo central da vela", (0,0,-.008), (0,0,.009), .0027, claro, vela)
    _mangueira("Eletrodo de massa", [(.005,0,.005),(.006,0,-.007),(.003,0,-.010)],
              .0022, metal, vela)
    _cil("Rosca da vela", (0,0,.007), (0,0,.027), .0095, metal, vela)
    rosca = [(.010*cos(i*tau/14), .010*sin(i*tau/14), .008+i*.00025) for i in range(70)]
    _mangueira("Filetes da rosca da vela", rosca, .0007, claro, vela, "POLY")
    _cil("Sextavado da vela", (0,0,.026), (0,0,.039), .013, claro, vela, lados=6)
    _cil("Isolador cerâmico", (0,0,.036), (0,0,.065), .009, claro, vela, .0015, r_final=.006)
    for i in range(3):
        _anel("Friso do isolador", (0,0,.046+i*.005), (0,0,1), EIXO,
              .0025, .011, .008, claro, vela, bevel=.0006)
    _cil("Cachimbo da vela", (0,0,.063), (0,0,.076), .010, escuro, vela, .002)
    _mangueira("Cabo de alta tensão", [(0,0,.072), (.016,.004,.078),
              (.044,.026,.061), (.058,.059,.034), (.068,.093,-.020)],
              .0042, escuro, vela)
    for nome, raio, mat, pontos in [
        ("Núcleo da centelha", .0021, plasma, [(0,0,.002),(.001,0,-.004),(.003,0,-.005),(.003,0,-.009)]),
        ("Ramo lateral da centelha", .0012, quente, [(0,0,-.002),(-.007,-.004,-.009),(-.004,-.012,-.022)]),
        ("Ramo descendente da centelha", .0011, quente, [(.002,0,-.003),(.006,-.004,-.015),(.017,-.016,-.024)]),
    ]:
        _mangueira(nome, pontos, raio, mat, faisca, "POLY")


def construir_motor(modo="externo"):
    """Cria todas as peças uma vez e seleciona a apresentação inicial."""
    raiz = _empty("Motor a gasolina | 1 cilindro OHV")
    bloco = _empty("Bloco e cabeçote | metade interna", raiz)
    externo = _empty("Revestimentos na linha do corte", raiz)
    frente = _empty("Bloco e cabeçote | metade removível", externo)
    partida = _empty("Partida e ventoinha", externo)
    puxador = _empty("Empunhadura da partida", partida)
    corda = _empty("Corda da partida", partida)
    filtro = _empty("Filtro de admissão", externo)
    miolo = _empty("Pistão, válvulas e virabrequim", raiz)
    pistao = _empty("Pistão animado", miolo)
    biela = _empty("Biela animada", miolo)
    virabrequim = _empty("Rotação do virabrequim", miolo, CENTRO)
    admissao = _empty("Válvula de admissão", miolo)
    exaustao = _empty("Válvula de escape", miolo)
    vela = _empty("Vela de ignição", miolo, _p(.259, 0, -.016))
    faisca = _empty("Centelha entre eletrodos", vela)
    carburador = _empty("Carburador, haste e alimentação", raiz)
    borboleta = _empty("Borboleta do acelerador", carburador, BORBOLETA)
    braco = _empty("Alavanca externa do acelerador", carburador, BORBOLETA + Vector((0,0,.065)))
    haste = _empty("Movimento da haste do governador", carburador)
    mola = _empty("Extensão da mola do governador", carburador)
    escape = _empty("Sistema de escape", raiz)

    fundido = _material("alumínio fundido", (.28,.32,.34), .70, .39, .0019)
    chapa = _material("alumínio usinado", (.57,.65,.68), .69, .27, .0006)
    claro = _material("faces polidas", (.72,.78,.8), .73, .25, .0004)
    ferro = _material("aço forjado", (.115,.143,.164), .76, .32, .0008)
    usinado = _material("camisa brunida", (.41,.46,.49), .86, .28, .0006)
    borracha = _material("borracha preta", (.014,.016,.018), 0, .56, .00055)
    preto = _material("polímero grafite", (.041,.047,.05), .12, .46, .0006)
    vermelho = _material("esmalte vermelho", (.53,.019,.015), .32, .28, .00025)
    latao = _material("latão da borboleta", (.63,.379,.074), .60, .31)
    corte = _material("face dos planos de corte", (.64,.365,.148), .35, .43)
    fibra = _material("fibra trançada", (.71,.655,.493), 0, .69, .0009)
    ceramica = _material("cerâmica da vela", (.89,.86,.79), 0, .22)
    plasma = _material("centelha branca", (.72,.81,1), brilho=18)
    quente = _material("ramos violetas", (.23,.36,1), brilho=13)

    _carter(bloco, frente, fundido, claro, ferro, borracha)
    _cilindro(bloco, frente, fundido, usinado, ferro, corte)
    _partida(partida, vermelho, borracha, ferro, fibra, puxador, corda)
    _admissao(carburador, filtro, borboleta, braco, haste, mola, fundido, claro,
              borracha, latao, preto)
    _escape(escape, ferro, preto, chapa)
    _mecanismo(pistao, biela, virabrequim, chapa, claro, ferro)
    _valvula(admissao, ferro, claro, latao)
    _valvula(exaustao, ferro, claro, latao)
    mola_adm = _mola_valvula(miolo, _p(.281,-.049,-.003), ferro)
    mola_esc = _mola_valvula(miolo, _p(.281,.049,-.003), ferro)
    _ignicao(vela, faisca, ceramica, chapa, borracha, quente, plasma)
    vela.rotation_mode = "QUATERNION"
    vela.rotation_quaternion = Vector((0,-.20,.98)).to_track_quat("Z","Y")
    pistao.rotation_mode = biela.rotation_mode = corda.rotation_mode = "QUATERNION"
    haste.rotation_mode = mola.rotation_mode = "QUATERNION"
    pistao.rotation_quaternion = CURSO.to_track_quat("Z","Y")
    for valvula in (admissao, exaustao):
        valvula.rotation_mode = "QUATERNION"
        valvula.rotation_quaternion = CURSO.to_track_quat("Z","Y")

    deslocamentos = [
        (bloco, (-.075, .09, .12)),
        (frente, (-.060, -.31, .13)),
        (partida, (-.38, -.04, -.012)),
        (filtro, (-.26, -.22, .064)),
        (miolo, (-.040, -.033, -.024)),
        (carburador, (-.19, -.17, .12)),
        (escape, (.080, .147, .085)),
    ]
    motor = dict(raiz=raiz, bloco=bloco, externo=externo, frente=frente, filtro=filtro,
                 partida=partida, pistao=pistao, biela=biela, virabrequim=virabrequim,
                 valvula_admissao=admissao, valvula_escape=exaustao, vela=vela,
                 faisca=faisca, carburador=carburador, borboleta=borboleta,
                 governador=braco, haste=haste, mola=mola, corda=corda,
                 puxador=puxador, escape=escape, deslocamentos=deslocamentos,
                 molas_valvulas=(mola_adm, mola_esc), miolo=miolo)
    modo_motor(motor, modo)
    animar_motor(motor, None, 0)
    return motor


def _chave(obj, dados, frame):
    if frame is not None:
        for propriedade in dados:
            obj.keyframe_insert(data_path=propriedade, frame=frame)


def modo_motor(motor, modo, frame=None):
    """Alterna as metades oclusoras do mesmo motor, com chave opcional."""
    visiveis = {
        "externo": ("frente", "partida", "filtro"),
        "corte": ("partida",),
        "explodido": ("frente", "partida", "filtro"),
    }[modo]
    for grupo in ("frente", "partida", "filtro"):
        for obj in motor[grupo].children_recursive:
            obj.hide_render = obj.hide_viewport = grupo not in visiveis
            _chave(obj, ("hide_render", "hide_viewport"), frame)
    explodir_motor(motor, float(modo == "explodido"), frame)


def explodir_motor(motor, fator, frame=None):
    """Separa carcaça, bloco, miolo, carburador, filtro, partida e escape."""
    fator = max(0., min(1., fator))
    for parte, vetor in motor["deslocamentos"]:
        parte.location = fator * Vector(vetor)
        _chave(parte, ("location",), frame)


def raio_x_motor(motor, fator, frame=None, grupos=("frente", "filtro")):
    """Faz a transição de opaco (0) a transparente (1) nas peças escolhidas.

    Comece em modo externo para manter as peças visíveis durante a transição.
    O modo corte pode ser ativado ao final para ocultá-las por completo.
    """
    opacidade = 1 - max(0., min(1., fator))
    for grupo in grupos:
        for obj in motor[grupo].children_recursive:
            if obj.type in {"MESH", "CURVE", "FONT"}:
                obj.color[3] = opacidade
                if frame is not None:
                    obj.keyframe_insert(data_path="color", index=3, frame=frame)


def _estender(obj, origem, ponta, frame):
    origem = Vector(origem)
    direcao = ponta - origem
    obj.location = origem
    obj.rotation_quaternion = direcao.to_track_quat("Z","Y")
    obj.scale.z = max(.0001, direcao.length)
    _chave(obj, ("location", "rotation_quaternion", "scale"), frame)


def _abertura(angulo, inicio, fim):
    largura = fim-inicio
    posicao = (angulo-inicio) % (2*tau)
    return .014 * sin(pi * posicao/largura)**2 if posicao < largura else 0.


def animar_motor(motor, frame, angulo, acelerador=.35, puxada=0.):
    """Atualiza mecanismo com ângulo contínuo em radianos.

    0–π admite, π–2π comprime, 2π–3π expande e 3π–4π expele.
    O pistão segue a equação da biela-manivela. Aberturas e avanço da
    centelha são uma aproximação visual do comando de 4 tempos.
    """
    ang = angulo % (2*tau)
    lateral = RAIO_MANIVELA*sin(ang)
    altura = RAIO_MANIVELA*cos(ang)
    pino = _p(altura + sqrt(ENTRE_PINOS**2 - lateral**2))
    moente = _p(altura, fundo=-lateral)
    pistao, biela, virabrequim = (motor[p] for p in ("pistao","biela","virabrequim"))
    pistao.location = pino
    biela.location = moente
    biela.rotation_quaternion = (pino-moente).to_track_quat("Z","Y")
    virabrequim.rotation_euler.x = angulo
    _chave(pistao, ("location",), frame)
    _chave(biela, ("location","rotation_quaternion"), frame)
    _chave(virabrequim, ("rotation_euler",), frame)

    condicoes = (("valvula_admissao", -.049, 0, pi),
                 ("valvula_escape", .049, 3*pi, 4*pi))
    for (nome, x, inicio, fim), mola in zip(condicoes, motor["molas_valvulas"]):
        lift = _abertura(ang, inicio, fim)
        valvula = motor[nome]
        valvula.location = _p(.259-lift,x,-.003)
        _chave(valvula, ("location",), frame)
        mola.scale.z = 1-lift/.053
        _chave(mola, ("scale",), frame)
    forca = max(0., 1 - abs(ang-tau+.028)/.092)
    motor["faisca"].scale = (forca,)*3
    _chave(motor["faisca"], ("scale",), frame)

    pedal = max(0., min(1., acelerador))
    giro = .12 + pedal*1.37
    motor["borboleta"].rotation_euler.z = giro
    motor["governador"].rotation_euler.z = giro
    _chave(motor["borboleta"], ("rotation_euler",), frame)
    _chave(motor["governador"], ("rotation_euler",), frame)
    ponta = motor["governador"].location + Vector((.036*cos(giro),.036*sin(giro),0))
    _estender(motor["haste"], (-.349,-.065,.582), ponta, frame)
    _estender(motor["mola"], (-.351,-.074,.554), ponta + Vector((-.002,0,-.006)), frame)

    ancora = BOCA + DIRECAO_CORDA*(.018+.36*max(0., min(1., puxada)))
    motor["puxador"].location = ancora
    _chave(motor["puxador"], ("location",), frame)
    _estender(motor["corda"], BOCA, ancora, frame)
