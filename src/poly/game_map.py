"""Map Polymarket NBA games (date, away, home) to ESPN event ids via the public scoreboard."""
import json, sys, time
from datetime import datetime, timedelta
import pandas as pd, requests

ROOT = '/home/user/nbadata/poly'
H = {'User-Agent': 'research-client/1.0'}
P2E = {'gsw': 'GS', 'nop': 'NO', 'sas': 'SA', 'nyk': 'NY', 'uta': 'UTAH', 'was': 'WSH', 'wsh': 'WSH'}


def e_abbr(p):
    return P2E.get(p, p.upper())


def get(d):
    for a in range(8):
        time.sleep(0.25)
        try:
            r = requests.get('https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard',
                             params=dict(dates=d, limit=100), headers=H, timeout=60)
            if r.status_code == 200:
                return r.json()
        except Exception:
            pass
        time.sleep(min(30, 2 ** a))
    return None


def main():
    m = pd.read_parquet(f'{ROOT}/markets_pre.parquet', columns=['game_date', 'away', 'home', 'event_id', 'poly_game_id', 'market_type', 'game_start_ts'])
    g = m.groupby(['game_date', 'away', 'home']).agg(poly_event_ids=('event_id', lambda s: sorted(set(map(int, s)))), poly_game_id=('poly_game_id', 'first'),
                                                     game_start_ts=('game_start_ts', 'median')).reset_index()
    days = set()
    for d in g.game_date.unique():
        dt = datetime.strptime(d, '%Y-%m-%d')
        for k in (-1, 0, 1):
            days.add((dt + timedelta(days=k)).strftime('%Y%m%d'))
    import os
    espn = {}
    for i, d in enumerate([] if os.path.exists(f'{ROOT}/_raw/espn_all.parquet') else sorted(days)):
        j = get(d)
        if not j:
            print('fail', d); continue
        for ev in j.get('events', []):
            comp = ev['competitions'][0]
            cs = {c['homeAway']: c for c in comp['competitors']}
            espn[ev['id']] = dict(espn_event_id=ev['id'], espn_date=ev['date'], espn_day=d, status=ev['status']['type']['name'],
                                  e_home=cs['home']['team']['abbreviation'], e_away=cs['away']['team']['abbreviation'],
                                  home_score=int(cs['home'].get('score') or 0), away_score=int(cs['away'].get('score') or 0),
                                  home_winner=bool(cs['home'].get('winner')), away_winner=bool(cs['away'].get('winner')),
                                  e_name=ev.get('name'))
        if i % 50 == 0:
            print(i, len(days), flush=True)
    if espn:
        E = pd.DataFrame(espn.values()); E.to_parquet(f'{ROOT}/_raw/espn_all.parquet')
    E = pd.read_parquet(f'{ROOT}/_raw/espn_all.parquet')
    rows = []
    for r in g.itertuples():
        ea, eh = e_abbr(r.away), e_abbr(r.home)
        cand = E[(E.e_away == ea) & (E.e_home == eh)].copy()
        if len(cand):
            gd = datetime.strptime(r.game_date, '%Y-%m-%d')
            cand['dd'] = [abs((datetime.strptime(x, '%Y%m%d') - gd).days) for x in cand.espn_day]
            cand = cand.sort_values(['dd', 'espn_date'])
            best = cand.iloc[0] if cand.iloc[0].dd <= 1 else None
        else:
            best = None
        swapped = False
        if best is None:   # fallback: slug team order reversed vs ESPN home/away
            cand = E[(E.e_away == eh) & (E.e_home == ea)].copy()
            if len(cand):
                gd = datetime.strptime(r.game_date, '%Y-%m-%d')
                cand['dd'] = [abs((datetime.strptime(x, '%Y%m%d') - gd).days) for x in cand.espn_day]
                cand = cand.sort_values(['dd', 'espn_date'])
                if cand.iloc[0].dd <= 1:
                    best = cand.iloc[0]; swapped = True
        row = dict(game_date=r.game_date, away=r.away, home=r.home, poly_event_ids=json.dumps(r.poly_event_ids), poly_game_id=r.poly_game_id,
                   game_start_ts=r.game_start_ts)
        if best is not None:
            row.update({k: best[k] for k in ['espn_event_id', 'espn_date', 'status', 'home_score', 'away_score', 'home_winner', 'away_winner']})
            row['espn_day_offset'] = int(best.dd); row['matched'] = True; row['home_away_swapped'] = swapped
        else:
            row['matched'] = False
        rows.append(row)
    G = pd.DataFrame(rows)
    G.to_parquet(f'{ROOT}/game_map.parquet', compression='zstd', index=False)
    print(len(G), G.matched.sum())
    print(G[~G.matched].to_string())


if __name__ == '__main__':
    main()
