"""Lista os exercícios em que um lado do corpo trabalha mais: é neles que a janela de perto pode mostrar o lado errado.

Uso (dentro do Blender): blender -b -P lados.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import engine as E  # noqa: E402

scope = {**{k: getattr(E, k) for k in dir(E) if not k.startswith("__")}, "__name__": "moves"}
for f in sorted(E.HERE.glob("moves*.py")):
    exec(compile(f.read_text(), f.name, "exec"), scope)
near = {(k, s): np.flatnonzero(np.linalg.norm(E.V - E.hd(f"{b}.{s}"), axis=1) < 0.06) for k, b in (("mão", "wrist"), ("pé", "foot")) for s in "LR"}
info = {e["slug"]: e for e in json.load(open(E.CATALOG))}
for slug, move in sorted(scope["MOVES"].items()):
    try:
        shapes = [E.skin(*E.solve(move["pose"](t))) for t in ([0.0, 0.33, 0.66] if move.get("cycle") else [0.0, 0.5, 1.0])]
        stir = {k: float(np.std([x[i] for x in shapes], 0).sum(-1).mean()) for k, i in near.items()}
        for part in ("mão", "pé"):
            a, b = stir[part, "L"], stir[part, "R"]
            if max(a, b) > 0.03 and min(a, b) < 0.75 * max(a, b):
                print("LADO", slug, part, "esquerda" if a > b else "direita", f"{a:.2f} {b:.2f}", ",".join(info[slug]["primary_muscles"]), flush=True)
    except Exception as e:
        print("SEM LADO", slug, repr(e), flush=True)
