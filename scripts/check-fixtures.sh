#!/bin/sh
# check-fixtures.sh — check that every committed fixture decodes to its input
# with the reference `brotli` tool, and that the manifest matches.
#
# Usage: scripts/check-fixtures.sh BROTLI_TOOL
#
# This is the fixture oracle: the reference tool must read every compressed
# fixture back to its input. Our own decoder checks the same thing in the test
# suite (once M2 lands); this script checks the fixtures themselves are sound
# so the test suite has a trustworthy oracle.
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

BROTLI="${1:-}"
if [ -z "$BROTLI" ]; then
    echo "usage: scripts/check-fixtures.sh BROTLI_TOOL" >&2
    exit 2
fi

INPUT_DIR="Tests/BrotliTests/Fixtures/inputs"
MANIFEST="Tests/BrotliTests/Fixtures/manifest.json"

if [ ! -f "$MANIFEST" ]; then
    echo "no manifest at $MANIFEST; run scripts/make-fixtures.sh" >&2
    exit 1
fi

# Walk the manifest with python3 (available on both CI runners) and check
# every entry: the compressed file decodes to the input, and the input and
# compressed SHA-256 sums match the manifest.
python3 - "$BROTLI" "$INPUT_DIR" "$MANIFEST" <<'PY'
import hashlib
import json
import subprocess
import sys

brotli, input_dir, manifest_path = sys.argv[1], sys.argv[2], sys.argv[3]
with open(manifest_path) as f:
    manifest = json.load(f)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

checked = 0
errors = []
for entry in manifest["inputs"]:
    name = entry["input"]
    quality = entry["quality"]
    window = entry["window"]
    comp = f"{input_dir}/../compressed/{quality}-{window}/{name}.br"
    orig = f"{input_dir}/{name}"
    # The compressed file must exist and decode to the input.
    try:
        out = subprocess.run(
            [brotli, "-d", "-c", comp],
            capture_output=True, check=True).stdout
    except subprocess.CalledProcessError as e:
        errors.append(f"{name} q{quality} w{window}: decode failed: {e}")
        continue
    with open(orig, "rb") as f:
        want = f.read()
    if out != want:
        errors.append(f"{name} q{quality} w{window}: decoded {len(out)} bytes, expected {len(want)}")
        continue
    # The manifest SHA-256 sums must match.
    if sha256(orig) != entry["input-sha256"]:
        errors.append(f"{name} q{quality} w{window}: input sha256 mismatch")
        continue
    if sha256(comp) != entry["compressed-sha256"]:
        errors.append(f"{name} q{quality} w{window}: compressed sha256 mismatch")
        continue
    checked += 1

if errors:
    for e in errors[:20]:
        print("FIXTURE ERROR:", e, file=sys.stderr)
    print(f"{len(errors)} fixture errors", file=sys.stderr)
    sys.exit(1)

print(f"checked {checked} fixtures: all decode to their input and match the manifest")
PY