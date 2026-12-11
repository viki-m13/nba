#!/usr/bin/env python3
"""Parse raw CLOB recording -> compact typed event arrays per hour file (paper research only).
events: t(recv ms,int64) tok(int16 idx into tokens.json) kind(0 level-set,1 clear-book,2 n/a) side(0 BUY/bid,1 SELL/ask) px(int16, 0.001 ticks) sz(float32)
trades: t tok side(taker side 0 BUY/1 SELL) px sz srv_ts txh(int64)"""
import sys, gzip, json, glob, os
from array import array
import numpy as np, orjson
from multiprocessing import Pool
DATA = "/home/user/nbadata/live"; OUT = "/home/user/nbadata/maker"
TOK = {t: i for i, t in enumerate(json.load(open(f"{DATA}/tokens.json")))}

def proc(fn):
    hr = os.path.basename(fn).split("_")[1].split(".")[0]
    T = array("q"); K = array("h"); KD = array("b"); S = array("b"); P = array("h"); Z = array("f")
    tT = array("q"); tK = array("h"); tS = array("b"); tP = array("h"); tZ = array("d"); tSrv = array("q"); tH = array("q")
    nbad = 0
    def ev(t, tok, kd, sd, px, sz):
        T.append(t); K.append(tok); KD.append(kd); S.append(sd); P.append(px); Z.append(sz)
    with gzip.open(fn, "rb") as f:
        for line in f:
            i = line.find(b"\t")
            if i < 0: continue
            try:
                t = int(line[:i]); msg = orjson.loads(line[i + 1:])
            except Exception:
                nbad += 1; continue
            for m in (msg if isinstance(msg, list) else [msg]):
                if not isinstance(m, dict): continue
                et = m.get("event_type")
                if et == "price_change":
                    for pc in m["price_changes"]:
                        k = TOK.get(pc["asset_id"])
                        if k is None: continue
                        ev(t, k, 0, 0 if pc["side"] == "BUY" else 1, round(float(pc["price"]) * 1000), float(pc["size"]))
                elif et == "book":
                    k = TOK.get(m["asset_id"])
                    if k is None: continue
                    ev(t, k, 1, 0, 0, 0.0)
                    for x in m.get("bids", []): ev(t, k, 0, 0, round(float(x["price"]) * 1000), float(x["size"]))
                    for x in m.get("asks", []): ev(t, k, 0, 1, round(float(x["price"]) * 1000), float(x["size"]))
                elif et == "last_trade_price":
                    k = TOK.get(m["asset_id"])
                    if k is None: continue
                    tT.append(t); tK.append(k); tS.append(0 if m["side"] == "BUY" else 1); tP.append(round(float(m["price"]) * 1000))
                    tZ.append(float(m["size"])); tSrv.append(int(m["timestamp"])); tH.append(int(m.get("transaction_hash", "0x0")[2:17] or "0", 16))
    np.savez(f"{OUT}/ev_{hr}.npz", t=np.frombuffer(T, "q"), tok=np.frombuffer(K, "h"), kind=np.frombuffer(KD, "b"), side=np.frombuffer(S, "b"),
             px=np.frombuffer(P, "h"), sz=np.frombuffer(Z, "f"))
    np.savez(f"{OUT}/tr_{hr}.npz", t=np.frombuffer(tT, "q"), tok=np.frombuffer(tK, "h"), side=np.frombuffer(tS, "b"), px=np.frombuffer(tP, "h"),
             sz=np.frombuffer(tZ, "d"), srv=np.frombuffer(tSrv, "q"), txh=np.frombuffer(tH, "q"))
    return hr, len(T), len(tT), nbad

if __name__ == "__main__":
    fs = sorted(glob.glob(f"{DATA}/clob/clob_*.jsonl.gz"), key=lambda f: -os.path.getsize(f))
    with Pool(4) as p:
        for r in p.imap_unordered(proc, fs): print(r, flush=True)
