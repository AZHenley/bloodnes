#!/bin/sh
set -eu
# Build a separate freestanding package from the actual emulator sources.
# The web target has no SDL, Homebrew library or desktop I/O dependency.
mkdir -p bin/web .cache
work=$(mktemp -d "$PWD/.cache/web-build.XXXXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir "$work/src"
cp web/package.blood "$work/"
for f in src/*.blood; do
  case "$f" in src/main.blood|src/desktop.blood|*_tests.blood) continue;; esac
  cp "$f" "$work/src/"
done
cp web/main.blood "$work/src/"
if [ -z "${BLOOD_CC:-}${BLOOD_WASM_LD:-}${BLOOD_ZIG:-}" ] && [ -x .cache/web/compiler/ziglang/zig ]; then
  export BLOOD_ZIG="$PWD/.cache/web/compiler/ziglang/zig"
fi
if [ -n "${BLOOD_ZIG:-}" ]; then
  export BLOOD_CC="$PWD/web/zig-cc"
  export BLOOD_WASM_LD="$PWD/web/zig-ld"
elif command -v brew >/dev/null; then
  prefix=$(brew --prefix)
  export PATH="$prefix/opt/llvm/bin:$prefix/opt/lld/bin:$PATH"
fi
# Blood builds the checkout that owns $BLOOD_DB, not the folder it runs in.
(cd "$work" && unset BLOOD_DB && blood build bloodnes.main --release --opt 3 --target wasm32-unknown --emit cdylib -o bloodnes.wasm)
mv "$work/bloodnes.wasm" bin/web/
cp web/*.mjs web/index.html web/player.css docs/assets/bloodnes.svg bin/web/
