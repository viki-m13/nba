#!/bin/bash
# PAPER-ONLY scanner supervisor: restarts scanner.py on any crash; stops only on disk/data-cap exit codes or STOP file.
export ARB_DATA=${ARB_DATA:-/home/user/nbadata/arb}
cd "$(dirname "$0")"
mkdir -p "$ARB_DATA"
while true; do
  python3 scanner.py >> "$ARB_DATA/stdout.log" 2>&1
  rc=$?
  echo "$(date -u +%FT%TZ) scanner exited rc=$rc" >> "$ARB_DATA/supervisor.log"
  if [ $rc -eq 3 ] || [ $rc -eq 4 ] || [ -f "$ARB_DATA/STOP" ]; then echo "supervisor stopping rc=$rc" >> "$ARB_DATA/supervisor.log"; break; fi
  sleep 5
done
