#!/bin/sh
# make-fixtures.sh — compress a committed set of inputs with the reference
# `brotli` tool at every quality (0-11) and window size (10, 16, 22, 24), and
# commit the compressed files with a manifest.
#
# Usage: scripts/make-fixtures.sh [BROTLI_TOOL]
#
#   BROTLI_TOOL  the reference `brotli` binary (default: build it with
#                scripts/build-reference.sh into a scratch folder).
#
# The inputs are the files under Tests/Fixtures/inputs/. Each is compressed at
# every (quality, window) pair into Tests/Fixtures/compressed/<quality>-<window>/
# and recorded in Tests/Fixtures/manifest.json with the input SHA-256, the
# quality, the window, and the compressed SHA-256.
#
# The decoder must read every one of these files back to its input.
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

BROTLI="${1:-}"
if [ -z "$BROTLI" ]; then
    echo "building the reference brotli tool ..." >&2
    BROTLI="$(scripts/build-reference.sh)"
    BROTLI="$BROTLI/brotli"
fi

INPUT_DIR="Tests/BrotliTests/Fixtures/inputs"
OUT_DIR="Tests/BrotliTests/Fixtures/compressed"
MANIFEST="Tests/BrotliTests/Fixtures/manifest.json"

if [ ! -d "$INPUT_DIR" ]; then
    echo "no input directory at $INPUT_DIR" >&2
    exit 1
fi

# The (quality, window) pairs.
QUALITIES="0 1 2 3 4 5 6 7 8 9 10 11"
WINDOWS="10 16 22 24"

rm -rf "$OUT_DIR"
mkdir -p "$OUT_DIR"

# Start the manifest.
{
    echo "{"
    echo '  "generated-by": "scripts/make-fixtures.sh",'
    echo '  "inputs": ['
} > "$MANIFEST"

first_input=1
for input in "$INPUT_DIR"/*; do
    [ -f "$input" ] || continue
    name="$(basename "$input")"
    input_sha="$(shasum -a 256 "$input" | cut -d' ' -f1)"
    for q in $QUALITIES; do
        for w in $WINDOWS; do
            dir="$OUT_DIR/$q-$w"
            mkdir -p "$dir"
            out="$dir/$name.br"
            "$BROTLI" -q "$q" -w "$w" -c "$input" > "$out" 2>/dev/null
            comp_sha="$(shasum -a 256 "$out" | cut -d' ' -f1)"
            if [ "$first_input" = "1" ]; then
                first_input=0
            else
                echo "," >> "$MANIFEST"
            fi
            printf '    {"input": "%s", "quality": %d, "window": %d, "input-sha256": "%s", "compressed-sha256": "%s"}' \
                "$name" "$q" "$w" "$input_sha" "$comp_sha" >> "$MANIFEST"
        done
    done
done

{
    echo ""
    echo "  ]"
    echo "}"
} >> "$MANIFEST"

count="$(find "$OUT_DIR" -name '*.br' | wc -l | tr -d ' ')"
echo "wrote $count compressed fixtures and $MANIFEST"