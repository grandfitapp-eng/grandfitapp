"""Liga as demonstrações prontas ao catálogo dos dois apps.

Uso: python3 scripts/exercise_motion/publish.py ENTREGAS PACOTE

ENTREGAS é a pasta com os artefatos `demo-*` baixados do GitHub (cada um com o seu `nomes.json`).
PACOTE recebe `media/exercises/...`, pronto para virar o `midias.tar` do lançamento de mídias.
O nome do arquivo leva um resumo do conteúdo, porque o app guarda a mídia no aparelho pelo endereço:
animação nova precisa de endereço novo. `backend/data/workout_motion.json` registra os nomes em uso
e é lido também por `build_workout_catalog.py`. Exercício sem arquivo novo interrompe tudo.
"""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "backend/data/workout_motion.json"
CATALOG = ROOT / "backend/data/workout_exercises_br.json"
OFFLINE = [ROOT / "frontend/src/lib/db/workoutSeedFallback.ts", ROOT / "android/app/src/main/assets/exercicios.json"]


def main(source: str, package: str) -> None:
    names: dict[str, str] = {}
    folder: dict[str, Path] = {}
    for f in sorted(Path(source).rglob("nomes.json"), key=lambda f: f.stat().st_mtime):  # a entrega mais nova vence
        for slug, digest in json.loads(f.read_text()).items():
            names[slug], folder[slug] = digest, f.parent
    missing = set(json.loads(MANIFEST.read_text())) - set(names)
    if missing:
        raise SystemExit(f"Faltam {len(missing)}: {' '.join(sorted(missing))}")
    media = Path(package) / "media/exercises"
    media.mkdir(parents=True)
    for slug, digest in names.items():
        for tail in ("", "-mini", "-poster"):
            shutil.copyfile(folder[slug] / f"{slug}-motion-{digest}{tail}.webp", media / f"{slug}-motion-{digest}{tail}.webp")
    MANIFEST.write_text(json.dumps(names, indent=2, sort_keys=True) + "\n")

    catalog = json.loads(CATALOG.read_text())
    for e in catalog:
        if e["slug"] in names:
            base = f"/media/exercises/{e['slug']}-motion-{names[e['slug']]}"
            e.update(media_kind="webp", media_url=f"{base}.webp", poster_url=f"{base}-poster.webp")
    CATALOG.write_text(json.dumps(catalog, ensure_ascii=False, separators=(",", ":")))
    for file in OFFLINE:
        text = file.read_text()
        for slug, digest in names.items():
            base = f"/media/exercises/{slug}"
            text = re.sub(rf'"{re.escape(base)}(?:-motion-[0-9a-f]{{8}})?(-poster)?\.webp"', rf'"{base}-motion-{digest}\1.webp"', text)
        file.write_text(text)
    print(f"{len(names)} exercícios, {sum(f.stat().st_size for f in media.iterdir()) / 1024 / 1024:.0f} MB")


if __name__ == "__main__":
    main(*sys.argv[1:3])
