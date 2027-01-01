# Hemotype patterns

Every sample is an excerpt of a file that compiles; the file is named above it.

## One service per area

`examples/hello/hello.blood`: models and the service. `@derive(http.Api, hemotype.ApiMeta)` generates the routes
(`Greeter.Http.App`), the contract (`Greeter.Http.contract()`), the typed client (`Greeter.Http.Client`) and the
metadata for docs (`Greeter.Api.meta()`).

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

Parameters: path (`{id}` in the path binds the parameter of the same name), query (`@http.query_params(q, limit)`),
headers (`@http.headers(p: "X-Header")`), cookies, `@http.body(p)`, `@http.form(p)`. Field rules
(`min_len`, `max_len`, `ge`, `le`, `format: "email"`, `max_items`, `description`, `example`) go in
`@hemotype.Model(..)` on a field or `@hemotype.param(..)` on an op. A rule on the wrong type is a compile error.
`examples/notes/model.blood` and `examples/notes/notes.blood` show all of them.

## The implementation is a layer

`examples/notes/notes.blood`: `Notes.Impl` needs a `Store` service, so the storage can be swapped (memory, SQLite,
PostgreSQL) without touching the API.

```blood
/// The notes API on top of whichever `Store` layer is provided.
pub layer Notes.Impl: Notes needs { Store } {
    fn get(id: u64) -> Note fails { std.NotFound, http.Answered } { nt_get(id)? }
```

## Typed failures

`examples/notes/model.blood`: a failure type derives `hemotype.Problem` and says its status. The op lists it in
`fails { .. }` (see `create` in `examples/notes/notes.blood`) and the OpenAPI document gets one response for it.

```blood
/// Another note already has this title.
@derive(Copy, Show, hemotype.Problem)
@hemotype.Problem(status: 409, description: "Another note already has this title.")
pub struct TitleTaken { n: u64 }
```

`std.NotFound` answers 404. A body that is not valid answers `422 application/problem+json` listing every broken
rule. `fails { http.Answered }` lets a layer answer with its own problem (`hemotype.problem(503, "..")`).

## Spec and main

`examples/hello/hello.blood`: `Spec` describes the app; `main` wires the layers. `main` provides
`std.tasks.PoolTasks` (it runs the reactors of `--workers N`), then your layers, then `hemotype.App`.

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

`hemotype.run_with` serves the app and also answers the `openapi`, `routes` and `gen ts` commands of the CLI.
Several services: one root service mounts the others with `@http.mount`; the contract merges all endpoints.

## Switches on Spec

- Docs: `/docs` and `/reference` are on by default; `.no_docs()` turns them off, `.try_it(false)` removes the
  in-memory try-it form, `.docs(DocsConfig)` configures them.
- MCP: `.mcp(hemotype.mcp.McpConfig.new().with_name("tickets").with_require_auth(true))` serves `/mcp`; each
  operation is a tool and goes through the same validation and auth as REST (`examples/agent/agent.blood`).
- Auth: `.security(hemotype.auth.AuthConfig.new().bearer_jwt("bearer", secret, "").api_key(..))` with
  `hemotype.SecureApp` makes every operation require credentials unless `@http.get(path:, public: true)`;
  scopes go in `@hemotype.op(scopes: "read")` (`examples/auth/auth.blood`). `hemotype.auth` is unaudited:
  terminate TLS in nginx.
- Other: `.openapi_url(..)`, `.health_url(..)`, `.strict_json(true)`, `.rate_limits(..)`, `.root_path(..)`.
- Observability (opt-in): `Metrics(MetricsConfig.default())` serves `/metrics`; `Tracing(cfg)` records spans.
  See `docs/guide/recipes/observability.md`.

## Tests

`examples/hello/hello_tests.blood`: `http.call` runs the whole stack in memory, no socket.

```blood
test "POST /hello rejects an empty name with 422" {
    provide { Greeter.Impl, Greeter.Http.App, hemotype.App(move spec()) } {
        let r = http.call(.Post, "/hello", "Content-Type: application/json", r#"{"name":""}"#)
        assert r.status == 422
        assert r.content_type.starts_with("application/problem+json")
    }
}
```

To swap a dependency, list another layer for the service in the test's `provide` (no override table). The typed
client works in memory with `http.Call.Loopback`: `let api = X.Http.Client { base: "http://local" }`
(`docs/guide/recipes/testing.md`, fixture `pkg/hemotype/guide_tests.blood`). `http.Response` has no `Show`: assert
on `status`, `content_type`, `body`.
Use port 0 for any test that really listens.
