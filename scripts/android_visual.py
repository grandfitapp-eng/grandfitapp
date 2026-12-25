#!/usr/bin/env python3
"""Gera as cores e os ícones do app Android a partir dos arquivos do app do navegador.

Uso: python3 scripts/android_visual.py [--check]
Com --check, falha se os arquivos gerados estiverem diferentes.
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / "frontend/src/styles/tokens.css"
ICONS = ROOT / "frontend/src/lib/icons/paths.ts"
OUT = ROOT / "android/app/src/main/kotlin/app/grandfit/ui"
HEAD = "// Gerado por scripts/android_visual.py. Não editar à mão.\npackage app.grandfit.ui\n\n"


def camel(name: str) -> str:
    first, *rest = name.split("-")
    return first + "".join(p.capitalize() for p in rest)


def argb(lum: float, chroma: float, hue: float, alpha: float) -> str:
    """OKLCH para sRGB, com o mesmo corte por canal que o navegador faz."""
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
    l_ = (lum + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (lum - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (lum - 0.0894841775 * a - 1.2914855480 * b) ** 3
    linear = (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )

    def channel(v: float) -> int:
        v = min(1.0, max(0.0, v))
        v = 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
        return round(v * 255)

    return "0x%02X%02X%02X%02X" % (round(alpha * 255), *map(channel, linear))


def palette(css: str) -> dict[str, str]:
    found = {}
    for name, value in re.findall(r"--([a-z0-9-]+):\s*oklch\(([^)]+)\);", css):
        numbers, _, alpha = value.partition("/")
        lum, chroma, hue = map(float, numbers.split())
        found[camel(name)] = argb(lum, chroma, hue, float(alpha or 1))
    return found


def colors() -> str:
    css = TOKENS.read_text(encoding="utf-8")
    light_css, dark_css = css.split("[data-theme='dark']")
    light, dark = palette(light_css), palette(dark_css)
    if light.keys() != dark.keys():
        raise SystemExit(f"Cores sem par: {sorted(light.keys() ^ dark.keys())}")
    fields = "".join(f"    val {n}: Color,\n" for n in light)

    def build(name: str, values: dict[str, str]) -> str:
        return f"val {name} = Cores(\n" + "".join(f"    {n} = Color({v}),\n" for n, v in values.items()) + ")\n"

    return (
        HEAD
        + "import androidx.compose.runtime.Immutable\nimport androidx.compose.ui.graphics.Color\n\n"
        + f"@Immutable\nclass Cores(\n{fields})\n\n{build('CoresClaras', light)}\n{build('CoresEscuras', dark)}"
    )


def icons() -> str:
    source = ICONS.read_text(encoding="utf-8")
    table = dict(re.findall(r"^  ([a-z]): '#([0-9A-F]{6})'", source, re.M))
    body = []
    for name, parts in re.findall(r"^  '([a-z0-9-]+)': \[(.*)\],?$", source, re.M):
        strokes = []
        for part in re.findall(r"\{ (d: .*?) \}", parts):
            field = dict(re.findall(r"(\w): '?([^',]+)'?", part))
            args = [f'"{field["d"]}"']
            if "c" in field:
                args.append("cor = 0" if field["c"] == "f" else f"cor = 0xFF{table[field['c']]}")
            args += [f"largura = {field['w']}f"] if "w" in field else []
            args += [f"opacidade = {field['o']}f"] if "o" in field else []
            strokes.append(f"Traco({', '.join(args)})")
        body.append((name, "32f", strokes))
    body += [(name, "256f", [f'Traco("{d}")']) for name, d in re.findall(r"^  '([a-z0-9-]+)': '([^']+)',?$", source, re.M)]
    if len(body) < 60 or not all(strokes for _, _, strokes in body):
        raise SystemExit("Ícones não reconhecidos em paths.ts")
    # Cada ícone só é montado quando aparece pela primeira vez.
    lines = "".join(
        f"    val {camel(name)} by lazy(LazyThreadSafetyMode.NONE) {{\n        Icone(\n            {side},\n"
        + "".join(f"            {s},\n" for s in strokes) + "        )\n    }\n"
        for name, side, strokes in body
    )
    return HEAD + "/** Os ícones do GrandFit, os mesmos do app do navegador. */\nobject Icones {\n" + lines + "}\n"


def main() -> int:
    stale = []
    for file, text in ((OUT / "Cores.kt", colors()), (OUT / "Icones.kt", icons())):
        if "--check" in sys.argv:
            if not file.exists() or file.read_text(encoding="utf-8") != text:
                stale.append(file.name)
        else:
            file.write_text(text, encoding="utf-8")
    if stale:
        print(f"Desatualizado: {', '.join(stale)}. Rode python3 scripts/android_visual.py")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
