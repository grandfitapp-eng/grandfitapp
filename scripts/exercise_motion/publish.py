"""Transforma os quadros renderizados em WebP animado e liga cada um ao catálogo.

Uso: python3 scripts/exercise_motion/publish.py [slug ...]   (sem argumentos: todos os de moves.py)

O nome do arquivo leva um resumo do conteúdo, porque o app guarda a mídia no aparelho pelo endereço:
animação nova precisa de endereço novo. `backend/data/workout_motion.json` registra os nomes em uso
e é lido também por `build_workout_catalog.py`.
"""
import hashlib
import io
import json
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
CACHE = Path(os.environ.get("GRANDFIT_MOTION_CACHE", Path.home() / ".cache/grandfit-anim"))
MEDIA = ROOT / "frontend/public/media/exercises"
MANIFEST = ROOT / "backend/data/workout_motion.json"
CATALOG = ROOT / "backend/data/workout_exercises_br.json"
OFFLINE = ROOT / "frontend/src/lib/db/workoutSeedFallback.ts"
FRAME_MS, HOLD_START_MS, HOLD_END_MS = 80, 380, 320
FULL, MINI = (480, 320), (180, 120)  # detalhe do exercício e miniatura das listas
FAINT = 40  # sombra mais fraca que isto sai: espalhada, ela vira degraus na compressão


def tidy(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Ajusta o tamanho, encurta a sombra e apaga a cor onde a imagem é transparente."""
    im = im if im.size == size else im.resize(size, Image.Resampling.LANCZOS)
    alpha = im.getchannel("A").point(lambda v: 0 if v <= FAINT else round((v - FAINT) * 255 / (255 - FAINT)))
    out = Image.composite(im.convert("RGB"), Image.new("RGB", size), alpha.point(lambda v: 255 if v else 0))
    out.putalpha(alpha)
    return out


def webp(im: Image.Image, **options) -> bytes:
    out = io.BytesIO()
    im.save(out, "WEBP", method=6, **options)
    return out.getvalue()


def unlit(im: Image.Image) -> bool:
    """Falha rara da placa de vídeo: o corpo sai preto. Em um quadro bom, menos de 1% da figura é preta."""
    solid = [max(p[:3]) for p in im.resize((180, 120), Image.Resampling.NEAREST).getdata() if p[3] > 250]
    return sum(v < 14 for v in solid) > 0.1 * len(solid)


def encode(slug: str) -> tuple[str, str, dict[str, bytes]]:
    folder = CACHE / "frames" / slug
    frames = [Image.open(p).convert("RGBA") for p in sorted(folder.glob("*.png"))]
    if any(map(unlit, frames)):
        raise SystemExit(f"{slug}: quadro com o corpo preto; apague {folder}/loop.txt e renderize de novo")
    if (folder / "loop.txt").read_text() == "cycle":
        order, times, still = list(range(len(frames))), [FRAME_MS] * len(frames), len(frames) // 4
    else:
        order = [*range(len(frames)), *range(len(frames) - 2, 0, -1)]
        times = [FRAME_MS] * len(order)
        times[0], times[len(frames) - 1] = HOLD_START_MS, HOLD_END_MS
        still = len(frames) - 1
    files = {}
    for suffix, size, quality, alpha in (("", FULL, 60, 75), ("-mini", MINI, 50, 60)):
        sized = [tidy(f, size) for f in frames]
        first, *rest = [sized[i] for i in order]
        files[suffix] = webp(first, save_all=True, append_images=rest, duration=times, loop=0, quality=quality, alpha_quality=alpha)
    files["-poster"] = webp(tidy(frames[still], FULL), quality=78, alpha_quality=80)
    return slug, hashlib.sha256(b"".join(files.values())).hexdigest()[:8], files


def main() -> None:
    known = re.findall(r'^@move\("([^"]+)"', "\n".join(f.read_text() for f in sorted(Path(__file__).parent.glob("moves*.py"))), re.M)
    slugs = sys.argv[1:] or known
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.is_file() else {}
    MEDIA.mkdir(parents=True, exist_ok=True)
    total: dict[str, int] = {}
    with ProcessPoolExecutor(4) as pool:
        for slug, digest, files in pool.map(encode, slugs):
            for old in MEDIA.glob(f"{slug}-motion-*.webp"):
                old.unlink()
            for suffix, data in files.items():
                (MEDIA / f"{slug}-motion-{digest}{suffix}.webp").write_bytes(data)
                total[suffix] = total.get(suffix, 0) + len(data)
            manifest[slug] = digest
    MANIFEST.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")

    catalog = json.loads(CATALOG.read_text())
    for e in catalog:
        if e["slug"] in manifest:
            base = f"/media/exercises/{e['slug']}-motion-{manifest[e['slug']]}"
            e.update(media_kind="webp", media_url=f"{base}.webp", poster_url=f"{base}-poster.webp")
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")))

    text = OFFLINE.read_text()
    for slug, digest in manifest.items():
        base = f"/media/exercises/{slug}"
        text = re.sub(rf'"{base}(-motion-[0-9a-f]{{8}})?(-poster)?\.webp"', rf'"{base}-motion-{digest}\2.webp"', text)
    OFFLINE.write_text(text)
    for suffix, size in total.items():
        print(f"{suffix or 'completa':>9}: {len(slugs)} arquivos, {size / 1024 / 1024:.1f} MB, média {size / 1024 / len(slugs):.0f} KB")


if __name__ == "__main__":
    main()
