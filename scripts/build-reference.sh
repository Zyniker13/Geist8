#!/bin/sh
# build-reference.sh — build the reference `brotli` command-line tool from the
# vendored google/brotli C sources, into a scratch folder.
#
# Usage: scripts/build-reference.sh [OUTPUT_DIR]
#
#   (default)  build into a temporary directory and print its path.
#   OUTPUT_DIR build the `brotli` tool into OUTPUT_DIR.
#
# The C sources are test tooling only (see vendor/brotli/SOURCE.md); they are
# never part of a product. The tool is built with the system C compiler (no
# setup action, no pinned toolchain), so CI and a local run produce the same
# binary from the same sources.
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

CC="${CC:-cc}"
SRC="vendor/brotli/c"

OUT_DIR="${1:-}"
if [ -z "$OUT_DIR" ]; then
    OUT_DIR="$(mktemp -d)"
    trap 'rm -rf "$OUT_DIR"' EXIT
fi

mkdir -p "$OUT_DIR"

# The tool is a single translation unit plus the common, decoder, and encoder
# sources. -I points at the source tree and the public include directory.
echo "building the reference brotli tool from vendor/brotli/c ..."
"$CC" -O2 \
    -I"$SRC" -I"$SRC/include" \
    -o "$OUT_DIR/brotli" \
    "$SRC/tools/brotli.c" \
    "$SRC"/common/*.c \
    "$SRC"/dec/*.c \
    "$SRC"/enc/*.c \
    -lm

echo "built: $OUT_DIR/brotli"
"$OUT_DIR/brotli" --version 2>&1 | head -1 || true
echo "$OUT_DIR"