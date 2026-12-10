"""Shared helpers for the paper-only live recorder (NO orders, NO wallet, NO keys)."""
import os, sys, gzip, json, time, threading
ROOT = "/home/user/nba"
DATA = os.environ.get("NBALIVE_DATA", "/home/user/nbadata/live")
RES = f"{ROOT}/results/live"
UA = {"User-Agent": "research-client/1.0"}
sys.path[:0] = [f"{ROOT}/src/espn", f"{ROOT}/src/strat"]
os.makedirs(DATA, exist_ok=True); os.makedirs(RES, exist_ok=True)
GAMMA = "https://gamma-api.polymarket.com"
MKT_TYPES = {"moneyline": "moneyline", "spreads": "spread", "totals": "total", "first_half_moneyline": "1h_moneyline",
             "first_half_spreads": "1h_spread", "first_half_totals": "1h_total"}
POLY2ESPN = {"gsw": "GS", "nop": "NO", "sas": "SA", "nyk": "NY", "uta": "UTAH", "was": "WSH"}


def now_ms():
    return int(time.time() * 1000)


class GzRoll:
    """Hourly-rolled gzip text writer.  File name: {DATA}/{stream}/{stream}_YYYYMMDDHH.part{N}.jsonl.gz ;
    each flush closes a gzip member (concatenated members are valid gzip), so a crash loses at most the unflushed buffer."""
    def __init__(self, stream, flush_s=5.0, level=3):
        self.stream = stream; self.dir = f"{DATA}/{stream}"; os.makedirs(self.dir, exist_ok=True)
        self.level = level; self.buf = []; self.flush_s = flush_s; self.last = time.time(); self.lock = threading.Lock(); self.n = 0

    def write(self, line):
        with self.lock:
            self.buf.append(line); self.n += 1
            if time.time() - self.last > self.flush_s:
                self._flush()

    def _flush(self):
        if not self.buf: self.last = time.time(); return
        hr = time.strftime("%Y%m%d%H", time.gmtime())
        data = ("\n".join(self.buf) + "\n").encode()
        with open(f"{self.dir}/{self.stream}_{hr}.jsonl.gz", "ab") as f:
            f.write(gzip.compress(data, self.level))
        self.buf = []; self.last = time.time()

    def flush(self):
        with self.lock: self._flush()


def read_stream(stream, since_hr=None):
    import glob
    for fn in sorted(glob.glob(f"{DATA}/{stream}/{stream}_*.jsonl.gz")):
        with gzip.open(fn, "rt") as f:
            for l in f:
                if l.strip(): yield l
