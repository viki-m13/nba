#!/usr/bin/env python3
"""events jsonl -> /home/user/nbadata/predict/markets_ml.parquet (one row per market)."""
import json, re, pandas as pd
R = '/home/user/nbadata/predict'
rows = []
def ts(s):
    return int(pd.Timestamp(s.replace('+00', '+00:00') if s and s.endswith('+00') else s).timestamp()) if s else None
for fn in ['events_true.jsonl', 'events_false.jsonl']:
    for l in open(f'{R}/raw/{fn}'):
        e = json.loads(l)
        if not re.match(r'^nba-[a-z]+-[a-z]+-\d{4}-\d\d-\d\d$', e['slug']) or not e['teams']: continue
        tm = {t['ordering']: t for t in e['teams']}
        if 'away' not in tm or 'home' not in tm: continue
        away, home = tm['away']['abbreviation'], tm['home']['abbreviation']
        name2abbr = {tm['away']['name']: away, tm['home']['name']: home}
        gdate = e['slug'][-10:]
        for m in e['markets']:
            t = m['sportsMarketType']; outs = json.loads(m['outcomes']) if isinstance(m['outcomes'], str) else m['outcomes']
            toks = json.loads(m['clobTokenIds']) if isinstance(m['clobTokenIds'], str) else m['clobTokenIds']
            op = json.loads(m['outcomePrices']) if isinstance(m['outcomePrices'], str) else m['outcomePrices']
            yt = name2abbr.get(outs[0]); line = None; player = None
            if t in ('spreads', 'first_half_spreads'):
                mm = re.search(r'\(([+-]?\d+(?:\.\d+)?)\)', m['question'])
                if not mm or yt is None: continue
                line = float(mm.group(1))
            elif t in ('points', 'rebounds', 'assists'):
                mm = re.match(r'^(.*): (?:Points|Rebounds|Assists) O/U (\d+(?:\.\d+)?)$', m['question'])
                if not mm: continue
                player = mm.group(1); line = float(mm.group(2))
            elif t in ('moneyline', 'first_half_moneyline'):
                if yt is None: continue
            fs = m.get('feeSchedule') or {}
            rows.append(dict(market_id=int(m['id']), condition_id=m['conditionId'], yes_token=toks[0], no_token=toks[1], event_slug=e['slug'],
                             game_date=gdate, away=away, home=home, mtype=t, line=line, yes_team=yt, player=player,
                             yes_final=float(op[0]) if op else None, closed=bool(m['closed']), game_start_ts=ts(m.get('gameStartTime')) or ts(e['startTime']),
                             created_ts=ts(m['createdAt']), volume=float(m['volumeNum'] or 0), fees_enabled=bool(m.get('feesEnabled')),
                             fee_type=m.get('feeType'), fee_rate=fs.get('rate'), seconds_delay=m.get('secondsDelay'),
                             tick=m.get('orderPriceMinTickSize'), question=m['question']))
d = pd.DataFrame(rows).drop_duplicates('market_id')
d.to_parquet(f'{R}/markets_ml.parquet', index=False)
print(d.shape); print(d.groupby('mtype').agg(n=('market_id', 'size'), vol=('volume', 'sum'), games=('event_slug', 'nunique')))
print(d.game_date.min(), d.game_date.max())
