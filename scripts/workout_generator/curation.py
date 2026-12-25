"""Lê a curadoria do gerador de treinos. Usado por build_workout_catalog.py e validate_workout_generator.py."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
LEVELS = {"b": "beginner", "i": "intermediate", "a": "advanced"}
SUPPORTS = {
    "B": "bench",
    "I": "incline_bench",
    "F": "pullup_bar",
    "P": "dip_bars",
    "A": "anchor",
    "G": "gym",
}
# movimento -> trabalha várias articulações (compound) ou uma só (isolation)
COMPOUND = {
    "horizontal_push", "incline_push", "decline_push", "vertical_pull", "row",
    "overhead_push", "triceps_press", "squat", "lunge", "hip_hinge", "hip_extension", "step_up",
}
ISOLATION = {
    "chest_fly", "chest_pullover", "lat_isolation", "back_extension", "scapular", "shrug", "lateral_raise", "rear_delt",
    "front_raise", "curl", "supported_curl", "hammer_curl", "reverse_curl", "triceps_pushdown",
    "overhead_extension", "lying_extension", "kickback_triceps", "wrist_flexion", "wrist_extension",
    "grip", "anti_movement", "trunk_flexion", "rotation", "leg_raise", "knee_extension", "adduction",
    "knee_flexion", "abduction", "kickback_glute", "calf_standing", "calf_seated",
}


def load_rows() -> dict[str, dict[str, Any]]:
    """slug -> classificação, na ordem do arquivo."""
    rows: dict[str, dict[str, Any]] = {}
    group = ""
    for number, line in enumerate((HERE / "curadoria.txt").read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if line.startswith("## "):
            group = line[3:]
            continue
        if not line or line.startswith("#"):
            continue
        slug, pattern, family, level, *rest = line.split("|")
        supports = rest[0] if rest else "-"
        flag = rest[1] if len(rest) > 1 else ""
        where = f"curadoria.txt:{number} ({slug})"
        if slug in rows:
            raise ValueError(f"{where}: repetido")
        if pattern not in COMPOUND | ISOLATION:
            raise ValueError(f"{where}: movimento desconhecido {pattern!r}")
        if level not in LEVELS or flag not in ("", "u") or set(supports) - set(SUPPORTS) - {"-"}:
            raise ValueError(f"{where}: nível, apoio ou marca inválida")
        rows[slug] = {
            "muscle_group": group,
            "movement_pattern": pattern,
            "mechanic": "compound" if pattern in COMPOUND else "isolation",
            "variation_family": family,
            "level": LEVELS[level],
            "requirements": sorted(SUPPORTS[c] for c in supports if c != "-"),
            "is_unilateral": flag == "u",
        }
    return rows


def load_corrections() -> dict[str, dict[str, str]]:
    """Correções de nível, equipamento e grupo que valem para o app todo."""
    fixes: dict[str, dict[str, str]] = json.loads((HERE / "correcoes.json").read_text(encoding="utf-8"))
    for slug, row in load_rows().items():
        if "level" in fixes.get(slug, {}):
            raise ValueError(f"{slug}: o nível já vem da curadoria, tire de correcoes.json")
        fixes[slug] = {**fixes.get(slug, {}), "level": row["level"]}
    return fixes
