"""Smoke test: the package imports and the checker passes on the snapshot."""

from pathlib import Path

import parlorlab

ROOT = Path(__file__).resolve().parent.parent


def test_version() -> None:
    assert parlorlab.__version__ == "0.1.0"


def test_snapshot_rulesets_are_consistent() -> None:
    """The snapshot's own checker passes against inputs/ (run by check.sh too)."""
    import subprocess
    import sys

    result = subprocess.run(
        [
            sys.executable,
            str(
                __import__("parlorlab.paths", fromlist=["INPUTS"]).INPUTS
                / "scripts"
                / "consistency.py"
            ),
        ],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert result.returncode == 0, result.stdout + result.stderr
