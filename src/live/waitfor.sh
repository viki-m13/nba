#!/bin/bash
# waitfor.sh <max_seconds> : block until MONITOR_DONE or timeout; print brief health
end=$(( $(date +%s) + $1 ))
while [ $(date +%s) -lt $end ] && [ ! -f /home/user/nbadata/live/MONITOR_DONE ]; do sleep 10; done
date -u +%H:%M; pgrep -f "src/live/recorder.py" >/dev/null && echo rec-alive || echo REC-DOWN
cut -c1-330 /home/user/nbadata/live/monitor_status.json
