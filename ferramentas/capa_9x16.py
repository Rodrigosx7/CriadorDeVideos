"""Gera capa 1080x1920 (Reels/TikTok/Shorts) a partir de uma imagem 16:9.

Uso: python ferramentas/capa_9x16.py <imagem_16x9> <saida.png>
Conteúdo importante fica na faixa central 3:4 (y 240..1680), que aparece na grade do Instagram.
"""
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageFont

W, H = 1080, 1920
FONTE_TIT = "C:/Windows/Fonts/ariblk.ttf"
FONTE_SUB = "C:/Windows/Fonts/arialbd.ttf"
LARANJA = (242, 92, 20)
BRANCO = (255, 255, 255)

# Recorte da imagem original (1672x941) só com o motor, sem o texto gerado.
RECORTE = (150, 280, 1672, 941)
LARG_MOTOR = 1220
Y_MOTOR = 860


def ajustar(texto, fonte_path, larg_max, tam_ini):
    tam = tam_ini
    while tam > 20:
        f = ImageFont.truetype(fonte_path, tam)
        if f.getbbox(texto)[2] <= larg_max:
            return f
        tam -= 2
    return ImageFont.truetype(fonte_path, tam)


def texto_centro(d, y, texto, fonte, cor, borda=0, cor_borda=None):
    w = d.textbbox((0, 0), texto, font=fonte, stroke_width=borda)[2]
    d.text(((W - w) // 2, y), texto, font=fonte, fill=cor,
           stroke_width=borda, stroke_fill=cor_borda)


def main(entrada, saida):
    src = Image.open(entrada).convert("RGB")
    motor = src.crop(RECORTE)

    # Fundo: a própria imagem ampliada, desfocada e escurecida.
    esc = H / motor.height
    fundo = motor.resize((int(motor.width * esc), H), Image.LANCZOS)
    x0 = (fundo.width - W) // 2
    fundo = fundo.crop((x0, 0, x0 + W, H)).filter(ImageFilter.GaussianBlur(40))
    fundo = ImageEnhance.Brightness(fundo).enhance(0.35)
    base = Image.new("RGB", (W, H), (10, 18, 40))
    base = Image.blend(base, fundo, 0.8)

    # Motor nítido, com bordas superior/inferior esmaecidas.
    alt = int(motor.height * LARG_MOTOR / motor.width)
    m = motor.resize((LARG_MOTOR, alt), Image.LANCZOS)
    mask = Image.new("L", m.size, 255)
    dm = ImageDraw.Draw(mask)
    faixa = 90
    for i in range(faixa):
        v = int(255 * i / faixa)
        dm.line([(0, i), (m.width, i)], fill=v)
        dm.line([(0, alt - 1 - i), (m.width, alt - 1 - i)], fill=v)
    base.paste(m, ((W - LARG_MOTOR) // 2, Y_MOTOR), mask)

    d = ImageDraw.Draw(base)
    f_tit = ajustar("ZERO FIOS", FONTE_TIT, 960, 190)
    texto_centro(d, 300, "ZERO FIOS", f_tit, BRANCO, 12, LARANJA)
    texto_centro(d, 300 + int(f_tit.size * 1.15), "NO ROTOR", f_tit, BRANCO, 12, LARANJA)
    f_sub = ajustar("COMO ELE GIRA?", FONTE_SUB, 820, 96)
    texto_centro(d, 300 + int(f_tit.size * 2.45), "COMO ELE GIRA?", f_sub, BRANCO, 4, (10, 18, 40))

    f_arr = ImageFont.truetype(FONTE_SUB, 48)
    texto_centro(d, 1560, "@napraticaofc", f_arr, (255, 200, 170))

    base.save(saida)
    print(saida, base.size)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
