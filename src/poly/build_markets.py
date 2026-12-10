"""Build /home/user/nbadata/poly/markets.parquet from the compact Gamma event dumps (_raw/events_*.jsonl).
Scope: NBA single-game events (slug nba-<away>-<home>-YYYY-MM-DD[-suffix]) with game date 2025-10-21..2026-12-08.
"""
import glob, json, os, re
from datetime import datetime, timezone
import pandas as pd

RAW = '/home/user/nbadata/poly/_raw'
OUT = '/home/user/nbadata/poly'
LO, HI = '2025-10-21', '2026-12-08'
SLUG_RE = re.compile(r'^nba-([a-z0-9]{2,4})-([a-z0-9]{2,4})-(20\d\d-\d\d-\d\d)')

TYPE_MAP = {
    'moneyline': 'moneyline', 'spreads': 'spread', 'totals': 'total',
    'first_half_moneyline': '1h_moneyline', 'first_half_spreads': '1h_spread', 'first_half_totals': '1h_total',
    'q1_moneyline': 'q1_moneyline', 'q1_spreads': 'q1_spread', 'q1_totals': 'q1_total',
    'q2_spreads': 'q2_spread', 'q2_totals': 'q2_total', 'q3_spreads': 'q3_spread', 'q3_totals': 'q3_total',
    'q4_spreads': 'q4_spread', 'q4_totals': 'q4_total',
    'team_totals': 'team_total', 'first_half_team_totals': '1h_team_total', 'second_half_team_totals': '2h_team_total',
    'h2_team_totals': '2h_team_total', 'q1_team_totals': 'q1_team_total',
    'points': 'player_points', 'rebounds': 'player_rebounds', 'assists': 'player_assists',
    'threes': 'player_threes', 'steals': 'player_steals', 'blocks': 'player_blocks',
}


def ts(s):
    if not s:
        return None
    s = str(s).replace(' ', 'T')
    if s.endswith('+00'):
        s += ':00'
    if s.endswith('Z'):
        s = s[:-1] + '+00:00'
    try:
        d = datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=timezone.utc)
        return int(d.timestamp())
    except Exception:
        return None


def lj(x):
    try:
        return json.loads(x) if isinstance(x, str) else (x or [])
    except Exception:
        return []


def fnum(x):
    try:
        return float(x)
    except Exception:
        return None


def slug_line(slug):
    m = re.search(r'-(\d+)pt(\d)$', slug)
    return float(f'{m.group(1)}.{m.group(2)}') if m else None


