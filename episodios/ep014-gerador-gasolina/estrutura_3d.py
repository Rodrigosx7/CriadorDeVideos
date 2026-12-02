"""Estrutura, tanque e painel do EP014, compartilhados por todos os planos."""
import math
from functools import lru_cache

import bpy
from mathutils import Vector


@lru_cache(maxsize=None)
def material(nome, cor, metal=0.0, rugosidade=0.38, emissao=0.0):
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = (*cor, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*cor, 1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rugosidade
    shader.inputs["Emission Color"].default_value = (*cor, 1)
    shader.inputs["Emission Strength"].default_value = emissao
    return mat


def vazio(nome, local=(0, 0, 0), pai=None):
    obj = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    obj.location = local
    return obj


def bloco(nome, local, dim, mat, raio=0.012, pai=None):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.name = nome
    obj.parent = pai
    obj.location = local
    obj.dimensions = dim
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if raio:
        bisel = obj.modifiers.new("Cantos arredondados", "BEVEL")
        bisel.width, bisel.segments = raio, 3
        obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return obj


def haste(nome, pontos, raio, mat, pai=None, suave=False):
    curva = bpy.data.curves.new(nome, "CURVE")
    curva.dimensions = "3D"
    curva.resolution_u = 12
    curva.bevel_depth, curva.bevel_resolution = raio, 3
    if suave:
        linha = curva.splines.new("BEZIER")
        linha.bezier_points.add(len(pontos) - 1)
        for v, p in zip(linha.bezier_points, pontos):
            v.co = p
            v.handle_left_type = v.handle_right_type = "AUTO"
    else:
        linha = curva.splines.new("POLY")
        linha.points.add(len(pontos) - 1)
        for v, p in zip(linha.points, pontos):
            v.co = (*p, 1)
    obj = bpy.data.objects.new(nome, curva)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    curva.materials.append(mat)
    return obj


def cilindro(nome, a, b, raio, mat, pai=None, lados=28):
    a, b = Vector(a), Vector(b)
    direcao = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=lados, radius=raio, depth=direcao.length)
    obj = bpy.context.object
    obj.name = nome
    obj.parent = pai
    obj.location = (a + b) / 2
    obj.rotation_euler = direcao.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj


def esfera(nome, local, escala, mat, pai=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8)
    obj = bpy.context.object
    obj.name = nome
    obj.parent = pai
    obj.location = local
    obj.scale = escala
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def texto(nome, corpo, local, tamanho, mat, pai=None):
    dados = bpy.data.curves.new(nome, "FONT")
    dados.body, dados.size = corpo, tamanho
    dados.align_x, dados.align_y = "CENTER", "CENTER"
    dados.extrude = 0.00025
    dados.materials.append(mat)
    obj = bpy.data.objects.new(nome, dados)
    bpy.context.collection.objects.link(obj)
    obj.parent = pai
    obj.location = local
    obj.rotation_euler.x = math.pi / 2
    return obj


def _arco_quadro():
    pontos = []
    for cx, cz, angulo in ((0.53, 0.72, 0), (-0.53, 0.72, 90),
                           (-0.53, 0.12, 180), (0.53, 0.12, 270)):
        for i in range(7):
            theta = math.radians(angulo + 90 * i / 6)
            pontos.append((cx + 0.073 * math.cos(theta), cz + 0.073 * math.sin(theta)))
    return pontos + pontos[:1]


