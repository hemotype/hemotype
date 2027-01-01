# agent

A small ticket tracker whose operations are also MCP tools. `.mcp(McpConfig..)` on the `Spec` serves Streamable
HTTP at `POST /mcp` on the same port as REST and `/docs`; `with_require_auth(true)` puts it behind the same API keys.
One tool per operation (name = `operation_id`, description = doc comment, input schema = parameters + `body`),
plus a `search` tool that ranks operations by words and returns TypeScript signatures. A tool call goes through the
same validation and auth as REST: a short title is a 422 result with `isError: true`, a reader key that opens a ticket is a 403.

Keys (header `X-API-Key`): `reader-key` (scope `read`), `agent-key` (`read`, `write`). Tools: `list_tickets`,
`get_ticket`, `open_ticket`, `close_ticket`, `search`.

```sh
blood run examples/agent -- --port 8000
curl -s localhost:8000/mcp -H 'Content-Type: application/json' -H 'Accept: application/json' -H 'X-API-Key: agent-key' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'
curl -s localhost:8000/mcp -H 'Content-Type: application/json' -H 'Accept: application/json' -H 'X-API-Key: agent-key' \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"open_ticket","arguments":{"body":{"title":"printer on fire"}}}}'
blood test examples/agent
```

## Connect an MCP client

For a client that speaks Streamable HTTP and lets you set headers (the JSON key names differ per client; this is
the common shape):

```json
{
  "mcpServers": {
    "tickets": {
      "type": "http",
      "url": "http://127.0.0.1:8000/mcp",
      "headers": { "X-API-Key": "agent-key" }
    }
  }
}
```

Limits: JSON responses only (no SSE, sessions or batching); no OAuth flow for MCP clients (API key header only);
tickets live in memory; the keys are demo values. Blood crypto is unaudited and TLS belongs in nginx.
