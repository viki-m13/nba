"""Anchored-ladder maker simulator (paper). numba kernel + python driver. See results/maker/SPEC_P1.md."""
import numpy as np, numba as nb, json, math
from scipy.special import ndtri
O = "/home/user/nbadata/maker"; D = "/home/user/nbadata/live"
NONE_ASK = 2000
PROBIT = np.array([ndtri(min(max(i / 2000.0, 0.02), 0.98)) for i in range(2001)])

# parameter vector indices
(P_L, P_MARGIN, P_PLACE, P_EMAX, P_SIZE, P_HALF, P_WMAX, P_DELAY, P_NOANC, P_CAPF, P_CAPCOST, P_CLO, P_CHI, P_STARTQ, P_RANDON, P_T0) = range(16)

@nb.njit(cache=True)
def Phi(x):
    return 0.5 * (1.0 + math.erf(x / 1.4142135623730951))

@nb.njit(cache=True)
def simulate(t, j, kind, side, px, sz, nm, fam, dd, tick, P, probit, rand_mask, FL):
    nt = 2 * nm
    L = int(P[P_L]); margin_u = P[P_MARGIN] * 1000.0; placement = int(P[P_PLACE]); Emax = P[P_EMAX]; osize = P[P_SIZE]
    half = P[P_HALF] * 1000.0; wmax = int(round(P[P_WMAX] * 1000)); delay = int(P[P_DELAY]); noanc = P[P_NOANC] > 0.5
    capf = P[P_CAPF]; capcost = P[P_CAPCOST]; clo = P[P_CLO]; chi = P[P_CHI]; startq = int(P[P_STARTQ]); randon = P[P_RANDON] > 0.5; T0 = int(P[P_T0])
    bsz = np.zeros((nt, 1001), np.float32); asz = np.zeros((nt, 1001), np.float32)
    bb = np.full(nt, -1, np.int32); ba = np.full(nt, NONE_ASK, np.int32)
    # market state
    midok = np.zeros(nm, np.bool_); zlast = np.zeros(nm); pi = np.zeros(nm); pit = np.zeros(nm, np.int64)
    # anchors
    anc = np.full(4, -1, np.int32); anc_z = np.zeros(4); anc_ok = np.zeros(4, np.bool_); anc_chk = np.full(4, -(1 << 60), np.int64)
    anc_mid = np.full(4, 0.5)
    # orders
    ord_p = np.zeros(nt, np.int32); ord_rem = np.zeros(nt); ord_ahead = np.zeros(nt); ord_t = np.zeros(nt, np.int64); ord_ahead0 = np.zeros(nt)
    ip = np.zeros(nt, np.int32)
    sh = np.zeros(nt); gcost = 0.0
    # queues
    QC = 1 << 22; q_t = np.zeros(QC, np.int64); q_ty = np.zeros(QC, np.int8); q_j = np.zeros(QC, np.int32); q_p = np.zeros(QC, np.int32)
    qh = 0; qt = 0
    IC = 1 << 20; i_t = np.zeros(IC, np.int64); i_f = np.zeros(IC, np.int8); i_v = np.zeros(IC); ih = 0; itl = 0
    dirty = np.zeros(nm, np.bool_); dl = np.zeros(nm, np.int32); nd = 0
    famdirty = np.zeros(4, np.bool_)
    stats = np.zeros(8)  # placed, cancelled, rejected, fills, prints_seen, replaced
    nf = 0
    n = len(t); i = 0
    pcache_ok = False
    while i < n:
        tc = t[i]
        # ---- apply pending actions with eff < tc
        while qh < qt and q_t[qh % QC] < tc:
            e = qh % QC; qh += 1; ty = q_ty[e]; jj = q_j[e]
            if ty == 2:  # cancel
                if ord_p[jj] > 0:
                    ord_p[jj] = 0; ord_rem[jj] = 0.0; stats[1] += 1
            else:  # place
                pp = q_p[e]
                if ord_p[jj] > 0:
                    ord_p[jj] = 0
                if pp >= ba[jj] or pp <= 0 or pp > 999:
                    stats[2] += 1
                    if ip[jj] == pp: ip[jj] = 0
                    kk = jj >> 1
                    if not dirty[kk]:
                        dirty[kk] = True; dl[nd] = kk; nd += 1
                else:
                    ord_p[jj] = pp; ord_rem[jj] = osize; ord_t[jj] = q_t[e]; stats[0] += 1
                    if pp > bb[jj]: ord_ahead[jj] = 0.0
                    else: ord_ahead[jj] = bsz[jj, pp]
                    ord_ahead0[jj] = ord_ahead[jj]
        # ---- delayed anchor increments due
        while ih < itl and i_t[ih % IC] <= tc:
            e = ih % IC; ih += 1; f = i_f[e]; dz = i_v[e]
            for k in range(nm):
                if fam[k] == f and k != anc[f] and midok[k]:
                    cur = pi[k] * math.exp(-0.6931471805599453 * (tc - pit[k]) / half)
                    pi[k] = cur + dd[k] * dz
                    pit[k] = tc
            famdirty[f] = True
        # ---- process all events at tc
        while i < n and t[i] == tc:
            kd = kind[i]; k = j[i]
            if kd == 2:
                stats[4] += 1
                # canonical YES frame
                ts = side[i]; p = px[i]; z = sz[i]
                mk = k >> 1
                if (k & 1) == 0:
                    dy = ts; py = p
                else:
                    dy = 1 - ts; py = 1000 - p
                if dy == 1: jj = 2 * mk; peq = py
                else: jj = 2 * mk + 1; peq = 1000 - py
                if ord_p[jj] > 0 and ord_p[jj] >= peq:
                    fillq = 0.0
                    if ord_p[jj] == peq:
                        if z <= ord_ahead[jj]:
                            ord_ahead[jj] -= z
                        else:
                            ex = z - ord_ahead[jj]; ord_ahead[jj] = 0.0; fillq = ex
                    else:
                        fillq = z
                    fq = min(ord_rem[jj], capf * fillq)
                    if fq > 1e-9:
                        if nf < FL.shape[0]:
                            FL[nf, 0] = tc; FL[nf, 1] = jj; FL[nf, 2] = ord_p[jj]; FL[nf, 3] = fq; FL[nf, 4] = ord_ahead0[jj]
                            FL[nf, 5] = ord_t[jj]; FL[nf, 6] = 1.0 if ord_p[jj] > peq else 0.0; FL[nf, 7] = z; FL[nf, 8] = peq; FL[nf, 9] = ord_ahead[jj]
                            nf += 1
                        ord_rem[jj] -= fq; sh[jj] += fq; gcost += fq * ord_p[jj] / 1000.0; stats[3] += 1
                        if ord_rem[jj] <= 1e-9:
                            if ip[jj] == ord_p[jj]: ip[jj] = 0
                            ord_p[jj] = 0; ord_rem[jj] = 0.0
                        if not dirty[mk]:
                            dirty[mk] = True; dl[nd] = mk; nd += 1
            else:
                if kd == 1:
                    bsz[k, :] = 0; asz[k, :] = 0; bb[k] = -1; ba[k] = NONE_ASK
                else:
                    p = px[i]
                    if p >= 0 and p <= 1000:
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
                mk = k >> 1
                if not dirty[mk]:
                    dirty[mk] = True; dl[nd] = mk; nd += 1
            i += 1
        # ---- batch evaluation at tc
        # (A) anchor re-designation
        for f in range(4):
            if tc - anc_chk[f] >= 30000 and tc >= startq - 60000:
                anc_chk[f] = tc
                best = -1; bd = 9.0
                for k in range(nm):
                    if fam[k] != f: continue
                    b0 = bb[2 * k]; a0 = ba[2 * k]
                    if b0 >= 0 and a0 <= 1000 and a0 - b0 <= 30:
                        dist = abs((a0 + b0) / 2000.0 - 0.5)
                        if dist < bd: bd = dist; best = k
                if best >= 0:
                    sw = False
                    if anc[f] < 0: sw = True
                    else:
                        ca = anc[f]; b0 = bb[2 * ca]; a0 = ba[2 * ca]
                        if not (b0 >= 0 and a0 <= 1000 and a0 - b0 <= 30): sw = True
                        elif bd < abs((a0 + b0) / 2000.0 - 0.5) - 0.05: sw = True
                    if sw and best != anc[f]:
                        if anc[f] >= 0 and not dirty[anc[f]]:
                            dirty[anc[f]] = True; dl[nd] = anc[f]; nd += 1
                        anc[f] = best; anc_ok[f] = False
                        pi[best] = 0.0; pit[best] = tc
                        famdirty[f] = True
        # (B) anchor mid changes -> increments
        for f in range(4):
            a = anc[f]
            if a < 0: continue
            b0 = bb[2 * a]; a0 = ba[2 * a]
            if b0 >= 0 and a0 <= 1000 and a0 - b0 <= wmax:
                zn = probit[b0 + a0]; anc_mid[f] = (b0 + a0) / 2000.0
                if anc_ok[f] and zn != anc_z[f] and not noanc:
                    dz = dd[a] * (zn - anc_z[f])
                    if itl - ih < IC - 2:
                        i_t[itl % IC] = tc + delay; i_f[itl % IC] = f; i_v[itl % IC] = dz; itl += 1
                anc_z[f] = zn; anc_ok[f] = True
                if not dirty[a]:
                    dirty[a] = True; dl[nd] = a; nd += 1
        # (C) apply due increments again (delay 0 case)
        while ih < itl and i_t[ih % IC] <= tc:
            e = ih % IC; ih += 1; f = i_f[e]; dz = i_v[e]
            for k in range(nm):
                if fam[k] == f and k != anc[f] and midok[k]:
                    cur = pi[k] * math.exp(-0.6931471805599453 * (tc - pit[k]) / half)
                    pi[k] = cur + dd[k] * dz
                    pit[k] = tc
            famdirty[f] = True
        # (D) rung own-mid catch-up
        for di in range(nd):
            k = dl[di]
            b0 = bb[2 * k]; a0 = ba[2 * k]
            if b0 >= 0 and a0 <= 1000 and a0 - b0 <= wmax:
                zn = probit[b0 + a0]
                if midok[k]:
                    dz = zn - zlast[k]
                    if dz != 0.0 and k != anc[fam[k]]:
                        cur = pi[k] * math.exp(-0.6931471805599453 * (tc - pit[k]) / half)
                        pi[k] = cur - dz; pit[k] = tc
                else:
                    pi[k] = 0.0; pit[k] = tc
                zlast[k] = zn; midok[k] = True
            else:
                midok[k] = False
        # family dirty -> mark all members
        for f in range(4):
            if famdirty[f]:
                famdirty[f] = False
                for k in range(nm):
                    if fam[k] == f and not dirty[k]:
                        dirty[k] = True; dl[nd] = k; nd += 1
        # (E) evaluate dirty markets
        inwin = tc >= startq
        if randon:
            bi = (tc - T0) // 60000
            inwin = inwin and bi >= 0 and bi < rand_mask.shape[0] and rand_mask[bi] > 0
        for di in range(nd):
            k = dl[di]; dirty[k] = False
            f = fam[k]
            okq = inwin and midok[k] and k != anc[f] and anc[f] >= 0 and anc_ok[f] and anc_mid[f] >= 0.02 and anc_mid[f] <= 0.98 and gcost < capcost
            if okq:
                cur = pi[k] * math.exp(-0.6931471805599453 * (tc - pit[k]) / half)
                fairY = Phi(zlast[k] + cur)
            for s in range(2):
                jj = 2 * k + s
                want = 0; fl_u = 0
                if okq:
                    fairT = fairY if s == 0 else 1.0 - fairY
                    if fairT >= clo and fairT <= chi and bb[jj] >= 0 and ba[jj] <= 1000:
                        tk = tick[k]
                        lim = int(math.floor((fairT * 1000.0 - margin_u) + 1e-9)); lim -= lim % tk
                        fl_u = int(math.floor(fairT * 1000.0 + 1e-9)); fl_u -= fl_u % tk
                        bestb = bb[jj]
                        if lim >= bestb and bestb >= 1:
                            if placement == 0: pp = bestb
                            else:
                                pp = min(bestb + tk, lim, ba[jj] - tk)
                                if pp > bestb: pp -= pp % tk
                                if pp < bestb: pp = bestb
                            if pp < ba[jj] and pp <= 990:
                                # exposure
                                e_dir = sh[jj] - sh[jj ^ 1]
                                if e_dir + osize <= Emax: want = pp
                cur_ip = ip[jj]
                if want == 0:
                    if cur_ip > 0:
                        if qt - qh < QC - 4:
                            q_t[qt % QC] = tc + L; q_ty[qt % QC] = 2; q_j[qt % QC] = jj; q_p[qt % QC] = 0; qt += 1
                        ip[jj] = 0
                else:
                    if cur_ip == 0:
                        if qt - qh < QC - 4:
                            q_t[qt % QC] = tc + L; q_ty[qt % QC] = 1; q_j[qt % QC] = jj; q_p[qt % QC] = want; qt += 1
                        ip[jj] = want
                    elif cur_ip > fl_u or want > cur_ip:
                        if qt - qh < QC - 8:
                            q_t[qt % QC] = tc + L; q_ty[qt % QC] = 2; q_j[qt % QC] = jj; q_p[qt % QC] = 0; qt += 1
                            q_t[qt % QC] = tc + L; q_ty[qt % QC] = 1; q_j[qt % QC] = jj; q_p[qt % QC] = want; qt += 1
                        ip[jj] = want; stats[5] += 1
        nd = 0
    return nf, stats, sh

