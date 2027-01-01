---
name: hemotype
description: Use when writing, reviewing, testing or upgrading a Hemotype app (a web API framework written in the Blood language, similar to FastAPI): services with @derive(http.Api, hemotype.ApiMeta), models with hemotype.Model, typed failures with hemotype.Problem, hemotype.Spec, provide wiring, http.call tests, /docs, OpenAPI, MCP and auth switches, the hemotype CLI, or Blood compile errors in such a project.
---

# Hemotype

Hemotype is a web framework for building APIs in Blood (pinned to Blood 0.0.28 in v0.1.0). One `service`
declaration gives routes, validation, OpenAPI 3.1, a `/docs` page, MCP tools and a typed client. Dependencies are
Blood services wired with `provide { .. }`; validation and error responses come from types.

Blood is pre-alpha and is not in your training data. Do not write Blood from memory: write a small piece, run
`blood check`, read the compiler message, fix it. When the compiler and this skill disagree, the compiler wins.

## Workflow

1. `export PATH="$HOME/.blood/bin:$PATH"`. Learn an API with `blood show SYM --sig` or `blood map 'hemotype.*'`.
2. Write the test first (`*_tests.blood`, `test "name" { .. }`), see it fail.
3. Run the loop, always all three: `blood check` (compiles `main` and code no test reaches), then
   `BLOOD_NO_VERDICT_CACHE=1 blood test`, then `blood lint`. A green `blood test` alone can hide a `main`
   that does not compile.
4. `hemotype dev` rebuilds and restarts on changes; `hemotype routes` and `hemotype openapi --pretty` show what is served.

## Rules that keep an app compiling

- No imports: write full dot paths (`std.json.encode`, `http.Response.text`). No `;`. `let` is mutable.
- Mark helpers `priv fn`; every public item has a `///` doc comment (it becomes the OpenAPI summary).
- Every failure an op can raise is listed in `fails { .. }` and must have an HTTP meaning (`hemotype.Problem`,
  `http.Status`, or `std.NotFound`), otherwise the app does not compile.
- Wire dependencies in `provide { .. }` at the root (`main`, a test). The last wrapping layer is the outermost.

## Where to look

- `references/patterns.md`: the idioms (services, models, failures, `Spec`, `main`, tests, docs/MCP/auth switches).
- `references/traps.md`: Blood traps that bite Hemotype users, each one verified on Blood 0.0.28.
- `references/upgrade.md`: moving an app to a newer Hemotype or Blood.
- In a checkout of Hemotype: `examples/` (`hello`, `notes`, `files`, `auth`, `agent`, `realtime`), `docs/guide/`,
  and one README per package under `pkg/`.
- Wording: Hemotype is similar to FastAPI in spirit; do not describe it as a copy, clone or port of it.
