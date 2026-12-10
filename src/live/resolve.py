#!/usr/bin/env python3
"""Fetch final outcomes of tonight's markets from Gamma (read-only) -> DATA/resolution.json {market_id: yes_final or null} + game status."""
import json, requests, sys
from cl import *
H = dict(UA); H["Accept-Encoding"] = "gzip"
games = json.load(open(f"{DATA}/tonight.json"))
out = {}; stat = {}
for g in games:
    j = requests.get(f"{GAMMA}/events", params=dict(slug=g["slug"]), headers=H, timeout=60).json()
    if not j: continue
    e = j[0]; stat[g["slug"]] = dict(closed=e.get("closed"), ended=e.get("ended"), score=e.get("score"), period=e.get("period"), finished=e.get("finishedTimestamp"))
    want = {m["market_id"] for m in g["markets"]}
    for m in e["markets"]:
        mid = int(m["id"])
        if mid not in want: continue
        pr = json.loads(m.get("outcomePrices") or "[]"); yf = None
        if not m.get("closed"): pr = []
        if len(pr) >= 2:
            p0, p1 = float(pr[0]), float(pr[1])
            if p0 >= 0.999 and p1 <= 0.001: yf = 1.0
            elif p0 <= 0.001 and p1 >= 0.999: yf = 0.0
            elif abs(p0 - .5) < 1e-6 and abs(p1 - .5) < 1e-6: yf = 0.5
        out[mid] = dict(yes_final=yf, closed=m.get("closed"), uma=m.get("umaResolutionStatus"), prices=pr)
json.dump(dict(markets=out, games=stat, fetched=int(__import__("time").time())), open(f"{DATA}/resolution.json", "w"))
n = sum(1 for v in out.values() if v["yes_final"] is not None)
print("resolved", n, "of", len(out)); print(stat)
