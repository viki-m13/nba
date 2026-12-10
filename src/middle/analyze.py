import sys,os,json,pickle; sys.path.insert(0,'/home/user/nba/src/middle')
import pandas as pd, numpy as np, wf, stats, budget, comp, load
from run_pool import MONTHS, OUT
RES='/home/user/nba/results/middle'
ch=json.load(open(f'{RES}/wf_choices.json')); picks=json.load(open(f'{RES}/val_picks.json')); names=json.load(open(f'{RES}/stress_names.json'))
cf=budget.all_configs()
TEST=MONTHS[1:]; DEVM=['2025-11','2025-12']; VALM=['2026-01','2026-02']; FRESH=[m for m in TEST if m not in DEVM+VALM]
def pool(tag): return wf.load_pool(tag) if tag=='base' else {m:pickle.load(open(f'{OUT}/{tag}_{m}.pkl','rb')) for m in MONTHS}
def sub(pl, months, names_or_choice):
    """packages for months; names_or_choice: str cfg name or dict month->cfg"""
    xs=[];days=[];gids=[]
    for m in months:
        days+=pl[m]['days']; gids+=pl[m]['gids']
        n=names_or_choice if isinstance(names_or_choice,str) else names_or_choice.get(m)
        if n and len(pl[m]['pk'][n]): xs.append(pl[m]['pk'][n].assign(month=m,cfg=n))
    return (pd.concat(xs,ignore_index=True) if xs else pd.DataFrame()), days, gids
def S(pk,days,gids): return stats.summarize(pk,days,gids)
if __name__=="__main__":
    out={}
    base=pool('base')
    # 1) walk-forward + subperiods
    for lab,ms in [('ALL',TEST),('DEVm',DEVM),('VALm',VALM),('FRESH',FRESH),('FRESH_2026-03..06',[m for m in FRESH if m<'2026-07']),('FRESH_2026-10..12',[m for m in FRESH if m>'2026-07'])]:
        pk,d,g=sub(base,ms,ch); out[f'WF|{lab}']=S(pk,d,g)
    # 2) fixed configs: DEV (months 10-12 of 2025), VAL months, all test
    for n in names:
        for lab,ms in [('DEV',['2025-10','2025-11','2025-12']),('VAL',VALM),('FRESH',FRESH),('ALL',TEST)]:
            pk,d,g=sub(base,ms,n); out[f'FIX|{n}|{lab}']=S(pk,d,g)
    # 3) stress on the WF sequence + picks on VAL
    for tag in ['base','d1','d5','s05','s10','s20','excl','p_rand','p_leg1','p_xgame','ttl60']:
        if not os.path.exists(f'{OUT}/{tag}_2026-12.pkl'): print('missing',tag); continue
        pl=pool(tag)
        for lab,ms in [('ALL',TEST),('FRESH',FRESH),('VALm',VALM)]:
            pk,d,g=sub(pl,ms,ch); out[f'STR|{tag}|WF|{lab}']=S(pk,d,g)
        for n in picks:
            for lab,ms in [('DEV',['2025-10','2025-11','2025-12']),('VAL',VALM)]:
                pk,d,g=sub(pl,ms,n); out[f'STR|{tag}|{n}|{lab}']=S(pk,d,g)
    json.dump(out,open(f'{RES}/all_stats.json','w'),default=float,indent=0)
    print('ok',len(out))
