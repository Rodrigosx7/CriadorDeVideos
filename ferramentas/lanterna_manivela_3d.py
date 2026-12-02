"""Lanterna do pedido US20040156193A1. Eixo longitudinal X, frente +X."""
import math

import bpy

TAU = math.tau
PITCH = .011
DENTES_MOTOR = 42
DENTES_MOVIDA = 16
RELACAO_ESTAGIO = DENTES_MOTOR / DENTES_MOVIDA
EMISSAO_LED = 4


def _material(name, color, metallic=0, emission=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = .29
    shader.inputs["Emission Color"].default_value = (*color, 1)
    shader.inputs["Emission Strength"].default_value = emission
    return mat


def _finish(obj, name, root, mat, bevel=0):
    obj.name = name
    obj.parent = root
    obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Arestas", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
        obj.modifiers.new("Normais", "WEIGHTED_NORMAL")
    return obj


def _ring(name, profile, root, mat, angle=TAU, start=0, bevel=.004):
    # Superfície de revolução com faces nos dois lábios do corte.
    segments = 72
    verts = [(x, radius * math.cos(start + angle * i / segments),
              radius * math.sin(start + angle * i / segments))
             for i in range(segments + 1) for x, radius in profile]
    size = len(profile)
    faces = [(i * size + j, i * size + (j + 1) % size,
              (i + 1) * size + (j + 1) % size, (i + 1) * size + j)
             for i in range(segments) for j in range(size)]
    if angle < TAU:
        faces.extend((tuple(reversed(range(size))), tuple(range(segments * size, len(verts)))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return _finish(obj, name, root, mat, bevel)


def _cylinder(name, radius, depth, pos, root, mat, axis="X"):
    rotate = (0, math.pi / 2, 0) if axis == "X" else (math.pi / 2, 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=radius, depth=depth,
                                        location=pos, rotation=rotate)
    return _finish(bpy.context.object, name, root, mat, .003)


def _wire(name, points, width, root, mat):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = width
    curve.bevel_resolution = 3
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, coords in zip(spline.points, points):
        point.co = (*coords, 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    return _finish(obj, name, root, mat)


def _gear(name, pos, teeth, root, mat):
    radius = teeth * PITCH / TAU
    outline = [
        (radius + offset, TAU * (i + phase) / teeth)
        for i in range(teeth)
        for phase, offset in ((0, -.002), (.24, .003), (.58, .003), (.81, -.002))
    ]
    verts = [(r * math.cos(a), y, r * math.sin(a))
             for y in (-.012, .012) for r, a in outline]
    n = len(outline)
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    faces.extend((i, i + n, n + (i + 1) % n, (i + 1) % n) for i in range(n))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = pos
    return _finish(obj, name, root, mat, .001)


def _pivo(nome, pos, root):
    objeto = bpy.data.objects.new(nome, None)
    bpy.context.collection.objects.link(objeto)
    objeto.parent = root
    objeto.location = pos
    return objeto


def animar_giro(root, giro, frame=None):
    """Define o ângulo da manivela, em radianos, e as rotações ligadas a ela."""
    angulos = {
        "Giro manivela": giro,
        "Giro eixo 1": giro,
        "Giro eixo 2": -giro * RELACAO_ESTAGIO,
        "Giro eixo 3": giro * RELACAO_ESTAGIO ** 2,
    }
    for pivo in root.children:
        papel = pivo.get("papel_de_rotacao")
        if papel in angulos:
            # A construção do perfil em X/Z tem sinal oposto à rotação em Y.
            pivo.rotation_euler.y = -angulos[papel]
            if frame is not None:
                pivo.keyframe_insert("rotation_euler", index=1, frame=frame)


def animar_led(root, intensidade, frame=None):
    """Controla a emissão conjunta dos LEDs, de apagados (0) a acesos (1)."""
    lampada = next(obj for obj in root.children if obj.get("led_da_lanterna"))
    material = lampada.active_material
    emissao = material.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    emissao.default_value = EMISSAO_LED * intensidade
    if frame is not None:
        emissao.keyframe_insert("default_value", frame=frame)


def construir_lanterna(modo="fechada", giro=0.0, acesa=False):
    """Cria a lanterna. Giro em radianos. A vista explodida separa as peças em Y."""
    if modo not in {"fechada", "explodida", "corte"}:
        raise ValueError(f"Modo de lanterna inválido: {modo}")
    root = bpy.data.objects.new(f"Lanterna · {modo}", None)
    bpy.context.collection.objects.link(root)

    shell = _material("ABS amarelo queimado", (.82, .27, .018))
    dark = _material("Borracha grafite", (.024, .032, .039))
    steel = _material("Aço escovado", (.32, .37, .43), .8)
    mirror = _material("Refletor aluminizado", (.65, .72, .82), .88)
    brass = _material("Latão", (.49, .27, .07), .68)
    nylon = _material("Náilon marfim", (.78, .64, .38))
    copper = _material("Cobre esmaltado", (.58, .16, .044), .67)
    blue = _material("Polo sul", (.025, .25, .75))
    red = _material("Polo norte", (.77, .045, .043))
    lens = _material("Difusor do LED", (.85, .91, 1), emission=EMISSAO_LED if acesa else 0)

    exploded = modo == "explodida"
    cut = modo == "corte"
    extent = TAU * .63 if cut else TAU
    start = -math.pi * .50 if cut else 0
    body = _ring("Corpo cilíndrico 1", [(-.70,.16),(.46,.16),(.46,.137),(-.70,.137)],
                 root, shell, extent, start)
    tail = _ring("Tampa 15", [(-.76,.01),(-.76,.158),(-.70,.166),(-.70,.137),(-.735,.01)],
                 root, dark, extent, start)
    for index in range(9):
        x = -.37 + index * .067
        grip = _ring(f"Friso de aderência {index}", [(x,.159),(x,.166),(x+.019,.166),(x+.019,.159)],
                     root, dark, extent, start, .002)
        grip.location.y = .25 if exploded else 0
        grip.location.z = .34 if exploded else 0
    body.location.y = .25 if exploded else 0
    body.location.z = .34 if exploded else 0
    tail.location.x = -.16 if exploded else 0

    head = _ring("Cabeça cônica 12", [(.40,.159),(.62,.228),(.74,.228),(.74,.203),
                 (.61,.202),(.41,.141)], root, shell, extent, start)
    reflector = _ring("Refletor cônico", [(.48,.062),(.697,.203),(.704,.203),(.49,.06)],
                     root, mirror, extent, start)
    rim = _ring("Aro frontal", [(.715,.211),(.715,.231),(.761,.231),(.761,.209)],
                root, dark, extent, start)
    plate = _cylinder("Placa dos LEDs", .068, .02, (.489, 0, 0), root, dark)
    lamps = [_cylinder(f"LED 13.{i}", .013, .027, (.514, offset, 0), root, lens)
             for i, offset in enumerate((-.043, 0, .043), 1)]
    for lamp in lamps:
        lamp["led_da_lanterna"] = True
    if exploded:
        head.location.x = .16
        reflector.location.x = .29
        rim.location.x = .41
        for obj in [plate, *lamps]:
            obj.location.x += .05

    x1 = -.52
    distancia = (DENTES_MOTOR + DENTES_MOVIDA) * PITCH / TAU
    x2, x3 = x1 + distancia, x1 + 2 * distancia
    crank_y = -.225 if exploded else -.184
    _cylinder("Pivô da manivela 4", .057, .036, (x1, crank_y, 0), root, steel, "Y")
    manivela = _pivo("Giro manivela", (x1, crank_y, 0), root)
    manivela["papel_de_rotacao"] = "Giro manivela"
    _wire("Braço da manivela 4", [(0, 0, 0), (-.19, 0, 0)], .029, manivela, dark)
    grip_y = -.074 if modo != "fechada" or giro else -.023
    _cylinder("Empunhadura dobrável 42", .027, .055, (-.19, grip_y, 0),
              manivela, shell, "Y")

    offset = -.14 if exploded else 0
    eixos = []
    for index, (x, y, largura) in enumerate(((x1,-.107,.14),(x2,-.014,.16),
                                             (x3,.022,.16)), 1):
        nome = f"Giro eixo {index}"
        pivo = _pivo(nome, (x, y + offset, 0), root)
        pivo["papel_de_rotacao"] = nome
        _cylinder(f"Eixo {index}", .013, largura, (0, 0, 0), pivo, steel, "Y")
        eixos.append(pivo)
    _gear("21 · Motora grande", (0,.039,0), DENTES_MOTOR, eixos[0], brass)
    _gear("22 · Movida pequena", (0,-.054,0), DENTES_MOVIDA, eixos[1], nylon)
    _gear("23 · Motora grande", (0,.040,0), DENTES_MOTOR, eixos[1], brass)
    _gear("24 · Movida pequena", (0,.004,0), DENTES_MOVIDA, eixos[2], nylon)

    rotor_y = .11 if exploded else .090
    rotor_local_y = rotor_y - eixos[2].location.y
    rotor_radius = .057
    for i, mat in enumerate((red, blue)):
        points = []
        for j in range(37):
            theta = math.pi * (i + j / 36)
            points.append((rotor_radius * math.cos(theta), rotor_local_y,
                           rotor_radius * math.sin(theta)))
        mesh = bpy.data.meshes.new("Polo")
        verts = [(x,y+side,z) for x,y,z in points for side in (-.024,.024)]
        # Organiza cada face semicircular em uma camada.
        verts = verts[::2] + verts[1::2]
        size = len(points)
        faces = [tuple(range(size)), tuple(reversed(range(size, 2 * size)))]
        faces.extend((j,j+size,(j+1)%size+size,(j+1)%size) for j in range(size))
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        part = bpy.data.objects.new(("Norte", "Sul")[i], mesh)
        bpy.context.collection.objects.link(part)
        _finish(part, f"32 · Polo {part.name}", eixos[2], mat, .002)
    coil_y = .17 if exploded else rotor_y
    windings = [(x3+.075*math.cos(TAU*j/40), coil_y-.028+.056*j/720,
                .075*math.sin(TAU*j/40)) for j in range(721)]
    _wire("31 · Bobina fixa", windings, .002, root, copper)
    for i, color in enumerate((red, dark)):
        z = (-1 if i else 1) * .052
        _wire(f"311 · Condutor {i+1}", [(x3+.064,coil_y,z),(-.13,.039,z),
              (.29,.039,z),(.45,.027,z*.56),(.485,0,z*.42)], .008, root, color)
    animar_giro(root, giro)
    return root
