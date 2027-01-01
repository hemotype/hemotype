# FAQ

Short answers with a link to the page that backs them.

1. [Can I build a REST API in Blood?](#can-i-build-a-rest-api-in-blood)
2. [Is Hemotype ready for production?](#is-hemotype-ready-for-production)
3. [Which platforms does it run on?](#which-platforms-does-it-run-on)
4. [How does it compare with FastAPI?](#how-does-it-compare-with-fastapi)
5. [Does it support MCP?](#does-it-support-mcp)
6. [How do I deploy it?](#how-do-i-deploy-it)
7. [What does "checked at compile time" mean?](#what-does-checked-at-compile-time-mean)
8. [How fast is it?](#how-fast-is-it)
9. [What is the license?](#what-is-the-license)
10. [Is it secure?](#is-it-secure)
11. [What happens when a handler crashes?](#what-happens-when-a-handler-crashes)
12. [Can I use a database?](#can-i-use-a-database)
13. [Can I run background jobs?](#can-i-run-background-jobs)
14. [Does it support WebSockets and streaming?](#does-it-support-websockets-and-streaming)
15. [How do I test my API?](#how-do-i-test-my-api)
16. [How do I generate a TypeScript client?](#how-do-i-generate-a-typescript-client)
17. [Why Blood?](#why-blood)
18. [How do I contribute?](#how-do-i-contribute)
19. [Something fails to build. Where do I look?](#something-fails-to-build-where-do-i-look)

## Can I build a REST API in Blood?

Yes. Declare a `service` with `@http.get`/`@http.post` operations and models with `hemotype.Model`; you get routes,
validation, OpenAPI 3.1 and `/docs`. Start with the [quick start](quickstart.md) or the [tutorial](guide/tutorial.md).

## Is Hemotype ready for production?

Not yet. It is version 0.1.0, local only, on a pre-alpha language pinned to Blood 0.0.28. Crypto and TLS come from
unaudited packages. The list is in the [honest limits](../README.md#honest-limits); the status of each feature is in the
[feature matrix](feature-matrix.md).

## Which platforms does it run on?

Blood's README lists macOS 15 or later on Apple Silicon (needs the Xcode Command Line Tools), Linux x86-64 and Linux
arm64 (both need glibc 2.27 or later and Clang 16 or later), and Windows 10/11 as experimental. Source:
[Blood README, "Get started"](https://github.com/anomalyco/blood#get-started), checked 2026-12-31. The benchmarks ran on macOS ([performance](performance.md)). Setup is in
[install](install.md).

## How does it compare with FastAPI?

It is similar to FastAPI in what it offers. The differences come from Blood features: dependencies are effects
(`service`, `layer`, `provide`), so a missing provider is a compile error and the same services serve HTTP, MCP, jobs,
CLI and tests; typed failures (`fails { E }`) are documented in OpenAPI automatically; derivers check models and
handler signatures at compile time; the app is one native binary. The full table is
[Coming from FastAPI](guide/coming-from-fastapi.md). FastAPI does things Hemotype does not, such as running on
Python's ecosystem and answering 500 after an unexpected error.

## Does it support MCP?

Yes. Each operation is a tool at `/mcp`, and a tool call goes through the same auth and validation as the REST
route. See the [MCP recipe](guide/recipes/mcp.md) and [architecture](architecture.md#request-path).

## How do I deploy it?

Build one binary, run it on a private address and terminate TLS in nginx. Choose the entry point (`run`, `run_live`,
`run_blocking`) by what your routes need. See the [deployment recipe](guide/recipes/deployment.md).

## What does "checked at compile time" mean?

`blood check` rejects a missing provider, a nested model without `hemotype.Model`, an error type without
`hemotype.Problem`, a wrong handler signature, an unbound path parameter and a validation rule on the wrong type.
Real messages are in the [README](../README.md#mistakes-are-caught-at-compile-time). Fixes for common messages:
[troubleshooting](troubleshooting.md).

## How fast is it?

On one Apple M4 Pro laptop with `ab -c 32` over loopback, `examples/hello` on one reactor served 19 798 `GET /health`
requests per second with a new connection each, against 11 907 for a FastAPI 0.170.8 app on one uvicorn worker. These
are toy-endpoint numbers; method and caveats are in [performance](performance.md) and
[bench/README.md](../bench/README.md).

## What is the license?

MIT. See [LICENSE](../LICENSE).

## Is it secure?

It has deny-by-default routes, API key, Basic, JWT, sessions, scopes and CSRF checks, but the crypto and TLS packages
are unaudited, OAuth2/OIDC verification is HS256 only, and there is no peer IP, so rate limits need trusted proxy
headers or known keys. See the [auth recipe](guide/recipes/auth.md) and [pkg/auth](../pkg/auth/README.md).

## What happens when a handler crashes?

A trap in a handler exits the process (status 101); FastAPI answers 500 and keeps running. Run Hemotype under a
supervisor. See [honest limits](../README.md#honest-limits) and the
[deployment recipe](guide/recipes/deployment.md).

## Can I use a database?

Blood has `sql.pg` and `sql.sqlite` packages (see `workspace.blood`), and `examples/notes` runs on SQLite or PostgreSQL (its compose file uses the
shared dev hub). Hemotype itself has no ORM. Start from [examples/notes](../examples/notes).

## Can I run background jobs?

Yes: `hemotype.Jobs` has retries, backoff, cancel and a concurrency cap. Jobs live in process memory and are lost on
restart; `AfterSend` works only with `run_live`. See the [jobs recipe](guide/recipes/jobs.md).

## Does it support WebSockets and streaming?

Yes: SSE (with `Last-Event-ID` replay), pull streams and WebSockets on the REST port through `run_live`, which runs
one reactor. The routes of the realtime example are open. See the [realtime recipe](guide/recipes/realtime.md).

## How do I test my API?

Call the app in memory with `http.call(..)` or the typed client, and swap a dependency by listing another layer in
`provide`. See the [testing recipe](guide/recipes/testing.md).

## How do I generate a TypeScript client?

Run `hemotype gen ts` on your app. See [pkg/cli](../pkg/cli/README.md) and the [tutorial](guide/tutorial.md).

## Why Blood?

Blood has effects, typed failures and compile-time derivers, which is what lets the compiler check wiring, models and
handler signatures. Blood is pre-alpha, so that is also the main risk. The reasoning is in
[architecture](architecture.md#why-wiring-is-checked-at-compile-time) and [Blood](https://blood-lang.org).

## How do I contribute?

Read [AGENTS.md](../AGENTS.md) for the rules and the verified Blood facts, and [CONTRIBUTING.md](../CONTRIBUTING.md) for the
conventions. Before a change, run `blood check`, `BLOOD_NO_VERDICT_CACHE=1 blood test` and `blood lint`.

## Something fails to build. Where do I look?

Start with [troubleshooting](troubleshooting.md), then the package README of the feature you use (see the
[manual map](README.md#api-reference-package-readmes)).
