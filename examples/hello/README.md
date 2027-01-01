# hello

The smallest Hemotype app: one model pair, one service with a `GET` and a `POST`, wrapped in `hemotype.App`.
The App adds, with no extra code: `GET /health`, `GET /openapi.json`, the `/docs` and `/reference` pages, and a
`422 application/problem+json` answer for a body that breaks a model rule (here `name` must be 1..40 characters).

```sh
blood run examples/hello -- --port 8000    # from the repo root; or `blood run` inside the folder
blood test examples/hello
curl localhost:8000/health
curl -XPOST localhost:8000/hello -H 'content-type: application/json' -d '{"name":"Ada"}'
```

Then open http://127.0.0.1:8000/docs. Files: `hello.blood` (models, service, layer, `spec`, `main`),
`hello_tests.blood` (in-memory calls with `http.call`, no socket).
