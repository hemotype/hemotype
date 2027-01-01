# Roadmap

Hemotype 0.1.0 is a first version on a pre-alpha language. This page lists the known limits that may be lifted. **None
of it is scheduled: there are no dates and no promises.** Priorities follow what people report and what Blood makes
possible. The status of every compared feature, with its test, is in the [feature matrix](docs/feature-matrix.md);
the limits that apply today are in the README under [Honest limits](README.md#honest-limits).

## Serving

- **One listener per reactor.** `run --workers N|auto` starts N reactors in one process on one shared listener. A
  `SO_REUSEPORT` listener per reactor on Linux may be possible with Blood's `http` package; not tried yet, and it would need measuring before it is adopted.
- **Consolidating `run` and `run_live`.** `run_live` (SSE, pull streams, WebSockets, `AfterSend` jobs) runs one reactor,
  while `run` runs several. Joining them would give live routes the same throughput path.
- **`AfterSend` on `run`.** After-send jobs work through `run_live`; `run` keeps `AfterResponse`, which runs before the
  reply is written. See the [jobs recipe](docs/guide/recipes/jobs.md).

## Requests

- **Upload streaming.** The multipart body is parsed from memory, bounded by `max_total_bytes`; `Upload.spool` writes
  the bytes to disk afterwards. Streaming a large upload to disk while it arrives is not implemented.
- **Header and cookie parameters.** Headers need their wire name written out (no automatic underscore-to-hyphen
  mapping) and repeated headers are not a list. Query models exist; header and cookie keys are not policed by
  `Spec.forbid_unknown_query`, and there are no header or cookie parameter models.
- **Several body parameters in one operation** are not implemented; wrap them in one struct today.

## Observability and state

- **More OpenTelemetry spans.** Today there is a server request span (the W3C parent is continued) and job spans;
  dependency, serialization and WebSocket spans are missing.
- **Persistent rate limits and jobs.** Both live in process memory and are lost on restart. Jobs are not persisted or
  scheduled.

## Feature matrix

Rows marked Partial in the [feature matrix](docs/feature-matrix.md) say what is missing. Examples: ReDoc is not bundled
(`/reference` is generated in Blood), OpenAPI input and output schemas are not separate, and a container image is not
built in CI.

## Not planned

Python-specific or vendor-specific features are marked Out of scope in the matrix, each with a reason. TLS and crypto
stay out of the framework: terminate TLS in a reverse proxy.

Want something here sooner? Open an issue with your use case; see [CONTRIBUTING.md](CONTRIBUTING.md).
