# Hemotype guide

Hemotype is a web framework for building APIs in Blood, similar to FastAPI, with wiring, validation rules and
documented errors checked by the compiler. Nothing here is a benchmark claim; the harness is in `bench/`.

The whole manual, with a learning path and a map of every page, starts at [docs/README.md](../README.md).

Every code block in this guide is an excerpt of a file that compiles (an example or a test) and names that file.

## Read in this order

1. [Tutorial](tutorial.md): first API, parameters, bodies, validation, errors, services, testing, docs, MCP, auth, running.
2. [Coming from FastAPI](coming-from-fastapi.md): a concept map, one row per FastAPI idea.
3. Recipes:
   - [Testing](recipes/testing.md)
   - [Auth](recipes/auth.md)
   - [MCP](recipes/mcp.md)
   - [Observability](recipes/observability.md)
   - [Realtime](recipes/realtime.md)
   - [Jobs](recipes/jobs.md)
   - [Deployment](recipes/deployment.md)

## Where the details live

- Package READMEs: `pkg/hemotype/README.md` (core), `pkg/schema`, `pkg/docs`, `pkg/mcp`, `pkg/auth`, `pkg/multipart`, `pkg/cli`.
- Runnable examples: `examples/hello`, `examples/auth`, `examples/agent`, `examples/realtime`.
- Known limits: the README of the repository ("Honest limits"), the [feature matrix](../feature-matrix.md) (partial rows) and the [roadmap](../../ROADMAP.md).

## Toolchain

Blood 0.0.28 (`export PATH="$HOME/.blood/bin:$PATH"`). The loop used everywhere in this guide:

```sh
blood check                              # compiles code that no test reaches, such as main
BLOOD_NO_VERDICT_CACHE=1 blood test      # runs the tests
blood lint
```
