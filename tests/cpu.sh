#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PATH="$PWD/.blood/toolchain:$PATH"
dir="${VECTOR_CACHE:-$PWD/.cache/vectors}"
python3 tests/vectors.py
mkdir -p .cache/validation/src
cp src/cpu.blood tests/cpu_bus.blood .cache/validation/src/
echo 'Package { name: "validation", src: "src" }' >.cache/validation/package.blood
(cd .cache/validation && blood build bloodnes.main --release -o runner)
.cache/validation/runner "$dir"/*.bin
