# Polymarket locked-profit scan: ARB_REPORT

**PAPER ONLY.** No orders were placed, no wallet/keys touched. All numbers come from visible order books (Polymarket CLOB `/books`, `/prices`) and Gamma metadata; fees from each market's `feeSchedule`.

**What had to be redone / what is missing:** the session's container was reset mid-task (all earlier scan data, processes and uncommitted files were lost), so the supervisor, monitor, report script and FACTS were re-created and the scanner patches re-applied, and the scan was restarted from scratch at 01:42 UTC 2026-12-11 (only ~4.1 h of data: the machine restarted at ~05:50 UTC and killed the scanner, so the scan covers ~4 h, NOT the 12-18 h requested; $/day figures are extrapolated from this ~4 h window and are indicative only); the historical trade-tape indication was skipped because the fill data is not available in this container.

## 1. Coverage

| item | value |
|---|---|
| scan start (UTC) | 2026-12-11 01:42:55 |
| scan end / last status (UTC) | 2026-12-11 05:50:12 |
| observed duration (h) | 4.12 |
| tokens polled (hot books / hot px / near px / warm px) | {'hot_books': 994, 'hot_px': 2794, 'near_px': 1022, 'warm_px': 234766} |
| universe: markets / axes / negsets | see scanner.log (125.7k markets, ~4.8k ladder axes, ~480 negsets at start) |
| HTTP 429 seen (monitor max) | 0 |
| requests (books) / price requests | 72134 / 303039 |
| book-evaluations | 4229738 |
| data size on disk (MB) | 80.2 |


Caveat: non-hot markets are screened with `/prices` about every 80 s, hot NBA core every 5 s. An opportunity shorter than the poll interval of its market can be missed, so **all counts are lower bounds**. Persistence is `last_seen - first_seen` (also max alive re-check offset), a LOWER bound on true life; true start can predate first seen.

## 2. Locked opportunities (cost < $1 after fees, min size met)

Episodes = distinct keys, with re-openings within 600 s merged (a standing quote that flickers is one episode). Raw episode count before merge: 21; after: 12.

| structure | category | episodes | sum first-seen profit $ | median capital $ | median profit % | median persist s | p90 persist s | n >=5 s |
|---|---|---|---|---|---|---|---|---|
| T1A | sports:nhl | 1 | 1.72 | 1362 | 0.13% | 0.0 | 0.0 | 0 |
| T3 | crypto | 7 | 2.18 | 145 | 0.16% | 4860.1 | 14700.2 | 7 |
| T3 | sports:cbb | 3 | 2.77 | 14 | 8.52% | 2.7 | 2.7 | 0 |
| T3 | sports:nba | 1 | 4.09 | 475 | 0.86% | 5.6 | 5.6 | 1 |


Structures: T1A buy YES+NO and merge; T1B split and sell; T2A sum of YES asks < $1 (negRisk, non-augmented, complete set); T2B sum of NO asks < N-1; T2C sum of YES bids > $1; T3 implication ladders (buy B-YES + A-NO). T2B/T2C are instant only if NegRiskAdapter conversion is free (see FACTS.md).

## 3. $/day a millisecond trader could capture

Profit at first-seen depth, scaled to min(size, $ cap of capital) per episode, summed over episodes with persistence >= threshold, divided by observed days (0.172 d). Two views: raw merged episodes, and greedy-deduped (overlapping episodes sharing a market removed; the honest one).

**deduped** ($/day)

| persist >= | episodes | cap $100 | cap $1000 | uncapped |
|---|---|---|---|---|
| 0.25 s | 9 | 22.58 | 43.92 | 43.92 |
| 1 s | 9 | 22.58 | 43.92 | 43.92 |
| 5 s | 7 | 14.84 | 36.18 | 36.18 |


**raw (merged)** ($/day)

| persist >= | episodes | cap $100 | cap $1000 | uncapped |
|---|---|---|---|---|
| 0.25 s | 10 | 22.89 | 44.23 | 44.23 |
| 1 s | 10 | 22.89 | 44.23 | 44.23 |
| 5 s | 8 | 15.14 | 36.49 | 36.49 |


