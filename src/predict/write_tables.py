#!/usr/bin/env python3
"""Make markdown tables for REPORT.md from result CSVs."""
import pandas as pd, numpy as np
O = '/home/user/nba/results/predict'
sk = pd.concat([pd.read_csv(f'{O}/forecast_skill.csv'), pd.read_csv(f'{O}/forecast_skill_ideas.csv')])
def f(x, d=4): return '' if pd.isna(x) else f'{x:+.{d}f}'
L = ['| type | time | source | period | n | game-clusters | LL market | LL source | gain (mkt-src) [95% CI] | P(gain<=0) |', '|---|---|---|---|---|---|---|---|---|---|']
for r in sk[(sk.dec.isin(['T30m', 'T24h', 'run'])) & sk.src.isin(['q_model', 'q_dk', 'q_stack', 'q_prior', 'q_wp_model'])].sort_values(['kind', 'dec', 'src', 'period']).itertuples():
    if r.kind in ('props',) and r.dec == 'T24h': continue
    L.append(f'| {r.kind} | {r.dec} | {r.src} | {r.period} | {r.n} | {r.games} | {r.ll_mkt:.4f} | {r.ll_src:.4f} | {f(r.gain)} [{f(r.lo)}, {f(r.hi)}] | {r.p_le0:.3f} |')
open(f'{O}/table_forecast_skill.md', 'w').write('\n'.join(L))
S = pd.read_csv(f'{O}/per_period_table.csv'); PL = pd.read_csv(f'{O}/pooled_bootstrap.csv')
sm = pd.concat([pd.read_csv(f'{O}/trading_summary_core.csv'), pd.read_csv(f'{O}/trading_summary_ideas.csv')])
gated = set(sm[sm.get('gated', True).fillna(True).astype(bool)].apply(lambda r: f'{r.kind}|{r.dec}|{r["mode"]}', axis=1))
def tab(keys, title):
    L = [f'**{title}**', '', '| strategy (type / time / mode) | period | trades | win % | ROI per $ staked | c/share | Sharpe | return on $10k | max DD | worst fresh month | trades/day |', '|---|---|---|---|---|---|---|---|---|---|---|']
    for k in keys:
        for per in ['VAL', 'TEST', 'NEW']:
            r = S[(S.key == k) & (S.series == 'strategy') & (S.period == per)]
            if not len(r): continue
            r = r.iloc[0]; L.append(f'| {k.replace("|", " / ")} | {per} | {int(r.n)} | {100*r.win:.1f} | {100*r.roi_per_dollar:+.1f}% | {r.cents_per_share:+.1f} | {r.sharpe:+.2f} | {100*r.ret_on_10k:+.1f}% | {100*r.max_dd:.1f}% | {100*r.worst_month:+.1f}% | {r.trades_per_day:.1f} |')
    return '\n'.join(L)
g1 = ['spreads|T2h|taker', 'spreads|T2h|maker', 'spreads|T30m|taker', 'spreads|T30m|maker']
open(f'{O}/table_gated.md', 'w').write(tab(g1, 'DEV-gated strategies (spreads: T-2h stack S0, T-30m stack S3)'))
g2 = ['ingame_wp|run|taker', 'ingame_momentum|run|taker', 'props|T2h|taker', 'props|T2h|maker', 'props|T30m|taker', 'props|T30m|maker']
open(f'{O}/table_ideas.md', 'w').write(tab(g2, 'Other pre-specified ideas (not DEV-gateable: in-game rules, props)'))
g3 = [k for k in sorted(PL.key) if k.split('|')[0] in ('moneyline', 'total')]
open(f'{O}/table_ungated.md', 'w').write(tab(g3, 'Report-only (failed the DEV forecast gate; ratings stack S1 shown for information)'))
pl = PL.copy(); pl['gated'] = pl.key.isin(gated)
L = ['| strategy | gated | VAL+TEST trades | mean P&L/trade | 95% CI | P(mean<=0) | ROI VAL | ROI TEST | deflated Sharpe prob | null ROI: random side | favourite | market price | shuffled |', '|---|---|---|---|---|---|---|---|---|---|---|---|---|']
for r in pl.itertuples():
    nz = lambda x: '' if pd.isna(x) else f'{100*x:+.1f}%'
    L.append(f'| {r.key.replace("|", " / ")} | {"yes" if r.gated else "no"} | {r.n} | ${r.mean_pnl_per_trade:+.2f} | [${r.ci_lo:+.2f}, ${r.ci_hi:+.2f}] | {r.p_mean_le0:.3f} | {nz(r.roi_val)} | {nz(r.roi_test)} | {r.dsr:.3f} | {nz(r.roi_null_randside)} | {nz(r.roi_null_fav)} | {nz(r.roi_null_marketprice)} | {nz(r.roi_null_shuffled)} |')
open(f'{O}/table_pooled.md', 'w').write('\n'.join(L))
print(open(f'{O}/table_gated.md').read()); print(open(f'{O}/table_ideas.md').read())
