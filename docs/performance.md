# Performance

This page compares Hemotype with a FastAPI app that exposes the same two endpoints. Every number on it comes from
files in `bench/results/`. The sections between the `bench:` markers are written by a program, not by hand:
`blood run bench/report -- render bench/results/<date>`.

## What is measured

- **Endpoints:** `GET /health` and `POST /hello`, the two routes of `examples/hello` and of the FastAPI app in
  `bench/fastapi/app.py`.
- **Connection modes:** keep-alive (connections are reused) and a new TCP connection per request.
- **Per result:** requests per second, p50 and p99 latency in milliseconds, and whether every response had the
  expected status.
- **Per server:** peak resident memory (RSS), startup time and artifact size.
- **Configurations:** Hemotype with 1 reactor and with `--workers auto`; FastAPI on uvicorn with 1 worker and with one
  worker per CPU.
- **Ratios:** the ratio lines compare every Hemotype configuration, including the multi-reactor one, with a
  FastAPI configuration of the stated worker count (1 worker). They are not a per-core comparison.

## Method

The harness is described in [`bench/README.md`](../bench/README.md): load generator `oha`, several rounds per result,
the same machine for both servers, loopback only. The raw files follow a fixed JSON layout (schema 1). The report
program in [`bench/report`](../bench/report/README.md) only reads those files; it measures nothing.

## Machine

<!-- bench:machine:begin -->
Measured on 2026-12-31.

| Item | Value |
|---|---|
| CPU | Apple M4 Pro, 14 cores |
| Memory | 48 GB |
| OS | Darwin 27.2.0 arm64 |
| Load average before the run | 5.6 |
| Blood | 0.0.28 |
| oha | 1.17.0 |
| Python | 3.14.9 |
| FastAPI | 0.170.9 |
| uvicorn | 0.58.0 |
| Load | 64 connections, 10 s per round, 3 rounds |
<!-- bench:machine:end -->

## Throughput

<!-- bench:throughput:begin -->
### Keep-alive connections

![Requests per second with keep-alive connections](assets/bench/throughput-keepalive.svg)

| Server | Config | GET /health (req/s) | POST /hello (req/s) | p99 GET (ms) |
|---|---|---:|---:|---:|
| Hemotype | --workers 1 (1 reactor) | 82,971 | 71,344 | 1.5 |
| Hemotype | --workers auto | 122,193 | 123,052 | 0.6 |
| FastAPI | uvicorn --workers 1 | 20,070 | 14,674 | 6.1 |
| FastAPI | uvicorn --workers 14 | 92,369 | 82,730 | 7.6 |

### New connection per request

![Requests per second with a new connection per request](assets/bench/throughput-newconn.svg)

| Server | Config | GET /health (req/s) | POST /hello (req/s) | p99 GET (ms) |
|---|---|---:|---:|---:|
| Hemotype | --workers 1 (1 reactor) | 16,985 | 16,808 | 4.3 |
| Hemotype | --workers auto | 12,507 | 12,437 | 5.5 |
| FastAPI | uvicorn --workers 1 | 12,131 | 10,243 | 6.0 |
| FastAPI | uvicorn --workers 14 | 10,920 | 11,089 | 6.1 |

- Hemotype --workers 1 (1 reactor) against FastAPI with 1 worker(s), `GET /health` keep-alive: 4.1x
- Hemotype --workers auto against FastAPI with 14 worker(s), `GET /health` keep-alive: 1.3x
<!-- bench:throughput:end -->

## Latency

<!-- bench:latency:begin -->
![Latency of GET /health with keep-alive connections](assets/bench/latency.svg)

| Server | Config | Mode | GET p50 (ms) | GET p99 (ms) | POST p50 (ms) | POST p99 (ms) |
|---|---|---|---:|---:|---:|---:|
| Hemotype | --workers 1 (1 reactor) | keep-alive | 0.7 | 1.5 | 0.8 | 1.8 |
| Hemotype | --workers 1 (1 reactor) | new-connection | 3.5 | 4.3 | 3.5 | 4.4 |
| Hemotype | --workers auto | keep-alive | 0.5 | 0.6 | 0.5 | 0.6 |
| Hemotype | --workers auto | new-connection | 4.9 | 5.5 | 4.9 | 5.6 |
| FastAPI | uvicorn --workers 1 | keep-alive | 3.1 | 6.1 | 4.3 | 8.5 |
| FastAPI | uvicorn --workers 1 | new-connection | 5.0 | 6.0 | 6.0 | 7.6 |
| FastAPI | uvicorn --workers 14 | keep-alive | 0.4 | 7.6 | 0.4 | 9.2 |
| FastAPI | uvicorn --workers 14 | new-connection | 5.6 | 6.1 | 5.5 | 6.2 |
<!-- bench:latency:end -->

