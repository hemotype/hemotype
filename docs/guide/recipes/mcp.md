# Recipe: MCP

From `examples/agent/agent.blood` and `examples/agent/agent_tests.blood`; protocol details: `pkg/mcp/README.md`.

FastAPI 0.169 added `app.mcp()` ([docs](https://fastapi.tiangolo.com/tutorial/mcp/)). In Hemotype the endpoint is
built from the same contract as REST, and a tool call goes back through the same pipeline, so validation and auth
are identical on both transports.

## Turn it on

```blood
pub fn spec() -> hemotype.Spec {
    let mcp = hemotype.mcp.McpConfig.new()
        .with_name("tickets")
        .with_instructions("Tickets API. Use `search` to find a tool, then call it.")
        .with_require_auth(true)
    hemotype.Spec.new("Tickets API")
        .version("0.1.0")
        .api(Tickets.Http.contract(), Tickets.Api.meta())
        .security(auth_config())
        .mcp(mcp)
}
```

`POST /mcp` serves Streamable HTTP (JSON responses) on the REST port. Tools: one per operation (name =
`operation_id`, description = doc comment, input = parameters plus `body`), and a `search` tool that ranks operations
by words and answers with TypeScript signatures. Narrow it with `.with_include(..)`, `.with_exclude(..)` or the
operation extension `x-mcp-hidden: true`.

## What a client sees

From `examples/agent/agent_tests.blood`:

```blood
test "mcp: the endpoint needs an API key" {
    provide { crypto.Unaudited, std.sys.Clock.Live, Tickets.Memory, Tickets.Http.App, hemotype.SecureApp(move spec()) } {
        let none = http.call(.Post, "/mcp", MCP, rpc("tools/list", "{}"))
        assert none.status == 401
```

A short title is `isError: true` with the `422` problem; a key with only `read` that opens a ticket gets `403`
(`mcp: tool errors come back as isError results with the problem`). ![Terminal: a tools/list request to /mcp with an API key, answered with the search tool and the tools list_tickets, get_ticket, open_ticket and close_ticket, each with its first doc-comment line.](../../assets/term/mcp-tools-list.svg)

*From `examples/agent` (tickets API).*

Connect a client with
`{"type":"http","url":"http://127.0.0.1:8000/mcp","headers":{"X-API-Key":"agent-key"}}` (the key names differ per client).

## Limits

JSON responses only: no SSE, sessions or batching; no OAuth flow for MCP clients (API key header only); MCP calls
bypass outer layers such as rate limits and CORS, because they re-enter the inner app; the protocol versions answered
are listed in `pkg/mcp/README.md`.
