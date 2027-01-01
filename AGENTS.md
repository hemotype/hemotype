# AGENTS.md — Hemotype

Hemotype is a web framework for building APIs, written in **Blood** (https://blood-lang.org, https://github.com/anomalyco/blood). It is *similar to
FastAPI, with its mistakes caught by the compiler*. This file is for any agent or person working in this repository.
Read it all before you touch code; it is short on purpose.

## Project rules

1. **Wording.** Never describe Hemotype as identical to, a copy of, a clone of, a port of, or a replica of FastAPI.
   Not in code, comments, docs, names or commit messages. Say "similar to FastAPI" and name the improvement and the
   Blood feature behind it. Comparisons stay factual and sourced; never use FastAPI's logo.
2. **Original work.** Write everything from scratch. Do not copy FastAPI, Starlette or Pydantic code or docs prose.
3. **License:** MIT (`LICENSE`). Third-party assets bundled into binaries need their notices in
   `THIRD_PARTY_NOTICES.md` (today there are none: Hemotype ships no Swagger UI/ReDoc; it has its own `/docs`).
4. **Blood-native.** Prefer Blood packages over non-Blood software. No CDN, no JS libraries. The optional script of
   `/docs` is our own small file, embedded in the binary.
5. **Honesty.** No performance numbers without a reproducible benchmark in `bench/`. Blood TLS/crypto is unaudited:
   production TLS terminates in nginx; JWT code carries a warning. Do not claim a feature works without the command
   output that shows it.
6. **Language.** Code, comments, docs and commit messages in English.
7. **Name.** **Hemotype** in prose and images; `hemotype` in code, CLI, package names and URLs; env prefix
   `HEMOTYPE_`; problem types `urn:hemotype:*`. Never "HemoType" or "Hemo Type".

## Blood toolchain

- Compiler: Blood **0.0.28**, pinned in `workspace.blood` (`toolchain: "0.0.28"`). Binary: `$HOME/.blood/bin/blood`.
  Start every shell with `export PATH="$HOME/.blood/bin:$PATH"` and run `blood` from the repository root.
- Blood is pre-alpha and NOT in most training data. **Never write Blood from memory.** Before writing code read:
  `blood guide` (overview), `blood guide language`, `blood guide effects`, `blood guide ownership`,
  `blood guide traps`, `blood guide testing`. To learn a package API: `blood show SYM --sig`, `blood map 'http.*'`,
  or read its source in `~/.cache/blood/v1/pkgs/<hash>/` (find it with
  `grep -rl "namespace http" ~/.cache/blood/v1/pkgs --include=*.blood | head`).
- If the compiler and any doc disagree, the compiler wins. Fix the doc.

## Blood essentials (verified on 0.0.28)

- No imports: write full dot paths (`std.json.encode`, `http.Response.text`). Never `::`. No `;`. `//` and `///` comments.
- `let` is mutable (there is no `let mut`). Params are read borrows; pass `mut x` / `move x` at call sites.
- `.len()` with parentheses. No `as`: use `x.to_u64()`. Strings: `"$name"`, `"${a.b}"`, `$$` for a literal dollar,
  `r#"..."#` raw strings. `s.push(t)` appends (no `+` on strings).
- Failures: `fn f() -> T fails { E }`, `fail E { .. }`, `?` propagates, `??` defaults, `try { .. } catch { .. }`.
  With several failure types, `try f()` does not build a `Result`; see `blood guide traps`.
- Effects: `service S { fn op() -> T }`, `layer S.Impl: S { .. }`, `layer A.Impl: A needs { B } { .. }` (verified),
  wrapping layers `layer S.Wrap: S needs { S }`. Roots (`main`, tests) wire `provide { L1, L2 } { .. }`.
- `@derive(std.Json, Eq, Show)`; never derive or impl `Clone`/`Copy` by hand (`.clone()` is built in).
- Visibility: functions without `pub`/`priv` count as public for lint; mark helpers `priv fn`. `priv` is
  invisible from another namespace of the same package.
- `test "name" { .. }` blocks; `assert cond`. `test` is a keyword (not a field name).
- `dbg(x)` MOVES `x` and RETURNS it: call it last or on `x.clone()`; as a test's last expression write `let _ = dbg(x)`.
- `http.Response` has no `Show`: print fields (`r.status`, `r.content_type`, `r.body`; `http.Body` has `Show`).
- Loops: `for k in 0..n { .. }`; a `for` with `break v` and `else { default }` is an expression.

## Verified pkg/http facts (0.0.28)

- `@derive(http.Api)` on a `service` gives `{T}.Http.App` (layer), `{T}.Http.Client { base }` (typed client),
  `{T}.Http.contract() -> http.ApiContract`, `{T}.Http.Url`, `{T}.Http.handle`.
  Op attributes: `@http.get/post/put/patch/delete/head/options/query(path: "/x/{id}", status: 201)`,
  `@http.body(p)`, `@http.form(p)`, `@http.raw_body(p)`, `@http.query_params(a, b: "wire")`,
  `@http.query_struct(p)`, `@http.headers(p: "X-Header")`, `@http.cookies(p: "sid")`, `@http.mount(path:)`,
  `@http.request(req)`. Service attribute: `@http.Api(prefix: "/v1", description: "..")`.
- `ApiContract { name, prefix, summary, endpoints: Vec<EndpointContract> }`; `EndpointContract { operation, method,
  path, status, summary, is_public, max_body, route_kind, body_plan, encoding, params: Vec<ParamContract>,
  response_type: str, errors: Vec<str> }`; `ParamContract { name, wire_name, location: http.ParamIn, type_name,
  required, wildcard }`. Summaries come from `///` doc comments. Type names are SHORT (`Note.Draft` -> `Draft`,
  `std.NotFound` -> `NotFound`).
- Errors: `impl http.Status for E { fn status(_e: Self) -> u16 { 409 } }` makes a typed failure answer
  `409 application/problem+json` `{"title":"Conflict","status":409}`. `std.NotFound` -> 404. A body that is not the
  expected JSON -> `422 application/problem+json` with `detail`, `field`, `expected`, `found` (first error only).
  `http.Problem` trait: `fn into_problem(move value: Self) -> http.ProblemDetails`.
- In-memory calls: `http.call(method: http.Method, target: str, headers: str = "", body: str = "") -> http.Response needs { http.App }`.
  Typed client in tests: `provide { X.Impl, X.Http.App, http.Call.Loopback } { let api = X.Http.Client { base: "http://local" } .. }`.
- `http.Response { status: u16, content_type: str, headers: str, body: http.Body }`, `http.Body { Empty, Text(str), Bytes(Vec<u8>), SizedEmpty(u64) }`.
- Serve: `provide { std.sys.Host, X.Impl, X.Http.App } { http.serve(8080)? }` (127.0.0.1 only; `http.serve_with(port,
  http.ServeOptions { addr: http.ANY_ADDR }, { _ => .Continue })` for containers). `http.serve` runs ONE poll reactor;
  a slow handler blocks it. A runtime trap in a handler exits the whole process (status 101).
- `pkg/http` dependency in `package.blood`:
  `Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }` plus grants
  `Grant { via: ["http", "schedule"], source: .Blood, caps: [.Clock] }`, `Grant { via: ["http", "tls"], source: .Blood, caps: [.Fs] }`,
  `Grant { via: ["http", "tls.io"], source: .Blood, caps: [.Fs, .Net] }` (grants go in `workspace.blood` in a workspace).
  `blood pkg add NAME --dry-run` prints the exact lines for any other package.


## Repository layout

```
workspace.blood          members + toolchain pin + grants
pkg/hemotype/            package "hemotype"        core: App, errors, middleware, jobs, health, limits
pkg/schema/              package "hemotype.schema" pure (caps: []): JSON Schema, validation, OpenAPI 3.1, TypeScript
pkg/docs/                package "hemotype.docs"   /docs HTML generated in Blood, try-it in memory
pkg/mcp/                 package "hemotype.mcp"    /mcp tools from the contract, search tool
pkg/auth/                package "hemotype.auth"   API key, bearer, basic, JWT (unaudited), sessions, deny-by-default
pkg/multipart/           package "hemotype.multipart" multipart and urlencoded parsing with limits
pkg/cli/                 package "hemotype.cli"    hemotype new|dev|run|openapi|routes|gen ts|skill|doctor
examples/<name>/         runnable examples, one package each
skills/hemotype/         the agent skill that `hemotype skill install` writes
docs/                    the manual (start at docs/README.md), link and snippet checkers
bench/                   reproducible benchmarks
scripts/                 generators (feature matrix, llms-full.txt, skill, media) and their tests
```

## Gates

Run these from the repository root before every commit that touches what they cover:

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check                                  # prints "ok: check"
BLOOD_NO_VERDICT_CACHE=1 blood test          # 0 refused
blood lint                                   # "ok: 0 lint findings"
python3 docs/check_snippets.py               # every doc code block is an excerpt of a compiled file
python3 docs/check_links.py                  # relative links, anchors, images
python3 scripts/gen_feature_matrix.py --check
python3 scripts/gen_llms.py --check          # llms-full.txt; rerun without --check after doc changes
```

## Conventions

- Test first: a failing test, then the minimal code, then green. Keep files focused (one responsibility).
- Every public item has a `///` doc comment; helpers are `priv fn`. Tests live in `*_tests.blood` next to the code.
- Docs prose: short sentences; every claim is backed by a link, a test name or a measured number; no superlatives.
  Every code block in a doc is an excerpt of a compiled file (`docs/check_snippets.py`).
- Generated files (`docs/feature-matrix.md`, `llms-full.txt`, `pkg/cli/skill_data.blood`) are never edited by hand;
  rerun their script.
- Keep the feature matrix honest: a row is Done only when a named test passes.
- Tests use port 0. Real runs use a free port, and you stop only processes you started.
- Commit messages in English, `area: what` (for example `hemotype: validate query models`).

## Where to find things

- What it is and its honest limits: `README.md`. The manual and its page map: `docs/README.md`.
- API per package: `pkg/*/README.md`. Examples: `examples/*/README.md`.
- Every compared FastAPI feature, status and test: `docs/feature-matrix.md`.
- How to contribute, report a security problem, and what is planned: `CONTRIBUTING.md`, `SECURITY.md`, `ROADMAP.md`.
- A one-file copy of the docs for language models: `llms.txt` (index) and `llms-full.txt`.
