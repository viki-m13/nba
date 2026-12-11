#!/usr/bin/env python3
"""Build results/arb/ARB_REPORT.md + episodes.csv from the scanner's data dir (paper-only analysis)."""
import os, sys, json, math, time, collections, csv, statistics
DATA = os.environ.get("ARB_DATA", "/home/user/nbadata/arb")
OUT = os.environ.get("ARB_OUT", "/home/user/nba/results/arb")
THR = [0.25, 1.0, 5.0]
CAPS = [100, 1000, None]
GAP = 600.0

def jl(p):
    out = []
    for l in open(p):
        try: out.append(json.loads(l))
        except Exception: pass
    return out

def flat(r, still_open=False):
    f = r.get("first_obs") or r.get("d0") or {}
    m = r.get("max_obs") or r.get("dmax") or {}
    return dict(key=r["key"], typ=r["typ"], variant=r["variant"], cat=r["cat"], title=r["title"], first=r["first"], last=r["last"],
                start_est=r.get("start_est"), vanish_obs=r.get("vanish_obs"), nlegs=r.get("nlegs", 2), profit=f.get("profit", 0) or 0,
                pmax=m.get("profit", 0) or 0, shares=f.get("shares", 0) or 0, capital=f.get("capital", 0) or 0, pct=f.get("pct", 0) or 0,
                fees=f.get("fees", 0) or 0, ev_ps=f.get("ev_ps"), minshares=f.get("minshares"), leg_cost=f.get("leg_cost"),
                chk=r.get("chk", []), px=r.get("leg_px_first") or [], end_ts=r.get("end_ts"), extra=r.get("extra"), open=still_open,
                reason=r.get("reason", "open"), sells=r.get("sells"))

def load():
    eps = [flat(r) for r in jl(os.path.join(DATA, "opps.jsonl")) if r.get("ev") == "close"]
    try:
        ck = json.load(open(os.path.join(DATA, "checkpoint.json")))
        for r in ck:
            eps.append(flat(r, True))
    except Exception:
        pass
    return eps

def persist(e):
    L = e["last"] - e["first"]
    for c in e["chk"]:
        if c[1]: L = max(L, c[0])
    return L

def cluster(eps):
    """merge re-openings of the same key within GAP seconds: one standing quote flickering is ONE episode"""
    by = collections.defaultdict(list)
    for e in eps: by[e["key"]].append(e)
    out = []
    for k, v in by.items():
        v.sort(key=lambda e: e["first"])
        cur = None
        for e in v:
            e = dict(e); e["L"] = persist(e); e["nseg"] = 1
            if cur is not None and e["first"] - cur["last"] <= GAP:
                cur["last"] = max(cur["last"], e["last"]); cur["L"] = max(cur["L"], e["L"]); cur["nseg"] += 1
                cur["profit"] = max(cur["profit"], e["profit"]); cur["open"] = e["open"]
            else:
                if cur: out.append(cur)
                cur = e
        out.append(cur)
    return out

def dedupe(eps, prof="profit"):
    """greedy: drop episodes that share a token/market part with a higher-profit accepted overlapping episode"""
    acc, used = [], collections.defaultdict(list)
    for e in sorted(eps, key=lambda e: -e[prof]):
        parts = e["key"].split("|")[1:-1] or [e["key"]]
        s, t = e["first"], e["last"]
        if any(not (t < a or s > b) for p in parts for a, b in used[p]): continue
        acc.append(e)
        for p in parts: used[p].append((s, t))
    return acc

def scaled(e, cap, prof="profit"):
    if cap is None or e["capital"] <= 0: return e[prof]
    return e[prof] * min(1.0, cap / e["capital"])

def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * len(xs)))] if xs else float("nan")

def leg_dead(e, st):
    """st = [[price,ts],..] per leg at a check; returns list of bool 'leg still at/better than first price'"""
    ok = []
    for i, (p, ts) in enumerate(st):
        if p is None or i >= len(e["px"]): ok.append(False); continue
        p0 = e["px"][i]
        sell = bool(e["sells"][i]) if e.get("sells") else False
        ok.append(p <= p0 + 1e-9 if not sell else p >= p0 - 1e-9)
    return ok

def md_table(h, rows):
    s = "| " + " | ".join(h) + " |\n|" + "---|" * len(h) + "\n"
    for r in rows: s += "| " + " | ".join(str(x) for x in r) + " |\n"
    return s

