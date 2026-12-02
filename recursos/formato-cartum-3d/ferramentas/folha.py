import sys, os
from PIL import Image, ImageDraw
pasta, saida = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 8
filtro = sys.argv[4] if len(sys.argv) > 4 else ''
arqs = sorted([f for f in os.listdir(pasta) if f.endswith('.png') and filtro in f], key=lambda f: float(f[1:].split('_')[0]))
w, h = 270, 480
rows = (len(arqs) + cols - 1) // cols
img = Image.new('RGB', (cols * w, rows * (h + 20)), (25, 25, 25))
d = ImageDraw.Draw(img)
for i, a in enumerate(arqs):
    im = Image.open(os.path.join(pasta, a)).convert('RGB').resize((w, h))
    x, y = (i % cols) * w, (i // cols) * (h + 20)
    img.paste(im, (x, y + 20)); d.text((x + 4, y + 4), a.split('_')[0], fill=(255, 220, 80))
img.save(saida, quality=88)
