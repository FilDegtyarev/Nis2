#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
rev=543786ef199a
src="external/AleaBFT-$rev-archive"
mkdir -p "$src"
if [ ! -f "$src/source.tar.gz" ]; then
    curl -fsSL --retry 5 "https://codeload.github.com/diogoantunes25/AleaBFT/tar.gz/$rev" -o "$src/source.tar.gz.part"
    mv "$src/source.tar.gz.part" "$src/source.tar.gz"
fi
exec docker build --platform linux/amd64 --build-context "upstream=$src" -t "alea-bft:$rev" src/docker
