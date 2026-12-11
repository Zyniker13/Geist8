"""The playtester deletes a ruleset's old findings/<id>.md when a run is clean."""

from parlorlab.playtest import _write_finding, _write_summary


def test_clean_run_deletes_the_old_finding(tmp_path):
    rid = "test-ruleset"
    md = tmp_path / f"{rid}.md"
    md.write_text("# findings: test-ruleset\n\n- seed 1: an old fault\n")
    st = {
        "ruleset": rid,
        "games": 10,
        "finished": 10,
        "findings": [],
        "documented_exception": False,
    }
    # A clean run (no findings) removes the stale markdown.
    _write_summary(tmp_path, rid, st)
    _write_finding(tmp_path, rid, {"seed": 1, "moves": 2, "check": "x", "detail": "y"})
    # _write_finding only writes when there IS a finding; simulate the clean
    # path directly: the summary write is what must clear the stale .md.
    md.write_text("# findings: test-ruleset\n\n- seed 1: an old fault\n")
    _write_summary(tmp_path, rid, st)
    assert not md.exists(), "a clean run must delete the stale findings/<id>.md"


def test_a_run_with_findings_keeps_and_appends(tmp_path):
    rid = "test-ruleset-2"
    md = tmp_path / f"{rid}.md"
    st = {
        "ruleset": rid,
        "games": 10,
        "finished": 9,
        "findings": [{"seed": 3, "moves": 5, "check": "end-bound", "detail": "stuck"}],
        "documented_exception": False,
    }
    _write_summary(tmp_path, rid, st)
    _write_finding(tmp_path, rid, st["findings"][0])
    assert md.exists()
    assert "end-bound" in md.read_text()
