"""Render docs/PLAYTEST.md from docs/PLAYTEST-raw.json.

Usage: .venv/bin/python scripts/playtest_doc.py
Reads the JSON the playtester writes (`--report docs/PLAYTEST-raw.json`)
and writes docs/PLAYTEST.md, the M3 deliverable: one row per ruleset with
its verdict, then the findings (deduplicated, with seeds) and the rule/
phase coverage gaps.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

RAW = Path("docs/PLAYTEST-raw.json")
OUT = Path("docs/PLAYTEST.md")


def _verdict(entry: dict[str, Any]) -> str:
    distinct = {str(f["key"]) for f in entry["findings"]}
    if distinct:
        return f"{len(distinct)} finding(s)"
    if entry["documented_exception"]:
        return "documented exception"
    return "clean"


def render(raw: dict[str, dict[str, Any]]) -> str:
    """Return the full markdown document text."""
    ids = sorted(raw)
    verdict_counts = Counter(_verdict(raw[rid]) for rid in ids)
    total_games = sum(int(raw[rid]["games"]) for rid in ids)
    lines = [
        "# Playtest results",
        "",
        "Every catalogue ruleset played by the reference interpreter with",
        "seeded random players (`parlorlab playtest inputs --all --games 1000`).",
        "Regenerate with `.venv/bin/python scripts/playtest_doc.py` after a",
        f"sweep. {len(ids)} rulesets, {total_games:,} games.",
        "",
        "| ruleset | games | finished | verdict |",
        "| --- | --- | --- | --- |",
    ]
    for rid in ids:
        e = raw[rid]
        lines.append(f"| {rid} | {e['games']} | {e['finished']} | {_verdict(e)} |")
    lines += [
        "",
        f"Verdicts: {verdict_counts.get('clean', 0)} clean, "
        f"{verdict_counts.get('documented exception', 0)} documented exception, "
        f"{sum(v for k, v in verdict_counts.items() if k.endswith('finding(s)'))} with findings.",
        "",
        "A documented exception is a ruleset the catalogue cannot express so a",
        "naive random player never finishes; the shape limitation is recorded in",
        "docs/SUPPORT.md, and these get the short move bound rather than findings.",
        "",
    ]
    with_findings = [rid for rid in ids if raw[rid]["findings"]]
    if with_findings:
        lines += ["## Findings", ""]
    for rid in with_findings:
        e = raw[rid]
        lines += [f"### {rid}", ""]
        seen: set[str] = set()
        for f in e["findings"]:
            key = str(f["key"])
            if key in seen:
                continue
            seen.add(key)
            seeds = [str(g["seed"]) for g in e["findings"] if g["key"] == key]
            rule = str(f.get("rule") or "—")
            lines.append(f"- `{key}` — rule {rule}, seeds: {', '.join(seeds)}")
        lines += [
            "",
            f"Per-finding minimal logs: `findings/{rid}.md`. A finding counts only",
            "when its seed reproduces it in two runs of the same seed.",
            "",
        ]
    missing_rules = [(rid, raw[rid]["rules_missing"]) for rid in ids if raw[rid]["rules_missing"]]
    if missing_rules:
        lines += ["## Rules never reached", ""]
        for rid, miss in missing_rules:
            lines.append(
                f"- {rid}: {len(miss)}/{raw[rid]['rules_total']} never reached — "
                + ", ".join(str(m) for m in miss)
            )
        lines += [""]
    missing_phases = [
        (rid, raw[rid]["phases_missing"]) for rid in ids if raw[rid]["phases_missing"]
    ]
    if missing_phases:
        lines += ["## Phases never entered", ""]
        for rid, miss in missing_phases:
            lines.append(f"- {rid}: " + ", ".join(str(m) for m in miss))
        lines += [""]
    return "\n".join(lines)


def main() -> None:
    raw = json.loads(RAW.read_text())
    OUT.write_text(render(raw))
    print(f"wrote {OUT} from {RAW}")


if __name__ == "__main__":
    main()
