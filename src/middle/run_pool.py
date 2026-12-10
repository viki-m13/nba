"""Run every logged DEV config on every calendar month (walk-forward pool).  Variants: --tag base|d1|d5|slip05|slip1|slip2|excl  (stress on fixed config list given by --cfgs json)."""
import sys,os,json,pickle,time,gc; sys.path.insert(0,'/home/user/nba/src/middle')
import pandas as pd, numpy as np, load, sim, runner, budget
MONTHS=['2025-10','2025-11','2025-12','2026-01','2026-02','2026-03','2026-04','2026-05','2026-06','2026-10','2026-11','2026-12']
OUT='/home/user/nbadata/middle_cache/pool'; os.makedirs(OUT,exist_ok=True)
def month_range(m):
    t0=pd.Timestamp(m+'-01'); t1=t0+pd.offsets.MonthEnd(1); return str(t0.date()),str(t1.date())
def run_month(m, cfgs, tag, excl=False, seed=0):
    p=f'{OUT}/{tag}_{m}.pkl'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    d0,d1=month_range(m)
    mk,f=load.world('mo_'+m,d0,d1); G=sim.build(mk,f,excl)
    res=dict(days=sorted({g.date for g in G}),gids=[g.id for g in G],pk={})
    for n,c in cfgs.items(): res['pk'][n]=sim.run(G,c,seed)
    pickle.dump(res,open(p,'wb')); return res
if __name__=="__main__":
    tag=sys.argv[1]; cfgs=budget.all_configs()
    over=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
    excl=bool(over.pop('excl',False)); import sim as _s; _s.TTL=over.pop('ttl',10)
    names=over.pop('names',None)
    if names: cfgs={n:cfgs[n] for n in names}
    for n in cfgs: cfgs[n].update(over)
    for m in MONTHS:
        t=time.time(); r=run_month(m,cfgs,tag,excl); print(tag,m,len(r['gids']),'games',{n:len(v) for n,v in list(r['pk'].items())[:3]},round(time.time()-t,1),flush=True); gc.collect()
