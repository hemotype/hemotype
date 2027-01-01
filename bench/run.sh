#!/bin/sh
# Benchmark harness on oha: examples/hello (Hemotype, release build) against bench/fastapi/app.py, same machine.
#
#   sh bench/run.sh          full run: per server a 2 s warm-up, then 3 rounds of 10 s with 64 connections per
#                            endpoint and connection mode; writes bench/results/<date>/<id>.json (schema 1) for
#                            hemotype-w1, hemotype-wauto, fastapi-w1 and fastapi-w<ncpu>
#   sh bench/run.sh smoke    1 round of 2 s, 8 connections, hemotype-w1 and fastapi-w1 only; output goes to a temp
#                            dir, nothing is written under bench/results/; exits 1 when any result is not ok
#
# Ports: 8462 Hemotype, 8463 FastAPI. The script refuses to run when either port is busy and stops what it
# started on exit. Needs blood, oha, curl, nc, lsof, perl, python3 and uv.
set -u
cd "$(dirname "$0")/.." || exit 1
export PATH="$HOME/.blood/bin:$HOME/.cargo/bin:$PATH"

MODE=${1:-full}
case "$MODE" in
  full) ROUNDS=3; DUR=10; CONNS=64; WARM=2; COLD=5 ;;
  smoke) ROUNDS=1; DUR=2; CONNS=8; WARM=1; COLD=1 ;;
  *) echo "usage: sh bench/run.sh [smoke]" >&2; exit 2 ;;
esac
DATE=$(date +%Y-%m-%d)
WORK=$(mktemp -d "${TMPDIR:-/tmp}/hemotype-bench.XXXXXX")
if [ "$MODE" = smoke ]; then OUT="$WORK/out"; else OUT="bench/results/$DATE"; fi
NCPU=$(sysctl -n hw.ncpu 2>/dev/null || nproc)
SPID=""
SAMPLER=""

now_ms() { perl -MTime::HiRes=time -e 'printf "%.3f\n", time * 1000'; }
port_free() { ! nc -z 127.0.0.1 "$1" 2>/dev/null; }

# descendants PID: the PID and all its descendants, one per line
descendants() {
  ps -axo pid=,ppid= | awk -v root="$1" '
    { parent[$1] = $2; ids[NR] = $1 }
    END {
      seen[root] = 1; changed = 1
      while (changed) {
        changed = 0
        for (i = 1; i <= NR; i++) if (!(ids[i] in seen) && (parent[ids[i]] in seen)) { seen[ids[i]] = 1; changed = 1 }
      }
      for (p in seen) print p
    }'
}

# rss_tree PID: summed resident set size (KB) of the server's process tree
rss_tree() {
  ps -axo pid=,ppid=,rss= | awk -v root="$1" '
    { parent[$1] = $2; rss[$1] = $3; ids[NR] = $1 }
    END {
      seen[root] = 1; changed = 1
      while (changed) {
        changed = 0
        for (i = 1; i <= NR; i++) if (!(ids[i] in seen) && (parent[ids[i]] in seen)) { seen[ids[i]] = 1; changed = 1 }
      }
      for (p in seen) sum += rss[p]
      print sum + 0
    }'
}

# stop_server: stops the server this script started (its whole process tree) and waits for the port to free up
stop_server() {
  [ -n "$SPID" ] || return 0
  tree=$(descendants "$SPID")
  # shellcheck disable=SC2086
  kill -TERM $tree 2>/dev/null
  i=0
  while [ $i -lt 50 ] && kill -0 "$SPID" 2>/dev/null; do i=$((i + 1)); sleep 0.1; done
  # shellcheck disable=SC2086
  kill -KILL $tree 2>/dev/null
  wait "$SPID" 2>/dev/null
  SPID=""
  i=0
  while [ $i -lt 100 ] && ! port_free "$PORT"; do i=$((i + 1)); sleep 0.1; done
}

cleanup() {
  [ -n "$SAMPLER" ] && kill "$SAMPLER" 2>/dev/null
  stop_server
  rm -rf "$WORK"
}
trap cleanup EXIT
trap 'exit 130' INT TERM

