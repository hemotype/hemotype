# Recipe: testing

Blood tests are `test "name" { .. }` blocks next to the code (`*_tests.blood`). Run them with
`BLOOD_NO_VERDICT_CACHE=1 blood test [-k NAME] [--show-output]`.

Source of every excerpt below: `pkg/hemotype/guide_tests.blood`.

## In-memory calls

`http.call(method, target, headers = "", body = "")` runs the whole stack without a socket. Wire the same layers
you serve with (the `App` adds validation and problem answers):

```blood
test "guide: typed failures become problem+json" {
    provide { GuideStamp.Fixed, GuideBooks.Impl, GuideBooks.Http.App, App(move guide_spec()) } {
        let r = http.call(.Post, "/books", "Content-Type: application/json", r#"{"title":"Dune","rating":5}"#)
        assert r.status == 409
        assert r.content_type.starts_with("application/problem+json")
        assert http.call(.Get, "/books/9").status == 404
        let ok = http.call(.Post, "/books", "Content-Type: application/json", r#"{"title":"Emma","rating":4}"#)
        assert ok.status == 201
    }
}
```

`http.Response` has `status`, `content_type`, `headers` and `body` (`.Text(str)`, `.Bytes`, ...). It has no `Show`:
assert on fields. To read a text body:

```blood
priv fn guide_text(r: http.Response) -> str {
    match r.body { .Text(t) => t.clone(), _ => "" }
}
```

## Swap a dependency

List another layer for the service. No override table, no global state:

```blood
test "guide: swapping a dependency in provide changes the answer" {
    provide { GuideStamp.Other, GuideBooks.Impl, GuideBooks.Http.App, App(move guide_spec()) } {
        assert guide_text(http.call(.Get, "/books/1")).contains("stamp-test")
    }
}
```

## Typed client

`X.Http.Client { base }` is generated from the declaration; with `http.Call.Loopback` its calls stay in memory.
A typed failure comes back as `Err`:

```blood
test "guide: the typed client calls the declaration in memory" {
    provide { GuideStamp.Fixed, GuideBooks.Impl, GuideBooks.Http.App, http.Call.Loopback } {
        let api = GuideBooks.Http.Client { base: "http://local" }
        let book = api.get(1)?
        assert book.title == "Dune"
        assert (try api.get(2)) is .Err(_)
    }
}
```

## Time, logs and jobs

- Time: `provide { std.sys.Clock.Test, .. }` lets rate-limit tests move the clock (`pkg/hemotype/mw_ratelimit_tests.blood`).
- Logs: `LogSink.Memory` collects access-log lines; read them with `LogSink.lines()` (`pkg/hemotype/mw_log_tests.blood`).
- Jobs: `Jobs.Inline(JobsConfig.new())` runs jobs inside `Jobs.drain()`, without sleeping (`pkg/hemotype/jobs_tests.blood`).
- Settings: a fixed layer for the settings service (`pkg/hemotype/settings_tests.blood`).
- WebSockets: `WebSocket.memory(..)` feeds scripted frames to a handler (`pkg/hemotype/websocket_tests.blood`).

## The three checks

![Terminal output of blood test examples/notes: ok listed=0 picked=16 executed=16 passed=16 failed=0 skipped=0 refused=0.](../../assets/term/tests-summary.svg)

*From the `notes` example.*

`blood check` (also compiles `main` and code no test reaches), `BLOOD_NO_VERDICT_CACHE=1 blood test`, `blood lint`.
A green `blood test` alone can hide a `main` that does not compile.
