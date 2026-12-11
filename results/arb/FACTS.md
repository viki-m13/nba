# FACTS relied on (docs.polymarket.com and Polymarket GitHub repos, fetched 2026-12-11 by plain GET with User-Agent research-client/1.0)

Quotes are verbatim. Items marked EMPIRICAL were measured by the scanner against the live API, not read from docs.

## 1. Order book endpoints (docs: market-data/prices-order-books)
- "Bids are ordered by ascending price and asks by descending price, so the best bid and ask are the last entries in their respective arrays." The scanner therefore sorts levels itself (bids descending, asks ascending).
- Book fields include `min_order_size` ("5" in examples), `tick_size` ("0.01"), `timestamp`, `hash`. `POST /books` is the batch form (up to 500 token ids per call used here).
- EMPIRICAL: `POST /prices` with `side` BUY returned the best BID and `SELL` the best ASK, i.e. the reverse of what the docs wording suggests. The scanner uses /prices only as a cheap screen (about 60 B/token vs about 1 KB/book); every candidate is confirmed on a full /books fetch before it is recorded.

## 2. Tick and minimum order size (docs: market-data/market-details)
- "Every market enforces a minimum price increment, also known as the **tick size**, and a minimum order size. ... Orders smaller than the minimum order size are rejected."
- `orderMinSize` (Gamma): "Minimum order size in USDC. The CLOB rejects orders below this threshold." Yet the book's `min_order_size` is "5" and py-clob-client's example is `OrderArgs(token_id=..., price=0.01, size=5.0, side=BUY)` where size is shares. AMBIGUOUS (shares vs USDC notional). The scanner requires, per leg, shares >= min_order_size AND notional >= $1; it also stores per-leg cost so a stricter "$5 notional per leg" rule can be checked afterwards.

## 3. Taker fee (docs: trading/fees)
- "fee = C × feeRate × p × (1 - p)" where "C = number of shares traded and p = price of the shares."
- "Makers are never charged fees. Only takers pay fees." Fee rates by category: Sports 0.05, Crypto (other than BTC 5/15-minute) 0.01, Politics excluding elections 0.01, Politics elections 0.05, Economics/Culture/Weather/Mentions 0.01, Geopolitics 0, Finance/Tech/Other 0.05.
- Per-market parameters (docs: market-data/market-details): `feesEnabled` ("Whether fees are active for this market"), `feeSchedule.rate` ("Base rate used in the fee calculation"), `feeSchedule.exponent` ("exponent applied to the price component"), `feeSchedule.takerOnly`. Scanner fee per share = rate × (p(1-p))^exponent when `feesEnabled`; a missing schedule falls back to 0.05 (conservative). Every leg is a taker leg here, so fees apply to every leg.

## 4. Split and merge (docs: concepts/positions-tokens)
- "Splitting `1 pUSD` creates 1 Yes position and 1 No position."
- Merge: "Convert a complete set back into pUSD. Merging requires equal amounts of Yes and No positions. 100 Yes positions + 100 No positions → 100 pUSD". It is an on-chain operation with no resolution wait, so T1A (buy YES + NO, merge) is locked at entry; T1B (split $1, sell both) uses the reverse. Gas is not modelled (small on Polygon, but non-zero).
- "A binary market can resolve to a split payout instead of a full $1 or $0, in which case each side redeems for its share. Negative-risk markets never split."
  => A YES+NO pair always redeems for $1 even then, so T1 is immune. Gamma also carries `fallbackResolutionType: equal_split` for some sports markets (game cancelled/postponed); for such markets ladders (T3) and sets (T2A) can pay less than the "guaranteed" amount. The scanner records the slug/title; this is called out as tail risk in the report.

## 5. NegRisk (docs: concepts/negative-risk; repo Polymarket/neg-risk-ctf-adapter README)
- "A **No share** in any market can be converted into **1 Yes share in every other market**." Conversion is atomic.
- Repo README: "exactly one outcome takes the full payout"; a position of 1 NO A + 1 NO B "is equivalent to 1 USDC and 1 YES C"; the adapter converts "a position of 1 or more NO tokens ... to the equivalent position of YES tokens plus some amount of USDC"; "The Vault holds USDC and Yes tokens which are collected as fees from users who choose to convert NO positions, given a positive fee rate." A conversion fee can therefore be positive, so the instant-unwind versions T2B/T2C are valid only if the conversion fee is zero; they are reported as "instant only if free". The T2A (sum of YES asks < $1, hold to resolution) variant needs no conversion.
- Augmented negRisk: "If the correct outcome at resolution is not named, the market resolves to 'Other'" and "Only trade on **named outcomes**." Hence augmented sets and any set where the Gamma `negRiskAugmented` flag is true are EXCLUDED. Required for a set: all markets negRisk, not augmented, and the number of markets in the event equals the number Gamma reports for the event (nothing unlisted).
- README warning: "it is vital that markets prepared on the NegRiskAdapter never result in a tie or will be unable to be determined" (UMA can return [1,1], which reverts); a rare unresolved/ tied event is a tail risk to sets.

## 6. Rate limits (docs: api-reference/rate-limits)
- "requests are throttled (delayed/queued) rather than immediately rejected." CLOB `/books` 500 req / 10 s; `/prices` 500 req / 10 s; Gamma `/events` 500 req / 10 s.
- The scanner budget is at most 16 req/s on /books and 24 req/s on /prices (below the 50/s limit each), and a 429 triggers exponential back-off plus a temporary rate cut. EMPIRICAL: Gamma `/events` offset paging stops at an offset cap (HTTP 422), so `/events/keyset` is used.

## 7. Ladder structure (not from docs; derived and validated by the scanner)
- Ladder tokens: U = "V > threshold", D = "V < threshold" (exact complements for half-point lines). For thresholds b <= a, buying U_b + D_a pays >= $1 in every state (pays $2 if b < V < a). The ladder generator accepts only: sports markets with identical `sportsMarketType` and half-point lines within one event (totals, team totals, player props, and a margin axis built from spreads plus full-game moneyline); and text ladders inside one event with identical masked question text, description, resolution source, outcomes Yes/No, exactly one varying numeric or date token adjacent to a direction word (above/over/at least ... or below/under/... ), identical `endDate` for numeric ladders, and date order consistent with `endDate` order. First-half and full-game markets are never mixed (separate scopes). Anything ambiguous is excluded (e.g. "reach"/"hit").
