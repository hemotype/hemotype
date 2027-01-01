# hemotype.docs

Pure package (`caps: []`; deps: `hemotype.schema`, `md`, `syntax`, `html`, `mermaid`). It renders the OpenAPI
model of `hemotype.schema` to HTML strings and builds try-it requests as plain data. It does not depend on
`http` or `hemotype`; the core App serves the pages. No CDN, fonts, JS libraries or external URLs: CSS is
inline (light/dark via `prefers-color-scheme`), and every page works without JavaScript.

## Public API
- `DocsConfig { title, docs_path "/docs", reference_path "/reference", openapi_path "/openapi.json", try_it true, script true, mcp_path "", base_url "" }`, `DocsConfig.new(title)`, fluent `with_title / with_docs_path / with_reference_path / with_openapi_path / with_try_it / with_script / with_mcp_path / with_base_url`.
- `render_docs(doc: OpenApi, cfg) -> str`: interactive page (header, authentication + Authorize forms, tag navigation, one `<section id="op-<operationId>">` per operation, schemas). Authorize forms post to `{docs_path}/authorize` (`scheme` + `username`/`password` for OAuth2 password and Basic, `scheme` + `token` otherwise). Try-it forms post to `{docs_path}/try` (`operation`, `p.<in>.<name>`, `body`).
- `render_reference(doc, cfg) -> str`: same content as one printable page, no forms, no script, panels open.
- `TryRequest { method, target, headers, body }`, `TryError { detail }`.
- `try_request(doc, fields: Vec<(str, str)>, token: str) -> TryRequest fails { TryError }`: path params percent-encoded and required; array query params split on commas into repeated keys; `Authorization: Bearer` only for secured operations.
- `render_try_result(doc, cfg, req, status, content_type, body) -> str`: request line, curl, status, content type, pretty JSON body (escaped), link back to the operation.
- `script_js() -> str`: our own script (<200 lines): live filter, copy buttons, try-it via `fetch`. Referenced as `{docs_path}/app.js` with `defer` only when `cfg.script`.
- `version() -> str`.

## Behavior notes
- Operation id: `operationId`, or `<method>-<slug of path>` when empty (the try-it `operation` field uses the same key).
- Security: the operation's list, else the document's; an empty effective list (or `security_override` with none) is "public".
- Markdown (`md`, GFM, raw HTML escaped, unsafe link schemes refused) for descriptions; ```` ```mermaid ```` fences render to inline SVG (falls back to code). Code samples use `syntax` (curl as shell, JSON, TypeScript).
- Links from the document (license, contact, terms, tag docs) are only linked for `http:`, `https:`, `mailto:`, `/` and `#`.
- Problem type column: the `const`/`default`/first example of a `type` property in an `application/problem+json` schema.
- MCP panel (when `mcp_path` is set): tool name = operationId, annotations by method, input schema = parameters by name plus `body`. This is a documentation view; `hemotype.mcp` is authoritative.

## Limits
- `try_request` fails `TryError` for control bytes (below 0x20 except tab, 0x7F) in the token, header and cookie values, for `;` in a cookie value and for path values `.`/`..`. PUT shows `destructiveHint: true` in the MCP panel.
- Only the first request-body media type of the document drives curl/try-it; the body example is generated for JSON media.
- Nested field tables follow references up to 4 levels; the Schemas section does not expand references.
- Filter input is rendered only when `script` is on. Try-it without JS shows the result page; the page does not call `http`.
- Mermaid output is a light-themed SVG on a white card; unsupported diagram types fall back to a code block.
