#!/usr/bin/env python3
"""Single long-sleeping monitor: every N seconds checks scanner heartbeat/disk, restarts the supervisor if dead,
appends a line to monitor.log.  Usage: monitor.py [interval_s=600] [until_epoch]"""
import os, sys, time, json, shutil, subprocess
DATA = os.environ.get("ARB_DATA", "/home/user/nbadata/arb")
HERE = os.path.dirname(os.path.abspath(__file__))
iv = int(sys.argv[1]) if len(sys.argv) > 1 else 600
until = float(sys.argv[2]) if len(sys.argv) > 2 else 1e18
def sup_alive():
    return subprocess.run(["pgrep", "-f", "run_forever.sh"], capture_output=True).returncode == 0
while time.time() < until:
    now = time.time()
    line = {"t": time.strftime("%FT%TZ", time.gmtime(now))}
    try:
        st = json.load(open(os.path.join(DATA, "status.json")))
        line.update(age=round(now - st["t"], 1), uptime_h=st["uptime_h"], open=st["open_opps"], opened=sum(st["opened_total"].values()),
                    free_gb=st["free_gb"], data_mb=st["data_mb"], n429=st["counters"].get("429", 0), req=st["counters"].get("req"), preq=st["counters"].get("preq"))
    except Exception as e:
        line["status_err"] = str(e)
    free = shutil.disk_usage(DATA).free / 1e9
    stopped = [f for f in ("STOPPED_DISK", "STOPPED_DATACAP", "STOP") if os.path.exists(os.path.join(DATA, f))]
    if free < 1.2 and not stopped:
        open(os.path.join(DATA, "STOP"), "w").write("monitor: disk")
        subprocess.run(["pkill", "-f", "python3 scanner.py"])
        line["action"] = "stopped_disk"
    elif not sup_alive() and not stopped:
        subprocess.Popen(["nohup", "bash", os.path.join(HERE, "run_forever.sh")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        line["action"] = "restarted_supervisor"
    line["stopped"] = stopped
    with open(os.path.join(DATA, "monitor.log"), "a") as f:
        f.write(json.dumps(line) + "\n")
    time.sleep(iv)
