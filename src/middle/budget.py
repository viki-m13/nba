"""Hard budget of DEV configs (<=30).  Every config evaluated on DEV for tuning is logged here BEFORE it runs."""
import os, json, csv
LOG = "/home/user/nba/results/middle/dev_configs.csv"; MAXN = 30

def register(name, cfg):
    rows = list(csv.reader(open(LOG))) if os.path.exists(LOG) else []
    names = [r[0] for r in rows]
    if name in names:
        return False
    if len(names) >= MAXN:
        raise RuntimeError(f"DEV config budget exhausted ({MAXN}); refusing {name}")
    with open(LOG, "a", newline="") as fh:
        csv.writer(fh).writerow([name, json.dumps(cfg, sort_keys=True)])
    return True

def all_configs():
    if not os.path.exists(LOG): return {}
    return {r[0]: json.loads(r[1]) for r in csv.reader(open(LOG))}
