# notes

CRUD notes API with validation, typed errors and a swappable database. Shows:

- models with constraints, a nested model (`Author`), an enum (`Status`), `Option` fields and schema examples (`model.blood`);
- typed errors: `TitleTaken` (`hemotype.Problem`, 409), `std.NotFound` (404), 422 for invalid bodies and query parameters;
- query parameters with constraints (`q`, `tag`, `limit` 1..100, `offset`), pagination, tags, a deprecated op (`GET /notes/search`) (`notes.blood`);
- a `Store` service with two layers: `Store.Memory` (`store.blood`) and `Store.Sql` over Blood's `sql` package (`store_sql.blood`). `main.blood` picks the database with one `provide` branch: change the layer, not the code.

`/docs`, `/reference`, `/openapi.json` and `/health` come from `hemotype.App`; there is no docs code here.

## Run

```sh
blood run examples/notes            # SQLite file notes.db in the current folder, http://127.0.0.1:8000
DATABASE_URL=sqlite:/tmp/n.db HEMOTYPE_PORT=8100 blood run examples/notes
DATABASE_URL=postgres://user:pass@127.0.0.1:5432/hemotype_notes blood run examples/notes
hemotype dev                         # from examples/notes, rebuilds on change
blood test examples/notes           # run from the repository root
```

`DATABASE_URL` unset, `sqlite:PATH` or a bare path selects SQLite; `postgres://...` selects PostgreSQL (the database named in the URL is created at startup when missing). `sql.pg` uses Blood's unaudited crypto and TLS (`tls.Disabled`: no TLS): keep it on a trusted network.

```sh
curl -s -XPOST localhost:8000/notes -H 'Content-Type: application/json' \
  -d '{"title":"Buy milk","body":"2 litres","tags":["home"],"author":{"name":"Ada"}}'
curl -s 'localhost:8000/notes?q=milk&limit=10'
```

## Dev compose (PostgreSQL on an external network)

`compose.yaml` runs ONE container (built from `Containerfile`: Blood 0.0.28 build stage, slim runtime) on the external network `trackhub-net`, and expects a PostgreSQL reachable there as `postgres_db:5432`. If you have none, create both first:

```sh
podman network create trackhub-net
podman run -d --name postgres_db --network trackhub-net -e POSTGRES_PASSWORD=dev postgres:17
```

Then:

```sh
PGPASSWORD=dev podman-compose -f examples/notes/compose.yaml up --build   # http://127.0.0.1:8461/docs
```

The app creates `hemotype_notes` at startup; the equivalent one-liner is `psql -h postgres_db -U postgres -c 'CREATE DATABASE hemotype_notes'`. `podman-compose config` validates the file; the image build and the Postgres path were not exercised.

## Tests

`notes_tests.blood`: the API over `Store.Memory` via `http.call` (status codes, problems, validation, pagination, OpenAPI content, `/docs`) and over `Store.Sql` on a SQLite file in a temp dir. `store_tests.blood`: one contract run against both store layers, and persistence across reopening the file.

## Limits

The tag filter and `q` use `LIKE` (`q` is case-insensitive); `%` and `_` in `q` are escaped (`ESCAPE '!'`) and match literally, in both stores. Titles are unique. No auth.
