"""Single source of truth for where the catalogue snapshot lives.

A1.1 (ROADMAP): the lab reads the Parlor Catalogue snapshot from one
setting, not a path edited in many files. ``PARLOR_INPUTS`` (environment)
names the snapshot directory relative to the repository root; it defaults
to ``inputs``. While the audited snapshot lives beside the old one
(``inputs-audit-20261212``), the move is ``PARLOR_INPUTS=inputs-audit-20261212``
— one setting, no file edits.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

#: The catalogue snapshot directory, from PARLOR_INPUTS (default "inputs").
INPUTS = ROOT / os.environ.get("PARLOR_INPUTS", "inputs")