def main():
    rows = {}
    for fn in sorted(glob.glob(f'{RAW}/events_*_slim.jsonl')) + sorted(glob.glob(f'{RAW}/events_false.jsonl')):
        for l in open(fn):
            e = json.loads(l)
            g = SLUG_RE.match(e['slug'])
            if not g:
                continue
            gd = g.group(3)
            if not (LO <= gd <= HI):
                continue
            teams = e.get('teams') or []
            tab = {t['abbreviation'].lower(): t for t in teams if t.get('abbreviation')}
            away = next((t['abbreviation'].lower() for t in teams if t.get('ordering') == 'away'), g.group(1))
            home = next((t['abbreviation'].lower() for t in teams if t.get('ordering') == 'home'), g.group(2))
            name2abbr = {}
            for t in teams:
                for k in (t.get('name'), t.get('alias')):
                    if k:
                        name2abbr[k.lower()] = t['abbreviation'].lower()
            for m in e['markets']:
                slug = m.get('slug') or ''
                smt = m.get('sportsMarketType')
                mtype = TYPE_MAP.get(smt, 'other')
                oc = lj(m.get('outcomes')); tk = lj(m.get('clobTokenIds')); pr = lj(m.get('outcomePrices'))
                q = m.get('question') or ''
                line = None; yes_team = None; player = None
                gl = fnum(m.get('line'))
                sl = slug_line(slug)
                if mtype.endswith('spread'):
                    mm = re.search(r'\(([+-]?\d+(?:\.\d+)?)\)\s*$', q)
                    line = float(mm.group(1)) if mm else None   # handicap of the YES team (outcome 0), parsed from question text
                    yes_team = name2abbr.get(str(oc[0]).lower()) if oc else None
                elif mtype in ('moneyline', '1h_moneyline', 'q1_moneyline'):
                    yes_team = name2abbr.get(str(oc[0]).lower()) if oc else None
                elif mtype.endswith('total'):
                    line = gl if gl is not None else sl
                    if 'team_total' in mtype:
                        mt = re.search(r'team-total-([a-z0-9]+)-', slug)
                        yes_team = mt.group(1) if mt else None
                elif mtype.startswith('player_'):
                    line = gl if gl is not None else sl
                    player = q.split(':')[0].strip() if ':' in q else None
                yes_final = None
                if len(pr) >= 2:
                    p0 = fnum(pr[0]); p1 = fnum(pr[1])
                    if p0 is not None and p1 is not None:
                        if p0 >= 0.999 and p1 <= 0.001: yes_final = 1.0
                        elif p0 <= 0.001 and p1 >= 0.999: yes_final = 0.0
                        elif abs(p0 - 0.5) < 1e-6 and abs(p1 - 0.5) < 1e-6: yes_final = 0.5
                fs = m.get('feeSchedule') or {}
                gst = ts(m.get('gameStartTime')) or ts(e.get('startTime'))
                rows[int(m['id'])] = dict(
                    market_id=int(m['id']), condition_id=(m.get('conditionId') or '').lower(),
                    yes_token=tk[0] if len(tk) > 1 else None, no_token=tk[1] if len(tk) > 1 else None,
                    yes_outcome=oc[0] if len(oc) > 1 else None, no_outcome=oc[1] if len(oc) > 1 else None,
                    slug=slug, question=q, event_id=int(e['id']), event_slug=e['slug'], event_title=e.get('title'),
                    game_date=gd, away=away, home=home, market_type=mtype, sports_market_type=smt,
                    line=line, line_gamma=gl, yes_team=yes_team, player=player,
                    yes_final=yes_final, outcome_prices=json.dumps(pr), closed=bool(m.get('closed')),
                    uma_status=m.get('umaResolutionStatus'),
                    created_ts=ts(m.get('createdAt')), start_ts=ts(m.get('startDate')), end_ts=ts(m.get('endDate')),
                    closed_ts=ts(m.get('closedTime')), game_start_ts=gst, accepting_orders_ts=ts(m.get('acceptingOrdersTimestamp')),
                    fees_enabled=m.get('feesEnabled'), fee_type=m.get('feeType'), fee_rate=fnum(fs.get('rate')),
                    fee_exponent=fnum(fs.get('exponent')), fee_taker_only=fs.get('takerOnly'), fee_rebate_rate=fnum(fs.get('rebateRate')),
                    maker_base_fee=fnum(m.get('makerBaseFee')), taker_base_fee=fnum(m.get('takerBaseFee')),
                    neg_risk=bool(m.get('negRisk')), gamma_volume=fnum(m.get('volumeNum')) or fnum(m.get('volume')) or 0.0,
                    tick_size=fnum(m.get('orderPriceMinTickSize')), poly_game_id=e.get('gameId'),
                    final_score=e.get('score'), game_ended=e.get('ended'),
                )
    d = pd.DataFrame(rows.values())
    d['split'] = 'DEV'
    d.loc[d.game_date >= '2026-01-01', 'split'] = 'VAL'
    d.loc[d.game_date >= '2026-03-01', 'split'] = 'HOLD'
    d.to_parquet(f'{OUT}/markets_pre.parquet', compression='zstd', index=False)
    print(len(d), d.event_id.nunique())
    print(d.groupby(['split', 'market_type']).size().unstack(0))


if __name__ == '__main__':
    main()
