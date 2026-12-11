import sys,pickle,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'/home/user/nba/src/nowcast')
import data, nowstate as N, labels, pandas as pd, numpy as np
FILLS=pickle.load(open(f"{data.CACHE}/hold_fills.pkl",'rb')); LAD=pickle.load(open(f"{data.CACHE}/hold_ladders.pkl",'rb'))
Ch,post,acc=pickle.load(open(f"{data.CACHE}/hold_cands.pkl",'rb')); EP=labels.espn_plays()
f=FILLS[('d1.0_pt30',50,True)]; out=[]
ts=lambda t: pd.to_datetime(t,unit='ms').strftime('%H:%M:%S.%f')[:-3]
def hand(r, tag):
    F=N.Feed(r.game); T=r.T; c=r.c
    cand=Ch[(Ch.game==r.game)&(Ch.c==c)].iloc[0]; pi=Ch.index[(Ch.game==r.game)&(Ch.c==c)][0]; pv=post[1.0][pi]
    names=['none','H1','H2','H3','A1','A2','A3']
    pl=EP[(EP.game==r.game)&(EP.wc.between(c-14000,c+3000))]
    sp=F.O[(F.O.src==1)&(F.O.recv>T)].head(1); es=F.e[F.e.recv>T].head(1)
    lad=LAD.get((r.tok,T+50))
    out.append(f"- **{tag}**: {r.game}, *{r.q}*, bought {'YES' if r.side==0 else 'NO'}. Book of the main total/spread/ML ladder first moved at {ts(c)} UTC (centre shift d_M={cand['dM0.0']:+.2f}, d_T={cand['dT0.0']:+.2f} pts; one second later d_M={cand['dM1.0']:+.2f}, d_T={cand['dT1.0']:+.2f}); decision at {ts(T)}, order at {ts(T+50)}. "
               f"Nowcast posterior {{{', '.join(f'{names[i]}: {pv[i]:.2f}' for i in range(7) if pv[i]>0.05)}}}. ESPN scoring play(s) with wallclock within the window: {[(ts(x.wc), f'{x.dh}-{x.da}', f'{int(x.hs)}-{int(x.as_)}') for x in pl.itertuples()] or 'none (false-positive candidate)'}. "
               f"Estimated score (feed + inferred) {r.est_H}-{r.est_A}, true score at T-2.5 s {r.true_H}-{r.true_A} (period {r.per}, {r.tleft:.0f} s left). Feed reports it later: next sports-WS message {[(ts(x.recv), f'{int(x.H)}-{int(x.A)}') for x in sp.itertuples()]}, next ESPN play received {[ts(x.recv) for x in es.itertuples()]}. "
               f"Model p={r.p:.3f}, limit {r.limit:.3f}; recorded ask ladder at order time (price, size) {lad[:4] if lad else lad}; filled {r.shares:.1f} sh, avg {r.avg:.3f}, fee ${r.fee:.2f}; settlement {'WON' if r.win==1 else 'LOST'}, P&L ${r.pnl:.2f}.")
key=Ch[['game','c','cls']].rename(columns={'cls':'ccls'}); m=f.merge(key,on=['game','c'],how='left')
a=m[(m.game=='nba-tor-mil-2026-12-10')&(m.mtype=='total')&(m.ccls!='none')&m.state_exact].head(1)
b=m[(m.game=='nba-por-dal-2026-12-10')&(m.pnl<0)].head(1)
c_=m[(m.game=='nba-den-gsw-2026-12-10')&(m.pnl<-45)].sort_values('pnl').head(1)
for r,t in ((a,'1. win, event detected, state exact'),(b,'2. loss, event detected but score mis-inferred'),(c_,'3. worst loss (false-positive candidate; spread blow-out lock)')):
    for x in r.itertuples(): hand(x,t)
open(f"{data.RES}/handchecks.md","w").write("# End-to-end hand-checks (HOLD, config d1.0_pt30, 50 ms)\n\n"+"\n\n".join(out)+"\n"); print("\n\n".join(out))
