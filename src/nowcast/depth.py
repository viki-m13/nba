"""Full-depth ask ladders at (token, time) queries from the raw CLOB WS messages."""
import sys, glob, gzip, json, subprocess, os, numpy as np, collections, pickle, data

def collect_queries(sig_sets):
    """sig_sets: list of (DataFrame signals, [offsets]) -> {tok: sorted unique times} for which top ask <= limit"""
    import nowtrade as NT
    Q = collections.defaultdict(set)
    for sig, offs in sig_sets:
        if not len(sig): continue
        a = {}; 
        for tok, g in sig.groupby("tok"):
            arr = NT.tob().get(data.TI[tok])
            if arr is None: continue
            for off in offs:
                t = g["T"].values + off
                i = np.searchsorted(arr["t"], t, side="right") - 1
                ok = (i >= 0)
                ask = np.where(ok, arr["ask"][np.clip(i, 0, None)], np.nan)
                keep = ok & np.isfinite(ask) & (ask <= g["limit"].values + 1e-9)
                for tt in t[keep]: Q[tok].add(int(tt))
    return {k: np.array(sorted(v), dtype=np.int64) for k, v in Q.items()}

def reconstruct(Q, out_path, log=print):
    toks = sorted(Q); pat = f"{data.CACHE}/depth_tokens.txt"; open(pat, "w").write("\n".join(toks) + "\n")
    book = {t: {} for t in toks}; ptr = {t: 0 for t in toks}; res = {}
    def answer_upto(tok, r):
        q = Q[tok]; p = ptr[tok]
        while p < len(q) and q[p] < r:
            res[(tok, int(q[p]))] = sorted((px, sz) for px, sz in book[tok].items() if sz > 0); p += 1
        ptr[tok] = p
    nl = 0
    for fn in sorted(glob.glob(f"{data.DATA}/clob/clob_*.jsonl.gz")):
        cmd = f"zcat '{fn}' | grep -F -f '{pat}'"
        pr = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, text=True, bufsize=1 << 20)
        for l in pr.stdout:
            try:
                a, b = l.split("\t", 1); recv = int(a); m = json.loads(b)
            except Exception: continue
            evs = m if isinstance(m, list) else [m]
            for e in evs:
                if not isinstance(e, dict): continue
                et = e.get("event_type")
                if et == "book":
                    tok = e.get("asset_id")
                    if tok in book:
                        answer_upto(tok, recv); book[tok] = {float(x["price"]): float(x["size"]) for x in e.get("asks", [])}
                elif "price_changes" in e:
                    for pc in e["price_changes"]:
                        tok = pc.get("asset_id")
                        if tok in book:
                            answer_upto(tok, recv)
                            if pc["side"] == "SELL":
                                px = float(pc["price"]); sz = float(pc["size"])
                                if sz <= 0: book[tok].pop(px, None)
                                else: book[tok][px] = sz
            nl += 1
        pr.wait(); log(os.path.basename(fn), "lines", nl, "answered", len(res), flush=True)
    for tok in toks: answer_upto(tok, 1 << 62)
    pickle.dump(res, open(out_path, "wb"), protocol=4); return res
