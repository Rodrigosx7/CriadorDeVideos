"""Renderiza amostras ou todos os quadros de um segmento do EP014."""
import argparse
import sys
from pathlib import Path

import bpy

EPISODIO = Path(__file__).resolve().parent
sys.path[:0] = [str(EPISODIO), str(EPISODIO.parents[1] / "ferramentas")]

from cenas_3d import construir_cena
from estrutura_3d import material
from tempos_episodio import carregar_tempos


def png_inteiro(caminho):
    if not caminho.is_file() or caminho.stat().st_size < 32:
        return False
    with caminho.open("rb") as arquivo:
        arquivo.seek(-12, 2)
        return arquivo.read(8)[4:] == b"IEND"


def renderizar(sid, tempo, args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    material.cache_clear()
    cena = construir_cena(sid, tempo)
    cena.render.fps = tempo["fps"]
    cena.render.resolution_x = args.largura
    cena.render.resolution_y = args.largura * 16 // 9
    cena.render.resolution_percentage = 100
    cena.render.image_settings.file_format = "PNG"
    cena.render.image_settings.color_mode = "RGB"
    cena.render.image_settings.compression = 11
    cena.eevee.taa_render_samples = args.amostras
    cena.frame_start, cena.frame_end = 1, tempo["n"]
    pasta = EPISODIO / "build" / ("amostras" if args.testar else "frames") / sid
    pasta.mkdir(parents=True, exist_ok=True)
    if args.testar:
        marcos = sorted({m.frame for m in cena.timeline_markers if m.camera})
        for inicio, fim in zip(marcos, marcos[1:] + [tempo["n"]+1]):
            meio = inicio + max(0,(fim-inicio)//2)
            cena.frame_set(meio)
            cena.render.filepath = str(pasta / f"{meio:04d}.png")
            bpy.ops.render.render(write_still=True)
        return
    passo = args.passo
    cena.frame_step = passo
    cena.render.use_overwrite = False
    cena.render.use_placeholder = False
    cena.render.filepath = str(pasta) + "/"
    for arquivo in pasta.glob("*.png"):
        if not png_inteiro(arquivo):
            copia = arquivo.with_suffix(".incompleto")
            sequencia = 1
            while copia.exists():
                copia = arquivo.with_suffix(f".incompleto-{sequencia}")
                sequencia += 1
            arquivo.rename(copia)
    bpy.ops.render.render(animation=True)
    for n in range(1, tempo["n"] + 1):
        arquivo = pasta / f"{n:04d}.png"
        if not arquivo.is_file():
            arquivo.hardlink_to(pasta / f"{1+(n-1)//passo*passo:04d}.png")
        if not png_inteiro(arquivo):
            raise RuntimeError(f"PNG inválido em {sid}: {arquivo.name}")
    print(f"{sid}: {tempo['n']} PNGs completos", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cenas", nargs="+", choices=[f"s{i}" for i in range(1,10)])
    parser.add_argument("--testar", action="store_true")
    parser.add_argument("--largura", type=int, default=1080, choices=(360,540,720,1080))
    parser.add_argument("--amostras", type=int, default=8)
    parser.add_argument("--passo", type=int, default=2)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.amostras < 1 or args.passo < 1:
        parser.error("amostras e passo devem ser positivos")
    tempos = carregar_tempos(EPISODIO)
    for sid in args.cenas:
        renderizar(sid, tempos[sid], args)


if __name__ == "__main__":
    main()
