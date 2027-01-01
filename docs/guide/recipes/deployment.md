# Recipe: deployment

Nothing here deploys anything; it is what to write when you do. A Hemotype app is one native binary
(`blood build NAMESPACE.main -o app`). Terminate TLS in nginx (Blood TLS and crypto are unaudited) and run the
binary on a private address behind it.

## Which entry point

`main` calls one of these. Pick by what your routes need.

| Entry point | Serves | Reactors | Reads |
|---|---|---|---|
| `hemotype.run(port)` / `run_with(spec, port)` | REST (`http.App`), `openapi`, `routes`, `ts` commands | N, on one shared listener | `--host`, `--port`, `--workers N\|auto`; env `HEMOTYPE_HOST`, `HEMOTYPE_PORT`, `HEMOTYPE_WORKERS` |
| `hemotype.run_live(port)` / `run_live_with(spec, port)` | REST plus SSE, pull streams, WebSockets, `AfterSend` jobs | one (`--workers N` warns and uses 1) | same flags and env |
| `hemotype.run_blocking(port)` | like `run`, plus pools for routes marked `body_plan: .Worker` | N, each with its own pool | adds `--blocking-workers N`, env `HEMOTYPE_BLOCKING_WORKERS` |
| `hemotype.run_live_blocking(port)` | like `run_live`, plus the worker pools | one | same as `run_blocking` |

`--workers auto` is the task pool width capped to 64. The startup line printed on stdout (JSON) reports the resolved
`workers`. All reactors poll one listener, so connections balance on macOS and Linux; N reactors live in one process.
Layers you add must be shareable (state in atomics or mutexes); a layer that is not is refused at compile time.
`run` and `run_live` keep working when `--blocking-workers` is given, but warn that it needs the `_blocking` entry.

### Blocking handlers

Handlers are plain synchronous functions; on a reactor a handler that sleeps or waits on a database stalls the
requests behind it. Mark such a route `@http.get(path: "/slow", body_plan: .Worker)` and serve with a pool; the
`http.WorkerHandler` layer re-provides the stack on the pool threads. Beyond `max_in_flight` the answer is
`503` with `Retry-After`. The `Blocking` middleware only warns after a slow handler returns.

From `pkg/hemotype/blocking_tests.blood`:

```blood
    /// Blocks its thread for 500 ms.
    @http.get(path: "/slow", body_plan: .Worker)
    fn slow() -> str
```

```blood
priv layer BkWorker: http.WorkerHandler needs { std.sys.Clock } {
    fn handle(_meta: http.RequestMeta, mut req: http.Request, _body: http.CompletedBody) -> http.Outcome {
        http.Outcome.Reply(bk_dispatch(mut req))
    }
}
```

## `main` and the task pool

`main` provides `std.tasks.Tasks = std.tasks.PoolTasks`: the reactors, the job workers and the WebSocket pool run on
that task pool.

From `examples/hello/hello.blood`:

```blood
pub fn main() -> u8 needs { std.sys.Host } {
    try {
        provide { std.sys.Host, std.tasks.Tasks = std.tasks.PoolTasks, Greeter.Impl, Greeter.Http.App, hemotype.App(move spec()) } {
            hemotype.run_with(spec(), 8000)?
        }
        0
    } catch {
        std.sys.IoError { .. } => 1
    }
}
```

## Always run under a supervisor

A runtime trap in a handler exits the whole process (status 101); FastAPI answers 500 and keeps serving. Run the
binary under something that restarts it: systemd, or a container restart policy. State kept in memory (rate limits,
jobs, hubs) is lost on restart.

`/etc/systemd/system/shop.service`:

```ini
[Unit]
Description=shop API (Hemotype)
After=network-online.target
Wants=network-online.target

[Service]
User=shop
ExecStart=/opt/shop/shop
Environment=HEMOTYPE_HOST=127.0.0.1
Environment=HEMOTYPE_PORT=8000
Environment=HEMOTYPE_WORKERS=auto
EnvironmentFile=-/etc/shop/env
# a trap exits the process with status 101: restart it
Restart=on-failure
RestartSec=1
KillSignal=SIGTERM
TimeoutStopSec=30
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true

[Install]
WantedBy=multi-user.target
```

