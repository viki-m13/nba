# Hand-checked fills (independent replay of raw data vs kernel record)

### Check 1: JOINED an existing level, filled only after the displayed queue was consumed (at-level print)
- game nba-ind-was-2026-12-10, market moneyline line None (yes=Pacers), token YES (local idx 0), cfg m0.01_join_E120
- order arrived at exchange t=1796955077309 (effective time = trigger + 50 ms); our bid price 0.780, size 10
- independent book replay at t=1796955077309: best bid 0.78, best ask 0.79, displayed size at our price 87.08 (kernel recorded queue ahead = 87.08; joined existing level)
- prints touching our price between arrival and fill (replayed from raw trades):
    t=1796955077326 (+17 ms after our order arrived) print on token 1 side=BUY px=0.220 size=5.14  -> in our token's frame: taker hits bids at 0.780
    t=1796955077370 (+61 ms after our order arrived) print on token 1 side=BUY px=0.220 size=87.08  -> in our token's frame: taker hits bids at 0.780
- kernel fill: t=1796955077370, 2.57 shares at 0.780, through=False, print size 87.08, queue ahead remaining after print 0.00
- settlement: yes_final=0.0 -> token payoff 0; pnl = 2.57 x (0 - 0.780) = -2.00 USD (maker fee 0)

### Check 2: IMPROVED above best bid (first in queue), filled by a print THROUGH our price (held-out game, headline config A)
- game nba-chi-orl-2026-12-10, market moneyline line None (yes=Bulls), token YES (local idx 0), cfg A|L50
- order arrived at exchange t=1796954576581 (effective time = trigger + 50 ms); our bid price 0.350, size 10
- independent book replay at t=1796954576581: best bid 0.34, best ask 0.36, displayed size at our price 0.00 (kernel recorded queue ahead = 0.00; improved above best bid => first in queue)
- prints touching our price between arrival and fill (replayed from raw trades):
    t=1796954580292 (+3711 ms after our order arrived) print on token 1 side=BUY px=0.670 size=243.84  -> in our token's frame: taker hits bids at 0.330
- kernel fill: t=1796954580292, 10.00 shares at 0.350, through=True, print size 243.84, queue ahead remaining after print 0.00
- settlement: yes_final=1.0 -> token payoff 1; pnl = 10.00 x (1 - 0.350) = +6.50 USD (maker fee 0)

### Check 3: at-level print fill, headline config A (held-out game)
- game nba-por-dal-2026-12-10, market moneyline line None (yes=Trail Blazers), token YES (local idx 0), cfg A|L50
- order arrived at exchange t=1796956523444 (effective time = trigger + 50 ms); our bid price 0.110, size 10
- independent book replay at t=1796956523444: best bid 0.11, best ask 0.12, displayed size at our price 719.44 (kernel recorded queue ahead = 719.44; joined existing level)
- prints touching our price between arrival and fill (replayed from raw trades):
    t=1796956523488 (+44 ms after our order arrived) print on token 1 side=BUY px=0.890 size=112.36  -> in our token's frame: taker hits bids at 0.110
    t=1796956524010 (+566 ms after our order arrived) print on token 1 side=BUY px=0.890 size=1599.99  -> in our token's frame: taker hits bids at 0.110
- kernel fill: t=1796956524010, 10.00 shares at 0.110, through=False, print size 1599.99, queue ahead remaining after print 0.00
- settlement: yes_final=0.0 -> token payoff 0; pnl = 10.00 x (0 - 0.110) = -1.10 USD (maker fee 0)
