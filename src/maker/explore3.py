import json, numpy as np, collections, sys, gzip
from scipy.special import ndtri
O="/home/user/nbadata/maker"; D="/home/user/nbadata/live"
games=json.load(open(f"{D}/tonight.json"))
def fam_of(m): 
    t=m["market_type"]; return {"moneyline":0,"spread":0,"total":1,"1h_moneyline":2,"1h_spread":2,"1h_total":3}[t]
def orient(g,m):
    t=m["market_type"]
    if t.endswith("total"): return 1
    s=1 if m["yes_team"]==g["home"] else -1
    return s  # both ML and spread: YES wins iff s*M > thr -> d=s
# espn windows
espn={}
import glob
for f in sorted(glob.glob(f"{D}/espn/espn_*.jsonl.gz")):
    for l in gzip.open(f,"rt"):
        try:d=json.loads(l)
        except: continue
        e=espn.setdefault(d["game"],[1<<62,0]); e[0]=min(e[0],d["wc"]); e[1]=max(e[1],d["wc"])
for gi in [4,8,10]:
    g=games[gi]; z=np.load(f"{O}/tob_{gi}.npz"); mk=g["markets"]; n=len(mk)
    t0=int(z["t"][0]); T1=int(z["t"][-1]); e=espn.get(g["slug"])
    print(g["slug"],"rec span min",(T1-t0)/6e4,"espn play span (h)",None if not e else ((e[1]-e[0])/3.6e6, (e[0]-t0)/6e4,(e[1]-t0)/6e4))
    # grid
    step=250; grid=np.arange(t0,T1,step); G=len(grid)
    M=np.full((n,G),np.nan,np.float32)
    for k in range(n):
        s=(z["j"]==2*k)
        tt=z["t"][s]; bb=z["bb"][s].astype(float); ba=z["ba"][s].astype(float)
        ok=(bb>=0)&(ba<=1000)&((ba-bb)<=60)
        mid=np.where(ok,(bb+ba)/2000,np.nan)
        idx=np.searchsorted(tt,grid,side="right")-1
        v=np.where(idx>=0,mid[np.clip(idx,0,None)],np.nan); M[k]=v
    # spreads
    sp=[]
    for k in range(n):
        s=(z["j"]==2*k); bb=z["bb"][s]; ba=z["ba"][s]; ok=(bb>=0)&(ba<=1000)
        sp.append(np.median((ba-bb)[ok])/1000 if ok.any() else np.nan)
    tickc=collections.Counter()
    # per family spread medians
    for f in range(4):
        ks=[k for k in range(n) if fam_of(mk[k])==f]
        print(" fam",f,"n",len(ks),"median spread by tick",np.nanmedian([sp[k] for k in ks]), "med valid-mid frac",np.nanmedian([np.isfinite(M[k]).mean() for k in ks]))
    # lead-lag per family
    for f in (0,1):
        ks=[k for k in range(n) if fam_of(mk[k])==f]
        Zs=[]; ds=[]
        for k in ks:
            m=M[k]; zz=ndtri(np.clip(m,0.02,0.98)); Zs.append(zz); ds.append(orient(g,mk[k]))
        Z=np.array(Zs)*np.array(ds)[:,None]  # oriented: increases with home margin/total
        dZ=np.diff(Z,axis=1)  # may have nan
        res=[]
        for a,k in enumerate(ks):
            others=[b for b in range(len(ks)) if b!=a]
            cons=np.nansum(dZ[others],axis=0)
            x=np.nan_to_num(dZ[a]); y=np.nan_to_num(cons)
            # smooth 1s
            best=None
            lags=range(-20,41)
            cs=[]
            for L in lags:
                if L>=0: c=np.dot(x[:len(x)-L],y[L:]) 
                else: c=np.dot(x[-L:],y[:len(y)+L])
                cs.append(c)
            cs=np.array(cs); 
            # x leads y if corr peak at positive L (x at t correlates with y at t+L)
            res.append((lags[int(np.argmax(cs))]*0.25, float(cs.max()/(np.sqrt((x*x).sum()*(y*y).sum())+1e-9)), k))
        res.sort()
        print(" fam",f,"top leaders (lag s: x leads consensus by this; corr; market; type line prob)")
        for lag,c,k in res[::-1][:5]:
            mm=mk[k]; print("   lead",lag,round(c,2),mm["market_type"],mm["line"],"midmed",np.nanmedian(M[k]),"ntr",0)
        print("   median lag all", np.median([r[0] for r in res]), "ML lag", [r[0] for r in res if mk[r[2]]["market_type"]=="moneyline"])
