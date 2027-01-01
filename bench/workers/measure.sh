#!/bin/sh
# usage: measure.sh BINARY PORT WORKERS
# Starts the server, sends one /slow (500 ms), then 8 /fast one after another while it runs.
# Prints each fast time and how many were under 50 ms; then SIGTERMs the server and checks it exited.
BIN=$1; PORT=$2; W=$3
"$BIN" serve --port "$PORT" --workers "$W" > /tmp/speed.$$.out 2>&1 &
PID=$!
sleep 1
head -1 /tmp/speed.$$.out
curl -s -o /dev/null "http://127.0.0.1:$PORT/slow" &
SLOW=$!
sleep 0.05
D=/tmp/speed.$$.d; mkdir -p $D
for i in 1 2 3 4 5 6 7 8; do
  curl -s -o /dev/null -m 3 -w "%{time_total}" "http://127.0.0.1:$PORT/fast" > $D/$i &
done
wait $SLOW
sleep 0.6
FAST=0
for i in 1 2 3 4 5 6 7 8; do
  T=$(cat $D/$i); echo "fast $i: ${T}s"
  if [ "$(echo "$T < 0.05" | bc)" = 1 ]; then FAST=$((FAST+1)); fi
done
rm -rf $D
echo "workers=$W fast under 50 ms: $FAST of 8"
kill -TERM $PID
sleep 0.5
if kill -0 $PID 2>/dev/null; then echo "STILL RUNNING after SIGTERM"; kill -9 $PID; else echo "exited after SIGTERM"; fi
rm -f /tmp/speed.$$.out
