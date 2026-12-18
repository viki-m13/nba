#!/usr/bin/env python3
"""Hand-check 3 simulated trades against raw Polymarket trade rows and the ESPN final score. -> results/predict/HAND_CHECK.txt"""
import json, numpy as np, pandas as pd
import common as C, sim as S
R = C.R; O = '/home/user/nba/results/predict'
tr = pd.read_csv(f'{O}/trades_core.csv.gz'); tr = tr[~tr.strategy.str.startswith('null_')]
m = pd.read_parquet(f'{R}/markets_ml.parquet').set_index('market_id')
sb = {}
for l in open('/home/user/nbadata/espn/index/scoreboard.jsonl'):
    r = json.loads(l); sb[(r['h_abbr'], r['a_abbr'], r['sb_date'])] = r
gt = pd.read_parquet(f'{R}/gt.parquet').set_index('event_slug')
tk = C.load_trades('spreads')
picks = []
for per, mode in [('VAL', 'taker'), ('TEST', 'maker'), ('VAL', 'maker')]:
    d = tr[(tr.game_date >= ('2026-10-21' if per == 'TEST' else '2026-01-01')) & (tr.game_date <= ('2026-12-31' if per == 'TEST' else '2026-06-30')) & (tr['mode'] == mode) & (tr.mtype == 'spreads')]
    if len(d): picks.append(d.sample(1, random_state=3).iloc[0])
out = []
for t in picks:
    mid = int(t.market_id); mk = m.loc[mid]; g = gt.loc[t.event_slug]
    es = g.espn_id; sbr = [v for k, v in sb.items() if str(v['espn_id']) == str(es)][0]
    hs, as_ = int(sbr['h_score']), int(sbr['a_score'])
    rows = tk[(tk.market_id == mid) & (tk.ts >= t.D - 1800) & (tk.ts <= t.D + 7200)].sort_values('ts')
    out.append(f"=== {t.event_slug}  market {mid}  '{mk.question}'  (YES = {mk.yes_team}, line {mk.line:+}) ===")
    out.append(f"strategy {t.strategy} mode={t['mode']} dec={t.dec} side={t.side} D={int(t.D)} ({pd.to_datetime(int(t.D), unit='s')}) limit={t.L:.2f} shares={t.shares:.1f} avg_cost={t.avg_cost:.4f} fee={t.fee:.3f} cost={t.cost:.2f} pnl={t.pnl:+.2f} won={t.won}")
    out.append(f"ESPN final: {sbr['a_abbr']} {as_} @ {sbr['h_abbr']} {hs}  (home margin {hs - as_:+d})")
    ym = (hs - as_) if mk.yes_team == mk.home else (as_ - hs); yes_win = (ym + mk.line) > 0
    out.append(f"YES team margin {ym:+d} + line {mk.line:+} = {ym + mk.line:+.1f} -> YES {'wins' if yes_win else 'loses'}; gamma yes_final={mk.yes_final}; our side {t.side} -> {'WIN' if t.won else 'LOSS'}; consistent={bool(yes_win == (mk.yes_final == 1.0)) and bool(((t.side == 'yes') == yes_win) == t.won)}")
    out.append('raw taker rows around D (ts-D, yes_price, size, taker bought YES):')
    for r in rows.head(14).itertuples(): out.append(f'   {int(r.ts - t.D):+6d}s  yes_price={r.yes_price:.3f}  size={r.size:8.2f}  tby={bool(r.tby)}')
    cost_side = lambda p: np.round(p.astype(float), 4) if t.side == 'yes' else np.round(1 - p.astype(float), 4)
    if t['mode'] == 'taker':
        cand = rows[(rows.ts >= t.D) & (rows.ts <= t.D + 60) & ((rows.tby) if t.side == 'yes' else (~rows.tby))]
        cand = cand[cost_side(cand.yes_price) <= t.L + 1e-6]
        out.append(f"first qualifying print: " + (f"{int(cand.iloc[0].ts - t.D):+d}s cost/share {cost_side(cand.iloc[0].yes_price):.3f} size {cand.iloc[0]['size']:.1f} -> our fill avg cost {t.avg_cost:.4f} (= print + 0.005 slip), shares<=50% of print: {t.shares <= 0.5 * cand.iloc[0]['size'] + 1e-6}" if len(cand) else 'NONE (mismatch!)'))
    else:
        cand = rows[(rows.ts >= t.D) & (rows.ts <= t.game_start_ts - 300 if False else True)]
        thr = t.L - 0.01 + 1e-6
        cand = rows[(rows.ts >= t.D) & (((~rows.tby) if t.side == 'yes' else rows.tby)) & (cost_side(rows.yes_price) <= thr)]
        out.append(f"qualifying trade-through prints after D: {len(cand)}; first {None if not len(cand) else (int(cand.iloc[0].ts - t.D), round(float(cost_side(cand.iloc[0].yes_price)), 3), float(cand.iloc[0]['size']))}; filled shares {t.shares:.1f} at limit {t.L:.2f}")
    out.append('')
open(f'{O}/HAND_CHECK.txt', 'w').write('\n'.join(out)); print('\n'.join(out))
