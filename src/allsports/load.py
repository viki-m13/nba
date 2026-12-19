"""Load games + ESPN timelines + outcomes; split DEV/VAL/TEST (by kickoff order within league: 60/20/20)."""
import json, os, sys, glob, collections
sys.path.insert(0, os.path.dirname(__file__)); from common import *
def jl(x): return json.loads(x) if isinstance(x, str) else x
def load(leagues=None):
    games = json.load(open(f'{D}/games.json')); out = []
    by = collections.defaultdict(list)
    for g in games:
        if leagues and g['league'] not in leagues: continue
        by[g['league']].append(g)
    for lg, gs in by.items():
        mp = json.load(open(f'{D}/espn/{lg}_map.json')) if os.path.exists(f'{D}/espn/{lg}_map.json') else {}
        tl = {}
        if os.path.exists(f'{D}/espn/{lg}.jsonl'):
            for l in open(f'{D}/espn/{lg}.jsonl'):
                try: r = json.loads(l); tl[r['eid']] = r
                except Exception: pass
        gs = [g for g in gs if g['key'] in mp and mp[g['key']]['eid'] in tl]
        gs.sort(key=lambda g: g['kick']); n = len(gs)
        for i, g in enumerate(gs):
            g['tl'] = tl[mp[g['key']]['eid']]; g['split'] = 'DEV' if i < 0.6 * n else ('VAL' if i < 0.8 * n else 'TEST'); out.append(g)
    return out
def winner(mk):
    p = [float(x) for x in jl(mk['outcomePrices'])]
    if max(p) < 0.99: return None
    return p.index(max(p))
def soccer_pre(g):
    """Parse soccer timeline: kickoff, ht, start2, end wallclocks; goals [(wc, h, a, period)]; reg final (h,a); 1H (h,a)."""
    ev = g['tl']['ev']; K = H1 = S2 = E2 = None; goals = []
    for e in ev:
        ty = e[1]
        if ty == 'kickoff' and K is None: K = e[0]
        elif ty == 'halftime' and H1 is None: H1 = e[0]
        elif ty == 'start-2nd-half' and S2 is None: S2 = e[0]
        elif ty == 'end-regular-time' and E2 is None: E2 = e[0]
        if e[4] is not None and e[3] <= 2: goals.append((e[0], e[4], e[5], e[3]))
    g['sx'] = dict(K=K, H1=H1, S2=S2, E2=E2, goals=goals)
    g['reg'] = (goals[-1][1], goals[-1][2]) if goals else (0, 0)
    g1 = [x for x in goals if x[3] == 1]; g['h1'] = (g1[-1][1], g1[-1][2]) if g1 else (0, 0)
    return g
import re
def soccer_target(g, mk):
    """-> ('ml', 'home'|'away'|'draw') or ('sp', 'home'|'away', signed_line_for_named_team) or None"""
    ty = mk['sportsMarketType']; q = mk.get('question') or ''
    h = [t for t in g['teams'] if t['ordering'] == 'home'][0]; a = [t for t in g['teams'] if t['ordering'] == 'away'][0]
    def who(name):
        sh = max(sim(name, h['name']), sim(name, h['alias'] or '')); sa = max(sim(name, a['name']), sim(name, a['alias'] or ''))
        return ('home' if sh > sa else 'away') if max(sh, sa) >= 0.5 and abs(sh - sa) > 0.1 else None
    if ty == 'moneyline':
        if 'end in a draw' in q: return ('ml', 'draw')
        m = re.match(r'Will (.+?) win on', q); w = who(m.group(1)) if m else None
        return ('ml', w) if w else None
    if ty == 'spreads':
        m = re.match(r'Spread: (.+?) \(([+-]?[\d.]+)\)', q)
        if not m: return None
        w = who(m.group(1)); return ('sp', w, float(m.group(2))) if w else None
    return None
def ev_true(tg, H, A):
    """Truth of the target event for final regulation goals (H home, A away): True -> outcome index 0 (Yes / named team) wins."""
    if tg[0] == 'ml': return {'home': H > A, 'away': A > H, 'draw': H == A}[tg[1]]
    mar = (H - A) if tg[1] == 'home' else (A - H)
    return mar + tg[2] > 0
def truth(g, mk):
    """Winning outcome index implied by ESPN data, or None if not computable."""
    ty = mk['sportsMarketType']; L = mk.get('line'); out = jl(mk['outcomes'])
    if g['league'] in SOCCER:
        if g['sx']['K'] is None or g['sx']['E2'] is None: return None
        if ty == 'totals': over = sum(g['reg']) > L
        elif ty == 'first_half_totals': over = sum(g['h1']) > L
        elif ty == 'both_teams_to_score': over = g['reg'][0] > 0 and g['reg'][1] > 0
        elif ty in ('moneyline', 'spreads'):
            tg = soccer_target(g, mk)
            if tg is None: return None
            return 0 if ev_true(tg, *g['reg']) else 1
        else: return None
        return (0 if over else 1) if out[0] in ('Over', 'Yes') else None
    if ty == 'totals':
        try: tot = int(g['tl']['hs']) + int(g['tl']['as_'])
        except Exception: return None
        return 0 if tot > L else 1
    return None