def construir_estrutura(modo="externo"):
    raiz = vazio("Gerador · quadro, tanque e painel")
    aco = material("Quadro em aço preto acetinado", (0.026, 0.034, 0.039), 0.62)
    vermelho = material("Tanque esmaltado vermelho", (0.61, 0.028, 0.016), 0.38, .27)
    prata = material("Parafuso de aço", (.37, .41, .45), .8)
    tampa_azul = material("Zinco azulado", (.18, .33, .46), .74, .30)
    borracha = material("Borracha das sapatas", (.018, .020, .022), 0, .72)
    preto = material("Painel preto texturizado", (.054, .059, .064), .18, .58)
    claro = material("Serigrafia do painel", (.80, .86, .86), 0, .45)
    cobre = material("Bornes elétricos", (.58, .30, .09), .72)
    amber = material("Combustível, indicação em corte", (.93, .25, .025), 0, .20, .20)
    quadro = vazio("Quadro tubular", pai=raiz)
    for y in (-.352, .352):
        haste("Perfil tubular contínuo", [(x, y, z) for x, z in _arco_quadro()], .030, aco, quadro)
        for x in (-.47, .47):
            bloco("Sapata de borracha", (x, y, .027), (.16, .093, .054), borracha, .016, quadro)
    for x in (-.48, .46):
        for z in (.11, .722):
            cilindro("Travessa da estrutura", (x, -.347, z), (x, .347, z), .024, aco, quadro)
        for y in (-.22, .22):
            bloco("Coxim suspenso", (x, y, .126), (.10, .10, .059), borracha, .017, quadro)
    tanque = vazio("Tanque e tampa", pai=raiz)
    tanque_cheio = bloco("Cuba do tanque estampada", (0, .027, .733),
                         (1.105, .62, .188), vermelho, .064, tanque)
    tanque_corte = vazio("Tanque aberto em corte", pai=tanque)
    bloco("Chapa traseira do tanque", (0, .187, .738), (1.1, .302, .18), vermelho, .055, tanque_corte)
    bloco("Borda dianteira do tanque cortado", (0, -.13, .654), (1.05, .358, .024), vermelho, .011, tanque_corte)
    bloco("Volume de combustível visível", (0, -.104, .702), (.948, .403, .068), amber, .022, tanque_corte)
    bloco("Flange soldada", (0, .027, .686), (1.125, .644, .031), vermelho, .015, tanque)
    for x in (-.47, .47):
        for y in (-.246, .292):
            cilindro("Parafuso do tanque", (x, y, .704), (x, y, .727), .018, prata, tanque, 12)
    cilindro("Bocal de enchimento", (-.03, .075, .805), (-.03, .075, .838), .080, aco, tanque)
    cilindro("Tampa do combustível", (-.03, .075, .839), (-.03, .075, .863), .074, tampa_azul, tanque)
    for i in range(16):
        angulo = i * math.tau / 16
        x, y = -.03 + .073 * math.cos(angulo), .075 + .073 * math.sin(angulo)
        cilindro("Estria da tampa", (x, y, .843), (x, y, .861), .0032, prata, tanque, 8)
    bloco("Visor de combustível", (-.238, .062, .827), (.09, .043, .013), borracha, .005, tanque)
    bloco("Marcador de nível", (-.238, .062, .835), (.064, .018, .003), claro, .002, tanque)
    haste("Mangueira de combustível", [(-.27, .06, .657), (-.38, .02, .610),
          (-.40, -.117, .54), (-.36, -.123, .518)], .013, borracha, raiz, True)

    painel = vazio("Painel de tomadas", pai=raiz)
    bloco("Chapa frontal dobrada", (.285, -.362, .495), (.61, .067, .263), preto, .022, painel)
    for x in (.005, .565):
        for z in (.397, .597):
            cilindro("Fixação do painel", (x, -.397, z), (x, -.408, z), .012, prata, painel, 12)
    for x, voltagem in ((.255, "115 V"), (.468, "230 V")):
        bloco("Moldura de tomada", (x, -.408, .484), (.138, .025, .108), borracha, .012, painel)
        for dx, dz in ((-.022, .011), (.022, .011), (0, -.023)):
            cilindro("Contato da tomada", (x + dx, -.423, .485 + dz),
                     (x + dx, -.428, .485 + dz), .009, aco, painel, 14)
        texto("Indicação de tensão", voltagem, (x, -.408, .567), .022, claro, painel)
    for a, b in (((.10, -.405, .478), (.10, -.421, .478)),
                 ((.10, -.411, .478), (.10, -.425, .478))):
        cilindro("Voltímetro analógico", a, b, .042 if b[1] == -.421 else .036,
                 aco if b[1] == -.421 else claro, painel)
    haste("Ponteiro do voltímetro", [( .099, -.428, .467), (.118, -.428, .493)],
          .0024, vermelho, painel)
    texto("Serigrafia principal", "GERADOR  ·  60 Hz", (.26, -.407, .598), .024, claro, painel)
    cilindro("Terminal auxiliar", (.39, -.400, .395), (.39, -.421, .395), .012, cobre, painel)
    bloco("Plugue com alívio de tração", (.247, -.436, .48), (.073, .059, .053), borracha, .008, painel)
    proj = dict(raiz=raiz, quadro=quadro, tanque=tanque, fechado=tanque_cheio, aberto=tanque_corte,
                painel=painel)
    modo_estrutura(proj, modo)
    return proj


def mostrar(obj, valor, frame=None):
    if obj is None:
        return
    for parte in (obj, *obj.children_recursive):
        parte.hide_render = not valor
        if frame is not None:
            parte.keyframe_insert(data_path="hide_render", frame=frame)


def modo_estrutura(estrutura, modo, frame=None):
    mostrar(estrutura["fechado"], modo == "externo", frame)
    mostrar(estrutura["aberto"], modo != "externo", frame)
    mostrar(estrutura["painel"], modo == "externo", frame)


def explodir_estrutura(estrutura, fator, frame=None):
    for chave, local in (("tanque", (0, 0, .37 * fator)), ("painel", (.16 * fator, -.18 * fator, 0))):
        objeto = estrutura[chave]
        objeto.location = local
        if frame is not None:
            objeto.keyframe_insert(data_path="location", frame=frame)
