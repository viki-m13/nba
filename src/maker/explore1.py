import json, numpy as np, collections
O="/home/user/nbadata/maker"; D="/home/user/nbadata/live"
games=json.load(open(f"{D}/tonight.json"))
tot=collections.Counter(); sz=[]; dup=collections.Counter()
for gi in range(13):
    z=np.load(f"{O}/game_{gi}.npz"); g=games[gi]
    mt=[m["market_type"] for m in g["markets"]]
    j=z["tr_j"]//2
    for k in j: tot[mt[k]]+=1
    h=z["tr_txh"]; u,c=np.unique(h,return_counts=True)
    dup.update(c.tolist())
    sz+=z["tr_sz"].tolist()
    if gi in (0,8):
        # for dup hashes show token pairs
        mul=u[c>1][:3]
        for hh in mul:
            idx=np.where(h==hh)[0]
            print(gi,[(int(z['tr_j'][i]),int(z['tr_side'][i]),int(z['tr_px'][i]),round(float(z['tr_sz'][i]),2),int(z['tr_t'][i]),int(z['tr_srv'][i])) for i in idx])
print(tot); print("dup hist",sorted(dup.items())[:8]); sz=np.array(sz); print("size pct",np.percentile(sz,[10,25,50,75,90,99]), sz.sum())
