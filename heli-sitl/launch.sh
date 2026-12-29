#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec 9>lp/session.lock
flock -n 9 || { echo "Another helicopter session is running."; exit 1; }
run=$(mktemp -d "$PWD/lp/run-XXXXXXXX")
echo "Session logs in $run"
elf="$HOME/lp-sitl/build/firmware/fw_simposix/fw_simposix.elf"
python3 lp/compare.py rotorflight-sim "$elf" lp/rf.csv "$run/flight.csv" >"$run/flight.log" 2>&1 &
driver=$!
sleep 1
kill -0 "$driver" || { cat "$run/flight.log"; exit 1; }
bash lp/gcs.sh >"$run/gcs.log" 2>&1 &
gcs=$!
echo "Open Flight data. The scripted helicopter lifts off at 18 simulated seconds."
wait "$driver" || { tail "$run/flight.log"; exit 1; }
result=0
python3 lp/report.py lp/rf.csv "$run/flight.csv" "$run/gcs.log" | tee "$run/report.txt" || result=$?
echo "Simulation finished. Close GCS to exit."
if [[ ${QT_QPA_PLATFORM:-} == offscreen ]]; then
    kill -KILL "$gcs" 2>/dev/null || true
    wait "$gcs" 2>/dev/null || true
else
    wait "$gcs"
fi
exit "$result"
