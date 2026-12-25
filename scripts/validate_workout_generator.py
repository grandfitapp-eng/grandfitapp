#!/usr/bin/env python3
"""Confere a curadoria do gerador de treinos e grava backend/data/workout_generator_br.json.

Uso: python3 scripts/validate_workout_generator.py [--write]
Sem --write, falha se o arquivo gravado estiver diferente da curadoria.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from workout_generator.curation import load_rows

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "backend/data/workout_exercises_br.json"
OUT = ROOT / "backend/data/workout_generator_br.json"
GROUPS = ["chest", "back", "shoulders", "biceps", "triceps", "forearms", "core", "quads", "hamstrings", "glutes", "calves"]
EQUIPMENT = ["bodyweight", "dumbbell", "barbell", "machine", "cable", "kettlebell", "band", "other"]
RANK = {"beginner": 0, "intermediate": 1, "advanced": 2}
# Nunca podem ser escolhidos sozinhos pelo app (plano, seção 6.1).
FORBIDDEN = re.compile(
    r"nuca|pescoço|arranco|arremesso|clean|snatch|jerk|salto|explosiv|guilhotina|corrente|parceiro|trenó", re.I
)


def main() -> int:
    catalog = {c["slug"]: c for c in json.loads(CATALOG.read_text(encoding="utf-8"))}
    rows = load_rows()
    errors: list[str] = []
    for slug, row in rows.items():
        item = catalog.get(slug)
        if item is None:
            errors.append(f"{slug}: não existe no catálogo")
            continue
        if item["muscle_group"] != row["muscle_group"]:
            errors.append(f"{slug}: grupo {item['muscle_group']} no catálogo e {row['muscle_group']} na curadoria")
        if item["level"] != row["level"]:
            errors.append(f"{slug}: nível {item['level']} no catálogo e {row['level']} na curadoria")
        if FORBIDDEN.search(item["name_pt"]):
            errors.append(f"{slug}: {item['name_pt']!r} não pode ser escolhido pelo gerador")
    if errors:
        print("\n".join(errors))
        return 1

    data = [
        {
            "slug": slug,
            "mechanic": r["mechanic"],
            "movement_pattern": r["movement_pattern"],
            "variation_family": r["variation_family"],
            "requirements": r["requirements"],
            "is_unilateral": r["is_unilateral"],
            "generator_status": "eligible" if r["level"] == "beginner" else "experienced_only",
        }
        for slug, r in rows.items()
    ]
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("},{", "},\n{") + "\n"
    if "--write" in sys.argv:
        OUT.write_text(text, encoding="utf-8")
    elif not OUT.is_file() or OUT.read_text(encoding="utf-8") != text:
        print(f"{OUT.relative_to(ROOT)} está desatualizado: rode de novo com --write")
        return 1

    print(f"{len(rows)} exercícios liberados de {len(catalog)}, em {len({r['variation_family'] for r in rows.values()})} famílias")
    for title, limit, home in (
        ("iniciante, em casa, sem apoios", 0, True),
        ("iniciante, com todos os apoios", 0, False),
        ("avançado, com todos os apoios", 2, False),
    ):
        print(f"\nFamílias por parte do corpo: {title}")
        print(" " * 12 + "".join(f"{g[:6]:>8}" for g in GROUPS))
        for equipment in EQUIPMENT:
            counts = [
                len({
                    r["variation_family"]
                    for s, r in rows.items()
                    if r["muscle_group"] == g
                    and catalog[s]["equipment"] == equipment
                    and RANK[r["level"]] <= limit
                    and not (home and r["requirements"])
                })
                for g in GROUPS
            ]
            print(f"{equipment:<12}" + "".join(f"{n or '-':>8}" for n in counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
