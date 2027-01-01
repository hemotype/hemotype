# auth

An API where every operation needs credentials unless it is marked `public: true` (`hemotype.SecureApp`, deny by default).

> **WARNING:** Blood crypto and the JWT code (`hemotype.auth`) are **unaudited**. Use this as a design example, put
> TLS in nginx, and do not treat it as a reviewed security boundary. The demo secret is public: the example refuses to
> start unless `AUTH_SECRET` (at least 32 bytes) is set or `HEMOTYPE_ENV=dev`; with `HEMOTYPE_ENV=dev` and no secret it prints a
> warning and uses the demo secret. The demo API key `ops-key` exists only with `HEMOTYPE_ENV=dev`.

| Op | Access |
|---|---|
| `GET /ping`, `POST /token`, `/health`, `/openapi.json`, `/docs` | public |
| `GET /me` | any valid bearer token or Basic credentials (answers through the `Auth` service) |
| `GET /notes` | scope `read` |
| `POST /notes` | scope `write` (403 for a token that only has `read`) |
| `GET /ops/stats` | scope `ops`: only the API key `ops-key` in `X-API-Key` has it |

Accounts: `ann` / `ann-pass` (read) and `bob` / `bob-pass` (read, write). `POST /token` is the OAuth2 password flow
(form fields `grant_type=password`, `username`, `password`, optional `scope` to ask for fewer scopes); it answers a
one-hour HS256 JWT. Statuses: 401 + `WWW-Authenticate` (no or bad credentials), 403 (missing scope), 422 (bad body).
`/docs` shows Authorize with the password flow and the API key.

```sh
HEMOTYPE_ENV=dev blood run examples/auth -- --port 8000
TOKEN=$(curl -s -XPOST localhost:8000/token -d 'grant_type=password&username=bob&password=bob-pass' | sed 's/.*"access_token":"\([^"]*\)".*/\1/')
curl -H "Authorization: Bearer $TOKEN" localhost:8000/notes
curl -H 'X-API-Key: ops-key' localhost:8000/ops/stats
blood test examples/auth
```

Limits: `/me` reads `Authorization` only, so an API-key caller gets 401 there; accounts live in memory and are
hashed with 10000 PBKDF2 rounds (the `hemotype.auth` default of 600000 is slow in pure Blood); no refresh tokens or revocation.
