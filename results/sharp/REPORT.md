# E50 Exchange / sportsbook anchor: fails at the DEV stage, TEST never opened (2026-12-22)
**Idea.** Use Betfair Exchange (soccer) or DraftKings closing odds (US sports), vig removed, as fair value; buy on Polymarket when it is cheaper by more than costs. Rules: SPEC.md.

| DEV sample | games | median/mean gap to reference | does the reference forecast better than Polymarket? |
|---|---|---|---|
| Soccer moneyline, near kickoff (tur, ere, por, elc) | 947 in all rows | 0.7c mean | no (t -1.0) |
| Soccer total 2.5, near kickoff | same | 0.85c mean | slightly (t 2.3) |
| Soccer, Fri/Tue evening | same | 1.3-1.4c mean | no (t 0.2 / 1.3) |
| NHL moneyline | 1,142 | 0.72c median | no (t -0.3) |
| College basketball moneyline | 863 | 1.17c median | no (t -0.05) |

**Trading.** No taker or resting configuration reached t 2. The large pre-game soccer number (+14 to +49c) is one match, Oxford-Preston 2025-12-12, where a single order swept the book.
With another game's odds as reference, resting orders lose 6-19c (t -2 to -11), so the simulator does separate real from fake references.
**Not run:** EPL (partial), Bundesliga, La Liga, Serie A, Ligue 1, MLS, MLB, NFL, CFB. Downloads were stopped once five leagues showed the same picture.
**Data rule learned:** drop references whose implied probabilities do not sum to 0.97-1.05; some "exchange" rows had no real market (sums up to 2.75).
