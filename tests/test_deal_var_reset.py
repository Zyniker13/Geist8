"""Deal-scoped vars (deal / seatDeal / teamDeal) reset to their declared
initial at the start of every deal cycle — the scope name promises a
per-deal lifetime, and an auction-level redeal (Schafkopf's all-pass,
proposal 0004's round allPass) must not leak the previous deal's contract
into the next auction."""

from parlorlab.engine import apply, legal_moves, new_game
from parlorlab.load import load_ruleset


def _doc():
    return load_ruleset("proposed-rulesets/0004/schafkopf.ruleset.json")


def _announce(st):
    """The greedy move for the auction: announce when allowed, else first."""
    ms = legal_moves(st)
    for m in ms:
        if m.get("call") in ("rufer", "solo", "callAce", "nameTrump"):
            return m
    return ms[0]


def test_deal_contract_resets_after_redeal():
    """A deal whose auction all-passes must leave the next deal's contract
    null (not the previous deal's value), so announcing is legal again."""
    doc = _doc()
    st = new_game(doc, seed=5)
    # deal 0: force an announce, play the deal out to its score
    guard = 0
    contract_during_deal0 = None
    while st.deal_index == 0 and guard < 600:
        ms = legal_moves(st)
        assert ms, f"stuck in phase {st.phase_index}"
        st = apply(st, _announce(st))
        guard += 1
        c = st.vars["deal"].get("contract", {}).get(0)
        if c is not None and contract_during_deal0 is None:
            contract_during_deal0 = c
    # deal 1 must start with a fresh contract: every seat may announce again
    ms = legal_moves(st)
    calls = {m.get("call") for m in ms}
    assert contract_during_deal0 is not None, "deal 0 should have announced"
    assert any(c in ("rufer", "solo") for c in calls), (
        f"deal 1 auction must allow announcing after a played deal; got {calls}"
    )


def test_redeal_resets_contract_for_the_next_auction():
    """An all-pass redeal must clear deal.contract so the next auction can
    announce — the exact staleness that made every later deal all-pass."""
    doc = _doc()
    st = new_game(doc, seed=1)
    # pass through deal 0's auction: every seat passes, the hand is thrown in
    guard = 0
    redeals = 0
    while guard < 40:
        ms = legal_moves(st)
        assert ms, f"stuck in phase {st.phase_index}"
        st = apply(st, ms[0])  # pass/skip-first policy
        guard += 1
        if any(e.get("event") == "allPass" and e.get("action") == "redeal" for e in st.log[-3:]):
            redeals += 1
            break
    assert redeals == 1, "an all-pass auction must trigger the round redeal"
    assert st.vars["deal"].get("contract", {}).get(0) is None, (
        "the redeal must reset deal.contract to its initial (null)"
    )
    # after the redeal, the auction of the fresh deal must allow announcing
    seen: set[str] = set()
    for _ in range(12):
        ms = legal_moves(st)
        assert ms, f"no moves in phase {st.phase_index} after redeal"
        seen |= {str(m.get("call")) for m in ms}
        if seen & {"rufer", "solo"}:
            break
        st = apply(st, ms[0])
    assert seen & {"rufer", "solo"}, (
        f"after an all-pass redeal the auction must allow announcing again; saw {seen}"
    )