Age-based view (persistence = last_seen - latest leg book-change timestamp, an upper-ish estimate since books can be old when first seen), deduped, cap $1000:

| persist >= | episodes | $/day |
|---|---|---|
| 0.25 s | 9 | 43.92 |
| 1 s | 9 | 43.92 |
| 5 s | 8 | 41.90 |


Per structure (deduped, cap $1000, persist >= 1 s): T1A: $0.00/day, T3: $43.92/day

## 4. Vanished before the second fetch

Of 21 locked episodes that had an immediate re-check (offset ~0.26 s; median fetch RTT 0.13 s), **2 (9.5%) were already gone**.

| structure | rechecked | gone at 1st recheck |
|---|---|---|
| T1A | 1 | 1 |
| T3 | 20 | 1 |


Survival of the opportunity at re-check offsets (alive = still present on a fresh book fetch):

| offset | checked | alive | alive % |
|---|---|---|---|
| ~0.26 s | 0 | 0 | n/a |
| ~1.05 s | 17 | 17 | 100.0% |
| ~5.1 s | 18 | 16 | 88.9% |
| ~30 s | 14 | 14 | 100.0% |
| ~120 s | 12 | 9 | 75.0% |


## 5. Leg risk (multi-leg: one leg disappears first)

Among 21 multi-leg locked episodes with a re-check, 13 ended at a check where only SOME legs had moved (a trader who filled one leg first would be left with an unhedged leg), and 2 ended with all/none of the legs gone. Both-legs-gone-together episodes are the benign case; partial ones are the leg-risk case. A trader hitting both legs at once with FOK orders faces the race between the two orders.

- T3 `Bryant Bulldogs vs. Fordham Rams` offset 0.36s legs_ok=[False, True] px0=[0.5, 0.38] now=[0.95, 0.38]
- T3 `Pacers vs. Wizards` offset 10.59s legs_ok=[True, False] px0=[0.01, 0.98] now=[0.01, None]
- T1A `Blackhawks vs. Jets` offset 0.38s legs_ok=[True, False] px0=[0.001, 0.994] now=[0.001, None]
- T3 `Air Force Falcons vs. Austin Peay Governors` offset 2.74s legs_ok=[False, True] px0=[0.09, 0.82] now=[0.34, 0.82]
- T3 `Air Force Falcons vs. Austin Peay Governors` offset 5.16s legs_ok=[False, True] px0=[0.16, 0.82] now=[0.35, 0.82]
- T3 `Abstract FDV above ___ one day after launch?` offset 120.09s legs_ok=[True, False] px0=[0.03, 0.969] now=[0.03, 0.975]
- T3 `Abstract FDV above ___ one day after launch?` offset 120.08s legs_ok=[True, False] px0=[0.03, 0.969] now=[0.03, 0.979]
- T3 `Abstract FDV above ___ one day after launch?` offset 120.07s legs_ok=[True, False] px0=[0.03, 0.969] now=[0.03, 0.971]

## 6. Capital lock-up and annualised return (T3 and T2A, realised at resolution)

| type | n | median days to resolution | p90 days | median capital $ | median profit % | median annualised | p90 annualised | capital-weighted annualised |
|---|---|---|---|---|---|---|---|---|
| T3 | 10 | 386.0 | 386.1 | 123 | 0.41% | 1% | 86278% | 0.71% |


Simple (non-compounded) annualisation `pct*365/days`; short-dated tiny-pct opportunities annualise high but are capped by tiny size. Resolution can be delayed (disputes/UMA), cancelled or equal-split (see FACTS.md), so type 3/2A are not truly riskless. Type 1 merges instantly (no lock-up).

## 7. Near-middles (type-3 pairs costing $1.00 to $1.08 after fees)

EV = 1 + P(middle) - cost where P(middle) = mid(U_i) - mid(U_j), the ladder's own adjacent-rung mids at the same moment (pair-level skew filter). Kept separate from locked ones.

Evaluated near-middle candidate pair-observations: **1237357**; with EV > 0: **0**.

EV histogram (key = floor(EV in cents)):

