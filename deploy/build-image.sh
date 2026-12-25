#!/bin/sh
# Build on a Linux amd64 workstation, outside the VPS.
set -eu
cd "$(dirname "$0")/../backend"
: "${GRANDFIT_TAG:?set a unique release tag}"
cargo build --locked --release --bin grandfit-api
stage=$(mktemp -d)
trap 'rm -f "$stage/grandfit-api"; rmdir "$stage"' EXIT
strip -o "$stage/grandfit-api" target/release/grandfit-api
docker build --network=none -t "grandfit-api:$GRANDFIT_TAG" -f ../deploy/Dockerfile.runtime "$stage"
