<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/banner-dark.svg">
    <img src="docs/assets/brand/banner-light.svg" alt="Hemotype: Typed web APIs for Blood." width="720">
  </picture>
</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-C62A1D"></a>
  <img alt="Blood 0.0.28" src="https://img.shields.io/badge/Blood-0.0.28-C62A1D">
  <img alt="Status: pre-alpha" src="https://img.shields.io/badge/status-pre--alpha-lightgrey">
</p>

**Hemotype is a web framework for building typed APIs in [Blood](https://blood-lang.org), similar to FastAPI.** One
`service` declaration gives you the routes, validation, OpenAPI 3.1, a `/docs` page, MCP tools and a typed client, as
one small native binary. Many mistakes that FastAPI finds only when a request arrives (a missing dependency, an
undocumented error, a rule on the wrong type) are found by the compiler.

> **Pre-alpha.** Hemotype 0.1.0 runs on Blood 0.0.28, a pre-alpha language with no backward compatibility. Read
> [Honest limits](#honest-limits) before you build on it.

## See it

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/screens/docs-overview-dark.png">
  <img src="docs/assets/screens/docs-overview.png" alt="The generated /docs page of an example API: a list of operations with methods, paths and summaries, no JavaScript.">
</picture>

*The `/docs` page of a Hemotype API, generated in Blood.*

![Terminal capture: a 422 problem+json response listing every broken validation rule.](docs/assets/term/validation-422.svg)

## Why Hemotype

Each point names the Blood feature behind it.

1. **Dependencies are checked at compile time.** Services wired with `provide { .. }`; a missing layer stops at
   `blood check`. *Blood feature: algebraic effects and services.*
2. **Failures are part of the contract.** `fails { E }` on an operation puts one typed problem response per failure
   in OpenAPI. An undocumented failure does not compile. *Blood feature: typed `fails` clauses.*
3. **Validation comes from types.** `@derive(hemotype.Model)` plus field attributes; a rule on the wrong type is a
   compile error. *Blood feature: derive attributes.*
4. **One contract, many front doors.** REST, MCP tools at `/mcp`, a typed client and OpenAPI all come from the same
   declaration and share auth and validation. *Blood feature: services that derive HTTP and client code.*
5. **Tests swap services, not monkey-patches.** List another layer in the test's `provide`. *Blood feature: layers
   chosen at the call site.*
6. **Small and fast.** One native binary, no interpreter, no CDN and no JavaScript on the docs page. *Blood feature:
   native compilation.*

## Mistakes are caught at compile time

In Hemotype, dependencies are Blood *services* wired with `provide { .. }`, and validation rules and error
responses come from types. These mistakes stop at `blood check`, before a request exists. Each message below is
real compiler output for Blood 0.0.28 (shortened; every case was reproduced in a throwaway package).

**1. A dependency nobody provides.** `S.Http.App` needs the service `S`, but the `provide` list lacks
a layer for it:

```
rejected missing_provider: layer `S.Http.App` needs `S`, which nothing provides here — add a layer for `S` to the
same `provide { ... }`, or write `needs { S }` on the enclosing definition and provide it one level up (main)
```

FastAPI's `Depends` is checked when the request arrives ([dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/)).

**2. A nested model without `hemotype.Model`.** `Address` is a field of a model but did not derive it:

```
rejected trait_impl: no impl of `hemotype.Model` for `Address` (User.Model.entries)
  hint: write `impl hemotype.Model for Address { ... }`
```

**3. An error type without `hemotype.Problem`.** An op says `fails { Gone }`, and `Gone` has no HTTP meaning:

```
rejected trait_impl: no impl of `hemotype.Problem` for `Gone` (S.Api.meta)
rejected trait_impl: no impl of `http.Status` for `Gone` (S.Http.handle)
```

Every failure an operation can raise is documented in OpenAPI as a problem response; an undocumented one does not compile.

**4. A wrong handler signature.** The layer implements `get(id: str)` for a service that declares `get(id: u64)`:

```
rejected type_mismatch: expected `u64`, found `str` (S.Impl)
```

**5. A path parameter nothing binds.** The route has `{id}` and the function has no `id`:

```
rejected derive_attr: get: path parameter `{id}` in `/x/{id}` is not bound by any parameter of `get`
```

**6. A validation rule on the wrong type.** `min_len` on an integer field:

```
rejected derive_attr: U.age: min_len, max_len, pattern and format need a string field, found integer
```

## Quick start

Install Blood 0.0.28 and the `hemotype` command ([install guide](docs/install.md), about ten minutes), then:

```sh
hemotype new shop
cd shop
blood pkg lock
hemotype dev
```

Open http://127.0.0.1:8000/docs. The [quick start](docs/quickstart.md) walks through the first API.

Without the CLI, run the smallest example from a checkout: `blood run examples/hello -- --port 8000`.

## A first API

From `examples/hello/hello.blood` (models and service):

```blood
/// What a client sends to the greeting endpoint.
@derive(std.Json, Eq, Show, hemotype.Model)
pub struct Greeting {
    @hemotype.Model(min_len: 1, max_len: 40, description: "Who to greet")
    pub name: str,
}

/// The whole API: one service, two operations.
@derive(http.Api, hemotype.ApiMeta)
pub service Greeter {
    /// Says hello to the world.
    @http.get(path: "/hello")
    fn world() -> str

    /// Says hello to someone by name.
    @http.post(path: "/hello", status: 201)
    @http.body(greeting)
    fn greet(greeting: Greeting) -> Hello
}
```

And the wiring, from the same file:

```blood
pub fn spec() -> hemotype.Spec {
    hemotype.Spec.new("Hello API")
        .version("0.1.0")
        .api(Greeter.Http.contract(), Greeter.Api.meta())
}

pub fn main() -> u8 needs { std.sys.Host } {
    try {
        provide { std.sys.Host, std.tasks.Tasks = std.tasks.PoolTasks, Greeter.Impl, Greeter.Http.App, hemotype.App(move spec()) } {
            hemotype.run_with(spec(), 8000)?
        }
        0
    } catch {
        std.sys.IoError { .. } => 1
    }
}
```

With no further code you get `GET /health`, `GET /openapi.json`, `/docs`, `/reference`, and a
`422 application/problem+json` answer listing every broken rule. Full walk-through: [docs/guide](docs/guide/index.md); recipes for realtime, jobs and deployment are in `docs/guide/recipes/`.

## Feature overview

The full list, with the rows that are only partly done, is in [docs/feature-matrix.md](docs/feature-matrix.md)
(159 done, 17 partial, 10 out of scope).

## What is in v1

- **Routing and parameters**: path, query, header and cookie parameters, JSON, form and multipart bodies, uploads,
  responses with status, streaming, static files, SPA frontend, templates (`pkg/hemotype`, `pkg/multipart`).
- **Validation** from the type and field attributes, all errors in one `422` (RFC 9457 `problem+json`).
- **OpenAPI 3.1** built from the contract, including one response per typed failure; TypeScript types (`pkg/schema`).
- **`/docs` and `/reference`** generated in Blood, no JavaScript needed, try-it in memory (`pkg/docs`).
- **MCP at `/mcp`**: each operation is a tool; a tool call goes through the same validation and auth as REST (`pkg/mcp`).
- **Auth**: API key, Basic, bearer JWT, sessions, OAuth2 password flow, scopes, deny by default, HTTP Digest with a nonce ledger (`SecureAppLedger`), OAuth2/OIDC bearer verification with issuer and audience checks (`pkg/auth`, unaudited).
- **Middleware layers**: CORS, gzip, trusted hosts, HTTPS redirect, request id, access log, rate limit, body limits.
- **Jobs and lifecycle**: retrying job queue with jobs after the response (`AfterResponse`) or after the reply is sent (`AfterSend`), graceful shutdown, readiness, typed settings from env and `.env`.
- **Serving**: `run --workers N|auto` (N reactors, one listener), `run_blocking --blocking-workers N` worker pools for blocking handlers.
- **Live**: SSE (with optional `Last-Event-ID` replay), pull streams, WebSockets and rooms on the REST port (`hemotype.Live`); with `LiveConfig.secure(..)` they are denied by default like REST routes.
- **Observability**: Prometheus-style metrics, opt-in OpenTelemetry spans.
- **CLI**: `hemotype new|dev|run|openapi|routes|gen ts|skill` (`pkg/cli`).
- **Agent skill**: `hemotype skill install` writes a version-matched skill for coding agents (`skills/hemotype/`) to `.agents/skills/hemotype/` (`--claude`: also `.claude/skills/`).

Each package has its own README (`pkg/*/README.md`) with the API and its limits; runnable examples are in
`examples/` (`hello`, `notes`, `files`, `auth`, `agent`, `realtime`).

## Performance

Measured on 2026-12-31 on one Apple M4 Pro laptop (14 cores), loopback, `oha`, 64 connections, three rounds of 10 s;
one Hemotype reactor against FastAPI with one uvicorn worker:

| | Hemotype (1 reactor) | FastAPI (1 worker) |
|---|---:|---:|
| `GET /health`, keep-alive (req/s) | 82,971 | 20,070 |
| Peak memory | 4.8 MB | 101 MB |
| Cold start | 32 ms | 563 ms |
| Artifact | 3.9 MB | 53 MB |

![Requests per second with keep-alive connections](docs/assets/bench/throughput-keepalive.svg)

These are framework-path numbers for a toy endpoint, not a claim about real services. The generator and the server
share one machine, and with many workers the generator is the limit. Method, caveats, new-connection numbers and a
capacity calculator are in [docs/performance.md](docs/performance.md).

## For AI agents

- [`llms.txt`](llms.txt) is an index of the docs; [`llms-full.txt`](llms-full.txt) is all of them in one file.
- [`AGENTS.md`](AGENTS.md) holds the repository rules for coding agents.
- `hemotype skill install` writes a version-matched skill for coding agents into your project
  (`.agents/skills/hemotype/`; `--claude` also writes `.claude/skills/`).
- Every operation is an MCP tool at `/mcp`, behind the same validation and auth as REST.

## Similar to FastAPI, and what is different

FastAPI's own documentation is the reference for how FastAPI behaves; the links point to it. The "Blood feature"
column is what makes the Hemotype column possible.

| Need | FastAPI | Hemotype | Blood feature behind it |
|---|---|---|---|
| Dependencies | `Depends` on route functions, resolved per request ([docs](https://fastapi.tiangolo.com/tutorial/dependencies/)) | Services and `provide`; usable in HTTP, MCP, jobs, CLI and tests; a missing provider is a compile error | Effects (`service`, `layer`, `provide`) |
| Test overrides | `app.dependency_overrides[..]` ([docs](https://fastapi.tiangolo.com/advanced/testing-dependencies/)) | List another layer in the test's `provide` | Layers are values chosen at the root |
| Errors | `HTTPException`, handlers, hand-written `responses=` ([docs](https://fastapi.tiangolo.com/tutorial/handling-errors/)) | `fails { E }` on the op; `@derive(hemotype.Problem)`; every failure is documented in OpenAPI | Typed failures |
| Models and validation | Pydantic `BaseModel` + `Field` ([docs](https://fastapi.tiangolo.com/tutorial/body-fields/)) | `@derive(std.Json, hemotype.Model)` + field attributes; rule placement checked at compile time; values validated per request time | Derivers run at compile time |
| Error format | `422` with a `detail` list ([docs](https://fastapi.tiangolo.com/tutorial/handling-errors/#override-request-validation-exceptions)) | `application/problem+json` with `errors[]` (`loc`, `field`, `rule`, `message`) | Typed schema + generated validator |
| Structure | `APIRouter` ([docs](https://fastapi.tiangolo.com/tutorial/bigger-applications/)) | A `service` per area, nested with `@http.mount` | Services are types, composed with `@http.mount` |
| Middleware | `@app.middleware`, Starlette middleware ([docs](https://fastapi.tiangolo.com/tutorial/middleware/)) | Wrapping layers stacked in `provide` | Layers that need the layer below |
| Background work | `BackgroundTasks` ([docs](https://fastapi.tiangolo.com/tutorial/background-tasks/)) | `hemotype.Jobs` (retries, backoff, cancel); `after_response` | Shareable services |
| Testing | `TestClient` ([docs](https://fastapi.tiangolo.com/tutorial/testing/)) | `http.call(..)` in memory, or the typed `X.Http.Client` | Client derived from the declaration |
| MCP | `app.mcp()` since 0.169 ([docs](https://fastapi.tiangolo.com/tutorial/mcp/)) | `Spec.mcp(..)`; tool calls re-enter the same pipeline, so REST and MCP share auth and validation | One contract feeds every front end |
| Settings | `pydantic-settings` ([docs](https://fastapi.tiangolo.com/advanced/settings/)) | `@derive(config.Config)` + `hemotype.load_settings`; all problems reported at once | Derived config loader |
| Docs UI | Swagger UI and ReDoc from a CDN by default ([docs](https://fastapi.tiangolo.com/tutorial/metadata/#docs-urls)) | Own `/docs` and `/reference`, no CDN, no JavaScript required | Blood packages (`md`, `syntax`, `html`) |
| Deployment | Uvicorn and workers ([docs](https://fastapi.tiangolo.com/deployment/)) | One native binary; `--workers N` reactors in one process; [deployment recipe](docs/guide/recipes/deployment.md) | Compiled executable |

A concept map for people who know FastAPI is in [docs/guide/coming-from-fastapi.md](docs/guide/coming-from-fastapi.md).

## Honest limits

- **Blood is pre-alpha** and pinned to 0.0.28; later releases may break things. Upgrades are deliberate.
- **Crypto is unaudited.** TLS, JWT, hashing and sessions come from Blood packages nobody has audited. Terminate TLS
  in nginx; `hemotype.auth` carries a warning.
- **A trap in a handler exits the process** (status 101); FastAPI answers 500 and keeps running. Run under a supervisor.
- **Blocking handlers**: `run --workers N|auto` starts N reactors in one process on one shared listener, so a slow
  handler no longer stalls every request, but it still holds its reactor. Mark such routes `body_plan: .Worker` and
  serve with `run_blocking --blocking-workers N`; beyond the pool's admission limit the answer is `503` + `Retry-After`.
  `Blocking` (middleware) only warns after the fact. `run_live` (SSE, pull streams, WebSockets, after-send jobs) runs
  **one reactor**: WebSocket sessions use `LivePool(n)` tasks, and extra throughput needs extra processes.
- **No peer address** from pkg/http: rate limits need trusted proxy headers or known API keys, otherwise
  all anonymous clients share one bucket. Rate limits and jobs live in process memory and are lost on restart.
- **After-response jobs**: `AfterResponse` runs jobs after the handler returns but before the reply is written (the
  client waits). `AfterSend` (live entry point, `Jobs.Pool` + `run_jobs`) runs them after the reply is queued. Held
  jobs are lost if the process stops first; jobs are not persisted or scheduled.
- **Auth details**: secrets for sessions and Digest need 32 bytes; plain `SecureApp` refuses a Digest spec (use
  `SecureAppLedger`); routes outside the contract (static, frontend, metrics) are denied unless `Spec.public_prefix` /
  `scopes_for_prefix` say otherwise; the docs cookie is `Secure` unless `Spec.docs_cookie_secure(false)`; the token
  endpoint or identity provider of OAuth2/OIDC is yours (no JWKS). A spec that cannot be served answers a generic 500
  and `run_with` prints the detail once at startup. Live routes are open unless `LiveConfig.secure(..)` is set.
- **Live streams**: `LiveInline` holds the reactor for a whole session (development only); `LivePool(n)` is bounded; no shared bus: hubs, replay buffers and WebSocket rooms live in one process. `Last-Event-ID`
  replay needs `SseReplay`; delivery is at least once.
- **Not implemented**: several `@http.body` parameters in one op; set types (use `Vec<T>` with `unique: true`);
  `Spec` takes no function hooks (custom error handlers are wrapping layers). A request timeout is not listed: FastAPI
  has none either, and a handler cannot be interrupted, which is why blocking work goes to a worker pool.
- Rows that are only partly done are listed in [docs/feature-matrix.md](docs/feature-matrix.md).

## Documentation

| Read | For |
|---|---|
| [docs/README.md](docs/README.md) | Manual home and learning path |
| [docs/install.md](docs/install.md), [docs/quickstart.md](docs/quickstart.md), [docs/troubleshooting.md](docs/troubleshooting.md) | Install and first API |
| [docs/guide](docs/guide/index.md) | Guide and recipes |
| [docs/architecture.md](docs/architecture.md), [docs/faq.md](docs/faq.md) | How it works, common questions |
| [docs/performance.md](docs/performance.md) | Benchmarks and capacity |
| [CHANGELOG.md](CHANGELOG.md), [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md) | Project |

## Status

Hemotype 0.1.0 is the first version. Blood is pre-alpha and Hemotype is pinned to it, so upgrades are deliberate.

## License

MIT, see [LICENSE](LICENSE). Hemotype ships no third-party front-end assets.