def main():
    eps_raw = load()
    st = json.load(open(os.path.join(DATA, "status.json")))
    try: ns = json.load(open(os.path.join(DATA, "near_stats.json")))
    except Exception: ns = {}
    t0 = None
    for l in open(os.path.join(DATA, "scanner.log")):
        if "scanner starting" in l: t0 = l[:19]; break
    days = max((st["t"] - time.mktime(time.strptime(t0, "%Y-%m-%d %H:%M:%S")) + time.timezone) / 86400.0, 1e-6) if t0 else 1.0
    days = max(days, 1e-6)
    locked_raw = [e for e in eps_raw if e["variant"] == "locked"]
    near_raw = [e for e in eps_raw if e["variant"] == "near"]
    locked, near = cluster(locked_raw), cluster(near_raw)
    mon = jl(os.path.join(DATA, "monitor.log"))
    n429 = max([m.get("n429", 0) or 0 for m in mon] + [0])
    R = []
    A = R.append
    A("# Polymarket locked-profit scan: ARB_REPORT\n")
    A("**PAPER ONLY.** No orders were placed, no wallet/keys touched. All numbers come from visible order books (Polymarket CLOB `/books`, `/prices`) and Gamma metadata; fees from each market's `feeSchedule`.\n")
    A("**What had to be redone / what is missing:** the session's container was reset mid-task (all earlier scan data, processes and uncommitted files were lost), so the supervisor, monitor, report script and FACTS were re-created and the scanner patches re-applied, and the scan was restarted from scratch at 01:42 UTC 2026-12-11 (only ~%.1f h of data: the machine restarted at ~05:50 UTC and killed the scanner, so the scan covers ~4 h, NOT the 12-18 h requested; $/day figures are extrapolated from this ~4 h window and are indicative only); the historical trade-tape indication was skipped because the fill data is not available in this container.\n" % (days * 24))
    A("## 1. Coverage\n")
    A(md_table(["item", "value"], [
        ["scan start (UTC)", t0], ["scan end / last status (UTC)", st["utc"]], ["observed duration (h)", "%.2f" % (days * 24)],
        ["tokens polled (hot books / hot px / near px / warm px)", str(st["tiers"])],
        ["universe: markets / axes / negsets", "see scanner.log (125.7k markets, ~4.8k ladder axes, ~480 negsets at start)"],
        ["HTTP 429 seen (monitor max)", n429], ["requests (books) / price requests", "%s / %s" % (st["counters"].get("req"), st["counters"].get("preq"))],
        ["book-evaluations", st["counters"].get("evals")], ["data size on disk (MB)", st["data_mb"]]]))
    A("\nCaveat: non-hot markets are screened with `/prices` about every 80 s, hot NBA core every 5 s. An opportunity shorter than the poll interval of its market can be missed, so **all counts are lower bounds**. Persistence is `last_seen - first_seen` (also max alive re-check offset), a LOWER bound on true life; true start can predate first seen.\n")
    A("## 2. Locked opportunities (cost < $1 after fees, min size met)\n")
    A("Episodes = distinct keys, with re-openings within 600 s merged (a standing quote that flickers is one episode). Raw episode count before merge: %d; after: %d.\n" % (len(locked_raw), len(locked)))
    cats = sorted({e["cat"] for e in locked}); typs = sorted({e["typ"] for e in locked})
    rows = []
    for t in typs:
        for c in cats:
            x = [e for e in locked if e["typ"] == t and e["cat"] == c]
            if not x: continue
            rows.append([t, c, len(x), "%.2f" % sum(e["profit"] for e in x), "%.0f" % statistics.median([e["capital"] for e in x]),
                         "%.2f%%" % (100 * statistics.median([e["pct"] for e in x])), "%.1f" % q([e["L"] for e in x], .5), "%.1f" % q([e["L"] for e in x], .9),
                         sum(1 for e in x if e["L"] >= 5)])
    A(md_table(["structure", "category", "episodes", "sum first-seen profit $", "median capital $", "median profit %", "median persist s", "p90 persist s", "n >=5 s"], rows) if rows else "_No locked opportunities recorded._\n")
    A("\nStructures: T1A buy YES+NO and merge; T1B split and sell; T2A sum of YES asks < $1 (negRisk, non-augmented, complete set); T2B sum of NO asks < N-1; T2C sum of YES bids > $1; T3 implication ladders (buy B-YES + A-NO). T2B/T2C are instant only if NegRiskAdapter conversion is free (see FACTS.md).\n")
    A("## 3. $/day a millisecond trader could capture\n")
    A("Profit at first-seen depth, scaled to min(size, $ cap of capital) per episode, summed over episodes with persistence >= threshold, divided by observed days (%.3f d). Two views: raw merged episodes, and greedy-deduped (overlapping episodes sharing a market removed; the honest one).\n" % days)
    for label, pool in (("deduped", dedupe(locked)), ("raw (merged)", locked)):
        rows = []
        for th in THR:
            row = ["%g s" % th, sum(1 for e in pool if e["L"] >= th)]
            for cap in CAPS:
                row.append("%.2f" % (sum(scaled(e, cap) for e in pool if e["L"] >= th) / days))
            rows.append(row)
        A("**%s** ($/day)\n" % label)
        A(md_table(["persist >=", "episodes", "cap $100", "cap $1000", "uncapped"], rows))
        A("")
    # age based
    pool = dedupe(locked)
    rows = []
    for th in THR:
        s = [e for e in pool if e["start_est"] and e["last"] - e["start_est"] >= th]
        rows.append(["%g s" % th, len(s), "%.2f" % (sum(scaled(e, 1000) for e in s) / days)])
    A("Age-based view (persistence = last_seen - latest leg book-change timestamp, an upper-ish estimate since books can be old when first seen), deduped, cap $1000:\n")
    A(md_table(["persist >=", "episodes", "$/day"], rows))
    A("\nPer structure (deduped, cap $1000, persist >= 1 s): " + ", ".join("%s: $%.2f/day" % (t, sum(scaled(e, 1000) for e in pool if e["typ"] == t and e["L"] >= 1) / days) for t in typs) + "\n")
    A("## 4. Vanished before the second fetch\n")
    first_chk = [(e, e["chk"][0]) for e in locked_raw if e["chk"]]
    if first_chk:
        dead = [e for e, c in first_chk if not c[1]]
        A("Of %d locked episodes that had an immediate re-check (offset ~0.26 s; median fetch RTT %.2f s), **%d (%.1f%%) were already gone**.\n" % (
            len(first_chk), statistics.median([c[3] for e, c in first_chk]), len(dead), 100.0 * len(dead) / len(first_chk)))
        byt = collections.defaultdict(lambda: [0, 0])
        for e, c in first_chk:
            byt[e["typ"]][0] += 1; byt[e["typ"]][1] += (not c[1])
        A(md_table(["structure", "rechecked", "gone at 1st recheck"], [[t, a, b] for t, (a, b) in sorted(byt.items())]))
        # survival by offsets
        rows = []
        for off in (0.26, 1.05, 5.1, 30, 120):
            tot = al = 0
            for e in locked_raw:
                for c in e["chk"]:
                    if abs(c[0] - off) / off < 0.3:
                        tot += 1; al += bool(c[1]); break
            rows.append(["~%g s" % off, tot, al, "%.1f%%" % (100.0 * al / tot) if tot else "n/a"])
        A("\nSurvival of the opportunity at re-check offsets (alive = still present on a fresh book fetch):\n")
        A(md_table(["offset", "checked", "alive", "alive %"], rows))
    else:
        A("No re-checks recorded yet.\n")
    A("\n## 5. Leg risk (multi-leg: one leg disappears first)\n")
    multi = [e for e in locked_raw if e["nlegs"] >= 2 and e["chk"]]
    part = full = 0; exs = []
    for e in multi:
        for c in e["chk"]:
            if not c[1]:
                ok = leg_dead(e, c[2])
                if any(ok) and not all(ok): part += 1; exs.append((e, c, ok))
                else: full += 1
                break
    A("Among %d multi-leg locked episodes with a re-check, %d ended at a check where only SOME legs had moved (a trader who filled one leg first would be left with an unhedged leg), and %d ended with all/none of the legs gone. Both-legs-gone-together episodes are the benign case; partial ones are the leg-risk case. A trader hitting both legs at once with FOK orders faces the race between the two orders.\n" % (len(multi), part, full))
    for e, c, ok in exs[:8]:
        A("- %s `%s` offset %.2fs legs_ok=%s px0=%s now=%s" % (e["typ"], e["title"][:60], c[0], ok, e["px"], [x[0] for x in c[2]]))
    A("\n## 6. Capital lock-up and annualised return (T3 and T2A, realised at resolution)\n")
    rows = []
    for t in ("T3", "T2A"):
        x = [e for e in dedupe(locked) if e["typ"] == t and e.get("end_ts")]
        if not x: continue
        days_res = [max((e["end_ts"] - e["first"]) / 86400.0, 0.01) for e in x]
        ann = [e["pct"] * 365.0 / d for e, d in zip(x, days_res)]
        rows.append([t, len(x), "%.1f" % q(days_res, .5), "%.1f" % q(days_res, .9), "%.0f" % statistics.median([e["capital"] for e in x]),
                     "%.2f%%" % (100 * statistics.median([e["pct"] for e in x])), "%.0f%%" % (100 * q(ann, .5)), "%.0f%%" % (100 * q(ann, .9)),
                     "%.2f" % (sum(e["profit"] for e in x) / max(sum(e["capital"] * d for e, d in zip(x, days_res)), 1e-9) * 365 * 100) + "%"])
    A(md_table(["type", "n", "median days to resolution", "p90 days", "median capital $", "median profit %", "median annualised", "p90 annualised", "capital-weighted annualised"], rows) if rows else "_none_\n")
    A("\nSimple (non-compounded) annualisation `pct*365/days`; short-dated tiny-pct opportunities annualise high but are capped by tiny size. Resolution can be delayed (disputes/UMA), cancelled or equal-split (see FACTS.md), so type 3/2A are not truly riskless. Type 1 merges instantly (no lock-up).\n")
    A("## 7. Near-middles (type-3 pairs costing $1.00 to $1.08 after fees)\n")
    A("EV = 1 + P(middle) - cost where P(middle) = mid(U_i) - mid(U_j), the ladder's own adjacent-rung mids at the same moment (pair-level skew filter). Kept separate from locked ones.\n")
    if ns:
        A("Evaluated near-middle candidate pair-observations: **%d**; with EV > 0: **%d**.\n" % (ns.get("n_eval", 0), ns.get("n_pos", 0)))
        h = ns.get("hist", {})
        A("EV histogram (key = floor(EV in cents)):\n")
        A(md_table(["EV bucket (cents)", "count"], [[k, v] for k, v in sorted(h.items(), key=lambda kv: int(kv[0]))]))
        A("\nBest (least negative) EV observations: " + "; ".join("EV=%.4f %s [%s..%s] cost=%.3f" % (b[0], b[1].split("|")[2][:40], b[2], b[3], b[4]) for b in ns.get("best", [])[:6]) + "\n")
    pos = [e for e in near if (e.get("ev_ps") or 0) > 0]
    A("Near-middle +EV episodes recorded: %d (of %d near episodes).\n" % (len(pos), len(near)))
    if pos:
        rows = []
        for th in THR:
            rows.append(["%g s" % th, sum(1 for e in pos if e["L"] >= th)] + ["%.2f" % (sum(scaled(e, c) for e in pos if e["L"] >= th) / days) for c in CAPS])
        A(md_table(["persist >=", "episodes", "EV $/day cap $100", "cap $1000", "uncapped"], rows))
    else:
        A("No +EV near-middle was found; $/day = $0 at every persistence threshold. Because the NO book mirrors the YES book, EV ~ -(half-spreads + fees) unless ladder mids are mutually incoherent.\n")
    A("\n## 8. Historical tape indication\n")
    A("**Skipped.** The NBA fill tape (`/home/user/nbadata/poly/fills`) and `/home/user/v4data_thick/fills` are not available in this container. (An earlier run, whose output was lost, found ~41.5k same-second T1 and ~4.5k T3 'locks' in NBA prints; those are price-jump artefacts of non-simultaneous prints, not books, and indicative only.)\n")
    A("## 9. Top locked episodes by first-seen profit (deduped)\n")
    top = sorted(dedupe(locked), key=lambda e: -e["profit"])[:20]
    A(md_table(["type", "cat", "title", "profit $", "pct", "capital $", "persist s", "legs"], [[e["typ"], e["cat"], e["title"][:60].replace("|", "/"), "%.2f" % e["profit"], "%.2f%%" % (100 * e["pct"]), "%.0f" % e["capital"], "%.1f" % e["L"], e["nlegs"]] for e in top]))
    t2 = [e for e in locked if e["typ"].startswith("T2") and e.get("extra")]
    if t2:
        A("\nT2 episodes need a manual exhaustiveness review (outcome lists as recorded):\n")
        for e in t2[:10]: A("- %s `%s` n=%s sumYES0=%s outcomes=%s" % (e["typ"], e["title"][:50], e["extra"].get("n"), e["extra"].get("p0sum"), str(e["extra"].get("outcomes"))[:200]))
    A("\n## 10. Conclusion\n")
    cp = os.path.join(OUT, "CONCLUSION.md")
    A(open(cp).read() if os.path.exists(cp) else "_(conclusion to be written)_")
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "ARB_REPORT.md"), "w").write("\n".join(R) + "\n")
    with open(os.path.join(OUT, "episodes.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["variant", "typ", "cat", "title", "first", "last", "L_s", "nseg", "profit", "capital", "pct", "fees", "nlegs", "end_ts", "key"])
        for e in locked + near:
            w.writerow([e["variant"], e["typ"], e["cat"], e["title"], e["first"], e["last"], round(e["L"], 3), e["nseg"], round(e["profit"], 4),
                        round(e["capital"], 2), round(e["pct"], 5), e["fees"], e["nlegs"], e["end_ts"], e["key"]])
    print("wrote", os.path.join(OUT, "ARB_REPORT.md"), "locked", len(locked), "near", len(near))

main()