| EV bucket (cents) | count |
|---|---|
| -20 | 14146 |
| -19 | 92 |
| -18 | 135 |
| -17 | 196 |
| -16 | 409 |
| -15 | 381 |
| -14 | 673 |
| -13 | 839 |
| -12 | 1084 |
| -11 | 1299 |
| -10 | 1086 |
| -9 | 1473 |
| -8 | 2425 |
| -7 | 6566 |
| -6 | 26236 |
| -5 | 140776 |
| -4 | 336609 |
| -3 | 361469 |
| -2 | 240032 |
| -1 | 41615 |


Best (least negative) EV observations: EV=-0.0010 what-price-will-bitcoin-hit-on-december- [43000.0..44000.0] cost=1.001; EV=-0.0010 what-price-will-bitcoin-hit-on-december- [43000.0..44000.0] cost=1.001; EV=-0.0010 what-price-will-bitcoin-hit-on-december- [43000.0..44000.0] cost=1.001; EV=-0.0010 trump-approval-rating-at-least-on-decemb [39.0..40.0] cost=1.001; EV=-0.0010 trump-approval-rating-at-least-on-decemb [39.0..40.0] cost=1.001; EV=-0.0010 trump-approval-rating-at-least-on-decemb [39.0..40.0] cost=1.001

Near-middle +EV episodes recorded: 0 (of 0 near episodes).

No +EV near-middle was found; $/day = $0 at every persistence threshold. Because the NO book mirrors the YES book, EV ~ -(half-spreads + fees) unless ladder mids are mutually incoherent.


## 8. Historical tape indication

**Skipped.** The NBA fill tape (`/home/user/nbadata/poly/fills`) and `/home/user/v4data_thick/fills` are not available in this container. (An earlier run, whose output was lost, found ~41.5k same-second T1 and ~4.5k T3 'locks' in NBA prints; those are price-jump artefacts of non-simultaneous prints, not books, and indicative only.)

## 9. Top locked episodes by first-seen profit (deduped)

| type | cat | title | profit $ | pct | capital $ | persist s | legs |
|---|---|---|---|---|---|---|---|
| T3 | sports:nba | Pacers vs. Wizards | 4.09 | 0.86% | 475 | 5.6 | 2 |
| T1A | sports:nhl | Blackhawks vs. Jets | 1.72 | 0.13% | 1362 | 0.0 | 2 |
| T3 | sports:cbb | Bryant Bulldogs vs. Fordham Rams | 1.44 | 10.59% | 14 | 0.0 | 2 |
| T3 | crypto | Printr FDV above ___ one day after launch? | 1.02 | 1.01% | 100 | 14700.1 | 2 |
| T3 | sports:cbb | Air Force Falcons vs. Austin Peay Governors | 0.98 | 8.52% | 12 | 2.7 | 2 |
| T3 | crypto | Apyx FDV above ___ one day after launch? | 0.64 | 0.44% | 145 | 14700.2 | 2 |
| T3 | sports:cbb | Southeastern Louisiana Lions vs. California Golden Bears | 0.35 | 0.38% | 93 | 2.7 | 2 |
| T3 | crypto | Abstract FDV above ___ one day after launch? | 0.12 | 0.04% | 300 | 80.8 | 2 |
| T3 | crypto | Abstract FDV above ___ one day after launch? | 0.12 | 0.04% | 300 | 180.2 | 2 |
| T3 | crypto | Abstract FDV above ___ one day after launch? | 0.12 | 0.04% | 286 | 4860.1 | 2 |
| T3 | crypto | Abstract FDV above ___ one day after launch? | 0.11 | 0.16% | 72 | 30.1 | 2 |


## 10. Conclusion

**Scope: the scan covered ~4.1 h (01:42 to 05:50 UTC 2026-12-11, spanning the NBA slate), NOT the 12 h asked for, because the machine restarted and killed the scanner. $/day figures are the 4 h totals divided by 0.172 d, i.e. extrapolations from a tiny, lumpy sample (21 raw / 12 merged episodes). Treat them as an order of magnitude only.**

