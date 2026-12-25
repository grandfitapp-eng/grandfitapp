#!/usr/bin/env python3
"""Desenha os ícones instaláveis do site com as cores de frontend/public/favicon.svg.

Uso: python3 scripts/icones_app.py  (precisa do Pillow)
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from PIL import Image, ImageDraw

PUBLICO = Path(__file__).resolve().parents[1] / "frontend/public"
CORES = [
    tuple(int(c[i : i + 2], 16) for i in (0, 2, 4))
    for c in re.findall(r'stop-color="#([0-9A-F]{6})"', (PUBLICO / "favicon.svg").read_text(encoding="utf-8"))
]


def fundo(lado: int) -> Image.Image:
    """Degradê do canto de baixo, à esquerda, para o canto de cima, à direita."""
    inicio, meio, fim = CORES
    rampa = []
    for i in range(2 * lado - 1):
        t = i / (2 * lado - 2) * 2
        a, b, parte = (inicio, meio, t) if t <= 1 else (meio, fim, t - 1)
        rampa.append(tuple(round(x + (y - x) * parte) for x, y in zip(a, b)))
    imagem = Image.new("RGB", (lado, lado))
    imagem.putdata([rampa[x + lado - 1 - y] for y in range(lado) for x in range(lado)])
    return imagem


def icone(lado: int, escala: float = 1, cantos: bool = False) -> Image.Image:
    grande = lado * 4
    u = grande / 64 * escala
    centro = grande / 2
    clara = Image.new("L", (grande, grande))
    desenho = ImageDraw.Draw(clara)

    def disco(x: float, y: float, raio: float, tom: int) -> None:
        desenho.ellipse((x - raio, y - raio, x + raio, y + raio), fill=tom)

    disco(centro, centro, 21 * u, 71)
    arco = math.degrees(math.atan2(7.8, -16.2))
    desenho.pieslice((centro - 21 * u, centro - 21 * u, centro + 21 * u, centro + 21 * u), -90, arco, fill=255)
    disco(centro, centro, 15 * u, 0)
    for graus in (-90, arco):
        disco(centro + 18 * u * math.cos(math.radians(graus)), centro + 18 * u * math.sin(math.radians(graus)), 3 * u, 255)
    disco(centro, centro, 4.5 * u, 255)

    imagem = fundo(lado)
    imagem.paste((255, 255, 255), mask=clara.resize((lado, lado), Image.Resampling.LANCZOS))
    if cantos:
        forma = Image.new("L", (grande, grande))
        ImageDraw.Draw(forma).rounded_rectangle((0, 0, grande - 1, grande - 1), grande / 4, fill=255)
        imagem.putalpha(forma.resize((lado, lado), Image.Resampling.LANCZOS))
    return imagem


if __name__ == "__main__":
    pasta = PUBLICO / "icons"
    icone(180).save(pasta / "apple-touch-icon.png", optimize=True)
    icone(192, cantos=True).save(pasta / "icon-192.png", optimize=True)
    icone(512, cantos=True).save(pasta / "icon-512.png", optimize=True)
    icone(512, 0.8).save(pasta / "icon-512-maskable.png", optimize=True)
