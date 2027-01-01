# hemotype.mcp

Pure package (`caps: []`, depends on `hemotype.schema` only; no `http`, no `hemotype`). It turns an
`hemotype.schema.OpenApi` model and JSON-RPC bytes into replies, or into a `CallPlan` the host runs through its own
request pipeline (so MCP calls get the same validation and auth as REST), then `finish` wraps the answer.

## Protocol

Streamable HTTP, JSON responses only (no SSE, no sessions, no batching, no `GET`/`DELETE`). Versions answered
(`supported_versions()`): `2026-07-28`, `2025-11-25`, `2025-06-18`, `2025-03-26`.
- `initialize` (the 2025 era) echoes the client's version when it is one of the three 2025 ones, else answers `2025-11-25`;
  `capabilities.tools.listChanged` is `false`; no `Mcp-Session-Id` is ever minted.
- `2026-07-28` (stateless): a request whose `params._meta["io.modelcontextprotocol/protocolVersion"]` is `2026-07-28`
  gets `resultType: "complete"` on its results and `ttlMs`/`cacheScope` on `tools/list`; `server/discover` is answered
  for every request. An unknown `_meta` version gets JSON-RPC error `-32022` with `data.supported`.
- Specification pages read (2026-12-31): https://modelcontextprotocol.io/specification/ (latest = `2026-07-28`),
  https://modelcontextprotocol.io/specification/2026-07-28/changelog.md,
  https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http.md,
  https://modelcontextprotocol.io/specification/2026-07-28/server/tools.md,
  https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization.md,
  https://modelcontextprotocol.io/specification/2026-07-28/schema.md (`DiscoverResult`),
  https://modelcontextprotocol.io/specification/2025-06-18/basic/lifecycle.md (initialize, version negotiation).

## Public API

- `McpConfig.new() -> McpConfig` and `with_path`, `with_name`, `with_version`, `with_instructions`, `with_include`,
  `with_exclude` (operation ids), `with_search_tool`, `with_require_auth`, `with_public_url`, `with_allowed_origins`.
  Defaults: path `/mcp`, name/version from the OpenAPI `info`, search tool on.
- `Tool { name, title, description, input_schema_json, output_schema_json, read_only, destructive, idempotent, open_world }`
  and `Tool.to_json(t) -> str` (the `tools/list` entry, with `annotations`).
- `tools(doc, cfg) -> Vec<Tool>`: `search` first, then one tool per exposed operation (see Tools below).
- `Step { Reply { json }, Accepted, Call { plan } }`, `CallPlan { id_json, tool, method, target, headers, body, modern }`
  (`method` upper-case, `headers` raw `Name: value\r\n` lines).
- `handle(doc, cfg, body: [u8], forward_headers: str) -> Step`: one JSON-RPC message. `initialize`, `ping`,
  `server/discover`, `tools/list`, `tools/call`; `notifications/*`, id-less messages and responses -> `Accepted`.
  Errors: -32700 parse, -32600 invalid request (also arrays and bad `id`), -32601 method, -32602 unknown/missing tool or bad
  params, all carrying the request `id` (or `null`).
- `finish(plan, status, content_type, body) -> str`: the `tools/call` response text.
- `check_request(cfg, method, headers) -> Option<Rejection { status, headers, body }>`: POST only (405 + `Allow: POST`),
  `Origin` allow-listed or equal to `public_url`'s origin (403), `MCP-Protocol-Version` supported (400), `Accept` allows JSON (406).
- `protected_resource_metadata_json(cfg, authorization_servers, scopes) -> str` (RFC 9728) and `www_authenticate(cfg) -> str`.
- `supported_versions() -> Vec<str>`.

## Tools

- Name: `operationId` (or `<method>_<path>`) with every character outside `[A-Za-z0-9_-]` turned into `_`, cut to 64,
  collisions get `_2`, `_3`... (`search` is reserved while the search tool is on).
- Exposed: all operations, minus `exclude`, minus operations outside a non-empty `include`, minus operations carrying the
  extension `x-mcp-hidden: true` (or `x-hidden`).
- Description: summary, description, then `Errors: 404 Not Found, 409 Conflict` from the 4xx/5xx responses.
- `inputSchema`: one property per path/query/header parameter (cookie parameters are not exposed) plus `body`
  (JSON media type preferred); every `$ref` is `#/$defs/<Name>` with the components used (transitively) copied to `$defs`.
  No parameters: `{"type":"object","additionalProperties":false}`.
- `outputSchema`: the first 2xx JSON response when it is an object (a `$ref` root becomes `{"type":"object","$ref":..,"$defs":..}`).
- Annotations: GET/HEAD/OPTIONS read-only+idempotent; DELETE destructive+idempotent; PUT destructive+idempotent;
  POST/PATCH not destructive, not idempotent; `openWorldHint` always false.
- `search` (`query`, optional `limit`, default 5, max 20): words matched (case-insensitive) against operation id/tool name (3),
  summary (2), tags (2), method+path (1), description (1); ranked by score; text lists each tool with its TypeScript signature
  (`hemotype.schema.ts_signature`) and the TypeScript interfaces of the components used.

## Calls

`tools/call` arguments become: path values percent-encoded (arrays joined with `,`); query `k=v` pairs with repeated keys for
arrays (`explode: false` -> one comma list); header values with line breaks removed; `body` as JSON text plus
`Content-Type: application/json`. Header parameters named `Authorization`, `Cookie`, `Host`, `Content-Length` or
`Content-Type` are ignored; `forward_headers` (the MCP request's credential lines) are appended so REST auth applies.
A missing required argument answers a `tools/call` result with `isError: true` (no request is run).

`finish`: `content: [{type:"text", text: body}]`; `structuredContent` is the body when status < 400, the content type is JSON
(or empty) and the body is a JSON object; `isError: true` when `status >= 400`, with the problem+json as the text (no
`structuredContent` then, so it cannot conflict with `outputSchema`). Empty bodies read `Done (HTTP 204)` / `HTTP 404`.

## Limits

- The unsupported-version JSON-RPC error is a `Reply` (the host decides the HTTP status; the spec wants 400 for 2026 requests).
- `Mcp-Method` / `Mcp-Name` header-vs-body validation of `2026-07-28` is not implemented; `ping` still answers (removed in 2026).
- No pagination, resources, prompts, SSE, sessions or `subscriptions/listen`. `x-mcp-header` is not emitted.
- A parameter named `body`, or repeated in another location, gets a suffixed argument name (`body_query`, `X-Id_query`); the wire name is unchanged. Cookie parameters are not tool arguments.
- Hardening: bodies nested deeper than 64 levels get -32600 (`hemotype.schema.json_depth_ok`); messages without `id` are answered with `"id":null`; path arguments `.`/`..` and header values with control bytes (below 0x20 except tab, 0x7F) are tool errors; path parameters are always required; PUT is `destructiveHint: true`; a `search` query with no ASCII word matches nothing.
- The metadata document uses `/.well-known/oauth-protected-resource` (not the path-suffixed form of RFC 9728).
- Tool names follow the 2025-06-18 rule (64 chars, no dots), stricter than 2026-07-28 (128, dots allowed).