`Restart=on-failure` restarts after a trap and does not restart after a clean stop. Secrets go in `/etc/shop/env`
(mode 0600), never in the unit.

## nginx with TLS

nginx terminates TLS; the app only sees plain HTTP on loopback. Because pkg/http exposes no peer address, put
`$remote_addr` in `X-Forwarded-For` and tell `hemotype.RateLimit` to trust one proxy hop
(`with_trust_proxy(true)`, `with_trusted_proxies(1)`); otherwise all anonymous clients share one bucket.

`/etc/nginx/conf.d/shop.conf`:

```nginx
upstream shop { server 127.0.0.1:8000; keepalive 32; }

server {
    listen 80;
    server_name api.example.com;
    return 308 https://$host$request_uri;
}

server {
    listen 443 ssl;
    http2 on;
    server_name api.example.com;
    ssl_certificate     /etc/letsencrypt/live/api.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/api.example.com/privkey.pem;
    client_max_body_size 2m;

    location / {
        proxy_pass http://shop;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Connection "";
    }

    # SSE and WebSockets (run_live): no buffering, long reads, upgrade headers
    location ~ ^/(events|chat) {
        proxy_pass http://shop;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_buffering off;
        proxy_read_timeout 1h;
    }
}

map $http_upgrade $connection_upgrade { default upgrade; '' close; }
```

(The `map` must sit at `http` level; with conf.d includes the file above already does.) Match the location regex to
your live paths. Set `TrustedHost` and `HttpsRedirect` in the app too if the port can be reached without nginx.

## Container

`examples/notes/Containerfile` is a two-stage build: Blood builds the binary, a slim Debian image runs it as a
non-root user with `HEMOTYPE_HOST=0.0.0.0` (the container needs an any-address listener; the published port or the
network keeps it private). Build context is the repository root:

```sh
podman build -f examples/notes/Containerfile -t hemotype-notes .
podman run -d --restart=on-failure --name notes -p 127.0.0.1:8000:8000 hemotype-notes
```

`--restart=on-failure` (or `restart: on-failure` in compose) plays the role of the systemd line above.
`examples/notes/compose.yaml` shows one container for the app and the database from a shared Postgres.

## Probes and graceful shutdown

- `GET /health` always answers `{"status":"ok"}` (liveness). `GET /ready` is the readiness probe; with
  `hemotype.Readiness("/readyz")` and `Lifecycle` it answers 503 before the server is started and again once it
  stops. Point the load balancer at it.

From `pkg/hemotype/integrate_tests.blood`:

```blood
    provide { Lifecycle.Flags, IgNotes.Mem, IgNotes.Http.App, App(move ig_spec().ready_url("")), Readiness("/readyz") } {
        let r0 = http.call(.Get, "/readyz")
        assert r0.status == 503
        Lifecycle.started()
        assert http.call(.Get, "/readyz").status == 200
        Lifecycle.stopping()
        assert http.call(.Get, "/readyz").status == 503
```

- SIGTERM and SIGINT start a drain in every reactor: open requests finish, then the process exits (`systemctl stop`
  and `podman stop` send SIGTERM). `run_live` also closes SSE streams and waits for open WebSocket sessions, bounded by
  `WsRoute.idle_ms`. Set `TimeoutStopSec` above that.

## Checklist

1. `blood build NAMESPACE.main -o app`; copy the binary and run it under the supervisor.
2. nginx with TLS in front; the app on loopback (or a private network).
3. Entry point from the table; `HEMOTYPE_WORKERS=auto` for `run`; `--blocking-workers` only with `run_blocking`.
4. Secrets from the environment (`hemotype.load_settings`), never from the image.
5. `/ready` for the balancer, restart on failure, logs to stderr (`LogSink.Stderr`, `AccessLog`), `/metrics` scraped
   from an internal address only.
