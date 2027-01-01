# Hemotype manual

Hemotype is a web framework for APIs written in [Blood](https://blood-lang.org). It is similar to FastAPI in what it
offers, and Blood lets the compiler check wiring, models and handler signatures. This is the manual; it is meant to be
read on GitHub. Hemotype is version 0.1.0, local only, on Blood 0.0.28 (pre-alpha). Read the
[honest limits](../README.md#honest-limits) before you build on it.

## Learning path

1. [Install](install.md): Blood 0.0.28 and the `hemotype` CLI.
2. [Quick start](quickstart.md): a first API running in a few minutes.
3. [Tutorial](guide/tutorial.md): parameters, bodies, validation, errors, services, testing, docs, MCP, auth.
4. [Coming from FastAPI](guide/coming-from-fastapi.md): one row per FastAPI idea.
5. [Testing recipe](guide/recipes/testing.md): call the app in memory and swap dependencies.
6. [Auth recipe](guide/recipes/auth.md): API keys, JWT, sessions, scopes.
7. [MCP recipe](guide/recipes/mcp.md): expose operations as tools.
8. [Deployment recipe](guide/recipes/deployment.md): one binary behind nginx.
9. [Architecture](architecture.md): how a request travels and how the packages fit.
10. [FAQ](faq.md): short answers with links.

## Map of the manual

| Page | What it covers |
|---|---|
| [Install](install.md) | Toolchain and CLI setup |
| [Quick start](quickstart.md) | First API |
| [Troubleshooting](troubleshooting.md) | Common errors and fixes |
| [Guide index](guide/index.md) | Reading order of the guide |
| [Tutorial](guide/tutorial.md) | From first route to running service |
| [Coming from FastAPI](guide/coming-from-fastapi.md) | Concept map |
| [Recipe: testing](guide/recipes/testing.md) | In-memory tests, overrides |
| [Recipe: auth](guide/recipes/auth.md) | Authentication and authorization |
| [Recipe: MCP](guide/recipes/mcp.md) | Tools from operations |
| [Recipe: observability](guide/recipes/observability.md) | Logs, metrics, tracing |
| [Recipe: realtime](guide/recipes/realtime.md) | SSE and WebSockets |
| [Recipe: jobs](guide/recipes/jobs.md) | Background jobs |
| [Recipe: deployment](guide/recipes/deployment.md) | Entry points, workers, nginx |
| [Architecture](architecture.md) | Request path and package map |
| [FAQ](faq.md) | Frequently asked questions |
| [Feature matrix](feature-matrix.md) | Every compared feature, status and test |
| [Performance](performance.md) | Benchmarks against a FastAPI app |

## API reference (package READMEs)

| Package | Reference |
|---|---|
| `hemotype` (core) | [pkg/hemotype/README.md](../pkg/hemotype/README.md) |
| `hemotype.schema` | [pkg/schema/README.md](../pkg/schema/README.md) |
| `hemotype.docs` | [pkg/docs/README.md](../pkg/docs/README.md) |
| `hemotype.mcp` | [pkg/mcp/README.md](../pkg/mcp/README.md) |
| `hemotype.auth` | [pkg/auth/README.md](../pkg/auth/README.md) |
| `hemotype.multipart` | [pkg/multipart/README.md](../pkg/multipart/README.md) |
| `hemotype.cli` | [pkg/cli/README.md](../pkg/cli/README.md) |

Runnable examples live in `examples/` (`hello`, `notes`, `files`, `auth`, `agent`, `realtime`). Benchmark method:
[bench/README.md](../bench/README.md).