## Memory, startup and size

<!-- bench:resources:begin -->
![Peak resident memory of each server process](assets/bench/memory.svg)

| Server | Config | Peak RSS (MB) | Startup (ms) | Artifact (MB) |
|---|---|---:|---:|---:|
| Hemotype | --workers 1 (1 reactor) | 4.8 | 31.7 | 3.9 |
| Hemotype | --workers auto | 7.1 | 30.9 | 3.9 |
| FastAPI | uvicorn --workers 1 | 101 | 563 | 53.3 |
| FastAPI | uvicorn --workers 14 | 928 | 892 | 53.3 |
<!-- bench:resources:end -->

## Capacity

The table answers one question: how many cores, and how many instances, serve a target load?

<!-- bench:capacity:begin -->
| Server | Config | Per-core req/s | Target req/s | Cores | Instances (2 vCPU) |
|---|---|---:|---:|---:|---:|
| Hemotype | --workers 1 (1 reactor) | 71,344 | 1000 | 1 | 1 |
| Hemotype | --workers 1 (1 reactor) | 71,344 | 10000 | 1 | 1 |
| Hemotype | --workers 1 (1 reactor) | 71,344 | 100000 | 3 | 2 |
| FastAPI | uvicorn --workers 1 | 14,674 | 1000 | 1 | 1 |
| FastAPI | uvicorn --workers 1 | 14,674 | 10000 | 2 | 1 |
| FastAPI | uvicorn --workers 1 | 14,674 | 100000 | 12 | 6 |
<!-- bench:capacity:end -->

How to read it:

- **Per-core req/s** is the lower of the two keep-alive rates (`GET /health`, `POST /hello`) of the single-worker
  run. Multi-worker runs are not listed: on this machine the load generator, not the server, limits them.
- **Cores** is `ceil(target / (per-core * util))`. The default `util` is 0.6, so each core runs at 60 percent of its
  measured rate. That leaves room for bursts.
- **Instances** is the cores divided by the vCPUs of one instance, rounded up (default 2).
- A row that says `failed` had a result with wrong statuses. It has no capacity figure.

## Caveats

- The machine was not idle: the load average before the runs was 5.6 to 8.5 (see Machine), with a desktop session
  and security agents running. Treat the figures as indicative and repeat them on a quiet machine, as the harness
  asks.
- The load generator and the server share one machine. Loopback hides network cost and the generator takes CPU from
  the server, so the figures understate both servers.
- The handlers do almost nothing. A real service spends time in a database or in other services, and then the
  framework share shrinks.
- The capacity table assumes cores scale linearly from the single-worker rate. Real scaling is usually sub-linear.
  Treat the table as an estimate for planning, not a guarantee.
- With many workers the load generator saturates before the server does. The multi-worker Hemotype rows
  (122k keep-alive, 12.5k new-connection) are lower bounds, and Hemotype with 14 workers shows a lower
  new-connection rate than with 1. Do not read that as a server regression.
- Peak memory is the sum over the server's process tree. Hemotype workers are threads of one process; uvicorn
  workers are separate processes, which is why its memory grows with the worker count.
- A round counts as valid with at most 0.05 percent connection errors (a few dropped connections appear when the
  generator is the limit). Any wrong status makes the round invalid.
- To reach new-connection rates above about 1.6k req/s on macOS, the run raised the ephemeral port range and
  lowered `net.inet.tcp.msl`; the harness prints the commands.
- Numbers depend on the CPU, the operating system and the versions listed in the Machine section. Compare runs only
  when those match.

## How to reproduce

On a quiet machine, from the repository root:

```sh
sh bench/run.sh
blood run bench/report -- render bench/results/<date>
```

`render` writes four charts to `docs/assets/bench/`, fills the five sections above and writes a `README.md` next to
the raw files. Review the figures against the raw JSON before you commit them.

## Capacity calculator

```sh
blood run bench/report -- calc bench/results/<date> --target 20000
blood run bench/report -- calc bench/results/<date> --target 20000 --util 0.5 --vcpus 4
```

It prints one row per server and configuration with the per-core rate, the cores and the instances needed.
`--util` defaults to 0.6 and `--vcpus` to 2. Bad input exits with status 2.
