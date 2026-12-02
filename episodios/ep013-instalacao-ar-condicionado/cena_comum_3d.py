"""Operações compartilhadas das cenas de instalação do EP013."""
import re

import bpy
from mathutils import Vector

from aparelho_3d import construir_aparelho
from cenario_3d import construir_cenario
from teste_visual import area, camera, configurar_cena


def mundo(interna=True, montado=True):
    """Cria a mesma casa e as duas faces iluminadas, em coordenadas de projeto."""
    cena = configurar_cena(interna)
    lado = 1 if interna else -1
    area("Luz do outro lado da parede", (-2.0, lado * 2.3, 4.2),
         (0, lado * 0.5, 1.4), 660, 3.6, (1.0, 0.82, 0.68))
    area("Preenchimento do outro lado", (2.2, lado * 2.2, 2.9),
         (0.1, lado * 0.45, 1.25), 330, 2.5, (0.74, 0.87, 1.0))
    return cena, construir_cenario(), construir_aparelho(montado=montado)


def movimento_camera(obj, frame, local, alvo):
    obj.location = local
    obj.rotation_euler = (Vector(alvo) - obj.location).to_track_quat("-Z", "Y").to_euler()
    obj.keyframe_insert(data_path="location", frame=frame)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def corte(cena, frame, local, alvo, lente):
    anterior = cena.camera
    camera(cena, local, alvo, lente)
    obj = cena.camera
    marca = cena.timeline_markers.new(f"Plano {frame:04d}", frame=int(frame))
    marca.camera = obj
    if anterior is not None:
        cena.camera = anterior
    return obj


def q(tempo, palavra, fracao=0.5, ocorrencia=0):
    def limpar(valor):
        return re.sub(r"[^\w]", "", valor.casefold())

    procurada = limpar(palavra)
    for entrada in tempo["pal"]:
        if limpar(entrada["palavra"]) == procurada:
            if ocorrencia == 0:
                return max(1, min(tempo["n"], 1 + round(entrada["inicio"] * tempo["fps"])))
            ocorrencia -= 1
    return max(1, min(tempo["n"], 1 + round(fracao * (tempo["n"] - 1))))


def animar(obj, caminho, chaves):
    """Insere chaves locais no plano para uma propriedade ou propriedade aninhada."""
    pai = obj
    propriedade = caminho
    if "." in caminho:
        atributo_pai, propriedade = caminho.rsplit(".", 1)
        pai = obj.path_resolve(atributo_pai)
    for frame, valor in chaves:
        setattr(pai, propriedade, valor)
        obj.keyframe_insert(data_path=caminho, frame=max(1, round(frame)))


def visivel(obj, frame, mostrar):
    if obj is None:
        return
    for elemento in (obj, *obj.children_recursive):
        elemento.hide_render = not mostrar
        elemento.keyframe_insert(data_path="hide_render", frame=max(1, round(frame)))


def cilindro(nome, a, b, raio, mat, lados=32):
    inicio, fim = Vector(a), Vector(b)
    eixo = fim - inicio
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=lados, radius=raio, depth=eixo.length, location=(inicio + fim) / 2,
    )
    obj = bpy.context.object
    obj.name = nome
    obj.rotation_euler = eixo.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    for face in obj.data.polygons:
        face.use_smooth = len(face.vertices) == 4
    return obj
