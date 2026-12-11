"""numba order-book reconstruction from level-set events."""
import numpy as np, numba as nb
NONE_ASK = 2000

@nb.njit(cache=True)
def tob_series(t, j, kind, side, px, sz, nt):
    bsz = np.zeros((nt, 1001), np.float32); asz = np.zeros((nt, 1001), np.float32)
    bb = np.full(nt, -1, np.int32); ba = np.full(nt, NONE_ASK, np.int32)
    n = len(t); ot = np.empty(n, np.int64); oj = np.empty(n, np.int16); obb = np.empty(n, np.int16); oba = np.empty(n, np.int16)
    obs = np.empty(n, np.float32); oas = np.empty(n, np.float32); m = 0
    for i in range(n):
        k = j[i]
        if kind[i] == 1:
            bsz[k, :] = 0; asz[k, :] = 0; bb[k] = -1; ba[k] = NONE_ASK
        else:
            p = px[i]
            if p < 0 or p > 1000: continue
            if side[i] == 0:
                bsz[k, p] = sz[i]
                if sz[i] > 0:
                    if p > bb[k]: bb[k] = p
                elif p == bb[k]:
                    q = p - 1
                    while q >= 0 and bsz[k, q] <= 0: q -= 1
                    bb[k] = q
            else:
                asz[k, p] = sz[i]
                if sz[i] > 0:
                    if p < ba[k]: ba[k] = p
                elif p == ba[k]:
                    q = p + 1
                    while q <= 1000 and asz[k, q] <= 0: q += 1
                    ba[k] = q if q <= 1000 else NONE_ASK
        if (k & 1) == 0:
            if m > 0 and oj[m - 1] == k and obb[m - 1] == bb[k] and oba[m - 1] == ba[k]: continue
            ot[m] = t[i]; oj[m] = k; obb[m] = bb[k]; oba[m] = ba[k]
            obs[m] = bsz[k, bb[k]] if bb[k] >= 0 else 0; oas[m] = asz[k, ba[k]] if ba[k] <= 1000 else 0; m += 1
    return ot[:m], oj[:m], obb[:m], oba[:m], obs[:m], oas[:m]
