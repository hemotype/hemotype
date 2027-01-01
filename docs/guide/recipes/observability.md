# Recipe: observability

Wire each piece as a layer; the last in `provide` is the outermost. Tests: `pkg/hemotype/mw_log_tests.blood`,
`metrics_tests.blood`, `otel_tests.blood`. Nothing is traced or exported unless you configure it.

## Access log

One JSON line per request: `ts`, `method`, `path`, `route`, `status`, `duration_ms`, `request_id`, `bytes`.

From `pkg/hemotype/mw_log_tests.blood`:

```blood
test "access log writes one json line with every field" {
    provide { std.sys.Random.Live, std.sys.Clock.Fixed, LogSink.Memory, MwBase, RequestId(RequestIdConfig.default()), AccessLog(AccessLogConfig.default()) } {
        let r = http.call(.Get, "/items/7?q=1", "X-Request-Id: req-1")
```

List `RequestId` before `AccessLog` so generated ids are logged. In production use `LogSink.Stderr`;
`AccessLogConfig.default().skip("/health")` hides noisy routes. `Blocking(BlockingConfig)` logs a `slow handler`
warning for handlers over a threshold (it measures after the fact; it cannot interrupt a handler).

## Metrics

From `pkg/hemotype/metrics_tests.blood`:

```blood
test "metrics path is configurable and the scrape is not counted" {
    let cfg = MetricsConfig.default().with_path("/internal/prom")
```

`Metrics(MetricsConfig.default())` serves `/metrics` in Prometheus text format: `http_requests_total` and
`http_request_duration_ms` (histogram) labelled `method`, `route` (the pattern, not the URL) and `status`. State is
per process.

## Tracing

From `pkg/hemotype/otel_tests.blood`:

```blood
test "disabled tracing records nothing and logs nothing" {
    let cfg = TracingConfig.disabled()
    let probe = cfg.share()
    provide { std.sys.Clock.Fixed, LogSink.Memory, OtelBase, Tracing(move cfg) } {
```

`TracingConfig.from_settings(OtelSettings.from_env())` reads `OTEL_TRACES_EXPORTER`, `OTEL_EXPORTER_OTLP_ENDPOINT`
and `OTEL_SERVICE_NAME`. `Tracing` makes one server span per request (continuing an incoming W3C `traceparent`), and a
5xx also writes a log line carrying `trace_id` and `span_id`. Limits: OTLP export (`TracingConfig.flush()`) compiles but was
not exercised against a collector, and there is no background flusher yet; call it from your own timer.
