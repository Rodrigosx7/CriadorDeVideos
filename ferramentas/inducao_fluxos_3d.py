"""Geometria didática de campo, correntes e calor no corte do cooktop."""

from math import asin, cos, pi, sin, tau

import bpy
from mathutils import Vector


def _material_emissivo(nome, cor, intensidade):
    material = bpy.data.materials.new(nome)
    material.diffuse_color = (*cor, 1)
    material.use_nodes = True
    nos = material.node_tree.nodes
    nos.clear()
    emissao = nos.new("ShaderNodeEmission")
    emissao.inputs["Color"].default_value = (*cor, 1)
    emissao.inputs["Strength"].default_value = intensidade
    saida = nos.new("ShaderNodeOutputMaterial")
    material.node_tree.links.new(emissao.outputs["Emission"], saida.inputs["Surface"])
    return material


def _linha(nome, pontos, material, raio, grupo, fechada=True):
    curva = bpy.data.curves.new(nome, "CURVE")
    curva.dimensions = "3D"
    curva.bevel_depth = raio
    curva.bevel_resolution = 3
    curva.use_fill_caps = True
    amostras = curva.splines.new("POLY")
    amostras.points.add(len(pontos) - 1)
    for vertice, ponto in zip(amostras.points, pontos):
        vertice.co = (*ponto, 1)
    amostras.use_cyclic_u = fechada
    objeto = bpy.data.objects.new(nome, curva)
    grupo.users_collection[0].objects.link(objeto)
    objeto.parent = grupo
    curva.materials.append(material)
    return objeto


def _seta(nome, ponto, sentido, material, raio, grupo):
    direcao = Vector(sentido).normalized()
    comprimento = 2.7 * raio
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=raio, radius2=0, depth=comprimento)
    seta = bpy.context.object
    seta.name = nome
    seta.parent = grupo
    seta.location = Vector(ponto) + direcao * (comprimento * 0.34)
    seta.rotation_mode = "QUATERNION"
    seta.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(direcao)
    seta.data.materials.append(material)
    return seta


def _grupo(nome, local, pai=None):
    objeto = bpy.data.objects.new(nome, None)
    colecao = pai.users_collection[0] if pai else bpy.context.scene.collection
    colecao.objects.link(objeto)
    objeto.parent = pai
    objeto.location = local
    return objeto


def _campo_magnetico(grupo, fase):
    campo = _material_emissivo("Inducao_Ciano", (0.014, 0.58, 0.86), 3.0)
    campo_suave = _material_emissivo("Inducao_Ciano_Suave", (0.012, 0.28, 0.50), 1.3)
    for lado in (-1, 1):
        for trilha, (interno, externo, profundidade, altura) in enumerate((
            (0.009, 0.090, -0.040, 0.014),
            (0.023, 0.074, -0.045, 0.009),
        )):
            meio = (interno + externo) / 2
            raio = (externo - interno) / 2
            material = campo if trilha == 0 else campo_suave
            pontos = []
            for passo in range(96):
                t = fase * tau * passo / 96
                x = lado * (meio + raio * cos(t))
                z = -0.014 - altura * sin(t)
                pontos.append((x, profundidade, z))
            nome = f"Campo_fechado_{lado}_{trilha + 1}"
            _linha(nome, pontos, material, 0.00082 if trilha == 0 else 0.00052, grupo)
            if trilha == 0:
                for trecho, amostra in enumerate((36, 76), 1):
                    sentido = Vector(pontos[(amostra + 1) % 96]) - Vector(pontos[amostra - 1])
                    _seta(f"{nome}_seta_{trecho}", pontos[amostra], sentido, material, 0.0016, grupo)


