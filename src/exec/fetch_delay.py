"""Fetch per-market secondsDelay / fee fields / tick / min size from Gamma (public API) for all six-type markets with fills.
Output: /home/user/nbadata/exec_cache/market_delay.parquet.  UA research-client/1.0, <=4 concurrent."""
import os, json, time, subprocess, concurrent.futures as cf
import pandas as pd
OUT = "/home/user/nbadata/exec_cache"; os.makedirs(OUT, exist_ok=True)
T = ['moneyline', 'spread', 'total', '1h_moneyline', '1h_spread', '1h_total']
m = pd.read_parquet('/home/user/nbadata/poly/markets.parquet', columns=['market_id', 'market_type', 'n_fills'])
ids = sorted(int(x) for x in m[m.market_type.isin(T) & (m.n_fills > 0)].market_id)
B = 100
chunks = [ids[i:i + B] for i in range(0, len(ids), B)]

def get(ch):
    q = "&".join(f"id={i}" for i in ch) + "&closed=true&limit=200"
    for a in range(5):
        p = subprocess.run(['curl', '-sL', '-A', 'research-client/1.0', '-m', '60', f"https://gamma-api.polymarket.com/markets?{q}"], capture_output=True, text=True)
        try:
            d = json.loads(p.stdout)
            if isinstance(d, list): return d
        except Exception: pass
        time.sleep(2 * (a + 1))
    return []
rows = []
with cf.ThreadPoolExecutor(4) as ex:
    for k, d in enumerate(ex.map(get, chunks)):
        for x in d:
            fs = x.get('feeSchedule') or {}
            rows.append(dict(market_id=int(x['id']), seconds_delay=x.get('secondsDelay'), g_tick=x.get('orderPriceMinTickSize'), g_min=x.get('orderMinSize'),
                             g_fees=x.get('feesEnabled'), g_rate=fs.get('rate'), g_exp=fs.get('exponent'), g_type=x.get('feeType'), g_rebate=fs.get('rebateRate'),
                             closed_time=x.get('closedTime'), accepting=x.get('acceptingOrders'), game_start=x.get('gameStartTime')))
        if k % 50 == 0: print(k, len(chunks), len(rows), flush=True)
pd.DataFrame(rows).to_parquet(f"{OUT}/market_delay.parquet")
print("done", len(rows), "of", len(ids))