# start_server SERVER WORKERS: sets SPID (the PID this script started) and PORT
start_server() {
  if [ "$1" = hemotype ]; then
    PORT=8462
    "$WORK/hello" --port 8462 --workers "$2" > "$WORK/hemotype.log" 2>&1 &
  else
    PORT=8463
    (cd bench/fastapi && exec uv run --quiet --with 'fastapi[standard]' uvicorn app:app --port 8463 --workers "$2" --log-level warning --no-access-log) > "$WORK/fastapi.log" 2>&1 &
  fi
  SPID=$!
}

# wait_health: polls /health every 10 ms until it answers 200 (up to 30 s). BENCH_HEALTH_PATH and BENCH_HEALTH_TRIES
# exist only so a test invocation can force a failure (a bogus path with few tries).
wait_health() {
  i=0
  while [ $i -lt "${BENCH_HEALTH_TRIES:-3000}" ]; do
    [ "$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT${BENCH_HEALTH_PATH:-/health}")" = 200 ] && return 0
    kill -0 "$SPID" 2>/dev/null || { echo "server on port $PORT exited early" >&2; return 1; }
    i=$((i + 1)); sleep 0.01
  done
  echo "server on port $PORT did not answer /health" >&2; return 1
}

# measure_startup SERVER WORKERS: sets STARTUP to the median of COLD cold starts (spawn to first 200 on /health, ms).
# Runs in the parent shell on purpose: SPID is known to the EXIT trap, so a failure or Ctrl-C leaves no server behind.
measure_startup() {
  : > "$WORK/startup.txt"
  n=0
  while [ $n -lt $COLD ]; do
    t0=$(now_ms)
    start_server "$1" "$2"
    wait_health || exit 1
    t1=$(now_ms)
    echo "$t1 $t0" | awk '{ printf "%.1f\n", $1 - $2 }' >> "$WORK/startup.txt"
    stop_server
    n=$((n + 1))
  done
  STARTUP=$(sort -n "$WORK/startup.txt" | awk '{ v[NR] = $1 } END { printf "%.1f", v[int((NR + 1) / 2)] }')
}

# drain_time_wait: new-connection rounds use up the loopback ephemeral ports (about 16 000, held ~30 s in TIME_WAIT);
# wait until they are free again so a round does not start with ports taken by the previous one (up to 120 s)
drain_time_wait() {
  i=0
  while [ $i -lt 240 ] && [ "$(netstat -an | grep -c TIME_WAIT)" -gt 500 ]; do i=$((i + 1)); sleep 0.5; done
}

# oha_run SLUG MODE_SLUG N: one oha round into $WORK/$ID/<slug>.<mode>.<n>.json
oha_run() {
  slug=$1; mode=$2; n=$3
  flags=""
  [ "$mode" = newconn ] && { flags="--disable-keepalive"; [ "$MODE" = smoke ] && flags="$flags -q 2000"; drain_time_wait; }
  if [ "$slug" = hello ]; then
    # shellcheck disable=SC2086
    oha -z "${DUR}s" -c "$CONNS" -w --no-tui --output-format json $flags -m POST -T application/json -d '{"name":"Ada"}' "http://127.0.0.1:$PORT/hello" > "$WORK/$ID/$slug.$mode.$n.json" 2>/dev/null
  else
    # shellcheck disable=SC2086
    oha -z "${DUR}s" -c "$CONNS" -w --no-tui --output-format json $flags "http://127.0.0.1:$PORT/health" > "$WORK/$ID/$slug.$mode.$n.json" 2>/dev/null
  fi
}

# warm_up: WARM seconds on each endpoint (keep-alive only), output discarded. The smoke run warms up for 1 s on
# purpose, to stay short; the full run uses 2 s.
warm_up() {
  oha -z "${WARM}s" -c "$CONNS" -w --no-tui --output-format json "http://127.0.0.1:$PORT/health" > /dev/null 2>&1
  oha -z "${WARM}s" -c "$CONNS" -w --no-tui --output-format json -m POST -T application/json -d '{"name":"Ada"}' "http://127.0.0.1:$PORT/hello" > /dev/null 2>&1
}

# sample_rss PID FILE: every 0.5 s writes the highest process-tree RSS seen so far to FILE
sample_rss() {
  max=0
  while :; do
    cur=$(rss_tree "$1")
    [ "$cur" -gt "$max" ] && { max=$cur; echo "$max" > "$2"; }
    sleep 0.5
  done
}

