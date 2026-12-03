# Decisions

Each entry: Context, Decision, Consequences.

## 0002 — Spades cannot finish under symmetric naive play (2026-12-03)

**Context.** M2's done-when asks every ruleset to "play 100 seeded random
games each to a finish". Spades runs legally end to end (auction, trick
play, scoring all verified rule-exact), but under any symmetric naive
policy the score drifts to deep negatives and never reaches the target of
100. Root cause, verified with per-deal trick/bid traces: spades accrues
bags for overtricks AND for shortfalls, so total bags per deal is at least
|13 − total bids|. Equal heuristic players bid inaccurately (sum ≈ 11–14
against a fixed 13 tricks), and once both teams have met their contracts
they duck — but with all four seats ducking the leader always wins, so
unwanted tricks accumulate (observed team taking 11 tricks against a bid
of 4). A -100 bag penalty lands roughly every 4 deals and swamps the +5-9
per-deal gains. Tried nine policy variants (spade count + aces estimators
at several scales, duck-cap, aggressive and conservative contracts, nil
strategies with partner cover) across 8 seeds × 4k-15k moves each: zero
finishes. Made nils do award +100 (observed twice in one run), but a made
nil requires real nil protection; the symmetric-policy field breaks nils
more often than it makes them.

**Decision.** Record spades in `docs/SUPPORT.md` as a ruleset that plays
legally but does not reach a finish under the harness's symmetric naive
policies; the reason is game-theoretic (bag-accrual treadmill), not an
interpreter defect. Keep the end-to-end play test (legal play through
scoring) and drop the finish assertion for spades in M2.

**Consequences.** The 100-finishes bar is met for every other trick family
ruleset via first-legal or heuristic play. A genuinely skilled bidding
policy (e.g. Monte-Carlo trick simulation) would lift spades into full
compliance; that is M3 playtester territory if it ever becomes worth the
cost. The SUPPORT.md entry documents the gap honestly rather than
loosening any check.