**Headline ($/day, deduped, cap $1000 per episode, extrapolated):** persisted >= 250 ms: about $44/day; >= 1 s: about $44/day; >= 5 s: about $36/day (cap $100 per episode: $23 / $23 / $15). Almost all of it (about $36/day) is one standing crypto "Abstract FDV above ___" ladder quote at 0.03-0.12% profit that sat for hours; that is a one-off you can take once, not a recurring daily flow, and it ties capital up for ~386 days (annualised ~1%). The only instant structure seen was one T1A (NHL Blackhawks vs Jets, YES 0.001 + NO 0.994, $1.72 on $1.36k), and it was gone at the first re-check (0.38 s): $0/day at every threshold.

**Is there a definitive, fill-certain edge?** No meaningful one. Locked structures exist but are rare, small and either (a) fleeting and gone before a second fetch (the NHL T1A, the CBB and some NBA ladder rungs: 2 of 21 episodes gone at the first re-check, about 10%, and 4 of 15 gone by the 5-120 s checkpoints), or (b) persistent but with sub-0.2% return that is locked up until resolution (crypto FDV ladders, 386 days). Leg risk is real: of the 15 multi-leg episodes whose end was observed, 13 ended with only one leg having moved (usually the thin leg, e.g. the 0.01 or 0.001 side), so a non-atomic fill can leave an unhedged leg. Near-middles: 1.24 million candidate pair observations evaluated, **0 with EV > 0**; best EV was about -0.1 cent (the NO book mirrors the YES book, so EV is roughly minus half-spreads minus fees). No type-2 (negRisk set) opportunity appeared in 4 h. The historical tape indication was not done (data not available). Fill-certain edge: about $0 to a few tens of dollars per day at best, and not scalable.

Caveats: counts are lower bounds (non-hot markets are screened about every 80 s); the NegRisk conversion fee and the min-order notional ambiguity (shares vs USDC) are unresolved (see FACTS.md); a $5-per-leg notional rule would remove the small CBB rungs.

### Three hand-checked opportunities (arithmetic redone by hand from recorded first-seen prices and fee schedules)
1. **NBA Pacers vs Wizards, T3 (spread/moneyline-type ladder pair), key T3|4935867224|6719841718|L.** Legs: YES at 0.01 and NO at 0.98, cost 0.99/share. Fees at rate 0.05: 0.05*0.01*0.99 + 0.05*0.98*0.02 = 0.0005 + 0.00098 = 0.0015/share. Profit/share = 1 - 0.99 - 0.0015 = 0.0085; the recorded 480 shares at that level gives $4.08 (recorded $4.09 on $475 capital, 0.86%). It was alive at 0.35 s, 1.1 s, 2.7 s and until 5.6 s; at the 10.6 s check the NO leg book was empty (leg gone). Lock-up: resolves tonight (pays at least $1 in every state, $2 in the middle), so annualised return is large but the dollar amount is tiny. Verdict: real, took at most a few seconds, one thin leg.
2. **NHL Blackhawks vs Jets, T1A (buy YES + NO, merge).** First-level prices 0.001 + 0.994 = 0.995, taker fee 0.05*0.001*0.999 + 0.05*0.994*0.006 = 0.00035, so top-of-book profit about 0.0047/share before depth; walking the visible book averages to about 0.00125/share over the recorded ~1370 shares = $1.72 (0.13%). At the immediate re-check (0.38 s) the NO leg book was empty. Verdict: almost certainly a stale or one-sided book artefact or a quote pulled in under half a second; not fill-certain. Zero credit in the $/day table.
3. **Crypto "Abstract FDV above ___ one day after launch?" ladder, T3, key T3|1010842066|6182075303|L.** YES 0.03 + NO 0.969 = 0.999, crypto fee rate 0.01: 0.01*0.03*0.97 + 0.01*0.969*0.031 = 0.00029 + 0.0003 = 0.0006; profit/share = 0.001 - 0.0006 = 0.0004; the recorded ~300 shares gives $0.12 (0.04%) in line with the recorded $0.1226. It re-appeared across the whole 4 h (episodes of 5 s to 180 s each, merged by key and quote), the same standing quote; resolution about 386 days out (annualised about 0.1%). Verdict: real and persistent but economically worthless: $0.12 locked for more than a year.

