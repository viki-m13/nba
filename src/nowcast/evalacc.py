import sys, warnings; warnings.filterwarnings("ignore"); sys.path.insert(0,'/home/user/nba/src/nowcast')
import data, infer, labels, numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
EP=labels.espn_plays()
C=pd.concat([infer.cand_table(s) for s in data.DEV],ignore_index=True); C=infer.label_cands(C,EP)
pos=(C.cls!='none'); tp=C.cls.str[1].apply(lambda s:int(s) if s.isdigit() else 0).clip(0,3)
for dl in infer.DELAYS:
    pred=pd.DataFrame(index=C.index,columns=['p_score','team','pts','conf','p_team','p_pts'],dtype=object)
    for g in data.DEV:
        tr=C[C.game!=g]; te=C[C.game==g]; pred.loc[te.index]=infer.Nowcaster(dl).fit(tr).predict(te)
    ps=pred.p_score.astype(float).values
    print('delay',dl,'AUC',round(roc_auc_score(pos,ps),3),'team acc',round((pred.team[pos]==C.cls[pos].str[0]).mean(),3),'pts acc',round((pred.pts[pos]==tp[pos]).mean(),3))
    ok=(pred.team==C.cls.str[0])&(pred.pts==tp)&pos
    for th in (0.2,0.3,0.5):
        sel=pred.conf.astype(float)>=th; print('  conf>=',th,'n',int(sel.sum()),'correct',int((ok&sel).sum()),'prec',round(float((ok&sel).sum()/max(sel.sum(),1)),2))
