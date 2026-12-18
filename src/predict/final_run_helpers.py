"""helpers shared by capacity.py (copy of the frozen selection logic; no new configs)."""
import glob, json
import numpy as np, pandas as pd
import common as C, stack as ST, sim as S
R = C.R; GATE = json.load(open('/home/user/nba/src/predict/gate.json'))
def load_ix(grp):
    tr = C.load_trades(grp) if grp != 'total' else pd.read_parquet('/home/user/nbadata/totals/fills.parquet'); return S.TradeIndex(tr)
def panel(kind):
    p = pd.read_parquet(f'{R}/panel_{kind}.parquet'); return p[p.price.between(0.05, 0.95)]
