#!/usr/bin/env bash
# Prepara a pasta de trabalho das animações: Blender portátil e corpo humano do MakeHuman (CC0).
# Nada é instalado no sistema; tudo fica em $GRANDFIT_MOTION_CACHE (~1,5 GB).
set -euo pipefail
curl() { command curl --retry 6 --retry-all-errors --retry-delay 4 "$@"; }
cache="${GRANDFIT_MOTION_CACHE:-$HOME/.cache/grandfit-anim}"
blender=blender-4.5.18-linux-x64
mkdir -p "$cache/blender"

if [ ! -x "$cache/blender/$blender/blender" ]; then
  base=https://download.blender.org/release/Blender4.5
  cd "$cache/blender"
  curl -fO "$base/$blender.tar.xz"
  curl -fs "$base/blender-4.5.18.sha256" | grep "$blender.tar.xz" | sha256sum -c -
  tar xf "$blender.tar.xz" && rm "$blender.tar.xz"
fi

# Corpo, pele, cabelo e tênis: MakeHuman (CC0). Músculos medidos: BodyParts3D, (c) The Database Center
# for Life Science, CC BY 4.0. O pacote é nosso, porque os sites de origem recusam downloads do GitHub.
if [ ! -d "$cache/packs/sys/proxymeshes" ] || [ ! -d "$cache/bp3d/obj" ]; then
  cd "$cache"
  curl -fsLO https://github.com/grandfitapp-eng/grandfitapp/releases/download/boneco-1/boneco-2.tar.xz
  echo "50fa2f41a373b8e91dd30e35026f83f31a03943dac7eed10f3adb86df036bd07  boneco-2.tar.xz" | sha256sum -c -
  tar xf boneco-2.tar.xz && rm boneco-2.tar.xz
fi
echo "Pronto em $cache"
