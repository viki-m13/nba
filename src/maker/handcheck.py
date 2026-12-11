import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/nba/src/maker")
O = "/home/user/nbadata/maker"; D = "/home/user/nbadata/live"
games = json.load(open(f"{D}/tonight.json")); res = json.load(open(f"{D}/resolution.json"))["markets"]
out = []
def check(F, label):
    r = F.iloc[0]; gi = int(r.game); j = int(r.j); k = j // 2; m = games[gi]["markets"][k]; z = np.load(f"{O}/game_{gi}.npz")
    tp = int(r.tplace); tf = int(r.t); p = int(r.p)
    # independent book replay of this token up to tplace
    sel = (z["j"] == j) & (z["t"] <= tp); bids = {}; asks = {}
    for kd, sd, px, sz in zip(z["kind"][sel], z["side"][sel], z["px"][sel], z["sz"][sel]):
        if kd == 1: bids.clear(); asks.clear(); continue
        d = bids if sd == 0 else asks
        if sz > 0: d[int(px)] = float(sz)
        else: d.pop(int(px), None)
    bbp = max(bids) if bids else None; bap = min(asks) if asks else None
    # prints (canonical YES-frame) after placement up to fill
    tr = pd.DataFrame(dict(t=z["tr_t"], j=z["tr_j"], side=z["tr_side"], px=z["tr_px"], sz=z["tr_sz"]))
    tr = tr[(tr.j // 2 == k) & (tr.t > tp) & (tr.t <= tf)]
    lines = []
    for _, q in tr.iterrows():
        if q.j % 2 == 0: dy = q.side; py = q.px
        else: dy = 1 - q.side; py = 1000 - q.px
        # relevant to our token?
        if (j % 2 == 0 and dy == 1) or (j % 2 == 1 and dy == 0):
            peq = py if j % 2 == 0 else 1000 - py
            lines.append(f"    t={int(q.t)} (+{int(q.t)-tp} ms after our order arrived) print on token {int(q.j)} side={'BUY' if q.side==0 else 'SELL'} px={q.px/1000:.3f} size={q.sz:.2f}  -> in our token's frame: taker hits bids at {peq/1000:.3f}")
    yes_final = res[str(m['market_id'])]["yes_final"]; payoff = yes_final if j % 2 == 0 else 1 - yes_final
    out.append(f"### {label}\n- game {games[gi]['slug']}, market {m['market_type']} line {m['line']} (yes={m['yes_outcome']}), token {'YES' if j%2==0 else 'NO'} (local idx {j}), cfg {r.cfg}\n"
               f"- order arrived at exchange t={tp} (effective time = trigger + 50 ms); our bid price {p/1000:.3f}, size 10\n"
               f"- independent book replay at t={tp}: best bid {None if bbp is None else bbp/1000}, best ask {None if bap is None else bap/1000}, displayed size at our price {bids.get(p,0):.2f} (kernel recorded queue ahead = {r.ahead0:.2f}; {'improved above best bid => first in queue' if bbp is not None and p>bbp else 'joined existing level'})\n"
               f"- prints touching our price between arrival and fill (replayed from raw trades):\n" + "\n".join(lines) + "\n"
               f"- kernel fill: t={tf}, {r.sh:.2f} shares at {p/1000:.3f}, through={bool(r.through)}, print size {r.prsz:.2f}, queue ahead remaining after print {r.ahead_after:.2f}\n"
               f"- settlement: yes_final={yes_final} -> token payoff {payoff:.0f}; pnl = {r.sh:.2f} x ({payoff:.0f} - {p/1000:.3f}) = {r.pnl:+.2f} USD (maker fee 0)\n")
Fj = pd.read_parquet(f"{O}/dev_grid_fills.parquet"); Fj = Fj[Fj.cfg == "m0.01_join_E120"]
Ff = pd.read_parquet(f"{O}/final_fills.parquet"); Ff = Ff[Ff.cfg == "A|L50"]
a = Fj[(Fj.through == 0) & (Fj.ahead0 > 20)].sort_values("t"); check(a.iloc[[len(a)//2]], "Check 1: JOINED an existing level, filled only after the displayed queue was consumed (at-level print)")
b = Ff[(Ff.through == 1)].sort_values("t"); check(b.iloc[[len(b)//3]], "Check 2: IMPROVED above best bid (first in queue), filled by a print THROUGH our price (held-out game, headline config A)")
c = Ff[(Ff.through == 0)].sort_values("t"); check(c.iloc[[len(c)//2]], "Check 3: at-level print fill, headline config A (held-out game)")
open("/home/user/nba/results/maker/handchecks.md", "w").write("# Hand-checked fills (independent replay of raw data vs kernel record)\n\n" + "\n".join(out))
print("\n".join(out))
