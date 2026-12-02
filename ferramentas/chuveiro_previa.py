"""Renderiza 5 estados do chuveiro em corte (1080x1080) e salva o .blend.

blender -b --factory-startup -P ferramentas/chuveiro_previa.py -- [pasta_saida] [estado1,estado2,...]
Saída padrão: recursos/chuveiro/ (estado_*.png + chuveiro.blend).
"""
import sys
import time
from pathlib import Path

import bpy

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import chuveiro_3d as ch  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
saida = Path(args[0] if args else AQUI.parent / "recursos" / "chuveiro").resolve()
saida.mkdir(parents=True, exist_ok=True)

# agua, diafragma, corrente, calor, queimar, jato
ESTADOS = {
    "vazio": dict(agua=0, diafragma_=0, corrente_=0, calor_=0, queimar_=0, jato_=0),
    "enchendo": dict(agua=0.6, diafragma_=0.15, corrente_=0, calor_=0, queimar_=0, jato_=0),
    "contato": dict(agua=1, diafragma_=1, corrente_=1, calor_=0.12, queimar_=0, jato_=0.5),
    "quente": dict(agua=1, diafragma_=1, corrente_=1, calor_=1, queimar_=0, jato_=0.7),
    "queimado": dict(agua=0, diafragma_=1, corrente_=0, calor_=1, queimar_=1, jato_=0),
}
quais = args[1].split(",") if len(args) > 1 else list(ESTADOS)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.resolution_x = sc.render.resolution_y = 1080
sc.view_settings.view_transform = "Standard"
try:
    sc.eevee.taa_render_samples = 48
except Exception:
    pass

c = ch.construir_chuveiro()

# parede de fundo azul claro
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 1.6, 1.0), rotation=(1.5708, 0, 0))
par = bpy.context.object
m = bpy.data.materials.new("parede"); m.use_nodes = True
b = m.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.2, 0.4, 0.8, 1)
b.inputs["Roughness"].default_value = 0.9
par.data.materials.append(m)

w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.72, 0.95, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 0.55

bpy.ops.object.empty_add(location=(-0.4, 0.15, 1.45))
alvo = bpy.context.object; alvo.name = "alvo"


def luz(loc, energia, cor=(1, 1, 1), tam=4):
    bpy.ops.object.light_add(type="AREA", location=loc)
    l = bpy.context.object
    l.data.energy = energia
    l.data.color = cor
    l.data.size = tam
    t = l.constraints.new("TRACK_TO"); t.target = alvo
    t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"


luz((3.5, -6, 6), 260)
luz((-5, -5, 3), 140, (0.85, 0.92, 1.0))
luz((0.5, -5, 0.2), 70, (1.0, 0.95, 0.9), 3)

bpy.ops.object.camera_add(location=(2.6, -7.0, 3.6))
cam = bpy.context.object
cam.data.lens = 62
t = cam.constraints.new("TRACK_TO"); t.target = alvo
t.track_axis = "TRACK_NEGATIVE_Z"; t.up_axis = "UP_Y"
sc.camera = cam

for nome in quais:
    ch.aplicar_estado(c, **ESTADOS[nome])
    sc.frame_set(20)
    sc.render.filepath = str(saida / f"estado_{nome}.png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"RENDER {nome}: {time.time() - t0:.1f}s")

ch.aplicar_estado(c, **ESTADOS["vazio"])
bpy.ops.wm.save_as_mainfile(filepath=str(saida / "chuveiro.blend"))
print("OK", len(quais))
