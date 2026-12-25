#!/usr/bin/env bash
# Renderiza os movimentos, um por vez e com pouca CPU, para o computador continuar utilizável.
# Uso: render.sh [slug ...]      Sem argumentos: só o que falta. Pode ser interrompido e retomado.
# Quadros em $GRANDFIT_MOTION_CACHE/frames/<slug>/NN.png; loop.txt marca o exercício como completo.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cache="${GRANDFIT_MOTION_CACHE:-$HOME/.cache/grandfit-anim}"
blender="$(ls -d "$cache"/blender/*/blender | tail -1)"
slugs=("$@")
if [ $# -eq 0 ]; then
  while read -r s; do [ -f "$cache/frames/$s/loop.txt" ] || slugs+=("$s"); done < <(grep -hoP '^@move\("\K[^"]+' "$here"/moves*.py)
fi
[ ${#slugs[@]} -gt 0 ] || { echo "Nada a renderizar."; exit 0; }
nice -n 10 "$blender" -b --factory-startup -t 2 -P "$here/engine.py" -- --out "$cache/frames" "${slugs[@]}" 2>&1 |
  grep --line-buffered -E '^(OK|ERRO)|Error'
