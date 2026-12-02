"""Renderiza quadros estáticos do EP013 com as mesmas coordenadas do plano."""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

EPISODIO = Path(__file__).resolve().parent
PROJETO = EPISODIO.parents[1]
sys.path[:0] = [str(EPISODIO), str(PROJETO / "ferramentas")]

from aparelho_3d import PORTA_SERVICO, construir_aparelho
from boneco_3d import construir_boneco, expressao, pose
from cenario_3d import construir_cenario
from ferramental_3d import construir_flange, construir_vacuo


def material(nome, cor, metal=0.0):
    mat = bpy.data.materials.new(nome)
    mat.diffuse_color = (*cor, 1.0)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*cor, 1.0)
    shader.inputs["Roughness"].default_value = 0.39
    shader.inputs["Metallic"].default_value = metal
    return mat


def bloco(nome, local, dimensoes, mat, raio=0.018):
    bpy.ops.mesh.primitive_cube_add(size=1, location=local)
    obj = bpy.context.object
    obj.name = nome
    obj.dimensions = dimensoes
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    bisel = obj.modifiers.new("Cantos arredondados", "BEVEL")
    bisel.width = raio
    bisel.segments = 3
    obj.modifiers.new("Normais ponderadas", "WEIGHTED_NORMAL")
    return obj


def area(nome, local, alvo, energia, tamanho, cor):
    luz = bpy.data.lights.new(nome, "AREA")
    luz.energy, luz.size, luz.color = energia, tamanho, cor
    obj = bpy.data.objects.new(nome, luz)
    bpy.context.collection.objects.link(obj)
    obj.location = local
    obj.rotation_euler = (Vector(alvo) - obj.location).to_track_quat("-Z", "Y").to_euler()


def configurar_cena(interna):
    cena = bpy.context.scene
    cena.render.engine = "BLENDER_EEVEE"
    cena.render.resolution_x, cena.render.resolution_y = 720, 1280
    cena.render.resolution_percentage = 100
    cena.render.image_settings.file_format = "PNG"
    cena.render.image_settings.color_mode = "RGB"
    cena.view_settings.view_transform = "AgX"

    mundo = bpy.data.worlds.new("Céu suave")
    cena.world = mundo
    mundo.use_nodes = True
    fundo = mundo.node_tree.nodes.get("Background")
    fundo.inputs["Color"].default_value = (0.58, 0.72, 0.91, 1.0)
    fundo.inputs["Strength"].default_value = 0.36

    lado = -1 if interna else 1
    area("Luz principal difusa", (-2.1, lado * 2.5, 4.2), (0, lado * 0.4, 1.4),
         650, 3.6, (1.0, 0.82, 0.67))
    area("Preenchimento", (2.4, lado * 2.4, 2.8), (0.1, lado * 0.35, 1.35),
         315, 2.5, (0.71, 0.85, 1.0))
    area("Recorte", (0.6, lado * 0.65, 3.2), (0.0, lado * 0.85, 1.15),
         140, 1.8, (1.0, 0.89, 0.71))
    return cena


def camera(cena, local, alvo, lente):
    dados = bpy.data.cameras.new("Câmera vertical")
    dados.lens = lente
    dados.sensor_fit = "VERTICAL"
    dados.sensor_height = 36
    obj = bpy.data.objects.new("Câmera vertical", dados)
    bpy.context.collection.objects.link(obj)
    obj.location = local
    obj.rotation_euler = (Vector(alvo) - obj.location).to_track_quat("-Z", "Y").to_euler()
    cena.camera = obj


def personagem(nome, local, mira, camisa, postura="neutro", rosto="neutro", pele=None):
    aparencia = {"pele": pele} if pele is not None else {}
    boneco = construir_boneco(
        nome, local, camisa=camisa, bermuda=(0.065, 0.087, 0.105),
        tenis=(0.11, 0.11, 0.13), **aparencia,
    )
    dx, dy = mira[0] - local[0], mira[1] - local[1]
    boneco["raiz"].rotation_euler.z = math.atan2(dx, -dy)
    pose(boneco, postura)
    expressao(boneco, rosto)
    return boneco


def maleta(local):
    x, y, z = local
    grafite = material("Polímero da maleta", (0.039, 0.056, 0.067))
    laranja = material("Fechos da maleta", (0.85, 0.15, 0.015))
    bloco("Caixa de ferramentas", (x, y, z + 0.10), (0.42, 0.24, 0.20), grafite)
    bloco("Tampa da maleta", (x, y, z + 0.20), (0.425, 0.245, 0.045), grafite)
    for dx in (-0.12, 0.12):
        bloco("Fecho da maleta", (x + dx, y - 0.125, z + 0.176), (0.055, 0.016, 0.061), laranja, 0.008)
    bloco("Alça da maleta", (x, y, z + 0.235), (0.17, 0.055, 0.025), grafite, 0.009)


def nivel(local):
    amarelo = material("Corpo do nível", (0.94, 0.52, 0.032), 0.18)
    verde = material("Ampola do nível", (0.30, 0.73, 0.05))
    grafite = material("Borda da ampola", (0.07, 0.092, 0.078))
    claro = material("Bolha na ampola", (0.85, 0.98, 0.48))
    x, y, z = local
    bloco("Nível de bolha", local, (0.58, 0.042, 0.046), amarelo, 0.010)
    bloco("Janela da ampola", (x, y - 0.026, z), (0.091, 0.014, 0.030), grafite, 0.006)
    bloco("Ampola verde", (x, y - 0.034, z), (0.074, 0.013, 0.021), verde, 0.006)
    bloco("Bolha central", (x, y - 0.043, z), (0.026, 0.009, 0.013), claro, 0.004)


