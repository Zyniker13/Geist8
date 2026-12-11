# 0019 — Écarté: the proposal exchange built as `exchange.proposal`

## What was built

Écarté (the catalogue's `ecarte`, proposal 0019) ships as
`proposed-rulesets/0019/ecarte.ruleset.json` on the new `exchange.proposal`
mechanic (`parlorlab/proposal.py`), with the forced overtake (the Stichzwang)
mapping to the shipped `follow.mode: "overtake"` (decision 0052) and the
special points reading three mech counters exposed to the DSL as
`exchanges()`, `proposals()` and `rejections()`.

The mechanic is a two-seat state machine driven entirely by the phase's
params and the ruleset's `allowed`/`declare` specs — no game-specific code:

- **The proposer's word** (default `left(dealer, 1)`, the elder hand):
  `propose` (only while the talon holds a card) or `play`.
- **The responder's word** (the dealer): `buy` or `reject`.
- **A buy** hands the word back to the proposer with `awaiting` set; the
  proposer then lays down any 1..min(maxBuy, talon, hand) cards as one
  `exchange` move (`discard` is an explicit card list) and draws the same
  count from the talon — hand size conserved, cards face up.
- **`reject` or `play`** ends the exchange (`proposal_done`), which is the
  phase's done-check, so the engine advances to trick play.
- **`declare`**: an optional single-shot declaration offered to every seat
  whose `allowed` holds — Écarté's trump-king declaration. The declaration's
  `set`/`to` run with `seat` bound; `mech["declare_spent"]` makes it
  single-shot.

The loop repeats exactly as decision 0019 describes: after a buy the
proposer may propose again, and the responder may buy or reject again,
until the proposer plays or the responder rejects; with the talon empty the
proposer's only word is `play`, so play must begin when the stock runs out.

## Scoring (Scheicher via Wikipedia/Pagat)

Each trick won scores 1. The trump-king declaration scores 1 immediately.
The vulnerability points: the elder hand is vulnerable when he never
proposed (`proposals() == 0`), the dealer when he rejected a proposal
(`rejections() > 0`); a vulnerable side taking three or more tricks concedes
a point to the other side. These are the order-dependent, conditional
bonuses decision 0019 called unexpressible — they turn out to be plain
expressions over the three counters, no event-ordering primitive needed.

## Simplifications

- The dealer's own exchange after a buy (Wikipedia: "the dealer should
  deal the same number of fresh cards ... following which the dealer must
  then also make an exchange") is modelled as the loop the rules already
  describe — the proposer keeps the word, and the dealer's counter-proposal
  is the proposer's `propose`/`play` choice. A dealer-initiated exchange is
  the same call the proposer makes; the mechanic is seat-agnostic, so the
  ruleset may name any seat as proposer.
- The cut for the dealer (the catalogue's "players cut") is modelled as
  `firstDealer: "random"` with rotation left.

## Verification

- `tests/test_proposal_exchange.py`: 4 tests — the proposer's first word,
  buy→exchange conserving hand size and draining the talon, reject/play
  ending the exchange, and the trump-king declaration gated and single-shot.
- `scripts/check_proposed.py`: OK.
- 1,000-game playtest: see STATUS.md.