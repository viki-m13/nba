#!/usr/bin/env python3
"""Fetch fills of every total / 1h_total market (Polymarket Data API v2, comma-separated `condition=` batches of <=10 markets of one game).
Per batch: taker_only=true (aggressor rows) and taker_only=false (taker + maker rows); maker rows = false minus true (multiset), tagged with taker wallet/direction
-> tape-fills schema (convert() copied unchanged from src/poly/fetch_fills.py).  Shards /home/user/nbadata/totals/shards/b<k>.parquet; resumable; 4 threads, global 0.12 s gap, backoff.
Markets fetched: Gamma volume > 0, plus all markets of game dates 2026-03-01..31 (Gamma reports volume 0 for many March-2026 markets that traded)."""
import glob, json, os, sys, threading, time
import numpy as np, pandas as pd, requests
from concurrent.futures import ThreadPoolExecutor
ROOT = '/home/user/nbadata/totals'; SH = f'{ROOT}/shards'; os.makedirs(SH, exist_ok=True)
H = {'User-Agent': 'research-client/1.0'}
URL = 'https://data-api.polymarket.com/v2/trades'
NT = int(os.environ.get('NT', 2)); BATCH = 10; MF = f'{ROOT}/manifest.jsonl'
lock = threading.Lock(); nxt = [0.0]; MINGAP = 0.12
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




def run_batch(k, ms):
    if os.path.exists(f'{SH}/b{k:05d}.parquet'): return
    cond2 = {c: (int(i), y) for c, i, y in zip(ms.condition_id, ms.market_id, ms.yes_token)}
    base = dict(condition=','.join(ms.condition_id))
    tk, p1 = pull(base, 'true')
    al, p2 = (pull(base, 'false') if tk is not None else (None, 0))
    rec = dict(batch=k, n_mkts=len(ms), pages=p1 + p2, t=int(time.time()))
    if tk is None or al is None: rec['failed'] = 1
    else:
        out, st = (None, dict(n_all=0)) if not al else convert(tk, al, cond2); rec.update(st); rec['failed'] = 0
        if out is not None and len(out):
            out.to_parquet(f'{SH}/b{k:05d}.parquet.tmp', index=False, compression='zstd', compression_level=9)
            os.replace(f'{SH}/b{k:05d}.parquet.tmp', f'{SH}/b{k:05d}.parquet')
        else:
            pd.DataFrame().to_parquet(f'{SH}/b{k:05d}.parquet')
    with lock: open(MF, 'a').write(json.dumps(rec) + '\n')


if __name__ == '__main__':
    m = pd.read_parquet(f'{ROOT}/markets_pre.parquet')
    need = m[(m.gamma_volume > 0) | m.game_date.between('2026-03-01', '2026-03-31')].sort_values(['game_date', 'event_id', 'market_id']).reset_index(drop=True)
    batches = []
    for _, g in need.groupby('event_id', sort=False):
        for i in range(0, len(g), BATCH): batches.append(g.iloc[i:i + BATCH])
    print(len(need), 'markets', len(batches), 'batches', flush=True)
    done = {json.loads(l)['batch'] for l in open(MF) if json.loads(l).get('failed', 1) == 0} if os.path.exists(MF) else set()
    todo = [(k, b) for k, b in enumerate(batches) if k not in done]
    print(len(todo), 'todo', flush=True)
    def wrap(a):
        try: run_batch(*a)
        except Exception as ex:
            with lock: open(MF, 'a').write(json.dumps(dict(batch=a[0], failed=1, err=str(ex)[:200])) + '\n')
    n = 0
    with ThreadPoolExecutor(NT) as ex:
        for _ in ex.map(wrap, todo):
            n += 1
            if n % 100 == 0: print(n, time.strftime('%H:%M:%S'), flush=True)
    print('DONE')
