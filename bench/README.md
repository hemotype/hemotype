# Benchmarks

A reproducible harness that compares `examples/hello` (Hemotype, release build) with `bench/fastapi/app.py`, a FastAPI
app with the same two endpoints, on the same machine. This file describes the method. The numbers live in
`bench/results/<date>/<id>.json` (schema 1) and the report built from them.

## What is measured

| Endpoint | Hemotype | Baseline |
|---|---|---|
| `GET /health` (expects 200) | `examples/hello` (built-in `{"status":"ok"}`) | `bench/fastapi/app.py` |
| `POST /hello` (`{"name":"Ada"}`, expects 201, validated JSON in and out) | `examples/hello` | `bench/fastapi/app.py` (Pydantic model with the same 1..40 rule) |

Four configurations: `hemotype-w1` (`--workers 1`), `hemotype-wauto` (started with `--workers auto`; the `workers` field of its file is the count the server reports in its `startup` log event, and the run fails if the event is missing),
`fastapi-w1` (uvicorn `--workers 1`) and `fastapi-w<N>` (uvicorn with N workers, N = online CPUs). Each endpoint runs in
two modes: `keep-alive` (connections are reused) and `new-connection` (`--disable-keepalive`, one TCP connection per
request).

## Tools and flags

- Load generator: [oha](https://github.com/hatoo/oha) 1.17.0. Each round is
  `oha -z 10s -c 64 -w --no-tui --output-format json` (plus `--disable-keepalive` for new-connection;
  `POST` adds `-m POST -T application/json -d '{"name":"Ada"}'`). `-w` waits for in-flight requests, so the run does
  not report "aborted due to deadline" errors.
- Per server: a 2 s warm-up (output discarded; it exercises only the keep-alive path, so the first new-connection round is not warmed separately), then 3 rounds of 10 s for every endpoint and mode. The reported
  value of each metric is the median of the 3 rounds, taken per metric.
- `ok` is true only when every round had no oha error and every response had the expected status (200 or 201).
  A row with `ok: false` is not a measurement of the server; read its errors first.
- FastAPI runs under uvicorn with uvloop and httptools (`fastapi[standard]`), `async def` handlers, `--no-access-log`,
  started with `uv run --with`; the versions are recorded in each file.

## Metrics

| Field | Meaning |
|---|---|
| `rps` | requests per second (`metrics.requests_per_sec` from oha), median of the rounds |
| `p50_ms`, `p99_ms` | latency percentiles in milliseconds (`metrics.latency_ms`), median of the rounds |
| `peak_rss_kb` | highest resident memory of the server process tree (all workers), sampled every 0.5 s during the keep-alive `GET /health` rounds |
| `startup_ms` | median of 5 cold starts, from spawning the process to the first 200 on `/health`, polled every 10 ms |
| `artifact_bytes` | Hemotype: size of the release binary. FastAPI: size of the uv environment (the `site-packages` directories uv puts on `sys.path`); it does not include the Python interpreter. uv's cache may use hard links, so `du` can over-count; the run fails if the total is 0 and prints the directories it counted |

The machine (CPU, cores, memory, OS, 1-minute load average at the end of the run) and the tool versions are recorded
in every file.

## Run

Needs `blood` 0.0.28, `oha`, `curl`, `nc`, `lsof`, `perl`, `python3` and `uv` on `PATH` (`~/.cargo/bin` and
`~/.blood/bin` are added by the script).

```sh
sh bench/run.sh          # full run: writes bench/results/<date>/<id>.json for the four configurations;
                         # exits 1 and lists the rows when any result is ok:false
sh bench/run.sh smoke    # 1 round of 2 s, 8 connections, new-connection rate-limited; temp output, writes
                         # nothing under bench/results/, exits 1 if any result is not ok
python3 -m unittest bench/test_normalize.py   # tests for the normalizer
```

Hemotype listens on port 8462 and FastAPI on 8463. The script refuses to run when either port is busy and stops what
it started. `bench/normalize.py <work-dir> <meta.json> <out.json>` turns the oha round files into one schema 1 file.

## Caveats

- Same machine, same client, loopback: the client and the servers share the CPU. Run on a quiet machine and repeat
  before trusting a number. The smoke run only proves the scripts work; its numbers mean nothing.
- macOS keeps closed loopback connections in TIME_WAIT for about 30 s (`net.inet.tcp.msl=15000`) and has about
  16 000 ephemeral ports. A new-connection round of 10 s above roughly 1 600 requests per second can run out of ports;
  oha then reports "Can't assign requested address" and the row is `ok: false`. The script waits for TIME_WAIT sockets
  to drain between rounds and warns when `msl` is the default; for a clean run lower it with `sudo sysctl -w net.inet.tcp.msl=1000`
  and restore it afterwards with `sudo sysctl -w net.inet.tcp.msl=15000`. The script prints both commands and never runs them.
- A "hello" endpoint measures the framework path (routing, validation, encoding), not your application, a database or
  the network.
- Hemotype `--workers N` runs N reactors in one process; uvicorn workers are processes, so `peak_rss_kb` sums the
  process tree.
- Release builds of Blood are pre-alpha; results can change between compiler versions.
- `bench/workers/` is a separate check (not a benchmark): `measure.sh BIN PORT WORKERS` shows whether a slow request
  stalls fast ones for each `--workers` value.
