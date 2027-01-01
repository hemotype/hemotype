# Tutorial

Source for the excerpts: `pkg/hemotype/guide_tests.blood` (a small Books API with tests), unless a block names
another file. Blood is not Python: there are no imports (write full paths such as `http.call`), `let` is mutable,
and failures are typed (`fails { E }`).

## 1. A first API

`examples/hello/hello.blood`:

```blood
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

/// The behaviour of the service; tests could swap it for another layer.
pub layer Greeter.Impl: Greeter {
    fn world() -> str { "Hello, world" }

    fn greet(greeting: Greeting) -> Hello {
        let message = "Hello, ${greeting.name}"
        Hello { message: message.clone(), length: message.len() }
    }
}
```

A `service` declares the operations; `@derive(http.Api)` turns it into routes; a `layer` implements it.
Doc comments become the summary shown in `/docs` and OpenAPI. `@derive(hemotype.ApiMeta)` adds the metadata
(`Greeter.Api.meta()`) that `hemotype.Spec` joins with the contract:

```blood
pub fn spec() -> hemotype.Spec {
    hemotype.Spec.new("Hello API")
        .version("0.1.0")
        .api(Greeter.Http.contract(), Greeter.Api.meta())
}
```

Run it: `blood run examples/hello -- --port 8000`, then open http://127.0.0.1:8000/docs.

## 2. Path, query and header parameters

`pkg/hemotype/guide_tests.blood`:

```blood
    /// Lists books, optionally filtered by a word of the title.
    @http.get(path: "/books")
    @http.query_params(limit, q)
    @hemotype.param(limit, ge: 1, le: 50, description: "Page size")
    fn list(limit: Option<u64>, q: Option<str>) -> Vec<GuideBook>

    /// Reads one book.
    @http.get(path: "/books/{id}")
    fn get(id: u64) -> GuideBook fails { std.NotFound }

    /// Echoes the caller's tenant header.
    @http.get(path: "/tenant")
    @http.headers(tenant: "X-Tenant")
    fn tenant(tenant: str) -> str
```

- A `{name}` in the path binds the parameter of the same name; an unbound one is a compile error.
- `@http.query_params(a, b)` marks query parameters; `Option<T>` is optional, a plain type is required.
- `@http.headers(p: "X-Header")` reads a header (cookies: `@http.cookies(p: "sid")`).
- `@hemotype.param(p, ge: 1, description: "..")` adds documented constraints; the App enforces them.

A wrong value never reaches your code (test `guide: path, query and header parameters`):

```blood
assert http.call(.Get, "/books/1x").status == 422
assert http.call(.Get, "/books?limit=0").status == 422
assert http.call(.Get, "/tenant").status == 422
```

## 3. Bodies and models

```blood
/// What a client sends to add a book.
@derive(std.Json, Eq, Show, hemotype.Model)
priv struct GuideDraft {
    @hemotype.Model(min_len: 3, max_len: 40, description: "Book title")
    title: str,
    @hemotype.Model(ge: 1, le: 5)
    rating: u8,
}
```

`@derive(std.Json, hemotype.Model)` gives the JSON codec and the JSON Schema. Field attributes: `min_len`, `max_len`,
`pattern`, `format`, `ge`, `gt`, `le`, `lt`, `multiple_of`, `min_items`, `max_items`, `unique`, `description`,
`example`, `default`, `deprecated`, `read_only`, `write_only`. A rule on the wrong type does not compile. Nested
models need `hemotype.Model` too. The full list and limits are in `pkg/hemotype/README.md`.

The op takes the model with `@http.body(draft)`:

```blood
    /// Adds a book.
    @http.post(path: "/books", status: 201)
    @http.body(draft)
    fn add(draft: GuideDraft) -> GuideBook fails { GuideTaken }
```

## 4. Validation and the 422 format

The App validates before your function runs and reports every broken rule, not only the first. Test
`guide: a broken body answers 422 with every field error` posts `{"title":"ab","rating":9}` and gets
`422 application/problem+json`:

```json
{"type":"urn:hemotype:validation","title":"Unprocessable Content","status":422,"detail":"2 validation error(s)",
 "errors":[{"loc":["body","title"],"field":"title","rule":"min_len","message":"must have at least 3 characters","input":"ab"},
           {"loc":["body","rating"],"field":"rating","rule":"le","message":"must be less than or equal to 5","input":9}]}
```

(Wrapped here for reading; the real body is one line.) `rule` is a stable name (`required`, `type`, `min_len`,
`ge`, `pattern`, `extra`, ...), so clients can branch on it. A body that is not JSON for a JSON operation gets `415`.

![Terminal: a curl POST to /notes with an empty title, and the 422 application/problem+json answer with one error whose loc is body, title and whose rule is min_len.](../assets/term/validation-422.svg)

*From the `notes` example (`examples/notes`), not the Books API.*

## 5. Errors and problem+json

Declare what an operation can fail with. An error type derives `hemotype.Problem`:

```blood
/// Raised when a title is already in the catalog.
@derive(Copy, Show, hemotype.Problem)
@hemotype.Problem(status: 409, description: "The title is already in the catalog.")
priv struct GuideTaken { n: u64 }
```

```blood
    fn add(draft: GuideDraft) -> GuideBook fails { GuideTaken } {
        if draft.title == "Dune" { fail GuideTaken { n: 1 } }
        GuideBook { id: 2, title: draft.title.clone(), stamp: GuideStamp.next() }
    }
```

