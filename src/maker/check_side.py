import numpy as np, sys
O="/home/user/nbadata/maker"
for gi in (4,9):
    z=np.load(f"{O}/game_{gi}.npz"); tb=np.load(f"{O}/tob_{gi}.npz")
    res={0:[0,0,0,0],1:[0,0,0,0]}  # per side: [px>=ask,px<=bid, between, n]
    for i in range(len(z["tr_t"])):
        j=int(z["tr_j"][i])
        if j%2: continue
        m=(tb["j"]==j)&(tb["t"]<z["tr_t"][i]-0)
        idx=np.where(m)[0]
        if len(idx)==0: continue
        k=idx[-1]; bb=int(tb["bb"][k]); ba=int(tb["ba"][k]); p=int(z["tr_px"][i]); s=int(z["tr_side"][i])
        r=res[s]; r[3]+=1
        if p>=ba: r[0]+=1
        elif p<=bb: r[1]+=1
        else: r[2]+=1
    print(gi,"BUY(0): at/above ask, at/below bid, between, n",res[0]," SELL(1):",res[1])
