# Changelog

## 0.1.0 (unreleased, local only)

First version. Blood 0.0.28.

- Naming (2026-12-31): package and CLI `hemotype`, env prefix `HEMOTYPE_`, problem types `urn:hemotype:*`.

- **Core** (`hemotype`): derivers `hemotype.Model`, `hemotype.Problem`, `hemotype.ApiMeta`; `Spec`, `App`, `SecureApp`;
  path, query, header and cookie parameters; JSON, form and multipart bodies; uploads; responses, streaming, static
  files, SPA frontend, templates; validation with all errors in one `422 application/problem+json`; `/health`, `/ready`.
- **OpenAPI 3.1** and TypeScript types from the contract (`hemotype.schema`); one response per typed failure.
- **Docs** (`hemotype.docs`): `/docs` and `/reference` generated in Blood, no CDN, no JavaScript required, try-it in memory.
- **MCP** (`hemotype.mcp`): `/mcp` Streamable HTTP, one tool per operation, `search` tool, same auth and validation as REST.
- **Auth** (`hemotype.auth`, unaudited): API key, Basic, bearer JWT, sessions, OAuth2 password flow, scopes, deny by default; HTTP Digest with `NonceLedger` (`SecureAppLedger`); OAuth2/OIDC bearer verification with issuer and audience; 32-byte secrets; `Spec.public_prefix` / `scopes_for_prefix` for routes outside the contract; docs cookie `Secure` by default and cross-site POSTs to the docs 403; a bad spec answers a generic 500 and is logged once at startup.
- **Middleware**: CORS, gzip, trusted hosts, HTTPS redirect, request id, access log, blocking detector, rate limit, body limit.
- **Jobs, lifecycle, settings**: retrying queue (inline and pool), jobs after the response (`AfterResponse`) and after the reply is sent (`AfterSend`), readiness, graceful shutdown, typed settings.
- **Serving**: `run --workers N|auto` (N reactors, one shared listener), blocking handlers on worker pools (`run_blocking`, `--blocking-workers N`).
- **Live**: SSE (with `SseReplay`), pull streams, WebSockets and rooms on the REST port, denied by default once `LiveConfig.secure(..)` is set (`.public_route`, `.scopes`, `LivePool` bounded) (`hemotype.Live`, `run_live`).
- **Observability**: metrics, opt-in OpenTelemetry tracing.
- **CLI** (`hemotype.cli`): `new`, `dev`, `run`, `openapi`, `routes`, `gen ts`, `skill install|print` (bundled agent skill in `skills/hemotype/`).
- **Examples**: `hello`, `auth`, `agent`, `realtime`.
- **Docs**: README, tutorial, FastAPI concept map, recipes (testing, auth, MCP, observability, realtime, jobs, deployment), `docs/check_snippets.py` (every code block is an excerpt of a compiled file), `bench/` harness (no published numbers yet).

Known limits are listed in the README ("Honest limits"). Benchmarks are pending (`bench/`).
