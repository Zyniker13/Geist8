"""auction.ladder: the winning level/strain store on their own addresses."""

from parlorlab.ladder import _set_result
from parlorlab.load import new_state


def _state() -> object:
    """A real GameState with deal-scoped bid/trump/contract/declarer vars."""
    doc = {
        "format": "parlor.ruleset/1",
        "id": "ladder-result-test.standard",
        "game": "ladder-result-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "gamelrt.name", "default": "Ladder Result Test"},
        "summary": {"key": "gamelrt.summary", "default": "A ladder-result test rig."},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [
            {"id": "test", "title": "test", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [4], "default": 4, "teams": "partnershipOpposite"},
        "deck": {"base": "french-52"},
        "options": [],
        "rules": [{"id": "LRT-1.1", "text": {"key": "rulelrt.1.1", "default": "Bid."}}],
        "zones": [{"id": "hand", "scope": "seat", "visibility": "owner"}],
        "vars": {
            "contract": {"scope": "deal", "type": "string?", "initial": "null"},
            "declarer": {"scope": "deal", "type": "seat?", "initial": "null"},
            "bid": {"scope": "deal", "type": "int", "initial": "0"},
            "trump": {"scope": "deal", "type": "suit?", "initial": "null"},
        },
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "bid",
                "mechanic": "auction.ladder",
                "rule": "LRT-1.1",
                "params": {
                    "ladder": {"levels": [7, 8], "strains": ["H", "S"]},
                    "end": {"consecutivePassesAfterBid": 1},
                    "result": {
                        "contract": "deal.contract",
                        "declarer": {"set": "deal.declarer"},
                        "level": "deal.bid",
                        "strain": "deal.trump",
                    },
                },
            }
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "four-players"},
        "ai": {"profile": "random", "params": {}},
    }
    return new_state(doc)


def test_result_stores_level_and_strain_on_their_addresses():
    """result.level / result.strain each store the winning bid's level and
    strain on the ruleset's address (Pedro's bid names trumps)."""
    state = _state()
    params = {
        "result": {
            "contract": "deal.contract",
            "declarer": {"set": "deal.declarer"},
            "level": "deal.bid",
            "strain": "deal.trump",
        }
    }
    last = {"seat": 2, "call": "bid", "level": 11, "strain": "S"}
    history = [{"seat": 2, "call": "bid", "level": 11, "strain": "S"}]
    out = _set_result(state, params, last, history)
    assert out.vars["deal"]["bid"][0] == 11
    assert out.vars["deal"]["trump"][0] == "S"
    assert out.vars["deal"]["contract"][0] == "11S"
    assert out.vars["deal"]["declarer"][0] == 2
    assert out.mech.get("ladder_done") is True


def test_result_without_level_strain_leaves_those_vars_untouched():
    state = _state()
    params = {"result": {"contract": "deal.contract", "declarer": {"set": "deal.declarer"}}}
    last = {"seat": 0, "call": "bid", "level": 7, "strain": "H"}
    out = _set_result(state, params, last, [])
    assert out.vars["deal"]["contract"][0] == "7H"
    assert out.vars["deal"]["bid"][0] == 0
    assert out.vars["deal"]["trump"][0] is None