def load_meta():
    games = json.load(open(f"{D}/tonight.json")); res = json.load(open(f"{D}/resolution.json"))["markets"]
    return games, res

FAM = {"moneyline": 0, "spread": 0, "total": 1, "1h_moneyline": 2, "1h_spread": 2, "1h_total": 3}
def game_static(g, res):
    mk = g["markets"]; nm = len(mk)
    fam = np.array([FAM[m["market_type"]] for m in mk], np.int8)
    dd = np.array([1.0 if m["market_type"].endswith("total") else (1.0 if m["yes_team"] == g["home"] else -1.0) for m in mk])
    tick = np.array([int(round(m["tick"] * 1000)) for m in mk], np.int32)
    yf = np.array([res[str(m["market_id"])]["yes_final"] for m in mk], float)
    return nm, fam, dd, tick, yf

def load_game(gi):
    z = np.load(f"{O}/game_{gi}.npz")
    nb_ = len(z["t"]); nt = len(z["tr_t"])
    t = np.concatenate([z["tr_t"], z["t"]]); key = np.concatenate([np.zeros(nt, np.int8), np.ones(nb_, np.int8)])
    o = np.lexsort((key, t))  # time, then trades first
    j = np.concatenate([z["tr_j"], z["j"]])[o].astype(np.int32)
    kind = np.concatenate([np.full(nt, 2, np.int8), z["kind"]])[o]
    side = np.concatenate([z["tr_side"], z["side"]])[o]
    px = np.concatenate([z["tr_px"], z["px"]])[o].astype(np.int32)
    sz = np.concatenate([z["tr_sz"], z["sz"].astype(float)])[o]
    return t[o], j, kind, side, px, sz

def default_params(**kw):
    P = np.zeros(16)
    P[P_L] = 50; P[P_MARGIN] = 0.01; P[P_PLACE] = 1; P[P_EMAX] = 40; P[P_SIZE] = 10; P[P_HALF] = 30; P[P_WMAX] = 0.06; P[P_DELAY] = 0; P[P_NOANC] = 0
    P[P_CAPF] = 0.5; P[P_CAPCOST] = 400; P[P_CLO] = 0.10; P[P_CHI] = 0.90; P[P_RANDON] = 0
    for k, v in kw.items(): P[globals()["P_" + k]] = v
    return P
