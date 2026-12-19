import json, re, unicodedata, difflib, datetime as dt
RAW = '/home/user/nbadata/allsports/raw'; D = '/home/user/nbadata/allsports'; R = '/home/user/nba/results/allsports'
H = {'User-Agent': 'research-client/1.0'}
SOCCER = {'epl': 'eng.1', 'lal': 'esp.1', 'bun': 'ger.1', 'fl1': 'fra.1', 'sea': 'ita.1', 'ucl': 'uefa.champions', 'uel': 'uefa.europa', 'mls': 'usa.1',
          'ere': 'ned.1', 'mex': 'mex.1', 'bra': 'bra.1', 'arg': 'arg.1', 'elc': 'eng.2', 'por': 'por.1', 'tur': 'tur.1', 'conl': 'uefa.europa.conf',
          'dfb': 'ger.dfb_pokal', 'lib': 'conmebol.libertadores'}
OTHER = {'mlb': 'baseball/mlb', 'nhl': 'hockey/nhl', 'nfl': 'football/nfl', 'cfb': 'football/college-football', 'cbb': 'basketball/mens-college-basketball'}
def espn_path(lg): return ('soccer/' + SOCCER[lg]) if lg in SOCCER else OTHER[lg]
def sport_of(lg): return 'soccer' if lg in SOCCER else lg
STOP = set('fc cf afc sc ac as ud cd rc ca club de the sv fk sk cfr fcsb og rcd us ssc sd ec esporte clube atletico'.split()) - {'atletico'}
def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    s = re.sub(r'[^a-z0-9 ]', ' ', s)
    return ' '.join(t for t in s.split() if t not in STOP)
def sim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b: return 0.0
    ta, tb = set(a.split()), set(b.split())
    j = len(ta & tb) / len(ta | tb)
    c = 1.0 if (a in b or b in a) and min(len(a), len(b)) >= 4 else 0.0
    return max(j, difflib.SequenceMatcher(None, a, b).ratio() * 0.9, c * 0.85)
def ts(s):  # '2025-10-19 15:30:00+00' or iso -> epoch
    s = s.replace(' ', 'T').replace('Z', '+00:00')
    if s[-3] == '+' or s[-3] == '-': s += ':00'
    return dt.datetime.fromisoformat(s).timestamp()
