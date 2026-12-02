"""Render dos segmentos do EP013 com a duração da narração alinhada.

Exemplo: blender -b --python-exit-code 1 -P cenas_3d.py -- s1 s2 --passo 2
"""
import argparse
import importlib
import sys
from pathlib import Path

import bpy

EPISODIO = Path(__file__).resolve().parent
PROJETO = EPISODIO.parents[1]
sys.path[:0] = [str(EPISODIO), str(PROJETO / "ferramentas")]

from aparelho_3d import _material as material_aparelho
from tempos_episodio import carregar_tempos

MODULO = {
    "s1": "cenas_inicio_3d", "s2": "cenas_inicio_3d", "s3": "cenas_inicio_3d",
    "s4": "cenas_meio_3d", "s5": "cenas_meio_3d", "s6": "cenas_meio_3d",
    "s7": "cenas_fim_3d", "s8": "cenas_fim_3d", "s9": "cenas_fim_3d",
}


def renderizar(sid, tempo, argumentos):
    material_aparelho.cache_clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    modulo = importlib.import_module(MODULO[sid])
    cena = getattr(modulo, f"cena_{sid}")(tempo)
    cena.render.fps = tempo["fps"]
    cena.render.resolution_x = argumentos.largura
    cena.render.resolution_y = argumentos.largura * 16 // 9
    cena.render.resolution_percentage = 100
    cena.render.image_settings.color_mode = "RGB"
    cena.render.image_settings.compression = 12
    if hasattr(cena.eevee, "taa_render_samples"):
        cena.eevee.taa_render_samples = argumentos.amostras
    cena.frame_start = 1
    cena.frame_end = tempo["n"]
    destino = EPISODIO / "build" / ("amostras" if argumentos.testar else "frames") / sid
    destino.mkdir(parents=True, exist_ok=True)
    if argumentos.testar:
        marcadores = sorted({m.frame for m in cena.timeline_markers if m.camera})
        quadros = [f + min(8, (prox - f - 1) // 2)
                   for f, prox in zip(marcadores, marcadores[1:] + [cena.frame_end + 1])]
        for frame in quadros:
            cena.frame_set(frame)
            cena.render.filepath = str(destino / f"{frame:04d}.png")
            bpy.ops.render.render(write_still=True)
        return

    cena.frame_step = argumentos.passo
    # Retoma os quadros completos se o processo de render foi interrompido.
    # Um PNG sem o bloco IEND é preservado com outro nome e renderizado novamente.
    for arq in destino.glob("*.png"):
        with arq.open("rb") as imagem:
            if arq.stat().st_size >= 12:
                imagem.seek(-12, 2)
                completo = imagem.read()[4:8] == b"IEND"
            else:
                completo = False
        if not completo:
            sufixo = 1
            copia = arq.with_suffix(f".incompleto-{sufixo}")
            while copia.exists():
                sufixo += 1
                copia = arq.with_suffix(f".incompleto-{sufixo}")
            arq.rename(copia)
    cena.render.use_overwrite = False
    cena.render.use_placeholder = False
    cena.render.filepath = str(destino) + "/"
    bpy.ops.render.render(animation=True)
    for frame in range(1, tempo["n"] + 1):
        arq = destino / f"{frame:04d}.png"
        fonte = destino / f"{1 + ((frame - 1) // argumentos.passo) * argumentos.passo:04d}.png"
        if arq != fonte and not arq.exists():
            arq.hardlink_to(fonte)
        if not arq.is_file():
            raise RuntimeError(f"{sid}: quadro ausente {arq.name}")
    print(f"{sid}: {tempo['n']} quadros disponíveis para montagem.", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cenas", nargs="+", choices=tuple(MODULO))
    parser.add_argument("--largura", type=int, default=1080, choices=(540, 720, 1080))
    parser.add_argument("--passo", type=int, default=1)
    parser.add_argument("--amostras", type=int, default=12)
    parser.add_argument("--testar", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    if args.passo < 1 or args.amostras < 1:
        parser.error("passo e amostras precisam ser positivos")
    tempos = carregar_tempos(EPISODIO)
    for sid in args.cenas:
        renderizar(sid, tempos[sid], args)


if __name__ == "__main__":
    main()
