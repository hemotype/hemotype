# bench/report

Turns the benchmark result files (schema 1, written by `bench/run.sh`) into SVG charts, Markdown tables and a
capacity estimate. It measures nothing. Package `bench_report`, namespace `report`.

## CLI

```sh
blood run bench/report -- render <results-dir>
blood run bench/report -- calc <results-dir> --target N [--util 0.6] [--vcpus 2]
```

`render` writes `docs/assets/bench/{throughput-keepalive,throughput-newconn,latency,memory}.svg`, replaces the five
marker sections (`machine`, `throughput`, `latency`, `resources`, `capacity`) of `docs/performance.md` and writes
`<results-dir>/README.md`. `calc` prints the capacity table for one target. Both exit 2 on bad input.

## Public API

- `parse_run(text: str) -> ServerRun fails { ReportError }`: decodes one schema 1 file; another schema fails.
- `ServerRun`, `Machine`, `Versions`, `RunResult`: mirror schema 1. `ServerRun.find(run, endpoint, mode) -> Option<RunResult>`.
- `ReportError { message: str }`.
- `per_core_rps(rps: f64, workers: u32, cores: u32) -> f64`: divides by `min(max(workers, 1), cores)`.
- `cores_needed(per_core: f64, target_rps: u64, util: f64) -> u64 fails { ReportError }`: ceiling; `util` in (0, 1].
- `instances_needed(cores: u64, vcpus: u64) -> u64`: ceiling.
- `ratio_text(a: f64, b: f64) -> str`: one decimal and `x`; `n/a` when `b` is 0.
- `Bar { label, series, value }`, `bar_chart(title, unit, bars) -> str`: standalone SVG, 760 wide, plot 260 high.
- `throughput_table`, `latency_table`, `resources_table`, `capacity_table`: Markdown tables.
- `replace_between(doc, name, body) -> str fails { ReportError }`: swaps the text between
  `<!-- bench:NAME:begin -->` and `<!-- bench:NAME:end -->`.
- `load_runs(dir)`, `render_to(results_dir, doc_path, assets_dir)`, `calc_text(results_dir, args)`: what the CLI calls.

## Limits

- Capacity uses the lower keep-alive rate of the two endpoints; a run with a failed keep-alive result has no figure.
- `testdata/` holds made-up numbers for the tests. Never render them into the docs.
