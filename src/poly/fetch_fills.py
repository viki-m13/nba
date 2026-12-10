"""Fetch NBA trades from the Polymarket Data API v2 for markets not fully covered by the on-chain tape and convert them to
the tape `fills` semantics (one row per resting/maker order hit).

Per task (event or single market) we pull
   taker_only=true   -> one row per aggressor (taker) order       (identifies the taker row / taker wallet / direction)
   taker_only=false  -> taker rows + maker rows (one per resting order hit)
maker rows = (false) minus (true) as a multiset; each carries the taker wallet + direction of its tx (tx, condition).
Shards -> /home/user/nbadata/poly/_raw/shards/<task>.parquet (wallets stored as 8-byte keys, mapped in finalize.py).
Resumable via manifest.  usage: fetch_fills.py [NTHREADS=4] [MAX_SHARD_MB=900]
"""
import glob, json, os, sys, threading, time
import numpy as np, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor

ROOT = '/home/user/nbadata/poly'; RAW = f'{ROOT}/_raw'; SH = f'{RAW}/shards'; os.makedirs(SH, exist_ok=True)
H = {'User-Agent': 'research-client/1.0'}
URL = 'https://data-api.polymarket.com/v2/trades'
NT = int(sys.argv[1]) if len(sys.argv) > 1 else 4
BUDGET = float(sys.argv[2]) * 1e6 if len(sys.argv) > 2 else 900e6
MF = f'{RAW}/manifest.jsonl'
lock = threading.Lock(); nxt = [0.0]; stop = [False]
MINGAP = 0.12


def get(params):
    for a in range(12):
        with lock:
            t = max(time.time(), nxt[0]); nxt[0] = t + MINGAP
        time.sleep(max(0, t - time.time()))
        try:
            r = requests.get(URL, params=params, headers=H, timeout=90)
        except Exception:
            time.sleep(min(60, 2 ** a)); continue
        if r.status_code == 200:
            return r.json()
        if r.status_code == 400 and a >= 2:
            return None
        time.sleep(min(120, 2 ** a * (3 if r.status_code == 429 else 1)))
    return None


def pull(base, taker_only):
    params = dict(base, limit=1000, taker_only=taker_only); rows = []; pages = 0
    while True:
        j = get(params)
        if j is None:
            return None, pages
        pages += 1; rows += j['data']
        p = j['pagination']
        if not p.get('has_more') or not p.get('next_cursor'):
            return rows, pages
        params = dict(base, cursor=p['next_cursor'], taker_only=taker_only, limit=1000)


def wkey(s):
    return int(s[2:18], 16) - (1 << 63)


def convert(tk_rows, all_rows, cond2):
    """-> DataFrame of maker rows in tape-fills schema (wallet keys instead of ids). cond2: condition->(market_id, yes_token)."""
    def frame(rows):
        df = pd.DataFrame(rows, columns=['proxy_wallet', 'side', 'token_id', 'condition_id', 'size', 'price', 'timestamp', 'transaction_hash'])
        df = df[df.condition_id.str.lower().isin(cond2)].copy()
        df['condition_id'] = df.condition_id.str.lower(); df['transaction_hash'] = df.transaction_hash.str.lower()
        df['proxy_wallet'] = df.proxy_wallet.str.lower()
        df['idx'] = (df.token_id != df.condition_id.map(lambda c: cond2[c][1])).astype('int8')   # 0 = YES token traded
        df['k'] = (df.transaction_hash + '|' + df.condition_id + '|' + df.proxy_wallet + '|' + df.side + '|' + df.idx.astype(str) + '|' +
                   df['size'].astype(str) + '|' + df.price.astype(str))
        df['occ'] = df.groupby('k').cumcount()
        return df
    A = frame(tk_rows); B = frame(all_rows)
    if not len(B):
        return None, dict(n_all=0, n_taker=0, n_maker=0, no_taker=0, multi_taker=0)
    tk = set(zip(A.k, A.occ))
    isT = np.fromiter(((k, o) in tk for k, o in zip(B.k, B.occ)), bool, len(B))
    M = B[~isT].copy()
    T = A.drop_duplicates(['transaction_hash', 'condition_id'], keep='first').set_index(['transaction_hash', 'condition_id'])
    multi = int(A.duplicated(['transaction_hash', 'condition_id']).sum())
    ix = pd.MultiIndex.from_arrays([M.transaction_hash, M.condition_id])
    tw = T.proxy_wallet.reindex(ix).values; tside = T.side.reindex(ix).values; tidx = T.idx.reindex(ix).values
    ok = pd.notna(tw)
    M = M[ok].copy(); tw = tw[ok]; tside = tside[ok]; tidx = tidx[ok].astype(int)
    out = pd.DataFrame(dict(
        ts=M.timestamp.astype('int32').values,
        market_id=M.condition_id.map(lambda c: cond2[c][0]).astype('int32').values,
        yes_price=np.where(M.idx.values == 0, M.price.values, 1 - M.price.values).round(6).astype('float32'),
        size=M['size'].astype('float32').values,
        tby=((tside == 'BUY') == (tidx == 0)),
        maker_w=M.proxy_wallet.map(wkey).astype('int64').values,
        taker_w=pd.Series(tw).map(wkey).astype('int64').values,
        mtok=M.idx.astype('int8').values,
        txh=M.transaction_hash.map(lambda x: int(x[2:18], 16) - (1 << 63)).astype('int64').values))
    return out, dict(n_all=len(B), n_taker=int(isT.sum()), n_maker=len(out), no_taker=int((~ok).sum()), multi_taker=multi)


