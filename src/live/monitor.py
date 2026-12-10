#!/usr/bin/env python3
"""Supervisor: (re)starts recorder.py, enforces disk/data limits, writes monitor_status.json, stops at 06:30Z 2026-12-11 and then
runs the resolution fetch.  Paper-only.  Start:  nohup python3 monitor.py > /home/user/nbadata/live/monitor.out 2>&1 &"""
import os, sys, time, json, subprocess, shutil, calendar
from cl import *
END = calendar.timegm(time.strptime("2026-12-11 06:30", "%Y-%m-%d %H:%M"))
STOP = f"{DATA}/STOP"; PIDF = f"{DATA}/monitor.pid"
open(PIDF, "w").write(str(os.getpid()))


def du(path):
    t = 0
    for r, d, fs in os.walk(path):
        for f in fs:
            try: t += os.path.getsize(os.path.join(r, f))
            except OSError: pass
    return t


def start():
    out = open(f"{DATA}/recorder.out", "a")
    p = subprocess.Popen([sys.executable, f"{ROOT}/src/live/recorder.py"], cwd=f"{ROOT}/src/live", stdout=out, stderr=out, start_new_session=True)
    return p


def log(*a):
    open(f"{DATA}/monitor.log", "a").write(time.strftime("%H:%M:%S ") + " ".join(map(str, a)) + "\n")


proc = None; restarts = 0
if os.path.exists(STOP) and time.time() < END: os.remove(STOP)
while True:
    now = time.time()
    free = shutil.disk_usage("/home/user").free / 1e9; size = du(DATA) / 1e9
    if free < 1.2 and not os.path.exists(STOP):
        open(STOP, "a").close(); log("DISK LOW", free, "-> STOP")
    if size > 0.55 and not os.path.exists(f"{DATA}/DROP_RAW"):
        open(f"{DATA}/DROP_RAW", "a").close(); log("DATA > 0.55GB -> DROP_RAW", size)
    if size > 1.0 and not os.path.exists(STOP):
        open(STOP, "a").close(); log("DATA > 1GB -> STOP", size)
    stopping = os.path.exists(STOP) or now > END
    alive = proc is not None and proc.poll() is None
    stale = False
    try:
        st = json.load(open(f"{DATA}/recorder_status.json")); stale = (now * 1000 - st["ts"]) > 120000 and alive and (now - proc_start > 150)
    except Exception: st = {}
    if alive and stale:
        log("recorder status stale -> kill"); proc.kill(); alive = False
    if not stopping and not alive:
        if proc is not None: log("recorder exited rc", proc.poll(), "-> restart"); restarts += 1
        proc = start(); proc_start = time.time(); log("recorder started pid", proc.pid)
    if stopping:
        if alive:
            try: proc.wait(60)
            except Exception: proc.kill()
        log("stopping; final"); break
    json.dump(dict(utc=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), free_gb=round(free, 2), data_gb=round(size, 3), restarts=restarts, alive=alive,
                   rec=st.get("counts"), age=st.get("age_s")), open(f"{DATA}/monitor_status.json", "w"))
    time.sleep(30)
open(f"{DATA}/MONITOR_DONE", "w").write(time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()))
