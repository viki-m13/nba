import numpy as np, pandas as pd
O="/home/user/nbadata/maker"
_tob={}
def mid_fn(gi):
    if gi in _tob: return _tob[gi]
    z=np.load(f"{O}/tob_{gi}.npz"); out={}
    ok=(z["bb"]>=0)&(z["ba"]<=1000)&((z["ba"].astype(int)-z["bb"])<=100)
    for j in np.unique(z["j"]):
        m=(z["j"]==j)&ok; out[int(j)]=(z["t"][m], ((z["bb"][m].astype(float)+z["ba"][m])/2000.0))
    _tob[gi]=out; return out
def add_markouts(F, horizons=(0,1000,10000,60000)):
    F=F.copy()
    for h in horizons: F[f"mo{h//1000}s"]=np.nan
    for gi,g in F.groupby("game"):
        md=mid_fn(gi)
        for idx,r in g.iterrows():
            jy=int(r.j)//2*2; tt,mm=md.get(jy,(None,None))
            if tt is None: continue
            for h in horizons:
                k=np.searchsorted(tt, r.t+h, side="right")-1
                if k<0: continue
                midy=mm[k]; midT=midy if int(r.j)%2==0 else 1-midy
                F.loc[idx,f"mo{h//1000}s"]=midT-r.price
    return F
