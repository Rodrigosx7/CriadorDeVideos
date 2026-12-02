"""Monta uma folha de revisão, com quadros numerados extraídos de um vídeo local."""
import argparse
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("tempos", type=float, nargs="+", help="Instantes, em segundos, separados por espaço")
    args = parser.parse_args()
    if any(t < 0 for t in args.tempos):
        parser.error("Os instantes devem ser positivos ou zero.")
    width, height, label = 240, 426, 30
    cols = min(4, len(args.tempos))
    rows = (len(args.tempos) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * width, rows * (height + label)), "#161b22")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=15)
    for i, time in enumerate(args.tempos):
        frame = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", str(time), "-i", str(args.video),
             "-frames:v", "1", "-vf", "scale=240:426:force_original_aspect_ratio=decrease",
             "-f", "image2pipe", "-c:v", "png", "pipe:1"],
            check=True, capture_output=True,
        ).stdout
        if not frame:
            parser.error(f"Nenhum quadro em {time:.3f} s.")
        x = i % cols * width
        y = i // cols * (height + label)
        draw.text((x + 9, y + 6), f"{i + 1:02d}   {time:.2f} s", font=font, fill="#f8d794")
        with Image.open(BytesIO(frame)) as img:
            sheet.paste(img, (x + (width-img.width)//2, y + label + (height-img.height)//2))
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    with args.saida.open("xb") as output:
        sheet.save(output, format="PNG")


if __name__ == "__main__":
    main()
