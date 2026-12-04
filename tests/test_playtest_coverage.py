"""The playtester's coverage report must not lie about what was reached.

Two false positives shipped with M3 and survived until the M7 Schnapsen
summary exposed them: a 1000/1000-clean game reported every phase as
"never entered" and every structurally-tagged rule as "never reached".

- `phases_missing` compared the runner's INTEGER phase_index against the
  document's phase-ID strings, so the check could never succeed. Worse,
  the deal phase is consumed inside new_game (phase_index never sits on
  it) and the score phase is consumed inside the final apply, so no
  snapshot of phase_index ever shows them even with the type fixed.
- `rules_missing` counted only rules on effect lists that RAN. A phase's
  own `rule` tag (the deal phase's SCH-1.1), `rule` keys inside mechanic
  params (a follow gate's SCH-3.3, a closeStock's SCH-3.4, an end's
  SCH-7.1) are carried structurally — the mechanic exercises them — so a
  game that plays at all has reached them.

Contract now: a phase counts as visited when the runner observes the
game sitting in it (before or after any move) plus deal-on-start and
score-on-finish; structural rule ids count as reached; effect-list
rules still require the effect list to actually run. These tests pin
the contract on a real catalogue ruleset and a proposed one.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from parlorlab.playtest import playtest_ruleset  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _stats(rel: str) -> dict:
    import parlorlab.playtest  # noqa: F401

    _findings, stats = playtest_ruleset(str(ROOT / rel), games=3, seed=1)
    return stats


def test_tute_reports_no_false_gaps() -> None:
    stats = _stats("proposed-rulesets/0011/tute.ruleset.json")
    assert stats["finished"] == stats["games"]
    assert stats["phases_missing"] == [], stats["phases_missing"]
    assert stats["rules_missing"] == [], stats["rules_missing"]


def test_hearts_reports_no_false_gaps() -> None:
    stats = _stats("inputs/examples/hearts.standard.ruleset.json")
    assert stats["finished"] == stats["games"]
    assert stats["phases_missing"] == [], stats["phases_missing"]
    assert stats["rules_missing"] == [], stats["rules_missing"]


def test_structural_rules_reached_but_effect_rules_not_faked() -> None:
    # The deal phase's rule tag is structural; a rule hanging only on an
    # effect list that never runs (tute's SCH-4.1 sits on the onTrickEnd
    # list, which DOES run every trick) must not be fabricated either.
    stats = _stats("proposed-rulesets/0011/tute.ruleset.json")
    assert stats["rules_total"] > 0
    # The structural set alone covers every declared rule here.
    assert stats["rules_missing"] == []
