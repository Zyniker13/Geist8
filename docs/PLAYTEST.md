# Playtest results

Every catalogue ruleset played by the reference interpreter with
seeded random players (`parlorlab playtest inputs --all --games 1000`).
Regenerate with `.venv/bin/python scripts/playtest_doc.py` after a
sweep. 34 rulesets, 34,000 games.

| ruleset | games | finished | verdict |
| --- | --- | --- | --- |
| beggar-my-neighbor.standard | 1000 | 0 | documented exception |
| belote.standard | 1000 | 1000 | clean |
| briscola.standard | 1000 | 1000 | clean |
| cassino.standard | 1000 | 1000 | clean |
| concentration.standard | 1000 | 1000 | clean |
| contract-bridge.rubber | 1000 | 0 | documented exception |
| crazy-eights.standard | 1000 | 1000 | clean |
| cribbage.six-card | 1000 | 1000 | clean |
| durak.standard | 1000 | 1000 | clean |
| euchre.standard | 1000 | 896 | 4 finding(s) |
| five-hundred-rummy.standard | 1000 | 1000 | clean |
| freecell.standard | 1000 | 0 | documented exception |
| gin-rummy.standard | 1000 | 1000 | clean |
| go-fish.standard | 1000 | 1000 | clean |
| golf.standard | 1000 | 1000 | clean |
| hearts.standard | 1000 | 1000 | clean |
| klondike.standard | 1000 | 0 | documented exception |
| manille.standard | 1000 | 1000 | clean |
| oh-hell.standard | 1000 | 0 | documented exception |
| old-maid.standard | 1000 | 1000 | clean |
| pinochle.double-deck | 1000 | 1000 | clean |
| pinochle.standard | 1000 | 1000 | clean |
| pitch.standard | 1000 | 1000 | clean |
| president.standard | 1000 | 1000 | clean |
| rummy.standard | 1000 | 1000 | clean |
| russian-bank.standard | 1000 | 1000 | clean |
| scopa.standard | 1000 | 1000 | clean |
| sevens.standard | 1000 | 1000 | clean |
| skat.standard | 1000 | 1000 | clean |
| spades.standard | 1000 | 4 | documented exception |
| spider.standard | 1000 | 0 | documented exception |
| spite-and-malice.standard | 1000 | 0 | documented exception |
| war.standard | 1000 | 1000 | clean |
| whist.standard | 1000 | 1000 | clean |

Verdicts: 25 clean, 8 documented exception, 1 with findings.

A documented exception is a ruleset the catalogue cannot express so a
naive random player never finishes; the shape limitation is recorded in
docs/SUPPORT.md, and these get the short move bound rather than findings.

## Findings

### euchre.standard

- `no-legal-move@9:no legal moves and game not finished` — rule —, seeds: 15
- `no-legal-move@7:no legal moves and game not finished` — rule —, seeds: 24
- `no-legal-move@6:no legal moves and game not finished` — rule —, seeds: 34
- `no-legal-move@8:no legal moves and game not finished` — rule —, seeds: 235

Per-finding minimal logs: `findings/euchre.standard.md`. A finding counts only
when its seed reproduces it in two runs of the same seed.

## Rules never reached

