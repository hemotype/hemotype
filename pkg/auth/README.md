# hemotype.auth

> **WARNING:** Blood crypto (`crypto`, `jwt`) is early pre-alpha and **unaudited**. Terminate TLS in nginx and
> do not treat this package as an audited security boundary.

Credentials, password hashing, HS256 JWTs, signed sessions, OAuth2 password-flow helpers and a guard that turns
configured schemes plus per-operation requirements into an `Allow`/`Deny` decision. It depends on `http`, `jwt` and
`crypto` only (not on `hemotype` or `hemotype.schema`). Namespace `hemotype.auth`.

Every function that hashes or signs has `needs { crypto.Crypto }`: wire a backend yourself, for example
`provide { crypto.Unaudited } { .. }`. Secrets are compared in constant time (`std.crypto.ct_eq`, `jwt`'s tag check).

## credentials.blood (pure)
- `RequestView { method, path, headers, query }`: the request parts the guard reads (`headers` = raw `Name: value\r\n` lines).
- `BasicCredentials { user, password }`
- `bearer(authorization: str) -> Option<str>`: token of `Bearer <t>`, scheme case-insensitive.
- `basic(authorization: str) -> Option<BasicCredentials>`: decodes `Basic <base64(user:password)>`.
- `cookie(cookie_header, name) -> Option<str>`: one cookie value (name case-sensitive, optional quotes removed).
- `query_value(query, name) -> Option<str>`: percent-decoded, `+` = space; a bare key gives `""`.
- `header_value(headers_text, name) -> Option<str>`: case-insensitive name, first match.

## password.blood
- `DEFAULT_ITERATIONS: u32 = 600000` (OWASP figure for PBKDF2-HMAC-SHA256; slow in pure Blood).
- `hash_password(password, iterations: u32) -> str fails { PasswordError }` needs `crypto.Crypto`, `std.sys.Random`:
  `$pbkdf2-sha256$i=<n>$<salt>$<hash>` (16-byte random salt, 32-byte key, unpadded base64). Argon2id is not used.
- `verify_password(password, phc) -> bool`: constant-time; malformed input or `i` > 10,000,000 gives `false`.
- `PasswordError { RandomFailed, CryptoFailed, InvalidIterations }`.

## token.blood
- `Claims { sub, iss, aud, nbf: u64, exp: u64, iat: u64, scope, extra_json }`, `Claims.new()`, `Claims.scopes(c) -> Vec<str>`.
  `exp`/`iat` of `0` are left out; a token without `exp` never verifies. `extra_json` is merged on sign (registered names
  ignored) and holds the non-registered members after verifying.
- `verify_hs256_for(token, secret, now, leeway, audience)`: like `verify_hs256`, and a non-empty `audience` must appear in `aud` (string or array). `nbf` is checked (leeway applies); `exp == now` is expired.
- `sign_hs256(claims, secret) -> str fails { TokenInvalid }` (secret >= 32 bytes, imposed by `jwt`).
- `verify_hs256(token, secret, now, leeway) -> Claims fails { TokenInvalid, TokenExpired }`: HS256 only (`none` and every
  other `alg` are rejected); `now` is Unix seconds; a token with `now >= exp + leeway` is expired.

## session.blood
- Secrets for sessions and Digest nonces must be at least `MIN_SECRET_BYTES` (32): `sign_until` fails `crypto.Error.InvalidKeyLength`, `unsign_at` and the guard refuse.
- `sign_until(value, secret, expires_at) -> str fails { crypto.Error }` / `unsign_at(signed, secret, now) -> Option<str>`: `value.<expiry>.<base64url HMAC-SHA256>`; the MAC covers `"hemotype.session\n<expiry>\n<value>"`, so JWTs and bare HMACs are not sessions. `sign(value, secret)` = no expiry (`0`); `unsign(signed, secret)` only accepts non-expiring values. The guard's session scheme uses `unsign_at`.
  Integrity only, not encryption.
- `SessionCookie { name, path, max_age, http_only, secure, same_site: SameSite }`, `SessionCookie.new(name)` (Path=/, HttpOnly, Secure, Lax),
  `set_cookie(c, value) -> str`, `clear_cookie(c) -> str` (header values), `SameSite { Strict, Lax, None }`.
- `new_session_id() -> str fails { std.os.Errno }`: 32 random bytes as base64url.

## oauth2.blood
- `PasswordForm { username, password, scopes, client_id, client_secret }`, `PasswordForm.parse(body) fails { FormInvalid }`
  (`grant_type=password`, `username`, `password` required).
- `token_response_json(access_token, expires_in, scopes) -> str` (`token_type: "bearer"`), `oauth_error_json(code, description) -> str` (RFC 6749 5.2).

## guard.blood
- `KeyIn { Header, Query, Cookie }`, `ApiKey { key, subject, scopes }`, `BasicUser { user, phc_hash, scopes }`.
- `AuthConfig.new()` and fluent `.api_key(scheme, location, param_name, keys)`, `.bearer_jwt(scheme, secret, issuer)`, `.with_audience(scheme, aud)` (`aud` check for bearer, OAuth2 and OpenID Connect schemes),
  `.basic(scheme, realm, users)`, `.session(scheme, cookie_name, secret)`, `.password_flow(token_url, scopes)` (docs metadata),
  `.deny_by_default(on)` (default true). Fields are public so docs can render the schemes.
- `OpAuth { public, scopes }`, `Principal { subject, scheme, scopes, claims_json }`, `Principal.anonymous()`,
  `Denial { status, www_authenticate, problem_json }`, `Decision { Allow(Principal), Deny(Denial) }`.
- `decide(cfg, op, req, now) -> Decision` (needs `crypto.Crypto`): see the rules below.

Rules: public op, or (`deny_by_default` off and op neither public nor listing scopes) -> `Allow` (authenticated principal if valid
credentials came along, else anonymous). No credentials -> 401 + challenge of the first scheme (`Basic realm="r"`,
`Bearer realm="api"`, `APIKey realm="api"`, `Session realm="api"`). Invalid credentials -> 401 (`Bearer error="invalid_token"` for
bearer). Valid but missing scopes -> 403; only bearer callers get `Bearer error="insufficient_scope", scope="a b"`. Schemes are tried
in order; the first valid one wins. Sessions carry a subject only (scopes empty), so scoped ops need another scheme.

## More schemes (`guard.blood`, `credentials.blood`)
- `AuthConfig.oauth2_code(scheme, OAuthUrls { authorization, token, refresh }, scopes, JwtVerifier { secret, issuer })`, `.oauth2_client_credentials(scheme, urls, scopes, jwt)`, `.openid_connect(scheme, openid_connect_url, jwt)`: OpenAPI `securitySchemes` (`oauth2` with `authorizationCode`/`clientCredentials` flows, `openIdConnect`); the guard extracts `Authorization: Bearer` and verifies an HS256 JWT exactly like `bearer_jwt` (`secret` = the verifier the app provides; `with_audience` adds an `aud` check; an EMPTY `issuer` is refused: the guard rejects every token of an OAuth2/OIDC scheme until `JwtVerifier.issuer` is set, and a wrong `iss` is 401), scopes from the `scope` claim, 401 `Bearer realm="api"` when missing, `Bearer error="invalid_token"` when bad, 403 `insufficient_scope`. `Auth.Of` handles them too. The token endpoint / identity provider is yours; no JWKS or asymmetric keys.
- `AuthConfig.digest(scheme, realm, nonce_secret: JwtVerifier, users: Vec<DigestUser>)`, `DigestUser { user, ha1, scopes }`, `digest_ha1(user, realm, password)`: HTTP Digest (RFC 7616, SHA-256, `qop=auth`). `digest(authorization) -> Option<Map<str, str>>` parses the raw `Digest k=v, ..` parameters. The guard checks realm, uri (path or path?query), HMAC-signed nonce (valid 300 s, `Digest realm=".." qop="auth" algorithm=SHA-256 nonce=".."` challenge), and the response hash; constant-time compares. OpenAPI: `type: http, scheme: digest`. `decide` only (`Auth.Of` has no method/uri). The nonce secret must be 32+ bytes (shorter: no nonce can be issued, every request 401). Nonces use their own MAC label (`hemotype.digest-nonce`), so they are not valid session cookies. A well-signed expired nonce with the right response answers 401 with `stale=true`. `decide` keeps no state, so it does not detect `nc` replay: use `decide_with_ledger` (below). Only SHA-256.
- Docs Authorize: OAuth2 code/client-credentials and OpenID Connect schemes get the token field (the token goes into the docs cookie and is sent as a bearer token); Digest cannot be tried in the browser form and says so.
- WARNING: all of this uses Blood crypto, which is unaudited.

## nonce_ledger.blood
- `shareable service NonceLedger { accept(nonce, nc) -> bool, size() -> u64 }`, `layer NonceLedger.Memory(capacity)`: highest `nc` per nonce, bounded (the oldest nonce is evicted when full, so size it for your traffic; an evicted nonce can be replayed until it expires).
- `decide_with_ledger(cfg, op, req, now) -> Decision` (needs `crypto.Crypto`, `NonceLedger`): `decide`, then a Digest-authenticated request whose `nc` is not higher than the last accepted for its nonce is 401 with a fresh challenge. The app must call it instead of `decide` and provide `NonceLedger.Memory(n)` (`SecureApp` still calls the stateless `decide`).

## service.blood
- `service Auth { user(authorization) -> Principal fails { Unauthorized }, require(authorization, scopes) -> Principal fails { Unauthorized, Forbidden } }`.
- `layer Auth.Of(move cfg)` needs `crypto.Crypto`, `std.sys.Clock`; time is `std.sys.Clock.wall()` in Unix seconds. It handles bearer JWT, Basic and
  api-key schemes sent in `Authorization` (an `Authorization` value containing CR/LF is refused). Query and cookie schemes need `decide`.
- `layer Auth.Fixed(move p)`: always `p`; `require` still enforces scopes against `p.scopes`.
- `Unauthorized { detail }` (401), `Forbidden { detail, scopes }` (403), both `impl http.Status`.

## csrf.blood
- `is_json_media_type(content_type) -> bool`: `application/json` or `application/<x>+json`, parameters ignored, case-insensitive.

## Limits
- Pure-Blood PBKDF2 at 600,000 iterations is slow; tests use 2-10. Unknown Basic users return faster than wrong passwords (timing leak).
- HS256 only; no key rotation, JWKS, refresh tokens, rate limiting or token revocation. `Auth.Of` cannot read query or cookies.
- `deny_by_default` off cannot express "authenticated, no scope" (an op without scopes is then public).

Notes: Basic auth verifies one hash even for an unknown user (same cost as a wrong password). Run `hemotype.RateLimit` outside (before) the guard so brute-force attempts are throttled.