def _camada_revelada(grupo):
    """Mantém legível o contorno da metade retirada pelo corte."""
    raio = 0.086
    linha_corte = -0.022
    altura = 0.00035
    angulo = asin(linha_corte / raio)
    pontos = [
        (raio * cos(t), raio * sin(t), altura)
        for t in (pi - angulo + (pi + 2 * angulo) * i / 48 for i in range(49))
    ]
    metal = bpy.data.materials.new("Camada magnética revelada")
    metal.use_nodes = True
    metal.surface_render_method = "DITHERED"
    bsdf = metal.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.19, 0.067, 0.02, 1)
    bsdf.inputs["Alpha"].default_value = 0.79
    bsdf.inputs["Metallic"].default_value = 0.10
    malha = bpy.data.meshes.new("Meia base revelada")
    malha.from_pydata(pontos, [], [tuple(reversed(range(len(pontos))))])
    malha.update()
    objeto = bpy.data.objects.new("Contorno do fundo da panela em raio-X", malha)
    grupo.users_collection[0].objects.link(objeto)
    objeto.parent = grupo
    malha.materials.append(metal)
    contorno = _material_emissivo("Limite laranja da base", (1.0, 0.31, 0.04), 0.95)
    _linha("Borda da base cortada", pontos, contorno, 0.00070, grupo, fechada=False)



def _correntes_no_fundo(grupo, fase):
    amarelo = _material_emissivo("Inducao_Corrente_Amarela", (1.0, 0.66, 0.04), 2.1)
    # Os laços anotam a parte retirada pela seção, na altura do aço magnético.
    # A elipse estilizada mantém a anotação dentro do disco original da panela.
    for numero, raio in enumerate((0.063, 0.046, 0.029), 1):
        pontos = []
        for passo in range(112):
            t = -fase * tau * passo / 112
            pontos.append((raio * cos(t), -0.034 + 0.55 * raio * sin(t), 0.0012))
        nome = f"Foucault_laco_{numero}"
        _linha(nome, pontos, amarelo, 0.00066, grupo)
        amostra = 26 if fase == 1 else 82
        sentido = Vector(pontos[amostra + 1]) - Vector(pontos[amostra - 1])
        _seta(f"{nome}_seta", pontos[amostra], sentido, amarelo, 0.0017, grupo)


def _calor_no_corte(grupo):
    nucleo = _material_emissivo("Inducao_Calor_Quente", (1.0, 0.16, 0.023), 1.4)
    borda = _material_emissivo("Inducao_Calor_Atenuado", (0.60, 0.095, 0.018), 0.8)
    # As faixas acompanham a espessura cortada. Aquecimento mais intenso no fundo.
    for nivel, (z, largura, raio, material) in enumerate((
        (0.0023, 0.076, 0.00082, nucleo),
        (0.0044, 0.066, 0.00055, borda),
        (0.0068, 0.048, 0.00046, borda),
    ), 1):
        pontos = []
        for passo in range(32):
            t = passo / 31
            x = largura * (2 * t - 1)
            pontos.append((x, -0.023, z + 0.00014 * sin(pi * t)))
        _linha(f"Calor_faixa_{nivel}", pontos, material, raio, grupo, fechada=False)


def construir_fluxos(centro=(0, 0, 0.955), direcao=1):
    """Cria a leitura sobre a seção frontal (-Y).

    `centro` é a base da camada magnética, centrada na zona. Use `direcao` +1
    ou -1 para selecionar um dos instantes didáticos de polaridade oposta.
    """
    raiz = _grupo("Inducao_Fluxos", centro)
    amplitude = 1 if direcao >= 0 else -1
    grupos = {
        "raiz": raiz,
        "campo": _grupo("Inducao_Campo", (0, 0, 0), raiz),
        "correntes": _grupo("Inducao_Correntes", (0, 0, 0), raiz),
        "calor": _grupo("Inducao_Calor", (0, 0, 0), raiz),
    }
    _campo_magnetico(grupos["campo"], amplitude)
    _camada_revelada(grupos["correntes"])
    _correntes_no_fundo(grupos["correntes"], amplitude)
    _calor_no_corte(grupos["calor"])
    return grupos