def run_task(t, cond2):
    name = t['name']
    if stop[0]:
        return
    if sum(os.path.getsize(f) for f in glob.glob(f'{SH}/*.parquet')) > BUDGET:
        stop[0] = True; return
    base = dict(event_id=t['event_id']) if t['kind'] == 'ev' else dict(condition=t['cond'])
    tk, p1 = pull(base, 'true')
    al, p2 = (pull(base, 'false') if tk is not None else (None, 0))
    rec = dict(task=name, kind=t['kind'], pages=p1 + p2, t=int(time.time()))
    if tk is None or al is None:
        rec['failed'] = 1
    else:
        out, st = convert(tk, al, cond2); rec.update(st); rec['failed'] = 0
        if out is not None and len(out):
            out.to_parquet(f'{SH}/{name}.parquet.tmp', index=False, compression='zstd', compression_level=9)
            os.replace(f'{SH}/{name}.parquet.tmp', f'{SH}/{name}.parquet')
    with lock:
        open(MF, 'a').write(json.dumps(rec) + '\n')


def plan():
    m = pd.read_parquet(f'{ROOT}/markets_pre.parquet', columns=['market_id', 'condition_id', 'yes_token', 'event_id', 'gamma_volume', 'game_date'])
    cov = pd.read_parquet(f'{RAW}/tape_cov.parquet')[['market_id', 'sz']]
    m = m.merge(cov, on='market_id', how='left'); m['sz'] = m.sz.fillna(0)
    ZERO = os.environ.get('ZERO_MARCH') == '1'   # Gamma volume field is 0 for ~68% of markets with game dates 2026-03-04..25 although trades exist
    if ZERO:
        m = m[(m.gamma_volume == 0) & m.game_date.between('2026-03-01', '2026-03-31')].copy()
        m['gamma_volume'] = 1.0
    else:
        m = m[m.gamma_volume > 0].copy()
    m['covered'] = ((m.sz - m.gamma_volume).abs() <= np.maximum(0.01 * m.gamma_volume, 5)) & (m.sz > 0)
    need = m[~m.covered]
    if ZERO:
        need = m
    tasks = []
    for e, g in m.groupby('event_id'):
        n = need[need.event_id == e]
        if not len(n):
            continue
        if len(n) >= 0.5 * len(g) and len(n) > 1:
            tasks.append(dict(kind='ev', name=f'ev{e}{"z" if ZERO else ""}', event_id=int(e), vol=n.gamma_volume.sum(), cands=n))
        else:
            for r in n.itertuples():
                tasks.append(dict(kind='c', name=f'c{r.market_id}{"z" if ZERO else ""}', cond=r.condition_id, vol=r.gamma_volume, cands=n[n.market_id == r.market_id]))
    return m, need, tasks


if __name__ == '__main__':
    m, need, tasks = plan()
    print(len(m), 'markets with volume;', len(need), 'need fetch;', len(tasks), 'tasks;', f'{need.gamma_volume.sum():.3e} shares', flush=True)
    done = {json.loads(l)['task'] for l in open(MF) if json.loads(l).get('failed', 1) == 0} if os.path.exists(MF) else set()
    tasks = [t for t in tasks if t['name'] not in done]
    tasks.sort(key=lambda t: -t['vol'])
    print(len(tasks), 'remaining', flush=True)
    cond2_all = {c: (int(i), y) for c, i, y in zip(m.condition_id, m.market_id, m.yes_token)}
    def wrap(t):
        c2 = {c: cond2_all[c] for c in t['cands'].condition_id}
        try:
            run_task(t, c2)
        except Exception as ex:
            with lock:
                open(MF, 'a').write(json.dumps(dict(task=t['name'], failed=1, err=str(ex)[:200])) + '\n')
    n = [0]
    with ThreadPoolExecutor(NT) as ex:
        for _ in ex.map(wrap, tasks):
            n[0] += 1
            if n[0] % 200 == 0:
                print(n[0], time.strftime('%H:%M:%S'), flush=True)
    print('DONE', 'BUDGET-STOP' if stop[0] else '')
