#!/usr/bin/env python3
"""Fit win-prob model on seasons <= TRAIN_MAX (2025 == 2024-25) only; save params."""
import json, sys, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
sys.path.insert(0, "/home/user/nba/src/espn")
import wp
TRAIN_MAX = 2025
KN = np.log(np.array([1, 2.5, 6, 13, 28, 60, 120, 240, 480, 960, 1920, 2881.])).tolist()
P = dict(sig=0.28, tau=6.0, s0=13.0, deg=3, tshift=1.0, knots=KN, train_max_season=TRAIN_MAX)
s = pd.read_parquet("/home/user/nbadata/espn/corpus/states.parquet",
                    columns=["season", "t", "margin", "poss_home", "poss_pending", "ft_owed_home", "p0", "y"])
tr = s[s.season <= TRAIN_MAX]
assert tr.season.max() <= TRAIN_MAX
Pn = dict(P); Pn["knots"] = np.array(KN)
X = wp.design(tr.margin.values.astype(float), tr.t.values.astype(float), tr.p0.values.astype(float),
              tr.poss_home.values.astype(float), tr.ft_owed_home.values.astype(float), tr.poss_pending.values.astype(float), Pn)
m = LogisticRegression(C=1e3, max_iter=400, tol=1e-6).fit(X, tr.y.values)
P["coef"] = m.coef_[0].tolist(); P["n_train_states"] = int(len(tr))
json.dump(P, open("/home/user/nba/src/espn/params/wp_params.json", "w"))
print("saved", len(P["coef"]), "coefs; train states", len(tr))
