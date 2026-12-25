"""Folha de conferência: um exercício por linha de quadros, sobre fundo claro ou escuro."""
import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw

out, src, cols, bg, *slugs = sys.argv[1:]
names = {e["slug"]: e["name_pt"] for e in json.load(open(Path(__file__).resolve().parents[2] / "backend/data/workout_exercises_br.json"))}
cols, src = int(cols), Path(src)
fill, ink = ((236, 239, 243), "black") if bg == "claro" else ((40, 45, 54), "white")
sets = [[Image.open(p).convert("RGBA") for p in sorted((src / s).glob("*.png"))] for s in slugs]
w, h = 250, 167
n = max(map(len, sets))
rows = -(-len(slugs) // cols)
S = Image.new("RGB", (cols * n * w, rows * (h + 16)), fill)
d = ImageDraw.Draw(S)
from PIL import ImageFont
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 11)
for i, (s, ims) in enumerate(zip(slugs, sets)):
    x, y = (i % cols) * n * w, (i // cols) * (h + 16)
    for k, im in enumerate(ims):
        im = im.resize((w, h))
        S.paste(im, (x + k * w, y + 16), im)
    d.text((x + 4, y + 2), f"{s} | {names[s]}", fill=ink, font=font)
S.save(out)
