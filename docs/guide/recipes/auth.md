# Recipe: auth

> **Warning:** Blood crypto and JWT code are early pre-alpha and **unaudited**. Terminate TLS in nginx and do not
> treat `hemotype.auth` as a reviewed security boundary. The demo secret in the example is public.

From `examples/auth/auth.blood` and `examples/auth/auth_tests.blood`; API of the package: `pkg/auth/README.md`.

## Deny by default

With `hemotype.SecureApp`, every operation needs valid credentials unless it is public, and the scopes listed on it:

```blood
    /// Liveness check, open to everyone.
    @http.get(path: "/ping", public: true)
    fn ping() -> str

    /// Lists notes. Needs the `read` scope.
    @http.get(path: "/notes")
    @hemotype.op(operation_id: "list_notes", scopes: "read")
    fn list() -> Vec<Note>
```

(`/health`, `/ready`, `/openapi.json` and the docs pages are public too.) Without credentials the answer is `401` with
`WWW-Authenticate`; valid credentials without the scope get `403`. FastAPI's equivalent is
[Security](https://fastapi.tiangolo.com/tutorial/security/); in Hemotype the scope list is part of the operation
declaration, so `/docs` and `/openapi.json` show it without extra code.

## Schemes

```blood
pub fn auth_config_with(secret: str, dev: bool) -> hemotype.auth.AuthConfig {
    hemotype.auth.AuthConfig.new()
        .bearer_jwt("bearer", secret, "")
        .api_key("key", .Header, "X-API-Key", ops_keys(dev))
        .password_flow("/token", [("read", "Read notes"), ("write", "Add notes")])
}

pub fn spec_with(secret: str, dev: bool) -> hemotype.Spec {
    hemotype.Spec.new("Auth API")
        .version("0.1.0")
        .api(Vault.Http.contract(), Vault.Api.meta())
        .security(auth_config_with(secret, dev))
}
```

Available: `.api_key(..)` (header, query or cookie), `.basic(..)`, `.bearer_jwt(..)`, `.with_audience(..)`,
`.session(..)`, `.password_flow(..)` (documents the OAuth2 password flow so `/docs` can authorize), `.digest(..)`,
`.oauth2_code(..)`, `.oauth2_client_credentials(..)`, `.openid_connect(..)`.

Rules the guard enforces (see `pkg/auth/README.md`):

- **Secrets of 32 bytes or more** for sessions and Digest nonces (shorter: no nonce can be issued, every request is 401).
  The example refuses to start without an `AUTH_SECRET` of 32+ bytes, unless `HEMOTYPE_ENV=dev`, which allows the public
  demo secret and prints a warning.
- **OAuth2 and OpenID Connect need an issuer** in `JwtVerifier`: an empty one rejects every token, a wrong `iss` is 401.
  `.with_audience(scheme, aud)` adds an `aud` check to bearer, OAuth2 and OpenID Connect schemes.
- **Digest needs a nonce ledger.** Plain `SecureApp` answers a generic 500 for a spec with a Digest scheme. Use
  `hemotype.SecureAppLedger(move spec)` and provide `hemotype.auth.NonceLedger.Memory(1000)`: a replayed or lower `nc` is
  401. The ledger is bounded (the oldest nonce is evicted when full) and per process.

## Wiring

```blood
provide { crypto.Unaudited, std.sys.Clock.Live, hemotype.auth.Auth.Of(move auth_config_with(secret, boot.dev)), Vault.Impl(secret.clone(), DEMO_ITERATIONS), Vault.Http.App, hemotype.SecureApp(move spec_with(secret, boot.dev)) } {
    hemotype.run_with(spec_with(secret, boot.dev), 8000)?
}
```

`App` with a security config refuses to run (it answers 500): use `SecureApp`. The `Auth` service (`Auth.Of`) lets an
operation read the caller itself (`Auth.user(authorization)`), as `GET /me` does in the example.

## Routes outside the contract, and the docs

Static files, a frontend or `/metrics` are served by the inner app, not declared in the contract. They are denied by
default (any valid credential passes unless a rule says otherwise). `Spec.public_prefix("/assets")` makes a prefix
public; `Spec.scopes_for_prefix("/metrics", ["ops"])` asks scopes.

The docs token cookie (`hemotype_docs_token`) is `Secure` by default; for plain-HTTP development use
`Spec.docs_cookie_secure(false)` (for example `!hemotype.is_dev()`). Cross-site browser POSTs to `/docs/try` and
`/docs/authorize` get 403. A spec that cannot be served answers a generic 500 to clients; `run_with` prints the
detail once at startup.

## Live routes

SSE, pull streams and WebSockets follow the same guard once you pass the config: see
[realtime](realtime.md#authentication).

## Testing it

From `examples/auth/auth_tests.blood`:

```blood
test "scopes: ann reads (200) but cannot write (403); bob writes (201); a bad body is 422" {
```

(see the whole test in `examples/auth/auth_tests.blood`); tests use a low PBKDF2 cost (`Vault.Impl(.., 2)`).

## Limits

HS256 only; no refresh tokens, key rotation, JWKS or revocation; the OAuth2 authorization code and OpenID Connect schemes only
verify the bearer JWT (the identity provider is yours); Digest is SHA-256 only (replay detection needs `SecureAppLedger`); a session scheme carries a subject but no scopes; accounts of the example live in memory;
put `hemotype.RateLimit` outside the guard to throttle brute force.
