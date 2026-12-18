"""Stacked probability: logit q = a + b*logit(price) + sum_j c_j*(logit(q_j) - logit(price)); fit by ridge logistic regression on DEV(+VAL).  Frozen code."""
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression

VARIANTS = {'S0': [], 'S1': ['q_model'], 'S2': ['q_ladder'], 'S3': ['q_dk'], 'S4': ['q_model', 'q_ladder'], 'S5': ['q_dk', 'q_ladder']}
EPS = 1e-3


def lg(p):
    p = np.clip(p, EPS, 1 - EPS); return np.log(p / (1 - p))


def design(d, feats):
    zp = lg(d.price.values)
    return np.c_[zp] if not feats else np.c_[zp, *[np.clip(lg(d[f].values) - zp, -3, 3) for f in feats]]


def fit(d, variant, C=1.0):
    feats = VARIANTS[variant]; d = d.dropna(subset=feats + ['price', 'yes_final'])
    X = design(d, feats); y = d.yes_final.values.astype(int)
    m = LogisticRegression(C=C, max_iter=500).fit(X, y)
    # penalise toward identity: refit on offset trick -> use residual regression instead
    return dict(variant=variant, feats=feats, coef=m.coef_[0].tolist(), icpt=float(m.intercept_[0]), n=len(d))


def fit_offset(d, variant, C=0.5):
    """ridge logistic regression of y on [dz, deltas] with zp coefficient pulled to 1 (offset=zp) -> shrinks toward q=price."""
    feats = VARIANTS[variant]; d = d.dropna(subset=feats + ['price', 'yes_final'])
    zp = lg(d.price.values); y = d.yes_final.values.astype(int)
    X = np.c_[np.ones(len(d)), zp, *[np.clip(lg(d[f].values) - zp, -3, 3) for f in feats]]
    w = np.zeros(X.shape[1]); lam = 1.0 / C
    for _ in range(50):          # Newton on offset logistic with ridge toward (0,0,0..) on [icpt, zp-1, deltas]
        eta = zp + X @ w; p = 1 / (1 + np.exp(-eta)); W = p * (1 - p)
        g = X.T @ (p - y) + lam * np.r_[0.0, *([1.0] * (X.shape[1] - 1))] * w
        # note: w[1] is deviation of zp coefficient from 1 (offset already has coefficient 1)
        H = (X * W[:, None]).T @ X + lam * np.diag(np.r_[0.0, *([1.0] * (X.shape[1] - 1))]) + 1e-6 * np.eye(X.shape[1])
        step = np.linalg.solve(H, g); w -= step
        if np.abs(step).max() < 1e-8: break
    return dict(variant=variant, feats=feats, w=w.tolist(), n=len(d))


def predict(model, d):
    feats = model['feats']; zp = lg(d.price.values)
    X = np.c_[np.ones(len(d)), zp, *[np.clip(lg(d[f].values) - zp, -3, 3) for f in feats]]
    eta = zp + X @ np.array(model['w'])
    q = 1 / (1 + np.exp(-eta))
    ok = d[feats + ['price']].notna().all(axis=1).values if feats else d.price.notna().values
    return np.where(ok, q, np.nan)
