# Architecture

This page summarizes how the packages fit. You declare a `service`; Blood derivers
produce the contract, schemas and handler; `hemotype.App` wraps the derived handler.

## Request path

```mermaid
flowchart LR
    S[Socket] --> R[Reactor]
    R --> L[Outer layers<br/>CORS, gzip, rate limit]
    L --> A[hemotype.App]
    A --> G[Auth guard<br/>deny by default]
    G --> V[Validation<br/>all errors]
    V --> H[Derived handler<br/>X.Http.App]
    H --> I[Your layer<br/>X.Impl]
    I --> P[Problem+json<br/>normalization]
    P --> W[Response]
```

- Outer layers are middleware you list after `hemotype.App` in `provide { .. }`.
- `hemotype.App` also answers its own routes: `/openapi.json`, `/docs`, `/mcp`, `/health`, `/ready`.
- Validation runs before the derived handler and reports every broken rule in one `422`.
- Typed failures (`fails { E }`) become `application/problem+json` and are listed in OpenAPI.

The same checks apply to MCP. A tool call re-enters `hemotype.App`, so it gets the same auth and validation:

```mermaid
sequenceDiagram
    participant C as MCP client
    participant A as hemotype.App
    participant H as Derived handler
    C->>A: POST /mcp tools/call
    A->>A: build the REST request
    A->>A: guard and validate
    A->>H: handle
    H-->>A: response
    A-->>C: JSON-RPC result
```

## Package map

```mermaid
flowchart TD
    CLI[hemotype.cli] -->|builds and runs| APP[your app binary]
    APP --> CORE[hemotype core]
    CORE --> SCHEMA[hemotype.schema]
    CORE --> DOCS[hemotype.docs]
    CORE --> MCP[hemotype.mcp]
    CORE --> AUTH[hemotype.auth]
    CORE --> MP[hemotype.multipart]
    DOCS --> SCHEMA
```

| Package | Role | Reference |
|---|---|---|
| `hemotype.schema` | JSON Schema model, validator, OpenAPI 3.1, TypeScript | [README](../pkg/schema/README.md) |
| `hemotype.docs` | `/docs` HTML from the OpenAPI model | [README](../pkg/docs/README.md) |
| `hemotype.mcp` | MCP JSON-RPC logic from the OpenAPI model | [README](../pkg/mcp/README.md) |
| `hemotype.auth` | Credentials, hashing, JWT, sessions, guard decisions | [README](../pkg/auth/README.md) |
| `hemotype.multipart` | multipart and urlencoded parsing with limits | [README](../pkg/multipart/README.md) |
| `hemotype` (core) | Derivers, `Spec`, `App`, middleware, jobs, `run` | [README](../pkg/hemotype/README.md) |
| `hemotype.cli` | `new`, `dev`, `run`, `openapi`, `routes`, `gen ts`, `skill` | [README](../pkg/cli/README.md) |

The arrows show what the core uses, plus the `docs` to `schema` dependency; they are not every import; each package README lists its own
dependencies. `schema`, `docs` and `mcp` are pure packages (no capabilities) and the HTTP glue is in the core: see their READMEs.

## Why wiring is checked at compile time

Dependencies are Blood services. `provide { .. }` lists the layers, and a missing one is a compile error
(see [the README](../README.md#mistakes-are-caught-at-compile-time)). The same services work in HTTP, MCP, jobs, CLI
and tests. For serving details (reactors, blocking pools, live routes) read the
[deployment recipe](guide/recipes/deployment.md).
