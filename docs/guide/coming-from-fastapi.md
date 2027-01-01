# Coming from FastAPI

Hemotype is similar to FastAPI in what it offers: typed routes, generated OpenAPI and docs, validation, dependencies,
background work, WebSockets, testing and MCP. It differs in where mistakes are caught. Blood has effects, typed
failures and compile-time derivers, so a missing dependency or an unbound path parameter is a compile error, and
the failures an operation declares with `fails` are part of its signature (validation 422s are produced by the
App, and a trap in a handler still exits the process). FastAPI's own documentation is the reference for FastAPI;
the links below point to it. The rows say plainly where FastAPI is ahead or Hemotype has no equivalent; the full
inventory, with a test name per row, is in [the feature matrix](../feature-matrix.md).

## Side by side

| Idea | FastAPI | Hemotype | What Blood adds |
|---|---|---|---|
| Routing | [`@app.get("/x/{id}")`](https://fastapi.tiangolo.com/tutorial/first-steps/) on a function | A `service` op with `@http.get(path: "/x/{id}")`; `@derive(http.Api, hemotype.ApiMeta)` | Derivers: the same declaration also feeds MCP tools, TypeScript types and a typed client, besides routes, OpenAPI and docs (FastAPI derives the last two as well) |
| Router groups | [`APIRouter`](https://fastapi.tiangolo.com/tutorial/bigger-applications/) | One `service` per area, nested by a root service with `@http.mount(path: "/")` | Compile-time checks: wiring is a list in `provide`, there are no imports to cycle |
| Path parameters | [Path params](https://fastapi.tiangolo.com/tutorial/path-params/) | `{id}` in the path binds the parameter `id` | Compile-time check: an unbound `{name}` does not compile |
| Query parameters | [`Query(ge=1)`](https://fastapi.tiangolo.com/tutorial/query-params-str-validations/) | `@http.query_params(a, b)` and `@hemotype.param(a, ge: 1)` | Derivers read the constraints; a rule on the wrong type does not compile |
| Header and cookie parameters | [`Header`, `Cookie`](https://fastapi.tiangolo.com/tutorial/header-params/) | `@http.headers(p: "X-Header")`, `@http.cookies(p: "sid")` | Typed failures: a wrong value is a 422 before your code runs. FastAPI is ahead: no underscore-to-hyphen mapping, no repeated headers as a list |
| Request bodies | [`BaseModel`](https://fastapi.tiangolo.com/tutorial/body/) | `@derive(std.Json, hemotype.Model)` struct, taken with `@http.body(draft)` | Derivers: codec and JSON Schema come from the struct. FastAPI is ahead: one body per operation (wrap several in a struct) |
| Field rules | [`Field`](https://fastapi.tiangolo.com/tutorial/body-fields/) | `@hemotype.Model(min_len: 3, ..)` on fields | Compile-time check of rule against field type |
| Response models | [`response_model`](https://fastapi.tiangolo.com/tutorial/response-model/) | The return type of the operation | One typed result; output structs filter fields. No per-call include/exclude lists |
| Validation errors | [422 with a `detail` list](https://fastapi.tiangolo.com/tutorial/handling-errors/) | `422 application/problem+json` (RFC 9457) with `errors[]`: `loc`, `field`, `rule`, `message`, `input` | Typed failures: `rule` is a stable name clients can branch on |
| Error responses | [`HTTPException`](https://fastapi.tiangolo.com/tutorial/handling-errors/) | `fails { E }` with `@derive(hemotype.Problem)`, or `fail hemotype.problem(status, detail)` | Typed failures: the error type is in the signature and OpenAPI lists its status |
| Exception handlers | [`@app.exception_handler`](https://fastapi.tiangolo.com/tutorial/handling-errors/) | A wrapping layer that reads `problem_of(resp)` and rewrites it | Effects: the layer lists what it needs. There is no handler hook on `Spec` |
| Dependencies | [`Depends`](https://fastapi.tiangolo.com/tutorial/dependencies/) | A `service` the layer lists in `needs { .. }`, wired in `provide { .. }` | Effects/services: checked at compile time (`missing_provider`); not a request parameter, so usable outside routes |
| Dependency overrides | [`dependency_overrides`](https://fastapi.tiangolo.com/advanced/testing-dependencies/) | List another layer in the test's `provide` | Services: no override table or global state |
| Dependencies with `yield` | [docs](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/) | A layer `defer` (a plain function call) | Effects. There is no separate request scope |
| Background tasks | [`BackgroundTasks`](https://fastapi.tiangolo.com/tutorial/background-tasks/) (run after the response is returned) | `hemotype.Jobs`: `enqueue`, `after_response`, retries, cancel, status. `AfterResponse` runs jobs before the reply is written; the closer match is `AfterSend` + `Jobs.Pool` + `run_jobs` + `run_live`, which serves one reactor | Services: a job's dependencies are ordinary services; retries and cancel come with the queue. Queue state is in the process, jobs are lost on restart |
| Lifespan | [Lifespan events](https://fastapi.tiangolo.com/advanced/events/) | Layer `let` steps in the root `provide`, plus `defer`; `Lifecycle` for readiness | Effects: startup and cleanup are part of the wiring |
| Middleware | [Middleware](https://fastapi.tiangolo.com/tutorial/middleware/) | A wrapping layer `layer L: http.App needs { http.App }`; built in: `Cors`, `Gzip`, `TrustedHost`, `HttpsRedirect`, `RequestId`, `AccessLog`, `RateLimit`, `BodyLimit` | Effects: each layer's needs are checked. The last layer in `provide` is the outermost |
| Security schemes | [Security](https://fastapi.tiangolo.com/tutorial/security/) | `Spec.security(AuthConfig)` + `hemotype.SecureApp`; scopes with `@hemotype.op(scopes: "read")` | Deny by default, `public: true` opts out. OAuth2 and OpenID schemes verify the bearer JWT; the token endpoint and identity provider are yours (no JWKS). Blood crypto is unaudited |
| OpenAPI and docs UI | [`/docs`, `/redoc`](https://fastapi.tiangolo.com/tutorial/metadata/) | `/openapi.json`, `/docs` and a printable `/reference`, no CDN | Derivers build the document at compile time. FastAPI is ahead: ReDoc is not bundled; fewer Swagger UI options |
| WebSockets | [WebSockets](https://fastapi.tiangolo.com/advanced/websockets/) | `WsApp` layer served by `hemotype.Live` on the same port; rooms with `hemotype.WsHub` | Effects. One reactor for live routes; no bus across processes |
| Server-sent events | [Server-Sent Events](https://fastapi.tiangolo.com/tutorial/server-sent-events/) (added in FastAPI 0.135.0) | `http.SseHub` topics, `LiveConfig.sse(..)`, `hemotype.sse/jsonl/stream_*` | Typed frames; see [recipes/realtime.md](recipes/realtime.md) |
| File uploads | [`UploadFile`](https://fastapi.tiangolo.com/tutorial/request-files/) | Multipart form structs with an `Upload` value (`examples/files`) | Derivers decode the form. FastAPI is ahead: no file-like object with seek/read/close; `Upload.spool` writes to disk |
| Static files | [`StaticFiles`](https://fastapi.tiangolo.com/tutorial/static-files/) | `hemotype.Static(..)`, `hemotype.Frontend(..)` | Served from the same binary |
| Testing | [`TestClient`](https://fastapi.tiangolo.com/tutorial/testing/) | `http.call(.Get, "/x")` inside `provide { .. }`, or the typed `X.Http.Client` with `http.Call.Loopback` | Services: no socket and no async client; the test uses the layers production uses |
| Settings | [Settings](https://fastapi.tiangolo.com/advanced/settings/) | `@derive(config.Config)` struct + `hemotype.load_settings(".env", [keys])` | Derivers; secrets are `std.Redacted<str>`; env wins over `.env` |
| CLI and deployment | [`uvicorn app:app --workers N`](https://fastapi.tiangolo.com/deployment/) | One binary: `hemotype run --workers N`, `openapi`, `routes`, `gen ts` | One binary. uvicorn workers are separate processes; Hemotype reactors share one process, so a trap in one reactor ends the whole process. FastAPI is ahead: live routes serve one reactor; no hosting service (see [recipes/deployment.md](recipes/deployment.md)) |
| MCP | [`app.mcp()`](https://fastapi.tiangolo.com/tutorial/mcp/) | `Spec.mcp(hemotype.mcp.McpConfig.new())` | Derivers: one tool per operation, calls re-enter the same pipeline, so auth and validation match REST. JSON responses only; API-key auth only |
| Runtime model | `async def`, or plain `def` run in a [threadpool](https://fastapi.tiangolo.com/async/) | Plain operations on one reactor; a blocking route can be marked `body_plan: .Worker` and served with `run_blocking` | FastAPI is ahead: a plain `def` handler never blocks the server, while a blocking Hemotype handler blocks its reactor unless marked `.Worker` (bounded pool, `503` beyond it). A trap in a handler exits the process where FastAPI answers 500 |

## Paired examples

The FastAPI side is a short illustration of the idea; the Hemotype side is an excerpt of code that compiles in this
repository (`python3 docs/check_snippets.py` checks it).

### A path parameter with validation

FastAPI ([docs](https://fastapi.tiangolo.com/tutorial/path-params-numeric-validations/)):

```python
from typing import Annotated

from fastapi import FastAPI, Path

app = FastAPI()

@app.get("/notes/{id}")
def read_note(id: Annotated[int, Path(ge=1)]):
    return find_note(id)
```

From `examples/notes/notes.blood` (Hemotype):

```blood
    /// Read one note.
    @http.get(path: "/notes/{id}")
    @hemotype.param(id, ge: 1)
    fn get(id: u64) -> Note fails { std.NotFound, http.Answered }
```

Blood feature: the path name is checked against the parameter at compile time, and `std.NotFound` is part of the type.

### A request body model

FastAPI ([docs](https://fastapi.tiangolo.com/tutorial/body/)):

```python
from pydantic import BaseModel, Field

class Draft(BaseModel):
    title: str = Field(min_length=3, max_length=40)
    rating: int = Field(ge=1, le=5)
```

From `pkg/hemotype/guide_tests.blood` (Hemotype):

```blood
@derive(std.Json, Eq, Show, hemotype.Model)
priv struct GuideDraft {
    @hemotype.Model(min_len: 3, max_len: 40, description: "Book title")
    title: str,
    @hemotype.Model(ge: 1, le: 5)
    rating: u8,
}
```

Blood feature: derivers produce the codec and the JSON Schema; a rule on the wrong type does not compile.

### A dependency

FastAPI ([docs](https://fastapi.tiangolo.com/tutorial/dependencies/)):

```python
from typing import Annotated

from fastapi import Depends

def get_stamp() -> str:
    return "stamp-1"

@app.get("/books/{id}")
def read_book(id: int, stamp: Annotated[str, Depends(get_stamp)]): ...
```

From `pkg/hemotype/guide_tests.blood` (Hemotype):

```blood
priv service GuideStamp {
    fn next() -> str
}

priv layer GuideStamp.Fixed: GuideStamp {
    fn next() -> str { "stamp-1" }
}

priv layer GuideBooks.Impl: GuideBooks needs { GuideStamp } {
        GuideBook { id: 2, title: draft.title.clone(), stamp: GuideStamp.next() }
```

The excerpt is partial: the last line is from the body of `add`, inside `GuideBooks.Impl`. Blood feature: services and `needs`; the compiler rejects a `provide` that omits `GuideStamp` (`missing_provider`).

### An error response

FastAPI ([docs](https://fastapi.tiangolo.com/tutorial/handling-errors/)):

```python
from fastapi import HTTPException

@app.post("/books", status_code=201)
def add(draft: Draft):
    if draft.title == "Dune":
        raise HTTPException(status_code=409, detail="taken")
```

From `pkg/hemotype/guide_tests.blood` (Hemotype):

```blood
@derive(Copy, Show, hemotype.Problem)
@hemotype.Problem(status: 409, description: "The title is already in the catalog.")
priv struct GuideTaken { n: u64 }
```

```blood
    fn add(draft: GuideDraft) -> GuideBook fails { GuideTaken } {
        if draft.title == "Dune" { fail GuideTaken { n: 1 } }
```

Blood feature: typed failures; `fails { GuideTaken }` puts the 409 in the signature and in `/openapi.json`.

### A background job

FastAPI ([docs](https://fastapi.tiangolo.com/tutorial/background-tasks/)):

```python
from fastapi import BackgroundTasks

@app.post("/orders", status_code=201)
def place(tasks: BackgroundTasks):
    tasks.add_task(send_receipt)
    return "ok"
```

FastAPI runs the task after the response is returned. The `after_response` example below is **not** equivalent:
with the `AfterResponse` layer the job runs when the handler has returned and **before the reply is written**, so
the client waits for it (it exists so the same code works on every entry point).

From `pkg/hemotype/jobs_tests.blood` (Hemotype):

```blood
priv layer Orders.Impl: Orders needs { Jobs, Probe } {
    fn place() -> str {
        let _ = Jobs.after_response("receipt", "")
        Probe.note("handler")
        "ok"
    }
}
```

The closer equivalent is `AfterSend` with `Jobs.Pool`, `run_jobs` in a `fork`, and the `run_live` entry point: jobs
are held until the reply is written, then run on worker threads. The handler code is the same; only the wiring
changes.

From `pkg/hemotype/after_send_tests.blood` (Hemotype, wiring):

```blood
        AsLog.Memory, AsWork, Jobs.Pool(JobsConfig.new().with_concurrency(2)), AsOrders.Impl, AsOrders.Http.App, App(move Spec.new("As")),
        NoStreams, NoWs, LiveInline, http.Exchange.FromApp, AfterSend,
```

Limit: `run_live` serves one reactor, and held jobs are lost if the process stops before the reply closes.
Blood feature: `Jobs` is a service in `needs`, so the handler is unchanged between wirings. Details:
[recipes/jobs.md](recipes/jobs.md).

### A test

FastAPI ([docs](https://fastapi.tiangolo.com/tutorial/testing/)):

```python
from fastapi.testclient import TestClient

def test_stamp():
    app.dependency_overrides[get_stamp] = lambda: "stamp-test"
    assert "stamp-test" in TestClient(app).get("/books/1").text
    app.dependency_overrides = {}
```

From `pkg/hemotype/guide_tests.blood` (Hemotype):

```blood
test "guide: swapping a dependency in provide changes the answer" {
    provide { GuideStamp.Other, GuideBooks.Impl, GuideBooks.Http.App, App(move guide_spec()) } {
        assert guide_text(http.call(.Get, "/books/1")).contains("stamp-test")
    }
}
```

Blood feature: effects and services; the override is another layer in `provide`, there is no override table to reset afterwards, because the layer list belongs to that test block. FastAPI's override is a dict on the app that the test must reset.

## Things that are different

- There is no `async`/`await` split. Handlers are plain operations on one reactor, so a blocking handler
  blocks the server (the `Blocking` layer warns about it afterwards).
- A runtime trap in a handler exits the whole process; FastAPI answers 500. Typed failures are the normal route
  for bad input, and the validator runs before your code.
- Declarations live in one place. The `service` also feeds MCP tools, TypeScript types and the typed client, so those
  are not written by hand; the wiring is checked at compile time, but the bodies of your handlers are still yours to keep correct.
- Wiring is explicit. Everything a layer uses appears in `needs` and in a `provide` list, so tests swap
  behavior the same way production does.
