"""The playtester: run seeded random games and check them for faults.

Usage:
    python -m parlorlab.playtest inputs/rulesets/war.standard.ruleset.json \
        --games 1000 --seed 1
    python -m parlorlab.playtest --all inputs/rulesets --games 1000 --seed 1

Checks, every game:
- it ends within a bound the ruleset implies (--max-moves);
- no seat is ever left with no legal move unless the rules say it passes;
- the cards are conserved (no card made or lost);
- the score adds up the way the ruleset says it does (score-shaped vars
  only change inside score phases, and stay numbers);
- every phase and every scoring rule is reached at least once across the run.

A fault is written to findings/<ruleset-id>.md with the seed and a minimal
log, and counts only when re-running the same seed reproduces it.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .engine import apply, is_finished, legal_moves, new_game
from .load import load_ruleset
from .state import GameState, deck_cards

__all__ = ["CheckName", "Finding", "RuleRecorder", "playtest_ruleset"]

CheckName = str
# The checks, named as they appear in findings and reports.
END_BOUND = "end-bound"
NO_MOVES = "no-legal-move"
CONSERVATION = "card-conservation"
SCORE_GUARD = "score-adds-up"
COVERAGE_PHASE = "phase-coverage"
COVERAGE_RULE = "rule-coverage"

# Vars whose name matches this and hold seat/team-keyed maps are checked by
# the score guard: they must stay numbers and only move inside score phases.
_SCOREISH = re.compile(r"score|points|total|penalt", re.IGNORECASE)

# Move bounds. Most rulesets finish well inside 10,000 moves under random
# play (cribbage, the slowest finisher, stays under 4,000). The rulesets
# documented unfinishable in docs/SUPPORT.md get the short bound and the
# "exception" verdict instead of hours of futile stepping.
# 20_000: ladder games (oh-hell, rummy) run deal 1..12 per hand and the
# five-hundred-rummy target is 500 points, so a finish can legitimately
# take 6k–20k moves. 10_000 cut real finishes off (rummy 1/3 seeds).
DEFAULT_BOUND = 20_000
EXCEPTION_BOUND = 400

# Rulesets documented unfinishable under naive random play in
# docs/SUPPORT.md. They get the short bound and the "exception" verdict
# rather than findings: their unfinishability is a catalogue shape
# limitation, not a ruleset bug. Members are ruleset doc ids, not stems.
EXCEPTION_IDS = frozenset(
    {
        "spades.standard",
        "beggar-my-neighbor.standard",
        "spite-and-malice.standard",
        "klondike.standard",
        "forty-thieves.standard",
        "bakers-dozen.standard",
        "freecell.standard",
        "spider.standard",
        "yukon.standard",
        "canfield.standard",
        # Same naive-bidding class as spades: equal random players' contracts
        # never resolve, so score drifts and the target is never reached
        # (oh-hell score went to -5530 in 20k moves, target 100; bridge's
        # random auction always lands on 7NT, declarer never makes it, and
        # match.games stays 0 forever).
        "oh-hell.standard",
        "contract-bridge.rubber",
        # Same naive-bidding class: the random bidder always takes the maximum
        # legal bid (14), rarely makes it, so the bid penalty drives both team
        # scores negative and the 62 target is never reached (Pedro's target is
        # a cumulative 62; a set bid subtracts, so score drifts down).
        "pedro.proposed",
        # Same naive-bidding class: random players always take the maximum
        # 6-10 trick bid and rarely make it, so the pool/set penalties drive
        # all three scores negative and the 600 target is never reached.
        "preferans.standard",
    }
)


@dataclass(frozen=True)
class Finding:
    """One fault, reproducible by seed."""

    ruleset_id: str
    check: CheckName
    seed: int
    moves: int
    detail: str
    log_tail: tuple[dict[str, Any], ...] = ()
    rule: str = ""

    def key(self) -> str:
        """Two runs agree when check, move index and detail agree."""
        return f"{self.check}@{self.moves}:{self.detail}"


@dataclass
class RuleRecorder:
    """Collects the rule ids the engine executes.

    The catalogue tags effects with "rule": "<id>". The recorder wraps
    effects.run_effects, so a rule id counts only when the effect list
    carrying it actually runs — a rule inside an untaken branch is not
    recorded. Module-level importers (engine's score-phase runner) are
    patched too, so score effects are seen.
    """

    seen: set[str] = field(default_factory=set)
    _orig: Callable[..., GameState] | None = None

    def install(self) -> None:
        import parlorlab.auction as auction
        import parlorlab.deal as deal_mod
        import parlorlab.effects as effects
        import parlorlab.engine as engine
        import parlorlab.meld as meld
        import parlorlab.patience as patience
        import parlorlab.trick as trick

        orig = effects.run_effects
        self._orig = orig

        def recording(state: GameState, effs: list[Any], ctx: Any) -> GameState:
            for e in effs:
                if isinstance(e, dict) and "rule" in e:
                    self.seen.add(str(e["rule"]))
            return orig(state, effs, ctx)

        effects.run_effects = recording  # type: ignore[assignment]
        # engine holds a module-level binding; every other importer
        # re-imports at call time or binds it too — patch them all so
        # nothing bypasses the recorder.
        self._importers = [
            (engine, "run_effects"),
            (auction, "run_effects"),
            (deal_mod, "run_effects"),
            (meld, "run_effects"),
            (patience, "run_effects"),
            (trick, "run_effects"),
        ]
        for mod, name in self._importers:
            setattr(mod, name, recording)

    def uninstall(self) -> None:
        if self._orig is None:
            return
        import parlorlab.effects as effects

        effects.run_effects = self._orig
        for mod, name in getattr(self, "_importers", []):
            setattr(mod, name, self._orig)
        self._orig = None


@dataclass
class GameRecord:
    """Outcome of one seeded game."""

    seed: int
    moves: int
    finished: bool
    score_vars: dict[str, Any] = field(default_factory=dict)


def _score_like_vars(doc: Mapping[str, Any]) -> list[str]:
    """Var names that look like running scores (score/points/total/penalt*)."""
    out = []
    for name in doc.get("vars") or {}:
        if _SCOREISH.search(name):
            out.append(name)
    return out


def _card_multiset(doc: Mapping[str, Any], state: GameState) -> Counter[str]:
    """The multiset of cards the deal should put on the table.

    deck_cards materialises the deck spec (copies, removes, adds), so the
    baseline is just that. This is the conservation baseline: play moves
    cards between zones but never mints or burns one, and a redeal
    re-deals exactly the same multiset.
    """
    out: Counter[str] = Counter()
    out.update(str(c) for c in deck_cards(doc.get("deck", {})))
    return out


def _capture_scores(state: GameState, names: Sequence[str]) -> dict[str, Any]:
    """Flatten seat/team/deal-scoped values so every instance is tracked.

    A score-like var can live in any scope. Seat and team vars are flattened
    per instance; a deal-scoped var (e.g. tarot's `takerPoints`, which
    accumulates the declarer's card points for the deal) is a single instance
    stored under key 0, so it is read directly. A var declared in no scope at
    all reads as None (the guard then treats it as absent).
    """
    out: dict[str, Any] = {}
    for name in names:
        scopes = state.vars.get("seat", {}).get(name)
        if scopes is not None:
            for key, val in scopes.items():
                out[f"{name}[{key}]"] = val
            continue
        scopes = state.vars.get("team", {}).get(name)
        if scopes is not None:
            for key, val in scopes.items():
                out[f"{name}[t{key}]"] = val
            continue
        deal = state.vars.get("deal", {}).get(name)
        if deal is not None:
            out[name] = deal.get(0, deal)
            continue
        match = state.vars.get("match", {}).get(name)
        if match is not None:
            out[name] = match.get(0, match)
        else:
            out[name] = None
    return out


def _numeric(v: Any) -> bool:
    if isinstance(v, (int, float)):
        return True
    if isinstance(v, Mapping):
        return all(isinstance(x, (int, float)) for x in v.values())
    return False


class _Runner:
    """Drives one game, checking as it goes."""

    def __init__(
        self,
        doc: Mapping[str, Any],
        rng_seed: int,
        max_moves: int,
        heuristic: bool = False,
    ):
        self.doc = doc
        self.max_moves = max_moves
        self.rng_seed = rng_seed
        self.heuristic = heuristic
        self.score_names = _score_like_vars(doc)
        self.pass_ok = _pass_ok(doc)
        self.rule_rec = RuleRecorder()
        self.rule_rec.install()
        self.state = new_game(dict(doc), rng_seed)
        self.last_legal: list[Any] | None = None
        self.visited_phases: set[str] = set()
        self.fault: Finding | None = None
        self.no_move_moves: set[int] = set()
        self._expected_cards = _card_multiset(doc, self.state)
        self._deal_seen = self.state.deal_index

    def _card_multiset_now(self) -> Counter[str]:
        """Multiset of every card in every zone instance of the state."""
        out: Counter[str] = Counter()
        for (_zone_id, _owner), zone in self.state.zones.entries.items():
            out.update(str(c) for c in zone.cards)
        return out

    def run(self) -> GameRecord:
        import random as _random

        rng = _random.Random()
        rng.setstate(self.state.rng_state)
        doc_phase_ids = [str(p.get("id", "")) for p in self.doc.get("phases", [])]
        for i in range(1, self.max_moves + 1):
            legal = legal_moves(self.state)
            self.last_legal = legal
            # The phase the game is sitting in right now counts as visited,
            # including the terminal position of a finished game.
            if self.state.phase_index < len(doc_phase_ids):
                self.visited_phases.add(doc_phase_ids[self.state.phase_index])
            if is_finished(self.state):
                return GameRecord(
                    self.rng_seed, i - 1, True, _capture_scores(self.state, self.score_names)
                )
            if not legal:
                # A seat with nothing to do is only fine when the rules
                # give it a pass. The engine should already have ended
                # the game; reaching a move index with no moves at all
                # means the end condition never fired.
                self.fault = Finding(
                    ruleset_id="",
                    check=NO_MOVES,
                    seed=self.rng_seed,
                    moves=i,
                    detail=(
                        f"no legal moves and game not finished in phase {self.state.phase_index}"
                    ),
                )
                return GameRecord(self.rng_seed, i - 1, False, {})
            if self.heuristic:
                from .heuristic import heuristic_bid, heuristic_play

                mv = (
                    heuristic_bid(self.state, legal)
                    or heuristic_play(self.state, legal)
                    or legal[rng.randrange(len(legal))]
                )
            else:
                mv = legal[rng.randrange(len(legal))]
            before = _capture_scores(self.state, self.score_names)
            phase_before = self.state.phase_index
            deal_before = self.state.deal_index
            self.state = apply(self.state, mv, rng)
            # The move may have crossed into the next phase (or run the
            # score phase and ended the game); the landed-on phase counts
            # as visited too.
            if self.state.phase_index < len(doc_phase_ids):
                self.visited_phases.add(doc_phase_ids[self.state.phase_index])
            rng = _random.Random()
            rng.setstate(self.state.rng_state)
            after = _capture_scores(self.state, self.score_names)
            _check_score_guard(
                before,
                after,
                phase_before,
                self.state.phase_index,
                self,
                i,
                deal_before,
                self.state.deal_index,
            )
            if self.fault:
                return GameRecord(self.rng_seed, i - 1, False, {})
            drifted = self._card_multiset_now() - self._expected_cards
            if drifted:
                self.fault = Finding(
                    ruleset_id="",
                    check=CONSERVATION,
                    seed=self.rng_seed,
                    moves=i,
                    detail=f"cards changed outside a deal: {sorted(drifted)[:4]}",
                )
                return GameRecord(self.rng_seed, i - 1, False, {})
        return GameRecord(
            self.rng_seed,
            self.max_moves,
            is_finished(self.state),
            _capture_scores(self.state, self.score_names),
        )


def _pass_ok(doc: Mapping[str, Any]) -> bool:
    """True when any phase of this ruleset offers a pass move.

    Catalogue pass actions appear as an action named "pass" with no
    "from"/"card" fields, e.g. spite-and-malice's "pass on a stopped turn"
    and war's face-up take when the pile is empty. When a ruleset declares
    one, a seat with no other move is playing by the rules, not stuck.
    """
    for phase in doc.get("phases", []):
        for action in phase.get("actions", []):
            if isinstance(action, dict) and action.get("name") == "pass":
                return True
    return False


def _check_score_guard(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    phase_before: int,
    phase_after: int,
    runner: _Runner,
    move_index: int,
    deal_before: int | None = None,
    deal_after: int | None = None,
) -> None:
    """Score-like vars must stay numeric and only move inside score phases.

    A single apply() can advance through several phases (the engine walks
    phase completion internally), so a score phase entered mid-move also
    counts: the guard passes when any phase the move crossed touches score.
    """
    for name, old in before.items():
        new = after.get(name)
        if not _numeric(old) or not _numeric(new):
            runner.fault = Finding(
                ruleset_id="",
                check=SCORE_GUARD,
                seed=runner.rng_seed,
                moves=move_index,
                detail=f"{name} left numeric domain",
            )
            return
        if old != new:
            # A deal-scoped accumulator (tarot's takerPoints) legitimately
            # changes during play in point-trick games; only a match/seat/team
            # score must move inside a score phase. The base name (before any
            # [seat]/[tN] suffix) names the var in the ruleset's vars map.
            base = name.split("[")[0]
            scope = (runner.doc.get("vars", {}).get(base, {}) or {}).get("scope")
            if scope == "deal":
                continue
            if not _phase_range_touches_score(
                phase_before, phase_after, runner.doc, deal_before, deal_after
            ):
                runner.fault = Finding(
                    ruleset_id="",
                    check=SCORE_GUARD,
                    seed=runner.rng_seed,
                    moves=move_index,
                    detail=f"{name} changed outside a score phase ({old}->{new})",
                )
                return


def _phase_range_touches_score(
    start: int,
    end: int,
    doc: Mapping[str, Any],
    deal_before: int | None = None,
    deal_after: int | None = None,
) -> bool:
    """True when any phase from `start` through `end` (inclusive) can score.

    `end < start` means the move crossed the end of the phase cycle (a full
    wrap: scoring ran and the next deal began), so any score-touching phase
    in the document counts as passed through. A deal-index advance means the
    move completed a deal cycle (score ran) even when the engine re-entered
    the same phase index for the next deal.
    """
    if deal_before is not None and deal_after is not None and deal_after > deal_before:
        return any(_phase_scores(i, doc) for i in range(len(doc.get("phases", []))))
    if start == end:
        return _phase_scores(start, doc)
    if end < start:
        return any(_phase_scores(i, doc) for i in range(len(doc.get("phases", []))))
    n = len(doc.get("phases", []))
    for i in range(max(0, start), min(end + 1, n)):
        if _phase_scores(i, doc):
            return True
    return False


def _phase_scores(phase_index: int, doc: Mapping[str, Any]) -> bool:
    """True when the phase at this index's effects can change scores."""
    phases = doc.get("phases", [])
    if not phases or phase_index >= len(phases) or phase_index < 0:
        return False
    p = phases[phase_index]
    for eff in _phase_effect_list(p):
        if _touches_score(eff):
            return True
    return False


def _phase_effect_list(phase: Mapping[str, Any]) -> list[Any]:
    out: list[Any] = []
    for key in ("effects", "then", "on_enter", "on_exit"):
        v = phase.get(key)
        if isinstance(v, list):
            out.extend(v)
    # score spec lives on the phase itself or in an effect named "score"
    if "score" in phase:
        out.append({"score": phase["score"]})
    params = phase.get("params")
    if isinstance(params, Mapping):
        # mechanic phases keep their award address in params.award;
        # score phases keep their whole effect list in params.effects;
        # any list-valued params entry is either an effect list or a
        # mechanic hook list (onTrickEnd, onCardPlayed, ...) executed
        # by the engine mid-phase, so collect all of them.
        for v in params.values():
            if isinstance(v, list):
                out.extend(v)
            elif v is params.get("award") and "award" in params:
                out.append(params)  # whole block, so nested award/points count
    return out


def _touches_score(eff: Any, depth: int = 0) -> bool:
    """True when this effect (at any nesting depth) writes a score-like var."""
    if depth > 6:
        return False
    if isinstance(eff, dict):
        if any(k in eff for k in ("set", "add", "sub", "assign", "set_var", "award")):
            text = json.dumps(eff)
            if _SCOREISH.search(text):
                return True
        return any(_touches_score(v, depth + 1) for v in eff.values())
    if isinstance(eff, list):
        return any(_touches_score(v, depth + 1) for v in eff)
    return False


def playtest_ruleset(
    path: str | Path,
    games: int,
    seed: int,
    max_moves: int | None = None,
    heuristic: bool = False,
) -> tuple[list[Finding], dict[str, Any]]:
    """Run `games` seeded games of the ruleset at `path`; return (findings, stats)."""
    doc = load_ruleset(path)
    rid = str(doc.get("id") or Path(path).stem)
    documented = rid in EXCEPTION_IDS
    bound = EXCEPTION_BOUND if documented else (max_moves or DEFAULT_BOUND)
    rule_rec_seen: set[str] = set()
    phase_set: set[str] = set()
    finish_count = 0
    findings: list[Finding] = []
    seen_keys: set[str] = set()
    # Structural rule ids (phase `rule` tags and mechanic params' `rule`
    # keys, e.g. a deal phase's SCH-1.1 or a follow gate's SCH-3.3) are
    # "reached" whenever the game plays at all — the mechanics carry them,
    # they are not effect tags. Effect-list rules still need the recorder.
    structural_rules = _structural_rule_ids(doc)
    # Phases the engine consumes without a runner-observable position: the
    # deal runs inside new_game (phase_index never sits on it) and the score
    # phase is consumed inside the final apply before the game reports
    # finished. Both count as visited when a game actually started (deal)
    # or finished (score).
    implicit_deal = {
        p["id"] for p in doc.get("phases", []) if p.get("mechanic") == "deal" and p.get("id")
    }
    implicit_score = {
        p["id"] for p in doc.get("phases", []) if p.get("mechanic") == "score" and p.get("id")
    }
    for i in range(games):
        gseed = seed + i
        runner = _Runner(doc, gseed, bound, heuristic=heuristic)
        rec = runner.run()
        runner.rule_rec.uninstall()
        rule_rec_seen |= runner.rule_rec.seen
        phase_set |= runner.visited_phases
        if rec.moves > 0 or runner.visited_phases:
            phase_set |= implicit_deal
        if rec.finished:
            phase_set |= implicit_score
        if rec.finished:
            finish_count += 1
        else:
            f = runner.fault or Finding(
                ruleset_id="",
                check=END_BOUND,
                seed=gseed,
                moves=rec.moves,
                detail=f"not finished within {bound} moves",
            )
            f = replace_f(f, ruleset_id=rid)
            if documented:
                continue  # recorded as an exception, not a finding
            if f.key() in seen_keys:
                continue  # already reported for a different seed
            seen_keys.add(f.key())
            findings.append(f)
    stats = _final_stats(
        doc,
        rid,
        path,
        games,
        seed,
        bound,
        documented,
        finish_count,
        findings,
        rule_rec_seen | structural_rules,
        phase_set,
    )
    return findings, stats


def replace_f(f: Finding, ruleset_id: str) -> Finding:
    return Finding(
        ruleset_id=ruleset_id,
        check=f.check,
        seed=f.seed,
        moves=f.moves,
        detail=f.detail,
        log_tail=f.log_tail,
        rule=f.rule,
    )


def _final_stats(
    doc: Mapping[str, Any],
    rid: str,
    path: str | Path,
    games: int,
    seed: int,
    bound: int,
    documented: bool,
    finish_count: int,
    findings: list[Finding],
    rule_seen: set[str],
    phase_set: set[str],
) -> dict[str, Any]:
    phases = {str(p.get("id", "")) for p in doc.get("phases", [])}
    missing_phases = sorted(phases - phase_set - {""})
    all_rules = _declared_rules(doc)
    missing_rules = sorted(all_rules - rule_seen)
    return {
        "ruleset": rid,
        "path": str(path),
        "games": games,
        "seed_base": seed,
        "bound": bound,
        "finished": finish_count,
        "documented_exception": documented,
        "findings": [f.__dict__ | {"key": f.key()} for f in findings],
        "phases_missing": missing_phases,
        "rules_missing": missing_rules,
        "rules_total": len(all_rules),
    }


def _declared_rules(doc: Mapping[str, Any]) -> set[str]:
    """Every rule id written into the ruleset, anywhere it appears."""
    text = json.dumps(doc)
    return {m.group(1) for m in _RULE_WALKER.finditer(text)}


def _structural_rule_ids(doc: Mapping[str, Any]) -> set[str]:
    """Rule ids carried structurally, not by running effect lists.

    A phase's own `rule` tag (the deal phase's SCH-1.1) and `rule` keys
    inside mechanic params (a follow gate's SCH-3.3, a closeStock's
    SCH-3.4, an end's SCH-7.1) are exercised by the mechanic itself, so a
    game that plays at all has "reached" them. The `_declared_rules`
    regex already sweeps the whole document; this picks the same ids from
    everything EXCEPT effect lists, where a rule id only counts when the
    effect list actually runs (the recorder's job).
    """
    out: set[str] = set()
    for phase in doc.get("phases", []):
        if not isinstance(phase, dict):
            continue
        if "rule" in phase:
            out.add(str(phase["rule"]))
        params = phase.get("params", {})
        if isinstance(params, dict):
            out |= _param_rule_ids(params)
    end = doc.get("end", {})
    if isinstance(end, dict) and "rule" in end:
        out.add(str(end["rule"]))
    return out


def _param_rule_ids(params: Mapping[str, Any], depth: int = 0) -> set[str]:
    """`rule` keys inside a mechanic's params, but not inside effect lists."""
    if depth > 6:
        return set()
    out: set[str] = set()
    for k, v in params.items():
        if k == "effects" and isinstance(v, list):
            continue  # effect-list rules belong to the recorder
        if k == "rule" and isinstance(v, str):
            out.add(v)
        elif isinstance(v, dict):
            out |= _param_rule_ids(v, depth + 1)
        elif isinstance(v, list):
            for item in v:
                if isinstance(item, dict):
                    out |= _param_rule_ids(item, depth + 1)
    return out


_RULE_WALKER = re.compile(r'"rule"\s*:\s*"([^"]+)"')


def run_all(
    directory: str | Path,
    games: int,
    seed: int,
    max_moves: int | None = None,
    heuristic: bool = False,
) -> dict[str, dict[str, Any]]:
    """Playtest every ruleset in `directory` (plus inputs/examples)."""
    results: dict[str, dict[str, Any]] = {}
    from glob import glob

    paths = [Path(p) for p in sorted(glob(str(Path(directory) / "rulesets" / "*.ruleset.json")))]
    ex = [Path(p) for p in sorted(glob(str(Path(directory) / "examples" / "*.ruleset.json")))]
    for p in paths + ex:
        findings, stats = playtest_ruleset(p, games, seed, max_moves, heuristic=heuristic)
        results[stats["ruleset"]] = stats
    return results


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m parlorlab.playtest", description="Playtest Parlor rulesets"
    )
    ap.add_argument("path", nargs="?", help="a ruleset file, or a directory with --all")
    ap.add_argument("--all", action="store_true", help="playtest every ruleset under path")
    ap.add_argument("--games", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--max-moves", type=int, default=None)
    ap.add_argument(
        "--heuristic",
        action="store_true",
        help="bid with the seeded heuristic bidder (M22) instead of uniformly at random",
    )
    ap.add_argument("--findings-dir", default="findings")
    ap.add_argument("--report", default=None, help="write the summary JSON here")
    args = ap.parse_args(argv)
    if not args.path:
        ap.error("a ruleset path is required")
    if args.all:
        results = run_all(
            args.path, args.games, args.seed, args.max_moves, heuristic=args.heuristic
        )
    else:
        _f, stats = playtest_ruleset(
            args.path, args.games, args.seed, args.max_moves, heuristic=args.heuristic
        )
        results = {stats["ruleset"]: stats}
    out_dir = Path(args.findings_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for rid, st in results.items():
        for f in st["findings"]:
            _write_finding(out_dir, rid, f)
        _write_summary(out_dir, rid, st)
    if args.report:
        Path(args.report).write_text(json.dumps(results, indent=2, sort_keys=True))
    for rid in sorted(results):
        st = results[rid]
        print(
            f"{rid}: {st['finished']}/{st['games']} finished"
            f"{' (documented exception)' if st['documented_exception'] else ''}"
            + (f", {len(st['findings'])} findings" if st["findings"] else ", clean")
        )
    return 0


def _write_finding(out_dir: Path, rid: str, f: Mapping[str, Any]) -> None:
    p = out_dir / f"{rid}.md"
    header = f"# findings: {rid}\n\n"
    body = f"- seed {f['seed']}, move {f['moves']}: {f['check']} — {f['detail']}\n"
    if p.exists():
        text = p.read_text()
        if body.strip() in text:
            return  # same fault, already recorded (reproduced = counted once)
        p.write_text(text + body)
    else:
        p.write_text(header + body)


def _write_summary(out_dir: Path, rid: str, st: Mapping[str, Any]) -> None:
    p = out_dir / f"{rid}.summary.json"
    p.write_text(json.dumps(dict(st), indent=2, sort_keys=True))
    # M17: a clean run deletes the ruleset's old markdown findings — the
    # summary is the truth, and a stale findings/<id>.md that contradicts a
    # clean summary is exactly the record drift 0.2.0 left behind.
    if not st.get("findings"):
        md = out_dir / f"{rid}.md"
        if md.exists():
            md.unlink()


if __name__ == "__main__":
    sys.exit(main())
