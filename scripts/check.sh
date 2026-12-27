#!/bin/sh
# check.sh — run exactly what CI runs (ROADMAP.md): the reference tool build,
# the fixture check, and the test suite through scripts/run-bounded.py.
#
# Usage: scripts/check.sh
#
# CI runs this on ubuntu-latest and macos-latest. It must pass before every
# push. The reference `brotli` tool is built from the vendored C sources with
# the system C compiler (no setup action, no pinned toolchain).
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

# 1. Build the reference tool from the vendored sources into a scratch folder.
echo "== building the reference brotli tool =="
REF_DIR="$(mktemp -d)"
trap 'rm -rf "$REF_DIR"' EXIT
scripts/build-reference.sh "$REF_DIR" >/dev/null
echo "built: $REF_DIR/brotli"

# 2. Check the committed fixtures decode to their inputs with the reference
#    tool (the decoder oracle for the fixtures; our own decoder checks this
#    in the test suite once M2 lands).
echo "== checking the committed fixtures =="
scripts/check-fixtures.sh "$REF_DIR/brotli"

# 3. The test suite, with a time limit.
echo "== running the test suite =="
TEST_TIMEOUT="${TEST_TIMEOUT:-600}"
python3 scripts/run-bounded.py "$TEST_TIMEOUT" swift test

echo "== check.sh: OK =="