The client sees `409 application/problem+json`, and `/openapi.json` lists a `409` response for `add`. `std.NotFound`
answers `404`. Test `guide: typed failures become problem+json` checks all three. For a one-off answer, an op that
declares `fails { http.Answered }` can `fail hemotype.problem(404, "note 7 not found")`.

## 6. Services as dependencies

A dependency is another service. The implementation names it in `needs`:

```blood
/// Something the API needs from the outside world: a stamp for new books.
priv service GuideStamp {
    fn next() -> str
}

priv layer GuideStamp.Fixed: GuideStamp {
    fn next() -> str { "stamp-1" }
}

priv layer GuideBooks.Impl: GuideBooks needs { GuideStamp } {
```

The root wires every layer once in `provide { .. }`, and the compiler checks that each `needs` is met:

```blood
provide { GuideStamp.Fixed, GuideBooks.Impl, GuideBooks.Http.App, App(move guide_spec()) } {
```

Forget `GuideStamp.Fixed` and `blood check` answers `missing_provider` (see the README). A capture of that error, from a
small throwaway project:

![Terminal output of blood check: rejected missing_provider, naming the layer that needs a service nothing provides, with a hint to add a layer to the same provide block.](../assets/term/compile-error.svg)

*Capture of a throwaway project with a deliberately missing layer, not the Books API.*

Because a dependency is
not a request parameter, it never appears in OpenAPI. More patterns (shared and parameterized layers, `defer` cleanup,
per-route layers, concurrency caps) are in `pkg/hemotype/di_recipes_tests.blood`.

## 7. Testing

```blood
test "guide: swapping a dependency in provide changes the answer" {
    provide { GuideStamp.Other, GuideBooks.Impl, GuideBooks.Http.App, App(move guide_spec()) } {
        assert guide_text(http.call(.Get, "/books/1")).contains("stamp-test")
    }
}

test "guide: the typed client calls the declaration in memory" {
    provide { GuideStamp.Fixed, GuideBooks.Impl, GuideBooks.Http.App, http.Call.Loopback } {
        let api = GuideBooks.Http.Client { base: "http://local" }
        let book = api.get(1)?
        assert book.title == "Dune"
        assert (try api.get(2)) is .Err(_)
    }
}
```

No socket, no server. More in [recipes/testing.md](recipes/testing.md). The `notes` example's test run:

![Terminal output of blood test examples/notes: ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0.](../assets/term/tests-summary.svg)

*From the `notes` example.*

## 8. The docs UI

The App adds `GET /docs` (interactive), `GET /reference` (printable) and `GET /openapi.json`. They work without
JavaScript; an optional small script of ours adds filtering and try-it. No CDN is used. `Spec.try_it(on)` enables
`POST /docs/try` (off by default; scaffolds enable it only when `HEMOTYPE_ENV=dev`); `Spec.no_docs()` removes the pages.
Details: `pkg/docs/README.md`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/screens/docs-overview-dark.png">
  <img src="../assets/screens/docs-overview.png" alt="The /docs page of the notes example: a sidebar listing the GET, POST, PUT and DELETE operations with a filter box, and the GET /notes operation with its query parameters, constraints and responses.">
</picture>

*From the `notes` example, not the Books API.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/screens/docs-create-note-dark.png">
  <img src="../assets/screens/docs-create-note.png" alt="The POST /notes operation: request body fields and the 201, 409 and 422 responses.">
</picture>

*From the `notes` example.*

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/screens/reference-dark.png">
  <img src="../assets/screens/reference.png" alt="The /reference page of the notes example: the same operations with the GET /notes parameters table and its 200 and 422 responses, with a link back to the interactive docs.">
</picture>

*From the `notes` example.*

## 9. MCP

`Spec.mcp(hemotype.mcp.McpConfig.new())` serves Streamable HTTP at `POST /mcp` on the same port. Each operation is a
tool; a tool call re-enters the same pipeline as REST. See [recipes/mcp.md](recipes/mcp.md).

## 10. Auth

`Spec.security(..)` plus `hemotype.SecureApp` makes every operation require credentials unless it is marked
`public: true`. See [recipes/auth.md](recipes/auth.md). Blood crypto is unaudited.

## 11. Running

`examples/hello/hello.blood`:

```blood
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

`hemotype.run_with` understands `serve` (default), `openapi`, `routes` and `ts DIR`, and the options `--host`,
`--port`, `--workers` (also `HEMOTYPE_HOST`, `HEMOTYPE_PORT`, `HEMOTYPE_WORKERS`). The CLI wraps them:
`hemotype run`, `hemotype openapi --pretty`, `hemotype routes`, `hemotype gen ts`. SIGTERM and SIGINT drain open
requests before exit. `GET /health` always answers `{"status":"ok"}`; `/ready` is the readiness probe
(`hemotype.Readiness` ties it to `Lifecycle`).

`--workers N|auto` starts N reactors in one process on one shared listener. Limits: TLS terminates in nginx (Blood
TLS is unaudited), a trap in a handler exits the process (run under a supervisor), and the server binds
`127.0.0.1` unless `--host` is given. Entry points, nginx, systemd and containers: [recipes/deployment.md](recipes/deployment.md);
live streams: [recipes/realtime.md](recipes/realtime.md); background work: [recipes/jobs.md](recipes/jobs.md).