def banco_trabalho():
    madeira = material("Tampo da bancada", (0.29, 0.13, 0.056))
    metal = material("Pés da bancada", (0.055, 0.073, 0.075), 0.45)
    bloco("Tampo da bancada", (0.10, 0.94, 0.66), (1.25, 0.51, 0.075), madeira)
    for x in (-0.43, 0.63):
        for y in (0.75, 1.13):
            bloco("Pé da bancada", (x, y, 0.32), (0.039, 0.041, 0.64), metal, 0.007)


def haste(nome, pontos, raio, mat):
    perfil = bpy.data.curves.new(nome, "CURVE")
    perfil.dimensions = "3D"
    perfil.bevel_depth = raio
    perfil.bevel_resolution = 3
    linha = perfil.splines.new("POLY")
    linha.points.add(len(pontos) - 1)
    for vertice, ponto in zip(linha.points, pontos):
        vertice.co = (*ponto, 1.0)
    obj = bpy.data.objects.new(nome, perfil)
    bpy.context.collection.objects.link(obj)
    perfil.materials.append(mat)
    return obj


def abertura_valvulas(aparelho):
    cobre = material("Cobre das linhas conectadas", (0.66, 0.24, 0.079), 0.74)
    aco = material("Aço da chave Allen", (0.23, 0.27, 0.30), 0.84)
    latao = material("Latão da haste", (0.61, 0.39, 0.12), 0.64)
    tampas = aparelho["tampas_valvulas"]
    for i, (y, z, r) in enumerate(((0.570, 1.070, 0.005), (0.597, 1.128, 0.004))):
        haste("Linha conectada", [(0.583, y, z - 0.037), (0.583, y, z - 0.11),
                                (0.598, y + 0.035, z - 0.17), (0.598, y + 0.10, z - 0.19)], r, cobre)
        tampas[i].location.x += 0.048 + i * 0.01
        tampas[i].location.y += 0.041
        tampas[i].location.z += 0.034
        bloco("Haste de acionamento", (0.582, y, z + 0.012), (0.011, 0.011, 0.018), latao, 0.001)
    haste("Chave Allen", [(0.582, 0.597, 1.143), (0.582, 0.597, 1.207),
                         (0.589, 0.602, 1.215), (0.666, 0.663, 1.215)], 0.0027, aco)


def preparar(quadro):
    cena = configurar_cena(quadro == "01-suportes")
    construir_cenario()
    aparelho = construir_aparelho(montado=quadro != "01-suportes")
    camisa = (0.044, 0.26, 0.35)

    if quadro == "01-suportes":
        tecnico = personagem("Refrigerista", (0.36, -0.40, 0.86), (-0.23, -0.12), camisa, "neutro", "pensativo")
        ombro = tecnico["ombro"]["D"]
        tecnico["cotovelo"]["D"].rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()
        alvo_mao = Vector((-0.22, -0.27, 1.96))
        alvo_local = ombro.parent.matrix_world.inverted() @ alvo_mao
        ombro.rotation_mode = "QUATERNION"
        ombro.rotation_quaternion = (alvo_local - ombro.location).to_track_quat("-Z", "Y")
        escada = material("Degrau da escada", (0.22, 0.26, 0.28), 0.58)
        for y, z in ((-0.40, 0.835), (-0.63, 0.60), (-0.81, 0.36), (-0.99, 0.14)):
            bloco("Degrau antiderrapante", (0.36, y, z), (0.56, 0.25, 0.05), escada)
        for x in (0.095, 0.625):
            haste("Longarina dianteira da escada", [(x, -1.15, 0.03), (x, -0.43, 0.854)], 0.020, escada)
            haste("Apoio traseiro da escada", [(x, -0.25, 0.03), (x, -0.37, 0.854)], 0.019, escada)
        personagem("Morador", (-0.83, -0.96, 0.0), (-0.25, -0.15), (0.51, 0.13, 0.07), "queixo",
                   "pensativo", (0.40, 0.22, 0.14))
        nivel((-0.30, -0.171, 2.29))
        maleta((0.96, -0.81, 0))
        camera(cena, (-0.53, -3.74, 2.08), (-0.17, -0.37, 1.53), 26)

    elif quadro == "02-flange":
        banco_trabalho()
        centro = (0.24, 1.02, 1.26)
        construir_flange(centro)
        maleta((-0.30, 0.98, 0.70))
        camera(cena, (1.26, 2.76, 1.59), (0.25, 1.04, 1.18), 36)

    elif quadro == "03-vacuo":
        banco_trabalho()
        construir_vacuo((0.66, 1.00, 0.70), PORTA_SERVICO)
        camera(cena, (2.24, 2.78, 1.68), (0.74, 0.87, 0.78), 49)

    else:
        abertura_valvulas(aparelho)
        camera(cena, (1.10, 1.11, 1.28), (0.60, 0.59, 1.076), 66)
    return cena


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("quadro", choices=("01-suportes", "02-flange", "03-vacuo", "04-valvulas"))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    cena = preparar(args.quadro)
    destino = EPISODIO / "build" / "teste-visual" / "renders"
    destino.mkdir(parents=True, exist_ok=True)
    cena.render.filepath = str(destino / f"{args.quadro}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
