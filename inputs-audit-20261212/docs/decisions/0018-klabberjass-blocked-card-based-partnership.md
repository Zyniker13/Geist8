# 0018 — Klabberjass blocked: card-based partnership, forced overtrump, sequence melds, out-of-turn doubles

## Context

Klabberjass (Wave 3, catalogue line 71) is a German Jass point-trick game on the 32-card Skat pack (french-52 minus 2–6 per suit). The catalogue names the four-player form (4 players, 4-card hands, partnership). Pagat's four-player version (the "Klabberjass for four" section) has these defining features:

- **Partnerships by card holding:** at the start, cards are dealt face-up one at a time until the first ace appears; dealing continues (omitting that player) until a second ace appears. The two players who received the aces are partners against the other two, and they change seats so partners sit opposite. This is a hidden, card-based partnership.
- **Deal and trump:** eight cards each (batches of 3, 2, 3); the dealer exposes the middle card of the last batch of three (the second-to-last card dealt) as the trump-suit card, which is added to the dealer's hand after the first round of bidding.
- **The forced overtrump/undertrump:** a player who cannot follow suit must trump; if trumps are led (or a side suit has been trumped) they must beat the highest trump played so far if possible, and if they cannot beat it they must still play a trump. This is a dynamic, trick-state-dependent obligation.
- **Sequence melds (Terz / Halber / Belle):** a Terz (three consecutive cards, 20 points) and a Halber (four or more consecutive, 50 points) are declared before the first trick; the team holding the best sequence scores *all* sequences held by both partners, the other team scoring nothing. A Belle (king and queen of trumps, 20 points) is scored separately when played. Sequences are ranked by a fixed comparison rule (Halber beats Terz; higher top card beats lower; trump-suit beats side-suit; earlier-to-play beats later).
- **Kontra / Re / Schenken:** an opponent of the trump-making team may double the score (Kontra) before the first trick; the trump maker or partner may double it again (Re); an opponent may offer to give up the game (Schenken) immediately after the auction. These are out-of-turn calls.
- **Scoring:** the trump-making team wins if it has more points (cards + melds + the last trick, worth 10 extra) than the opposing team; ties go to the opponents. The game value is 1 point (doubled to 2 by Kontra, 4 by Re), and the losing side scores twice what the winners would have.

## Decision

Klabberjass is **blocked** and recorded under Needs the Maintainer. The first and independent blocker is the **card-based partnership**: the two players holding the first two aces dealt face-up are partners, a hidden partnership defined by card holding. The DSL's team model is seat-based (`players.teams` is a static string; `team(seat)`/`partner(seat)` derive from it; `holderOf(card)` returns a seat but cannot *define* a team). No team-assignment-by-card mechanic exists — the same blocker as Sheepshead and Doppelkopf (decision 0005).

Additional independent blockers, each a known blocker class:

- **The forced overtrump/undertrump** is a dynamic, trick-state-dependent play obligation the DSL's trick-play mechanic (static `follow.mustFollow`, `winner`/`strength`) doesn't evidence — same class as Tute's forced overtake (decision 0011).
- **The sequence melds with the "best sequence scores all" rule** are comparative per-category declaration scoring: only the team with the best combination scores, with a fixed comparison rule (Halber > Terz, top card, trump suit, turn order) and a separate always-scored Belle. The DSL's `meld.declare`/`meldTotal()` sums the declarer's own melds (as in pinochle), not a per-category comparison between the two teams — same class as Piquet's comparative declaration scoring (decision 0013).
- **Kontra / Re / Schenken** are out-of-turn doubles and a give-up offer; the DSL's auction mechanics are strictly turn-based with no interrupt/out-of-turn concept — same class as Coinche (decision 0006) and Mus's envite/órdago (decision 0012).

The 32-card Skat pack, the eight-card deal, the exposed trump-suit card, the follow-suit trick play, the card point values (jass 20, mi 14, ace 11, ten 10, king 4, queen 3, jack 2, others 0), the last-trick bonus (10), and the partnership margin scoring are expressible; the card-based partnership is the first and independent blocker.

## Consequences

- Klabberjass is not added to `rulesets/` in M4; it is listed under Needs the Maintainer in `STATUS.md`.
- A card-based (dynamic, hidden) team-assignment mechanic is the prerequisite, the same extension needed for Sheepshead and Doppelkopf (decision 0005). The forced overtrump (decision 0011), the comparative meld scoring (decision 0013), and the out-of-turn doubles (decision 0006/0012) are separate, independent blockers that would each need their own engine support.
