import json, numpy as np, collections, sys
sys.path.insert(0,"/home/user/nba/src/maker")
from book import tob_series
O="/home/user/nbadata/maker"; D="/home/user/nbadata/live"
games=json.load(open(f"{D}/tonight.json"))
import time
for gi in range(13):
    t0=time.time(); z=np.load(f"{O}/game_{gi}.npz"); nt=2*len(games[gi]["markets"])
    r=tob_series(z["t"],z["j"].astype(np.int32),z["kind"],z["side"],z["px"].astype(np.int32),z["sz"],nt)
    np.savez(f"{O}/tob_{gi}.npz",t=r[0],j=r[1],bb=r[2],ba=r[3],bs=r[4],as_=r[5])
    print(gi,len(r[0]),round(time.time()-t0,1),flush=True)
