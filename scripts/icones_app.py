#!/usr/bin/env python3
"""Desenha os ícones instaláveis do site com as cores e o símbolo de frontend/public/favicon.svg.

Uso: python3 scripts/icones_app.py  (precisa do Pillow)
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from PIL import Image, ImageDraw

PUBLICO = Path(__file__).resolve().parents[1] / "frontend/public"
SVG = (PUBLICO / "favicon.svg").read_text(encoding="utf-8")
CORES = [
    tuple(int(c[i : i + 2], 16) for i in (0, 2, 4))
    for c in re.findall(r'stop-color="#([0-9A-F]{6})"', SVG)
]

HALTER = [tuple(map(float, r)) for r in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)" rx="([\d.]+)"', SVG)]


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

    def ponto(x: float, y: float) -> tuple[float, float]:
        return centro + (x - 32) * u, centro + (y - 32) * u

    # O G: um arco com pontas redondas e o halter no lugar da barra da letra.
    raio, meia = 18.5, 3.5
    inicio, fim = (math.degrees(math.atan2(y - 32, x - 32)) for x, y in ((50.4, 34), (45.9, 19.8)))
    desenho.pieslice((*ponto(32 - raio - meia, 32 - raio - meia), *ponto(32 + raio + meia, 32 + raio + meia)), inicio, fim, fill=255)
    desenho.ellipse((*ponto(32 - raio + meia, 32 - raio + meia), *ponto(32 + raio - meia, 32 + raio - meia)), fill=0)
    for graus in (inicio, fim):
        x, y = (32 + raio * eixo(math.radians(graus)) for eixo in (math.cos, math.sin))
        desenho.ellipse((*ponto(x - meia, y - meia), *ponto(x + meia, y + meia)), fill=255)
    for x, y, largura, altura, canto in HALTER:
        desenho.rounded_rectangle((*ponto(x, y), *ponto(x + largura, y + altura)), canto * u, fill=255)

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
