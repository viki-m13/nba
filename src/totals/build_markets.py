#!/usr/bin/env python3
"""Build /home/user/nbadata/totals/markets.parquet (total + 1h_total markets of NBA single-game events, game dates 2025-10-21..) from enum_totals output."""
import glob, json, re
import numpy as np, pandas as pd
import sys; sys.path.insert(0, '/home/user/nba/src/poly')
from build_markets import ts, lj, fnum, slug_line, SLUG_RE
RAW = '/home/user/nbadata/totals/raw'; OUT = '/home/user/nbadata/totals'
LO = '2025-10-21'
TYPE = {'totals': 'total', 'first_half_totals': '1h_total'}
rows = {}
for fn in sorted(glob.glob(f'{RAW}/events_*.jsonl')):
    for l in open(fn):
        e = json.loads(l); g = SLUG_RE.match(e['slug'])
        if not g or g.group(3) < LO: continue
        teams = e.get('teams') or []
        away = next((t['abbreviation'].lower() for t in teams if t.get('ordering') == 'away'), g.group(1))
        home = next((t['abbreviation'].lower() for t in teams if t.get('ordering') == 'home'), g.group(2))
        for m in e['markets']:
            oc = lj(m.get('outcomes')); tk = lj(m.get('clobTokenIds')); pr = lj(m.get('outcomePrices'))
            if len(oc) != 2 or len(tk) != 2: continue
            gl = fnum(m.get('line')); sl = slug_line(m.get('slug') or '')
            line = gl if gl is not None else sl
            yf = None
            p0, p1 = fnum(pr[0]) if len(pr) > 1 else None, fnum(pr[1]) if len(pr) > 1 else None
            if p0 is not None and p1 is not None:
                if p0 >= 0.999 and p1 <= 0.001: yf = 1.0
                elif p0 <= 0.001 and p1 >= 0.999: yf = 0.0
                elif abs(p0 - .5) < 1e-6 and abs(p1 - .5) < 1e-6: yf = 0.5
            fs = m.get('feeSchedule') or {}
            rows[int(m['id'])] = dict(
                market_id=int(m['id']), condition_id=(m.get('conditionId') or '').lower(), yes_token=tk[0], no_token=tk[1], yes_outcome=oc[0], no_outcome=oc[1],
                slug=m.get('slug'), question=m.get('question'), event_id=int(e['id']), event_slug=e['slug'], game_date=g.group(3), away=away, home=home,
                market_type=TYPE[m['sportsMarketType']], line=line, yes_final=yf, closed=bool(m.get('closed')), uma_status=m.get('umaResolutionStatus'),
                created_ts=ts(m.get('createdAt')), closed_ts=ts(m.get('closedTime')), game_start_ts=ts(m.get('gameStartTime')) or ts(e.get('startTime')),
                accepting_orders_ts=ts(m.get('acceptingOrdersTimestamp')), fees_enabled=m.get('feesEnabled'), fee_type=m.get('feeType'), fee_rate=fnum(fs.get('rate')),
                fee_rebate_rate=fnum(fs.get('rebateRate')), seconds_delay=m.get('secondsDelay'), min_size=m.get('orderMinSize'), tick_size=fnum(m.get('orderPriceMinTickSize')),
                gamma_volume=fnum(m.get('volumeNum')) or fnum(m.get('volume')) or 0.0, final_score=e.get('score'), poly_game_id=e.get('gameId'))
d = pd.DataFrame(rows.values())
d.to_parquet(f'{OUT}/markets_pre.parquet', compression='zstd', index=False)
print(len(d), d.event_id.nunique(), d.game_date.min(), d.game_date.max())
print(d.groupby('market_type').agg(n=('market_id', 'size'), vol=('gamma_volume', lambda s: (s > 0).sum()), res=('yes_final', lambda s: s.notna().sum()), line_null=('line', lambda s: s.isna().sum())))
print(d.yes_outcome.value_counts().head(), d.seconds_delay.value_counts(dropna=False).head())
print(d.groupby(d.game_date.str[:7]).agg(n=('market_id', 'size'), vol=('gamma_volume', lambda s: (s > 0).sum())).T.to_string())
