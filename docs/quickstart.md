# Quick start

From `hemotype new` to the `/docs` page in about five minutes. Install first: [install.md](install.md). Hemotype is
pre-alpha on a pre-alpha language (Blood 0.0.28).

## 1. Create a project

<!-- rehearse -->
```sh
hemotype new hello
cd hello
```

```text
  created ./hello/package.blood
  created ./hello/hello.blood
  created ./hello/hello_tests.blood
  created ./hello/README.md
  created ./hello/.gitignore
project ready: cd ./hello && hemotype dev   (coding agent? run `hemotype skill install` inside it)
```

![Terminal capture: hemotype new demo creates five files, then hemotype run builds the app and prints the startup line.](assets/term/new-and-run.svg)

*A capture of the same steps for a project named `demo`.*

Outside a Hemotype checkout, the project depends on `https://github.com/hemotype/hemotype` at tag `v0.1.0`. Set
`HEMOTYPE_SOURCE=git:<url>@<tag>` (or `--source`) to use another Git source. `path:<dir>` and `--source workspace` only
work inside a workspace that holds both the project and the framework: elsewhere Blood refuses with
`dependency 'hemotype' at '<dir>' does not resolve to a workspace member; declare both packages in a workspace at their common ancestor`.
Testing the docs against a local copy: see [Rehearsal and offline installs](install.md#rehearsal-and-offline-installs).

## 2. Lock the dependencies

<!-- rehearse -->
```sh
blood pkg lock
```

```text
pkg: 27 verified dependencies
```

(The count may differ in your run.)

This downloads the packages and checks the [grants](install.md#grants). Skip it and the next command stops with
`package.lock: external dependency 'http' in package 'hello' (package.blood) needs blood pkg lock`.

## 3. Run the tests

<!-- rehearse -->
```sh
blood test
```

```text
ok listed=0 picked=3 executed=3 passed=3 failed=0 skipped=0 refused=0
```

The three tests are in `hello_tests.blood`: create and read an item, a 422 for an empty name, and the OpenAPI document.

## 4. Run the API

```sh
hemotype dev --port 18570
```

Output:

```text
ok: built hello.main -> .hemotype/app
hemotype: app running on http://127.0.0.1:18570 (dev mode); watching for changes
{"event":"startup","host":"127.0.0.1","port":18570,"workers":1}
```

`hemotype dev` rebuilds and restarts when a `.blood` file changes. Stop it with Ctrl-C. The default port is 8000;
`--port` picks another. `hemotype run` is the release build and listens on `0.0.0.0` unless `--host` is given.

`hemotype dev` never returns, so the blocks below start the same app from a build, call it, and stop it again
(`trap ... EXIT`), each block on its own. Interactively, use the `hemotype dev` terminal and a second terminal for `curl`.

<!-- rehearse -->
```sh
blood build hello.main -o .hemotype/hello
.hemotype/hello serve --host 127.0.0.1 --port 18570 > app.log 2>&1 &
APP=$!
trap 'kill $APP; wait $APP 2>/dev/null' EXIT
for i in $(seq 1 30); do curl -sf http://127.0.0.1:18570/health >/dev/null && break; sleep 1; done
curl -s http://127.0.0.1:18570/health
echo
curl -s -X POST http://127.0.0.1:18570/items -H 'Content-Type: application/json' -d '{"name":"first"}'
echo
curl -s http://127.0.0.1:18570/items
echo
```

```text
{"status":"ok"}
{"id":1,"name":"first"}
[{"id":1,"name":"first"}]
```

## 5. See validation

<!-- rehearse -->
```sh
blood build hello.main -o .hemotype/hello
.hemotype/hello serve --host 127.0.0.1 --port 18570 > app.log 2>&1 &
APP=$!
trap 'kill $APP; wait $APP 2>/dev/null' EXIT
for i in $(seq 1 30); do curl -sf http://127.0.0.1:18570/health >/dev/null && break; sleep 1; done
curl -s -i -X POST http://127.0.0.1:18570/items -H 'Content-Type: application/json' -d '{"name":""}'
echo
```

```text
HTTP/1.1 422 Unprocessable Content
Content-Type: application/problem+json
...
{"type":"urn:hemotype:validation","title":"Unprocessable Content","status":422,"detail":"1 validation error(s)","errors":[{"loc":["body","name"],"field":"name","rule":"min_len","message":"must have at least 1 character","input":""}]}
```

The rule `min_len: 1` is on the `name` field in `hello.blood`. A missing item answers `404` with
`Content-Type: application/problem+json`.

![Terminal capture: POST /notes with an empty title answers HTTP 422 with an application/problem+json body that names the field, the rule and the message.](assets/term/validation-422.svg)

*From the `notes` example, which has a `title` field with the same kind of rule.*

## 6. Open the docs

Open `http://127.0.0.1:18570/docs` in a browser. The OpenAPI 3.1 document is at `/openapi.json`.

<!-- rehearse -->
```sh
blood build hello.main -o .hemotype/hello
.hemotype/hello serve --host 127.0.0.1 --port 18570 > app.log 2>&1 &
APP=$!
trap 'kill $APP; wait $APP 2>/dev/null' EXIT
for i in $(seq 1 30); do curl -sf http://127.0.0.1:18570/health >/dev/null && break; sleep 1; done
curl -s -o /dev/null -w '%{http_code} %{content_type}\n' http://127.0.0.1:18570/docs
curl -s http://127.0.0.1:18570/openapi.json | head -c 60
echo
```

```text
200 text/html; charset=utf-8
{"openapi":"3.1.0","info":{"title":"hello","version":"0.1.0"},
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screens/docs-overview-dark.png">
  <img src="assets/screens/docs-overview.png" alt="The /docs page of the notes example: the list of operations on the left, then the GET /notes operation with its parameters table and responses.">
</picture>

*The `/docs` page of the `notes` example. Your project shows its own operations.*

## 7. What the compiler catches

Remove `Items.Memory` from the `provide { ... }` list in `main` of `hello.blood`; `hemotype dev` prints:

```text
[check] rejected missing_provider: layer `hello.Items.Http.App` needs `hello.Items`, which nothing provides here — add a layer for `hello.Items` to the same `provide { ... }`, or write `needs { hello.Items }` on the enclosing definition and provide it one level up (hello.main) at hello.blood:68:9 (expr 2)
```

(The source position may differ in your file.)

and then `hemotype: build failed; waiting for changes`. Put the layer back and it rebuilds.

![Terminal capture of blood check: the compiler rejects a missing provider and points at the line that needs it.](assets/term/compile-error.svg)

*A real compiler message for a layer that needs a service nothing provides.*

## Next

[Tutorial](guide/tutorial.md), [troubleshooting](troubleshooting.md), [guide index](guide/index.md).
