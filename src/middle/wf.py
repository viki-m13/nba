import sys,os,json,pickle; sys.path.insert(0,'/home/user/nba/src/middle')
import pandas as pd, numpy as np, stats, budget
from run_pool import MONTHS, OUT
def load_pool(tag='base'):
    return {m: pickle.load(open(f'{OUT}/{tag}_{m}.pkl','rb')) for m in MONTHS}
def train_stats(pool, names, months):
    days=[d for m in months for d in pool[m]['days']]; gids=[g for m in months for g in pool[m]['gids']]
    res={}
    for n in names:
        pk=pd.concat([pool[m]['pk'][n] for m in months if len(pool[m]['pk'][n])], ignore_index=True) if any(len(pool[m]['pk'][n]) for m in months) else pd.DataFrame()
        res[n]=stats.summarize(pk,days,gids) if len(pk) else dict(n=0,sharpe=np.nan,pnl=0.0,c_per_dollar=np.nan)
    return res
def select(pool, names, min_n=30):
    """monthly expanding-window selection; returns {test_month: chosen name or None} (first test month 2025-11)"""
    ch={}
    for i,m in enumerate(MONTHS):
        if i==0: continue
        tr=MONTHS[:i]; st=train_stats(pool,names,tr)
        el={n:s for n,s in st.items() if s.get('n',0)>=min_n and s.get('pnl',0)>0 and s.get('sharpe')==s.get('sharpe')}
        ch[m]=max(el,key=lambda n:(el[n]['sharpe'],el[n].get('c_per_dollar',0))) if el else None
    return ch
def wf_packages(pool, ch, tagpool=None):
    pool2=tagpool or pool; out=[]; days=[]; gids=[]
    for m,n in ch.items():
        days+=pool2[m]['days']; gids+=pool2[m]['gids']
        if n is not None and len(pool2[m]['pk'][n]):
            x=pool2[m]['pk'][n].copy(); x['month']=m; x['cfg']=n; out.append(x)
    return (pd.concat(out,ignore_index=True) if out else pd.DataFrame()), days, gids