# real_workers: the worker count the Hemotype server itself reports in its startup log event; fails when missing
real_workers() {
  i=0
  while [ $i -lt 40 ]; do
    w=$(sed -n 's/.*"event":"startup".*"workers":\([0-9][0-9]*\).*/\1/p' "$WORK/hemotype.log" | head -1)
    [ -n "$w" ] && { echo "$w"; return 0; }
    i=$((i + 1)); sleep 0.05
  done
  echo "no startup event with workers in $WORK/hemotype.log" >&2
  return 1
}

# run_config ID SERVER CONFIG WORKERS: startup, warm-up, rounds, then the schema 1 file
run_config() {
  ID=$1; server=$2; config=$3; workers=$4
  mkdir -p "$WORK/$ID" "$OUT"
  echo "== $ID ($config)"
  measure_startup "$server" "$workers"
  start_server "$server" "$workers"
  wait_health || exit 1
  if [ "$server" = hemotype ]; then
    workers=$(real_workers) || exit 1
    echo "   server reports workers=$workers"
  fi
  [ "$(curl -s -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -d '{"name":"Ada"}' "http://127.0.0.1:$PORT/hello")" = 201 ] || { echo "$ID: POST /hello is not 201" >&2; exit 1; }
  warm_up
  echo 0 > "$WORK/$ID.rss"
  sample_rss "$SPID" "$WORK/$ID.rss" &
  SAMPLER=$!
  n=1
  while [ $n -le $ROUNDS ]; do oha_run health keepalive $n; n=$((n + 1)); done
  kill "$SAMPLER" 2>/dev/null; wait "$SAMPLER" 2>/dev/null; SAMPLER=""
  for pair in "hello keepalive" "health newconn" "hello newconn"; do
    # shellcheck disable=SC2086
    set -- $pair
    n=1
    while [ $n -le $ROUNDS ]; do oha_run "$1" "$2" $n; n=$((n + 1)); done
  done
  stop_server
  if [ "$server" = hemotype ]; then
    artifact=$(stat -f %z "$WORK/hello" 2>/dev/null || stat -c %s "$WORK/hello")
  else
    artifact=$(fastapi_env_bytes) || exit 1
  fi
  ID=$ID SERVER=$server CONFIG=$config WORKERS=$workers STARTUP=$STARTUP ARTIFACT=$artifact RSS=$(cat "$WORK/$ID.rss") \
    python3 - "$WORK/$ID.meta.json" <<'PY'
import json, os, platform, subprocess, sys

def sh(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=120).stdout.strip()
    except Exception:
        return ""

e = os.environ
fast = e["SERVER"] == "fastapi"
versions = {"blood": "", "oha": sh("oha --version").split()[-1], "python": "", "fastapi": "", "uvicorn": ""}
if fast:
    out = sh("cd bench/fastapi && uv run --quiet --with 'fastapi[standard]' python -c "
             "'import sys,fastapi,uvicorn;print(sys.version.split()[0],fastapi.__version__,uvicorn.__version__)'").split()
    if len(out) == 3:
        versions["python"], versions["fastapi"], versions["uvicorn"] = out
else:
    v = sh("blood --version").splitlines()[0] if sh("blood --version") else ""
    versions["blood"] = v.split()[1] if len(v.split()) > 1 else ""
mem = int(sh("sysctl -n hw.memsize") or 0) // 2**30
meta = {
    "schema": 1,
    "id": e["ID"],
    "server": "FastAPI" if fast else "Hemotype",
    "config": e["CONFIG"],
    "workers": int(e["WORKERS"]),
    "date": sh("date +%Y-%m-%d"),
    "machine": {
        "cpu": sh("sysctl -n machdep.cpu.brand_string") or platform.machine(),
        "cores": os.cpu_count(),
        "memory_gb": mem,
        "os": platform.system() + " " + platform.release() + " " + platform.machine(),
        "load_1m": round(os.getloadavg()[0], 2),
    },
    "versions": versions,
    "rounds": int(os.environ.get("BENCH_ROUNDS", "0")),
    "duration_s": int(os.environ.get("BENCH_DUR", "0")),
    "connections": int(os.environ.get("BENCH_CONNS", "0")),
    "peak_rss_kb": int(e["RSS"]),
    "startup_ms": float(e["STARTUP"]),
    "artifact_bytes": int(e["ARTIFACT"]),
}
with open(sys.argv[1], "w") as f:
    json.dump(meta, f)
PY
  python3 bench/normalize.py "$WORK" "$WORK/$ID.meta.json" "$OUT/$ID.json" || exit 1
  echo "wrote $OUT/$ID.json"
}

# fastapi_env_bytes: size of the uv environment: every uv site-packages directory on sys.path (uv --with links the
# resolved packages from its cache and sys.prefix is a near-empty temp dir)
fastapi_env_bytes() {
  dirs=$(cd bench/fastapi && uv run --quiet --with 'fastapi[standard]' python -c '
import os, sys
seen = []
for p in sys.path:
    if p and os.path.isdir(p) and ("/uv/" in p or "/.cache/uv" in p) and "builds-v0" not in p and "/uv/python/" not in p and "site-packages" in p:
        root = p.split("/lib/python")[0] if "/lib/python" in p else p
        if root not in seen:
            seen.append(root)
print("\n".join(seen))')
  total=0
  for d in $dirs; do
    [ -d "$d" ] || continue
    kb=$(du -sk "$d" | awk '{ print $1 }')
    echo "   artifact dir: $d (${kb} KB)" >&2
    total=$((total + kb))
  done
  [ "$total" -gt 0 ] || { echo "FastAPI environment size is 0: no uv site-packages directory found" >&2; return 1; }
  echo $((total * 1024))
}

for p in 8462 8463; do
  port_free "$p" || { echo "port $p is in use; stop what listens there" >&2; exit 1; }
done
command -v oha > /dev/null || { echo "oha is not on PATH" >&2; exit 1; }

if [ "$MODE" = full ] && [ "$(sysctl -n net.inet.tcp.msl 2>/dev/null || echo 0)" -gt 2000 ]; then
  echo "warning: macOS keeps closed loopback connections in TIME_WAIT for 30 s (net.inet.tcp.msl is above 2000), so a 10 s" >&2
  echo "  new-connection round above ~1 600 requests/s runs out of ephemeral ports and is reported ok=false." >&2
  echo "  Lower it before the run:  sudo sysctl -w net.inet.tcp.msl=1000" >&2
  echo "  Restore it afterwards:    sudo sysctl -w net.inet.tcp.msl=15000" >&2
fi
echo "building examples/hello (release)"
blood build hemotype_example_hello.main --release -o "$WORK/hello" || exit 1

export BENCH_ROUNDS=$ROUNDS BENCH_DUR=$DUR BENCH_CONNS=$CONNS
run_config hemotype-w1 hemotype "--workers 1 (1 reactor)" 1
[ "$MODE" = full ] && run_config hemotype-wauto hemotype "--workers auto" auto
run_config fastapi-w1 fastapi "uvicorn --workers 1" 1
[ "$MODE" = full ] && run_config "fastapi-w$NCPU" fastapi "uvicorn --workers $NCPU" "$NCPU"

python3 - "$OUT" "$MODE" <<'PY'
import glob, json, sys
bad = 0
for path in sorted(glob.glob(sys.argv[1] + "/*.json")):
    doc = json.load(open(path))
    name = path.rsplit("/", 1)[-1]
    for r in doc["results"]:
        if sys.argv[2] == "smoke" or not r["ok"]:
            print("%-18s %-12s %-15s rps=%.0f p50=%.2fms p99=%.2fms ok=%s" % (
                name, r["endpoint"], r["mode"], r["rps"], r["p50_ms"], r["p99_ms"], r["ok"]))
        bad += not r["ok"]
    if sys.argv[2] == "smoke":
        print("   rss_kb=%d startup_ms=%.1f artifact_bytes=%d" % (doc["peak_rss_kb"], doc["startup_ms"], doc["artifact_bytes"]))
if bad:
    print("%d result(s) with ok=false" % bad, file=sys.stderr)
sys.exit(1 if bad else 0)
PY
rc=$?
if [ "$MODE" = smoke ]; then echo "smoke: exit $rc (nothing written under bench/results/)"; exit $rc; fi
echo "done; ports 8462 and 8463 are free: $(port_free 8462 && port_free 8463 && echo yes || echo NO)"
exit $rc
