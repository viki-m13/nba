# Polymarket execution facts relevant to the NBA lock-harvest backtest

Retrieved 2026-12-10 (docs.polymarket.com `.md` pages, Polymarket Gamma API, Polymarket CLOB API; User-Agent `research-client/1.0`, no account data sent).
Raw API checks: `src/exec/fetch_delay.py` (Gamma `GET /markets?id=...&closed=true` for **all 49,297** NBA markets of the six types with fills; output `/home/user/nbadata/exec_cache/market_delay.parquet`),
plus `GET https://clob.polymarket.com/markets/{condition_id}` and `/clob-markets/{condition_id}` for 36 sampled markets (2 months x 3 types).
Whatever could not be confirmed is marked **UNCONFIRMED**.

---

## 1. Taker fee

**Formula (docs, https://docs.polymarket.com/trading/fees.md):**

> `fee = C × feeRate × p × (1 - p)`
> Where **C** = number of shares traded and **p** = price of the shares.
> **Makers are never charged fees.** Only takers pay fees.
> Taker fees are calculated in USDC and vary based on the share price. The fee amount in USDC is symmetric around 50% probability.
> ## Fee Precision: Fees are rounded to 5 decimal places. The smallest fee charged is **0.00001 USDC**. Anything smaller rounds to zero.

* So our engine formula `fee = shares x rate x p x (1-p)` (exponent 1) is **confirmed**. The fee is charged in **USDC** (not in shares), on the taker only. For a market BUY "the amount is the pre-fee USD notional.
  Applicable platform fees ... are charged on top" (https://docs.polymarket.com/trading/place-orders.md, "Place a Market Order"). No minimum fee other than the 0.00001 USDC rounding floor.
  Fee at p = 0.97, 5% rate: 0.05 x 0.97 x 0.03 = 0.146 c/share; at p = 0.90: 0.45 c/share; at p = 0.50: 1.25 c/share (docs table "Sports", 100 shares: $0.24 at $0.05/$0.95, $1.25 at $0.50).
* **Sports taker rate today: 0.05** (fee table "Sports, including NFL and college football | 0.05 | 0 (maker)").
* **Maker rebates** fund from taker fees ("These fees fund the Maker Rebates Program, which redistributes fees daily to market makers"; https://docs.polymarket.com/programs/maker-rebates.md). Takers can earn a tiered
  "Taker Rebate Program" back (https://docs.polymarket.com/programs/taker-rebates.md; not modelled, rates not retrieved).
* **History (changelog, https://docs.polymarket.com/changelog/predictions.md):**
  * "**Mar 30, 2026** Fee Structure V2 - Fees now apply to Crypto, Sports, Finance, ..."; "**Mar 31, 2026** ... Fees should now be calculated using the `feeSchedule` object within a market."
  * "**Jul 10, 2026** Sports taker fee and maker rebate update: The sports taker fee rate increases from `0.03` to `0.05` at midnight UTC. The sports maker rebate decreases from 25% to 15% of collected taker fees."
* **How to read our `markets.parquet` fee fields** (verified against the live Gamma API for **every** one of the 49,297 markets: fees_enabled, rate, type all match 100%):

| parquet field | meaning (Gamma `feeSchedule` / CLOB `fd`) | values seen in our NBA markets |
|---|---|---|
| `fees_enabled` / `fee_type` | `feesEnabled`, `feeType` | `False`/null for game dates 2025-10-21..2026-03-29 (18,093 markets: **no fee charged**, `taker_base_fee` = 0 on CLOB); `sports_fees_v2` 2026-03-30..2026-06-19 (4,625); `zero_fees` 2026-10-20..2026-10-31 (6,131); `sports_fees_v3` 2026-10-03..2026-12-08 (20,448) |
| `fee_rate` | `feeSchedule.rate` (the `feeRate` in the formula) | 0.03 (v2), 0.05 (v3), 0.00 (zero_fees), NaN = no fee fields |
| `fee_exponent` | `feeSchedule.exponent` (CLOB: `fd.e`) | always 1.0 (so `p x (1-p)` exactly) |
| `fee_taker_only` | `feeSchedule.takerOnly` (CLOB `fd.to`) | always True |
| `fee_rebate_rate` | `feeSchedule.rebateRate` = share of fees redistributed to makers | 0.25 (v2), 0.15 (v3), 0 (zero_fees) |
| `maker_base_fee`/`taker_base_fee` | legacy CLOB fields (bps), 1000 on every fee-enabled market, 0 on pre-2026-03-30 markets | do **not** use as the rate; the changelog (Mar 31) says to use `feeSchedule` |

  Spot check of 36 sampled markets (2025-10..2026-12): Gamma `feeSchedule` and CLOB `fd` agree with the parquet in every case, e.g. `nba-lac-phx-2026-12-01-spread-away-3pt5`: Gamma `{'exponent': 1, 'rate': 0.05, 'takerOnly': True, 'rebateRate': 0.15}`, CLOB `"fd":{"r":0.05,"e":1,"to":true}`.
* Consequences for the backtest: (i) before 2026-03-30 the platform charged nothing, so any fee there is a pure safety haircut (the walk-forward used max(rate, 3%) everywhere; the headline here uses 3% only where the
  market has no fee fields, 0 for `zero_fees`, 3%/5% as listed otherwise); (ii) **going forward the cost is the 5% schedule** (rows "fee C" in EXEC_REPORT). Because lock trades happen at p ~ 0.90-0.99, fee/share is only 0.1-0.45 c.
* **UNCONFIRMED:** whether fees actually charged on-chain matched the schedule for every historical fill (the fills tape carries no fee column). `zero_fees` markets (Oct 2026) are listed as zero by the API; why they exist is not documented.

## 2. Matching delay on marketable orders ("sports delay")  -- **EXISTS, and was 3 s for most of our sample**

**Docs (https://docs.polymarket.com/concepts/order-lifecycle.md, "Match or Rest"):**

> **If the order is marketable** ... Some markets apply a short taker delay before matching:
> * **Taker delay:** used on selected crypto and finance up/down markets. The order is held for 150 ms ...
> * **Sports/game delay:** enabled on configured sports markets around live game conditions. The order waits for the market's configured delay window before matching. Each market reports its delay in seconds in its market data; see Market Timing.
> During either delay, the order is pending and cannot be canceled. If the market, balance, allowance, or risk checks fail when the delay expires, the order is rejected instead of matching.

Order statuses: "`delayed` | Marketable order accepted into an asynchronous delay window on configured seconds-delay markets, such as sports markets"; "`unmatched` | Marketable order placed on the book after the delay expired without a match".
(https://docs.polymarket.com/trading/place-orders.md: "`delayed` | The market imposes a matching delay. Matching begins after the delay elapses. A `delayed` response is accepted but has not matched yet. Its `makingAmount` and `takingAmount` are "0" ...
Treat it as a pending order rather than a fill".) Market data field (https://docs.polymarket.com/market-data/market-details.md, "Market Timing"): "`secondsDelay` | integer | Delay, in seconds, before a newly placed marketable order can match." Error code list: "`order match delayed due to market conditions`".

**What the API says for our actual NBA markets (all 49,297 six-type markets with fills; Gamma `secondsDelay` == CLOB `seconds_delay` in every spot check):**

| game dates | `secondsDelay` | markets |
|---|---|---|
| 2025-10-21 .. 2026-04-05 (markets created 2025-10-20 .. 2026-04-05) | **3 s** | 19,049 |
| 2026-04-05 .. 2026-05-14 (created 2026-03-31 .. 2026-05-11) | **1 s** | 2,872 |
| 2026-05-12 .. 2026-12-08 (all of the 2026 playoffs from mid-May, all of 2026-27) | **0 s** | 27,376 (incl. 15 stray markets of one 2026-01-08 game) |

The 3 -> 1 and 1 -> 0 switches are cohort-wise (markets created in an overlap window of a few days carry either value, even inside one game), i.e. the value is a **market-level configuration** that Polymarket lowered twice. The changelog
does **not** announce either change (searched all changelog entries; the only delay changes listed are for crypto: 250 ms -> 50 ms -> 150 ms -> 100 ms planned Dec 18, 2026, "Delays on other markets stay the same").
Closed old markets still show 3, so the field was not reset at resolution; I therefore treat it as the in-force delay. **UNCONFIRMED:** I cannot observe from historical fills whether the 3 s hold was applied from tip-off or only to certain game states ("around live game conditions"), nor the exact dates of the switches
(date ranges above are the observed boundaries of stored values).

How it is modelled: every signal time = ESPN play wallclock + d + `secondsDelay`(market). So for the DEV/VAL months and March 2026 every order effectively waits 3 s on top of d; from mid-May 2026 on there is no platform delay.
A held order matches against the book at expiry of the hold (it cannot be cancelled in between), so the model "first print strictly after the signal second" is the right frame.
Other relevant facts: "Specifically for sports markets, outstanding limit orders are **automatically cancelled** once the game begins, clearing the order book at the official start time"
(https://docs.polymarket.com/concepts/markets-events.md; Gamma `clearBookOnStart: true` on our markets) - so all in-game liquidity is resting orders placed after tip-off; cancellations of resting orders are not delayed (the delay applies to marketable orders).

## 3. Minimum size, tick, order types, bounds, rate limits, when trading stops

* **Minimum order size: 5.** Gamma `orderMinSize` = 5 and CLOB `minimum_order_size` = 5 on **every** one of the 49,297 markets. Units: the place-orders page says "`min_order_size` is the minimum number of shares the CLOB accepts for an order" (order-book
  response `"min_order_size": "5"`) and "a 10 USD BUY ... produces 19.2307 shares ... This exceeds the five-share minimum in the order book"; the market-details page labels the same Gamma field "Minimum order size in USDC". **The two pages disagree**;
  at lock prices (0.90-0.99) 5 shares = $4.5-4.95, so the practical difference is < $0.5. I enforce **>= 5 shares** (the stricter reading in shares of the order-book page; a $5 reading would drop 0-10% more of the tiny fills).
* **Tick size:** 0.001 for 49,074 of our markets, 0.01 for 223 (almost all DEV-period 1H markets plus a few moneylines/totals/spreads; printed prices in those markets are all on the 0.01 grid). Gamma `orderPriceMinTickSize` == parquet `tick_size` for all. Price/size/amount decimals by tick (place-orders page):
  0.01 -> 2 / 2 / 4, 0.001 -> 3 / 2 / 5. "The CLOB rejects an order whose price does not conform to the market's current tick size"; the tick can change mid-market (`tick_size_change` event, example 0.01 -> 0.001), so a 0.01-tick market may become finer near extreme prices (not modelled; the stored value is used and limits are rounded DOWN to it).
  Sizes have 2 decimals (modelled: shares floored to 0.01).
* **Order types (order-lifecycle / place-orders pages):** GTC, GTD ("GTD orders expire one minute before their stated expiration ... the expiration must be at least 3 minutes in the future"), FOK ("fill entirely or cancel immediately"), FAK ("fill what's available, cancel the rest"; market orders default FAK), post-only (rejected if it would cross).
  A taker order is a limit order priced to cross ("Market orders are simply limit orders with a price set to execute immediately"). Lock harvesting = FAK/FOK limit buy at our `limit`, then the order sits through the sports delay.
* **Price bounds:** "Every share on Polymarket is priced between $0.00 and $1.00" (concepts/prices-orderbook.md); no tighter explicit bound is documented in the pages I retrieved (**UNCONFIRMED** whether 0.999 or 0.99 is the hard cap). Our limits are <= 0.995 and are rounded to the tick (a 0.995 limit becomes 0.99 on 0.01-tick markets).
* **Rate limits:** per-signer token buckets (https://docs.polymarket.com/api-reference/trading-rate-limits.md): Standard tier 40 orders/s refill, burst 60 (higher tiers up to 600/s by 30-day volume); "Beginning July 24, 2026, the limiter will run in warning mode for two weeks ... Polymarket will announce when live enforcement begins" (**enforcement start UNCONFIRMED**).
  Cloudflare IP limits (https://docs.polymarket.com/api-reference/rate-limits.md): `POST /order` 5,000 per 10 s burst, 120,000 per 10 min sustained. The strategy needs ~25 orders/day -> irrelevant.
* **When markets stop accepting orders:** trading is open until the market is closed ("After Resolution ... **Trading stops**", concepts/resolution.md); `acceptingOrders` turns False at close. It does **not** stop at the final whistle: in our tape 63% of full-game markets still print fills after the last ESPN play (median 200 s after, 24% > 1 h after), because close happens 17 min - 2.5 h after the game (see 4).
  Per-market `accepting_orders_ts` is the opening time. Matching-engine restarts: "post-only mode" after maintenance windows (https://docs.polymarket.com/trading/matching-engine.md) - rare, not modelled.
  The model excludes fills at/after the final play (post-buzzer), as in the frozen spec.

## 4. Settlement / capital lock-up

* **Resolution rule (docs, concepts/resolution.md):** UMA optimistic oracle: proposal, then "a **2-hour challenge period**"; "**No dispute** - Propose then Resolve (fastest, ~2 hours)"; disputed 4-6 days. After resolution: "Winning tokens become redeemable for $1.00 each"; redeem = "exchange positions for pUSD according to the recorded payout" (concepts/positions-tokens.md);
  position operations can be sent gaslessly through the Relayer (trading/positions/manage.md, trading/wallets-auth.md).
* **Measured in our data** (`closed_ts` from Gamma minus the wallclock of the game's last ESPN play, full-game markets; minutes): median 128-168 min for games Oct 2025-Mar 2026 (consistent with the 2-h challenge window), 122 in Apr, 69 in May, then
  **~17-18 min median in Jun 2026 and all of 2026-27** (10th pct 3-7 min, 90th pct ~18-20 min). So capital is locked ~2.2-2.8 h per winning position until 2026-05, ~20 min since mid-May 2026. The compounding sim uses 600 s after the last play (WF convention); the "capital locked until market close" row in EXEC_REPORT uses the measured per-market close time - the result is almost unchanged because lock trades are many small positions and the book, not cash, is the binding constraint.
  (Selling winning tokens at ~0.99 right after the buzzer would also free capital earlier; not modelled.)
* **Costs:** "Withdrawals are **instant** and **free** - Polymarket does not charge withdrawal fees" (trading/bridge/withdraw.md); pUSD is unwrapped to USDC and swapped through a Uniswap v3 pool with "less than 10bp difference in output amount" enforced by the UI (pool can be exhausted; withdrawing pUSD directly avoids it). Deposits free, third-party intermediaries may charge. Gas for redemption: sponsored by the Relayer (gasless wallets).
  A Deposit Wallet withdrawal delay of 48 h applies only after a wallet is paused (changelog Dec 4, 2026) - irrelevant to normal operation.
