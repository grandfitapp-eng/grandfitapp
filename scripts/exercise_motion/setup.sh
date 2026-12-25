#!/usr/bin/env bash
# Prepara a pasta de trabalho das animações: Blender portátil e corpo humano do MakeHuman (CC0).
# Nada é instalado no sistema; tudo fica em $GRANDFIT_MOTION_CACHE (~1,5 GB).
set -euo pipefail
curl() { command curl --retry 6 --retry-all-errors --retry-delay 4 "$@"; }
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

# corpo musculoso, pele, olhos, cabelo e tênis: pacote oficial do MakeHuman (CC0)
if [ ! -d "$cache/packs/sys/proxymeshes" ]; then
  mkdir -p "$cache/packs/sys" && cd "$cache/packs"
  curl -fsLO https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip
  unzip -qo makehuman_system_assets_cc0.zip 'proxymeshes/male_*' 'hair/short0*' 'clothes/shoes0*' 'skins/young_*_male*' 'eyebrows/*' 'eyelashes/eyelashes01/*' 'eyes/*' 'packs/*' -d sys
  rm makehuman_system_assets_cc0.zip
fi

# músculos medidos: BodyParts3D, (c) The Database Center for Life Science, CC BY 4.0
if [ ! -d "$cache/bp3d/obj" ]; then
  mkdir -p "$cache/bp3d/obj" && cd "$cache/bp3d"
  url=https://dbarchive.biosciencedbc.jp/data/bodyparts3d/LATEST/isa_BP3D_4.0_obj_99.zip
  size=$(curl -fsIL "$url" | tr -d '\r' | awk 'tolower($1)=="content-length:"{s=$2} END{print s}')
  part=$((size / 8 + 1))
  for i in 0 1 2 3 4 5 6 7; do
    end=$((i * part + part - 1)); [ $end -lt "$size" ] || end=$((size - 1))
    curl -fsL -r $((i * part))-$end "$url" -o "part$i" &
  done
  wait
  cat part0 part1 part2 part3 part4 part5 part6 part7 > isa.zip
  unzip -qoj isa.zip '*/FJ14*' '*/FJ15*' '*/FJ2810*' -d obj
  rm part? isa.zip
fi
echo "Pronto em $cache"
