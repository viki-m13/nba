"""Signal generation (pure locks + near-locks) and DEV-fitted models. gen() returns [(t_sig, side, p, kind)] for a market, t_sig in epoch seconds."""
import math, bisect, os, sys, collections
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); from common import *
from load import jl
PERLEN = {'nhl': 1200, 'cbb': 1200, 'nfl': 900, 'cfb': 900}; NPER = {'nhl': 3, 'cbb': 2, 'nfl': 4, 'cfb': 4}
T_END2, T_END1 = 96.0, 47.0     # assumed minute at which soccer 2H / 1H ends (stoppage unknown in real time)
def pois_cdf(k, mu):  # P(N <= k)
    if k < 0: return 0.0
    s = t = math.exp(-mu)
    for i in range(1, k + 1): t *= mu / i; s += t
    return min(1.0, s)
class Models:
    def __init__(self): self.rate = {}; self.emp = {}
    def fit(self, games):
        # soccer: total goals per elapsed minute in 1H (0-47) and 2H (45-96) from DEV games
        # explicit loop (ints are immutable)
        n = 0; c1 = c2 = 0
        for g in games:
            if g['league'] in SOCCER and g['split'] == 'DEV' and g['sx']['K'] and g['sx']['E2']:
                n += 1; gl = g['sx']['goals']; prev = (0, 0)
                for (w, h, a, p) in gl:
                    if p == 1: c1 += (h + a) - sum(prev)
                    else: c2 += (h + a) - sum(prev)
                    prev = (h, a)
        hg = ag = 0
        for g in games:
            if g['league'] in SOCCER and g['split'] == 'DEV' and g['sx']['K'] and g['sx']['E2']: hg += g['reg'][0]; ag += g['reg'][1]
        self.share_home = hg / max(hg + ag, 1)
        self.rate['soccer'] = (c1 / max(n, 1) / T_END1, c2 / max(n, 1) / (T_END2 - 45.0)); self.n_soccer = n
        # other sports: empirical remaining-points distribution by remaining-time bucket
        for sp in ('nhl', 'cbb', 'nfl', 'cfb', 'mlb'):
            tab = collections.defaultdict(list)
            for g in games:
                if g['league'] != sp or g['split'] != 'DEV': continue
                ev = g['tl']['ev']
                try: fin = int(g['tl']['hs']) + int(g['tl']['as_'])
                except Exception: continue
                seen = set()
                for e in ev:
                    b = self.key(sp, e)
                    if b is None or b in seen: continue
                    seen.add(b); tab[b].append(fin - (e[3] + e[4]))
            self.emp[sp] = {b: np.sort(np.array(v)) for b, v in tab.items()}
    def key(self, sp, e, mult=1.0):
        if sp == 'mlb':
            inn, half = e[1], e[5]
            if half is None or inn is None or inn > 9: return None
            return (9 - inn) * 2 + (1 if half == 0 else 0) + 1      # half-innings left including the current one (top=2 more incl. current)
        per, c = e[1], e[2]
        if c is None or per is None or per > NPER[sp]: return None
        if sp == 'nhl': c = PERLEN[sp] - c          # NHL clock counts elapsed time
        rem = ((NPER[sp] - per) * PERLEN[sp] + c) * mult
        return int(rem // 30)
    def p_over_emp(self, sp, e, k, mult=1.0):
        """P(remaining points >= k) from the DEV table (3 neighbouring buckets pooled), Laplace-smoothed, and sample size."""
        b = self.key(sp, e, mult)
        if b is None: return None, 0
        arrs = [self.emp[sp].get(x) for x in (b - 1, b, b + 1) if self.emp[sp].get(x) is not None]
        if not arrs: return None, 0
        n = sum(len(a) for a in arrs); c = sum(len(a) - np.searchsorted(a, k, 'left') for a in arrs)
        return (c + 1.0) / (n + 2.0), n
def minute_of(sx, t):
    K, H1, S2 = sx['K'], sx['H1'], sx['S2']
    if t < K: return 0.0, 0
    if H1 is not None and S2 is not None and t >= S2: return 45.0 + (t - S2) / 60.0, 2
    if H1 is not None and t >= H1: return 45.0, 0           # half-time break
    if H1 is None and S2 is not None and t >= S2: return 45.0 + (t - S2) / 60.0, 2
    return (t - K) / 60.0, 1
def gen(M, g, mk, cfg, d):
    """cfg: dict(pmin, mult). d: feed delay (s). Returns list of (t_sig, side, p, kind). side = index of outcome to buy."""
    ty = mk['sportsMarketType']; L = mk.get('line'); sd = float(mk.get('secondsDelay') or 0); lg = g['league']; out = jl(mk['outcomes'])
    res = []
    if lg in SOCCER:
        sx = g['sx']
        if sx['K'] is None or sx['E2'] is None: return res
        end = sx['E2']; goals = sx['goals']
        if ty in ('totals', 'first_half_totals'):
            per = 1 if ty == 'first_half_totals' else 2
            cum = 0
            for (w, h, a, p) in goals:
                if per == 1 and p != 1: break
                if h + a > L:
                    res.append((w + d + sd, 0, 1.0, 'lock')); break
            if res: return [r for r in res if r[0] <= end + 5]
            if per == 1 and sx['H1'] is not None:
                g1 = sum(g['h1']); res.append((sx['H1'] + d + sd, 1, 1.0, 'lock'))   # half over, still not above the line -> Under locked
                return res
            if per == 2:   # Under near-lock on a 20 s grid from minute 60 (state seen with delay d)
                r1, r2 = M.rate['soccer']; r2 = r2 * cfg['mult']
                t0 = sx['S2'] + 15 * 60 if sx['S2'] else None
                if t0 is None: return res
                t = t0
                while t <= end:
                    ts_ = t - d; m, ph = minute_of(sx, ts_)
                    gl = 0
                    for (w, h, a, p) in goals:
                        if w + d <= t: gl = h + a
                    need = int(math.floor(L)) - gl + 1       # extra goals needed for Over
                    if need >= 1:
                        mu = r2 * max(T_END2 - m, 3.0)
                        pu = pois_cdf(need - 1, mu)
                        if pu >= cfg['pmin']: res.append((t + sd, 1, pu, 'near'))
                    t += 20
            return res
        if ty in ('moneyline', 'spreads'):
            from load import soccer_target, ev_true
            tg = soccer_target(g, mk)
            if tg is None or sx['S2'] is None: return res
            r2 = M.rate['soccer'][1] * cfg['mult']; sh = M.share_home
            t = sx['S2'] + 10 * 60
            while t <= end:
                m, ph = minute_of(sx, t - d); gh = ga = 0
                for (w, h, a, p) in goals:
                    if w + d <= t: gh, ga = h, a
                rem = max(T_END2 - m, 3.0); mh, ma = r2 * rem * sh, r2 * rem * (1 - sh)
                ph_ = [pois_cdf(i, mh) - pois_cdf(i - 1, mh) for i in range(0, 9)]; pa_ = [pois_cdf(i, ma) - pois_cdf(i - 1, ma) for i in range(0, 9)]
                p_yes = sum(ph_[i] * pa_[j] for i in range(9) for j in range(9) if ev_true(tg, gh + i, ga + j)) / (sum(ph_) * sum(pa_))
                if p_yes >= cfg['pmin']: res.append((t + sd, 0, p_yes, 'near'))
                elif 1 - p_yes >= cfg['pmin']: res.append((t + sd, 1, 1 - p_yes, 'near'))
                t += 20
            return res
        if ty == 'both_teams_to_score':
            for (w, h, a, p) in goals:
                if h > 0 and a > 0: res.append((w + d + sd, 0, 1.0, 'lock')); break
            return [r for r in res if r[0] <= end + 5]
        return res
    # ---- non-soccer totals
    if ty != 'totals': return res
    ev = g['tl']['ev']
    if not ev: return res
    end = ev[-1][0]; sp = lg
    # AMENDMENT (after VAL/TEST had been viewed, see SPEC section 8): ESPN non-soccer play wallclocks are not monotone in score (a scoring play can carry an
    # earlier stamp than later plays that still show the old score).  Lock = first play i with total > line whose NEXT play also shows total > line;
    # signal time = wallclock of that next play (one-play confirmation, no further look-ahead; later score reversals are NOT filtered out).
    tots = [e[3] + e[4] for e in ev]
    for i in range(len(ev)):
        if tots[i] > L and (i + 1 >= len(ev) or tots[i + 1] > L):
            t0 = ev[min(i + 1, len(ev) - 1)][0]
            if t0 + d + sd <= end + 5: res.append((t0 + d + sd, 0, 1.0, 'lock'))
            return res
    # Under near-lock at each play
    for e in ev:
        tot = e[3] + e[4]; k = int(math.floor(L)) - tot + 1
        if k < 1: continue
        p_over, n = M.p_over_emp(sp, e, k, cfg['mult'])
        if p_over is None or n < 150: continue
        pu = 1.0 - p_over
        if pu >= cfg['pmin'] and e[0] + d + sd <= end: res.append((e[0] + d + sd, 1, pu, 'near'))
    return res

# ---- POST-HOC VAR STRESS TEST (added after VAL/TEST were viewed; see SPEC section 9) ----
PH_DELTA = 90.0     # assumed seconds between a goal being shown and the VAR overturn decision
def overturned(g):
    """[(wc_goal_shown, wc_overturn, 'home'|'away'|None, period)] from ESPN commentary 'GOAL OVERTURNED BY VAR' lines (these goals are absent from keyEvents)."""
    from load import soccer_target  # noqa
    sx = g['sx']; out = []; h = [t for t in g['teams'] if t['ordering'] == 'home'][0]; a = [t for t in g['teams'] if t['ordering'] == 'away'][0]
    for tv, txt in g['tl']['var']:
        if tv is None or not txt.startswith('GOAL OVERTURNED BY VAR'): continue
        if tv <= 2700 or sx['S2'] is None: wo = sx['K'] + tv; per = 1
        else: wo = sx['S2'] + tv - 2700; per = 2
        m = re.search(r'\((.+?)\) scores', txt); team = None
        if m:
            sh = max(sim(m.group(1), h['name']), sim(m.group(1), h['alias'] or '')); sa = max(sim(m.group(1), a['name']), sim(m.group(1), a['alias'] or ''))
            team = 'home' if sh > sa + 0.1 else ('away' if sa > sh + 0.1 else None)
        out.append((wo - PH_DELTA, wo, team, per))
    return out
def phantom_sigs(g, mk, d):
    ty = mk['sportsMarketType']; L = mk.get('line'); sd = float(mk.get('secondsDelay') or 0); sx = g['sx']; res = []
    if sx['K'] is None or sx['E2'] is None or ty not in ('totals', 'first_half_totals', 'both_teams_to_score'): return res
    for (wg, wo, team, per) in overturned(g):
        if ty == 'first_half_totals' and per != 1: continue
        base = [(w, h, a) for (w, h, a, p) in sx['goals'] if w <= wg and (p == 1 or ty != 'first_half_totals')]
        h, a = (base[-1][1], base[-1][2]) if base else (0, 0)
        if ty == 'both_teams_to_score':
            if team is None: continue
            h2, a2 = h + (team == 'home'), a + (team == 'away')
            if h2 > 0 and a2 > 0 and not (h > 0 and a > 0): res.append((wg + d + sd, 0, 1.0, 'lock_ph'))
        elif h + a + 1 > L and not (h + a > L): res.append((wg + d + sd, 0, 1.0, 'lock_ph'))
    return res
