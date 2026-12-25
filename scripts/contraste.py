#!/usr/bin/env python3
"""Confere a leitura das cores do app: texto 4,5:1 e formas 3:1, no claro e no escuro.

Uso: python3 scripts/contraste.py
"""

from __future__ import annotations

import sys

from android_visual import TOKENS, palette

FUNDOS = ("bgCanvas", "bgSurface")
SUAVES = {
    "accent": "accentSoft", "signalWater": "signalWaterSoft", "signalExercise": "signalExerciseSoft",
    "signalSuccess": "signalSuccessSoft", "signalFire": "signalFireSoft", "signalOver": "signalOverSoft",
    "mealBreakfast": "mealBreakfastSoft", "mealLunch": "mealLunchSoft",
    "mealSnacks": "mealSnacksSoft", "mealDinner": "mealDinnerSoft",
}
TEXTO = [(t, f) for t in ("inkPrimary", "inkSecondary", "inkTertiary") for f in (*FUNDOS, "bgWell")]
TEXTO += [(t, f) for t in (*SUAVES, "macroProtein", "macroCarb", "macroFat") for f in FUNDOS]
TEXTO += [(t, "bgWell") for t in ("macroProtein", "macroCarb", "macroFat", "signalWater", "signalSuccess", "signalExercise")]
TEXTO += [*SUAVES.items(), ("accent", "bgWell"), ("inkPrimary", "accentSoft"), ("onAccent", "accentFill")]
FORMAS = [("toggleOn", "bgSurface"), ("musclePrimary", "bgSurface"), ("muscleSupport", "bgSurface")]


def luz(cor: str) -> float:
    canais = [int(cor[i : i + 2], 16) / 255 for i in (4, 6, 8)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in canais)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    menor, maior = sorted((luz(a), luz(b)))
    return (maior + 0.05) / (menor + 0.05)


def main() -> int:
    falhas = 0
    for modo, css in zip(("claro", "escuro"), TOKENS.read_text(encoding="utf-8").split("[data-theme='dark']")):
        cores = palette(css)
        pares = [(a, cores[a], b, cores[b], 4.5) for a, b in TEXTO]
        pares += [(a, cores[a], b, cores[b], 3.0) for a, b in FORMAS]
        pares.append(("botão da chave", "0xFFFFFFFF", "toggleOn", cores["toggleOn"], 3.0))
        for a, cor_a, b, cor_b, minimo in pares:
            valor = contraste(cor_a, cor_b)
            if valor < minimo:
                falhas += 1
                print(f"{modo}: {a} sobre {b} tem {valor:.2f}; precisa de {minimo}")
    print("Leitura das cores: " + (f"{falhas} par(es) abaixo do mínimo" if falhas else "tudo certo"))
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