- beggar-my-neighbor.standard: 6/6 never reached — BMN-1.1, BMN-2.1, BMN-3.1, BMN-3.2, BMN-3.3, BMN-4.1
- belote.standard: 3/5 never reached — BEL-1.1, BEL-3.2, BEL-7.1
- briscola.standard: 6/7 never reached — BRI-1.1, BRI-2.1, BRI-2.2, BRI-2.4, BRI-2.5, BRI-5.1
- cassino.standard: 6/12 never reached — CAS-1.1, CAS-2.1, CAS-2.2, CAS-2.3, CAS-2.4, CAS-6.1
- concentration.standard: 5/5 never reached — CC-1.1, CC-2.1, CC-2.2, CC-2.3, CC-4.1
- contract-bridge.rubber: 8/12 never reached — BRG-1.1, BRG-2.2, BRG-2.4, BRG-2.6, BRG-3.2, BRG-4.1, BRG-4.6, firstOfWinningSideToNameStrain
- crazy-eights.standard: 4/5 never reached — CE-1.1, CE-2.2, CE-2.3, CE-5.1
- cribbage.six-card: 8/9 never reached — CRB-1.1, CRB-2.1, CRB-3.1, CRB-3.2, CRB-4.1, CRB-4.2, CRB-5.1, CRB-6.1
- durak.standard: 7/8 never reached — DUK-1.1, DUK-2.1, DUK-2.3, DUK-2.4, DUK-2.5, DUK-2.6, DUK-5.1
- euchre.standard: 7/9 never reached — EUC-1.1, EUC-2.1, EUC-2.2, EUC-2.3, EUC-2.4, EUC-3.2, EUC-5.1
- five-hundred-rummy.standard: 3/4 never reached — R5-1.1, R5-4.1, R5-5.1
- freecell.standard: 6/6 never reached — FC-1.1, FC-2.1, FC-2.2, FC-2.3, FC-3.1, FC-4.1
- gin-rummy.standard: 4/5 never reached — GIN-1.1, GIN-3.2, GIN-3.3, GIN-5.1
- go-fish.standard: 7/7 never reached — GF-1.1, GF-2.1, GF-2.2, GF-2.3, GF-3.1, GF-3.2, GF-5.1
- golf.standard: 3/4 never reached — GLF-1.1, GLF-3.1, GLF-5.1
- hearts.standard: 7/8 never reached — HRT-1.1, HRT-2.1, HRT-3.2, HRT-3.3, HRT-3.4, HRT-4.1, HRT-5.1
- klondike.standard: 7/7 never reached — KL-1.1, KL-2.1, KL-2.2, KL-2.3, KL-3.1, KL-3.2, KL-4.1
- manille.standard: 3/5 never reached — MAN-1.1, MAN-3.2, MAN-7.1
- oh-hell.standard: 4/5 never reached — OH-1.1, OH-2.1, OH-2.3, OH-4.1
- old-maid.standard: 5/5 never reached — OM-1.1, OM-2.1, OM-2.2, OM-2.3, OM-4.1
- pinochle.double-deck: 5/8 never reached — PDD-1.1, PDD-2.1, PDD-3.1, PDD-4.2, PDD-7.1
- pinochle.standard: 5/10 never reached — PIN-1.1, PIN-2.1, PIN-3.1, PIN-4.2, PIN-7.1
- pitch.standard: 4/5 never reached — PIT-1.1, PIT-2.1, PIT-2.2, PIT-7.1
- president.standard: 3/4 never reached — PRE-1.1, PRE-2.1, PRE-2.2
- rummy.standard: 4/5 never reached — RU-1.1, RU-3.2, RU-3.3, RU-5.1
- russian-bank.standard: 6/6 never reached — RB-1.1, RB-2.1, RB-2.2, RB-2.3, RB-3.1, RB-4.1
- scopa.standard: 7/11 never reached — SCP-1.1, SCP-2.1, SCP-2.2, SCP-2.3, SCP-2.4, SCP-4.5, SCP-6.1
- sevens.standard: 4/4 never reached — SEV-1.1, SEV-2.1, SEV-3.1, SEV-4.1
- skat.standard: 7/10 never reached — SKT-1.1, SKT-2.1, SKT-2.2, SKT-2.3, SKT-4.2, SKT-7.1, firstToAccept
- spades.standard: 5/8 never reached — SPD-1.1, SPD-2.1, SPD-2.2, SPD-3.2, SPD-5.1
- spider.standard: 5/5 never reached — SP-1.1, SP-2.1, SP-2.2, SP-3.1, SP-4.1
- spite-and-malice.standard: 5/5 never reached — SM-1.1, SM-2.1, SM-2.2, SM-2.3, SM-3.1
- war.standard: 5/5 never reached — WR-1.1, WR-2.1, WR-2.2, WR-2.3, WR-4.1
- whist.standard: 3/4 never reached — WH-1.1, WH-2.2, WH-4.1

## Phases never entered

- beggar-my-neighbor.standard: deal, play, score
- belote.standard: deal, play, score
- briscola.standard: deal, play, score
- cassino.standard: deal, play, score
- concentration.standard: deal, play, score
- contract-bridge.rubber: auction, deal, play, score
- crazy-eights.standard: deal, play, score
- cribbage.six-card: deal, layAway, pegging, show, starter
- durak.standard: deal, play, score
- euchre.standard: bid, deal, pickup, play, score
- five-hundred-rummy.standard: deal, score, turn
- freecell.standard: deal, play
- gin-rummy.standard: deal, score, turn
- go-fish.standard: deal, play, score
- golf.standard: deal, play, score
- hearts.standard: deal, pass, play, score
- klondike.standard: deal, play
- manille.standard: deal, play, score
- oh-hell.standard: bid, deal, play, score
- old-maid.standard: deal, play, score
- pinochle.double-deck: bid, deal, meld, play, score
- pinochle.standard: bid, deal, meld, play, score
- pitch.standard: deal, play, score
- president.standard: deal, play, score
- rummy.standard: deal, score, turn
- russian-bank.standard: deal, play
- scopa.standard: deal, play, score
- sevens.standard: deal, play, score
- skat.standard: auction, deal, play, score
- spades.standard: bid, deal, play, score
- spider.standard: deal, play
- spite-and-malice.standard: deal, play
- war.standard: deal, play, score
- whist.standard: deal, play, score
