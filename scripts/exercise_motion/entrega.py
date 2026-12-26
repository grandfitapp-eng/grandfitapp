"""Monta os arquivos finais de cada exercício a partir dos quadros do estúdio.

    python3 entrega.py QUADROS SAIDA

Para cada exercício saem três WebP com fundo transparente: a animação completa (com a janela de
perto), a miniatura das listas (só o corpo, cortada bem junto) e a imagem parada. O nome leva um
resumo do conteúdo, porque o app guarda a mídia no aparelho pelo endereço.
"""
import hashlib
import io
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw

FULL, MINI = (1080, 720), (216, 144)
FRAME_MS, HOLD_START_MS, HOLD_END_MS = 70, 420, 360
BORDER, FILL = (0, 176, 88, 255), (128, 150, 140, 40)


def tidy(im, size=None):
    """Ajusta o tamanho e apaga a cor onde a imagem é transparente."""
    if size and im.size != size:
        im = im.resize(size, Image.Resampling.LANCZOS)
    alpha = im.getchannel("A")
    out = Image.composite(im.convert("RGB"), Image.new("RGB", im.size), alpha.point(lambda v: 255 if v else 0))
    out.putalpha(alpha)
    return out


def window(base, near, q):
    """Cola a janela de perto no canto escolhido pelo estúdio."""
    w, h = base.size
    s, gap = round(q["window"] * h), round(q["gap"] * h)
    x = gap if q["side"] < 0 else w - gap - s
    y = gap if q["top"] > 0 else h - gap - s
    big = Image.new("L", (s * 4, s * 4), 0)
    ImageDraw.Draw(big).rounded_rectangle([0, 0, s * 4 - 1, s * 4 - 1], 30 * 4, fill=255)
    shape = big.resize((s, s), Image.Resampling.LANCZOS)
    card = Image.new("RGBA", (s, s), FILL)
    card.alpha_composite(tidy(near, (s, s)))
    line = Image.new("L", (s * 4, s * 4), 0)
    ImageDraw.Draw(line).rounded_rectangle([6, 6, s * 4 - 7, s * 4 - 7], 29 * 4, outline=255, width=16)
    card.paste(BORDER, (0, 0), line.resize((s, s), Image.Resampling.LANCZOS))
    card.putalpha(ImageChops.multiply(card.getchannel("A"), shape))
    out = base.copy()
    out.paste(Image.new("RGBA", (s, s)), (x, y), shape)  # a janela cobre o que estiver atrás
    out.alpha_composite(card, (x, y))
    return out


def shadowed(im, path):
    """Põe a sombra do chão por baixo, em degraus finos demais para o olho e leves para o arquivo."""
    s = Image.fromarray(np.load(path), "F").resize(im.size, Image.Resampling.BICUBIC)
    s = (np.round(np.asarray(s).clip(0, 252) / 3) * 3).astype(np.uint8)
    a = np.asarray(im.getchannel("A")).astype(np.float32)
    edge = (a > 0) & (a < 255)
    im = im.copy()
    im.putalpha(Image.fromarray(np.where(edge, np.round(a / 17) * 17, a).astype(np.uint8), "L"))
    out = Image.new("RGBA", im.size)
    out.putalpha(Image.fromarray(s, "L"))
    out.alpha_composite(im)
    return out


def body_box(frames):
    """Menor recorte 3:2 que contém o corpo e o aparelho em todos os quadros, sem contar a sombra."""
    box = None
    for f in frames:
        b = f.getchannel("A").point(lambda v: 255 if v > 200 else 0).getbbox()
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    x0, y0, x1, y1 = box
    w, h = (x1 - x0) * 1.06, (y1 - y0) * 1.06
    w, h = max(w, h * 1.5), max(h, w / 1.5)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return tuple(round(v) for v in (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))


def webp(im, **options):
    out = io.BytesIO()
    im.save(out, "WEBP", method=6, **options)
    return out.getvalue()


def encode(folder):
    q = json.loads((folder / "quadro.json").read_text())
    wide = [Image.open(p).convert("RGBA") for p in sorted(folder.glob("[0-9][0-9].png"))]
    near = [Image.open(p).convert("RGBA") for p in sorted(folder.glob("[0-9][0-9]-perto.png"))]
    if q["loop"] == "cycle":
        order, still = list(range(len(wide))), len(wide) // 4
        times = [FRAME_MS] * len(order)
    else:
        order, still = [*range(len(wide)), *range(len(wide) - 2, 0, -1)], len(wide) - 1
        times = [FRAME_MS] * len(order)
        times[0], times[len(wide) - 1] = HOLD_START_MS, HOLD_END_MS
    crop = body_box(wide)
    mini = [tidy(w.crop(crop), MINI) for w in wide]  # pequena demais para a sombra: sem ela fica limpa e leve
    wide = [shadowed(w, folder / f"{i:02d}-sombra.npy") for i, w in enumerate(wide)]
    full = [window(tidy(w, FULL), n, q) for w, n in zip(wide, near)]
    files = {}
    for tail, ims, quality, alpha in (("", full, 58, 100), ("-mini", mini, 45, 50)):
        first, *rest = [ims[i] for i in order]
        files[tail] = webp(first, save_all=True, append_images=rest, duration=times, loop=0, quality=quality, alpha_quality=alpha)
    files["-poster"] = webp(full[still], quality=82, alpha_quality=100)
    return folder.name, hashlib.sha256(b"".join(files.values())).hexdigest()[:8], files


def main(src, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    folders = sorted(p.parent for p in Path(src).glob("*/quadro.json"))
    names, total = {}, {}
    with ProcessPoolExecutor() as pool:
        for slug, digest, files in pool.map(encode, folders):
            names[slug] = digest
            for tail, data in files.items():
                (out / f"{slug}-motion-{digest}{tail}.webp").write_bytes(data)
                total[tail] = total.get(tail, 0) + len(data)
    (out / "nomes.json").write_text(json.dumps(names, indent=1, sort_keys=True))
    for tail, size in total.items():
        print(f"{tail or 'completa':>9}: {len(names)} arquivos, média {size / 1024 / max(1, len(names)):.0f} KB")


if __name__ == "__main__":
    main(*sys.argv[1:3])
