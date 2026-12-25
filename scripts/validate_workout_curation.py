#!/usr/bin/env python3
"""Valida os textos PT-BR dos exercícios em scripts/workout_curation/*.json.

Uso: python3 scripts/validate_workout_curation.py [arquivo.json ...]
Sem argumentos, valida todos os arquivos e a unicidade entre eles e CURATED_BR.
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_workout_catalog import CURATED_BR, strip_accents  # noqa: E402

CURATION_DIR = Path(__file__).resolve().parent / "workout_curation"
MUSCLES = {
    "chest", "back", "quads", "hamstrings", "glutes", "shoulders", "biceps",
    "triceps", "forearms", "core", "calves", "cardio", "mobility",
}
EQUIPMENT = {
    "bodyweight", "dumbbell", "barbell", "machine", "cable", "kettlebell",
    "band", "bench", "other",
}
TRACKING = {"weight_reps", "bodyweight_reps", "assisted_reps", "duration", "distance_duration"}
KEYS = {"name_pt", "aliases", "instructions", "mistakes", "muscle_group", "equipment", "tracking_mode"}

# Palavras inglesas que não são usadas em academia brasileira.
ENGLISH = set(
    """the with and from arm arms leg legs side rear front straight stretch superior-body lateral-raise
    stiff-legged fours jogging blocks chair advanced stomach reverse close wide seated lying standing
    floor ball band bands chain chains pull push over under head behind neck back shoulder hip hips
    knee knees ankle raise raises curl curls row rows extension bent single double alternating internal
    external medicine walk walking split muscle hammer throw kick crunch circles circle high low
    feet elevated machine cable inverted twist roll stance deficit partial board pin rack linear dynamic
    hold drag carry farmer thigh calf calves groin swimming water rope grip bench chest upper lower
    body press-down pushdown pulldown lunge squat squats deadlift shrug fly flye flyes dip dips
    stretching barrara elevaçãos your you""".split()
)


def words(text: str) -> list[str]:
    return re.findall(r"[a-záàâãéêíóôõúç\-]+", text.lower())


def check_item(ex_id: str, item: dict) -> list[str]:
    errs: list[str] = []
    extra = set(item) - KEYS
    if extra:
        errs.append(f"chaves desconhecidas {sorted(extra)}")
    name = item.get("name_pt", "")
    if not 3 <= len(name) <= 70:
        errs.append(f"name_pt com {len(name)} caracteres (3 a 70)")
    if name and (name != name.strip() or not name[0].isupper()):
        errs.append("name_pt deve começar com maiúscula e sem espaço sobrando")
    if "," in name or "/" in name:
        errs.append("name_pt não deve ter vírgula nem barra")
    if not isinstance(item.get("aliases"), str) or not item["aliases"].strip():
        errs.append("aliases vazio")
    steps, mistakes = item.get("instructions") or [], item.get("mistakes") or []
    if not 3 <= len(steps) <= 5:
        errs.append(f"{len(steps)} passos (3 a 5)")
    if not 2 <= len(mistakes) <= 3:
        errs.append(f"{len(mistakes)} erros comuns (2 ou 3)")
    for text in [*steps, *mistakes]:
        if not 20 <= len(text) <= 190:
            errs.append(f"texto com {len(text)} caracteres (20 a 190): {text[:50]!r}")
        if not text.endswith(".") or not text[0].isupper():
            errs.append(f"deve começar com maiúscula e terminar com ponto: {text[:50]!r}")
    for text in [name, *steps, *mistakes]:
        # "Leg press" é o nome usado no Brasil.
        leaked = sorted(set(words(re.sub(r"(?i)leg press", "", text))) & ENGLISH)
        if leaked:
            errs.append(f"inglês {leaked} em {text[:60]!r}")
    for key, allowed in (("muscle_group", MUSCLES), ("equipment", EQUIPMENT), ("tracking_mode", TRACKING)):
        if key in item and item[key] not in allowed:
            errs.append(f"{key} inválido: {item[key]}")
    return errs


def main() -> int:
    files = [Path(p) for p in sys.argv[1:]] or sorted(CURATION_DIR.glob("*.json"))
    problems = 0
    names: dict[str, list[str]] = collections.defaultdict(list)
    guides: dict[tuple[str, ...], list[str]] = collections.defaultdict(list)
    for ex_id, cur in CURATED_BR.items():
        names[strip_accents(cur["name_pt"])].append(ex_id)
        guides[tuple(cur["instructions"])].append(ex_id)
    total = 0
    for path in files:
        for ex_id, item in json.loads(path.read_text(encoding="utf-8")).items():
            total += 1
            for err in check_item(ex_id, item):
                problems += 1
                print(f"{path.name} · {ex_id}: {err}")
            names[strip_accents(item.get("name_pt", ""))].append(ex_id)
            guides[tuple(item.get("instructions") or [])].append(ex_id)
    for label, table in (("nome repetido", names), ("passo a passo repetido", guides)):
        for key, ids in table.items():
            if len(ids) > 1:
                problems += 1
                print(f"{label}: {ids} -> {key if isinstance(key, str) else key[0]!r}")
    print(f"{total} exercícios verificados, {problems} problema(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
