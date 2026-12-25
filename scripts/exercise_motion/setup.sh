#!/usr/bin/env bash
# Prepara a pasta de trabalho das animações: Blender portátil e corpo humano do MakeHuman (CC0).
# Nada é instalado no sistema; tudo fica em $GRANDFIT_MOTION_CACHE (~1,5 GB).
set -euo pipefail
cache="${GRANDFIT_MOTION_CACHE:-$HOME/.cache/grandfit-anim}"
blender=blender-4.5.18-linux-x64
mh_commit=a8bc2d54ff0ac92e78ff71431b1023eda42bf482
mkdir -p "$cache/blender" "$cache/mh"

if [ ! -x "$cache/blender/$blender/blender" ]; then
  base=https://download.blender.org/release/Blender4.5
  cd "$cache/blender"
  curl -fO "$base/$blender.tar.xz"
  curl -fs "$base/blender-4.5.18.sha256" | grep "$blender.tar.xz" | sha256sum -c -
  tar xf "$blender.tar.xz" && rm "$blender.tar.xz"
fi

cd "$cache/mh"
raw="https://raw.githubusercontent.com/makehumancommunity/makehuman/$mh_commit"
data="$raw/makehuman/data"
for url in "$raw/LICENSE.ASSETS.md" "$data/3dobjs/base.obj" "$data/rigs/default.mhskel" "$data/rigs/default_weights.mhw" \
  "$data/targets/macrodetails/"{caucasian-male-young,universal-male-young-averagemuscle-averageweight,universal-male-young-maxmuscle-averageweight}.target; do
  [ -f "$(basename "$url")" ] || curl -fsO "$url"
done
echo "Pronto em $cache"
