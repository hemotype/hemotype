# Recipe: realtime (SSE, pull streams, WebSockets)

One port serves REST, server-sent events, a pull stream and WebSockets. The REST stack (`hemotype.App`) is untouched;
`hemotype.Live` wraps pkg/http's `http.Exchange` and answers the live routes first. Runnable example:
`examples/realtime` (`blood run examples/realtime -- --port 8000`).

Live routes need the live entry point (`run_live` / `run_live_with`), which serves **one reactor**: see
[deployment](deployment.md#which-entry-point).

## What it looks like

![Two browser windows of the examples/realtime page side by side: window A sends messages, window B receives them live, and both list the same three messages.](../../assets/screens/realtime.png)

*From `examples/realtime`.*

![Animation of two browser windows of examples/realtime: text typed in window A and sent appears in window B's list without reloading; three messages are sent.](../../assets/screens/realtime.gif)

*From `examples/realtime`.*

## Publish once, reach every client

A handler publishes to a topic of `http.SseHub`; every connection subscribed to that topic receives the frame.

From `examples/realtime/board.blood`:

```blood
        let n = http.SseHub.publish(TOPIC, http.SseFrame { event: "message", id: "${made.id}", data: std.json.encode(made.clone()) })
```

The route is declared in the live config, and `Spec.document_live` / `Spec.document_websocket` put it in OpenAPI:

From `examples/realtime/live.blood`:

```blood
pub fn live_config() -> hemotype.LiveConfig {
    hemotype.LiveConfig.new().sse("/events", TOPIC).pull(FEED_PATH, "feed", "application/jsonl")
}
```

`curl -N localhost:8000/events` then `POST /messages` shows each message arriving. Heartbeat comments keep proxies
from closing an idle stream (`LiveSse.heartbeat_ms`, default 15 s).

## Wiring

Everything is a layer in one `provide`; the live layers come after `hemotype.App`:

From `examples/realtime/live.blood`:

```blood
        provide {
            std.sys.Host, std.tasks.Tasks = std.tasks.PoolTasks,
            http.SseHub.Memory(http.SseHubConfig {}),
            Board.Hub, Messages.Impl, FeedStreamer, hemotype.WsHub.Memory(64), Chat, hemotype.LivePool(4),
            Messages.Http.App, hemotype.App(move spec()),
            http.Exchange.FromApp, crypto.Unaudited, hemotype.Live(move live_config()),
        } {
            hemotype.run_live_with(spec(), 8000)?
        }
```

`Live` needs `crypto.Crypto` (the guard verifies credentials), hence `crypto.Unaudited`. `NoStreams` and `NoWs` are
the empty layers for a part you do not use. `LiveInline` runs a session on the reactor and holds it for the whole
session (no other request is served meanwhile): development only. `LivePool(n)` hands each session to one of `n`
worker tasks and its queue is bounded to the pool (the handshake beyond it gets 503).

## Authentication

`LiveConfig.secure(auth)` takes the same `AuthConfig` as `Spec.security`. After that every SSE, pull and WebSocket route
is **denied by default**: 401 with `WWW-Authenticate`, or 403 for missing scopes. The guard runs before the
subscription, the stream or the upgrade; `WsApp.authorize` runs afterwards as an extra hook. Open a route with
`.public_route(path)`, ask scopes with `.scopes(path, ["read"])`. Without `.secure` the routes are open.
`Spec.document_live(cfg)` and `Spec.document_websocket_in(cfg, path, summary)` document the same security (plain
`document_websocket` adds none). Browsers cannot set `Authorization` on a WebSocket: use a cookie or an API key in the
query. Do not publish private data to a topic unless every route that subscribes to it is secured.

## Pull streams

`hemotype.Streamer` (`open`, `next`, `close`) writes a body a line at a time: `More`, `Wait` (asked again within
50 ms), `Done`, `Abort`. `close` runs once per stream however it ends. The example streams the newest 50 messages as
JSON lines. `Streamer` cannot wake the reactor, so a waiting stream is polled each turn (at most 50 ms of delay).

## WebSockets and rooms

A `WsApp` layer lists its routes, decides `authorize` (accept or reject the handshake) and runs `serve`. Between
sessions of one process, `hemotype.WsHub` gives rooms: `open`, `join`, `publish(room, text, sender)`, `close`.

From `examples/realtime/live.blood`:

```blood
    let _ = hemotype.WsHub.publish(CHAT_ROOM, std.json.encode(m.clone()), me)
```

Sessions drop the oldest queued message of a slow client (queue 64). The hub lives in one process: with several
processes behind nginx, a message reaches only the sessions of its own process (there is no shared bus).

## Reconnecting clients

The hub keeps no history. For `Last-Event-ID` resume, add `hemotype.SseReplay(n)` (keeps the last `n` frames per
topic) and mark the route with `LiveConfig.sse_replay(path, topic)`; a reconnecting client then receives the frames
after its id before live ones. Delivery is at least once: a frame published during the reconnect can arrive twice,
and frames without an `id` cannot anchor a resume. The alternative is app-driven: a pull route with media type
`text/event-stream` whose `Streamer.open` reads `sse_last_event_id(headers)`. Both are tested in
`pkg/hemotype/live_replay_tests.blood`.

## Limits

- One reactor (`--workers N` prints `workers: 1` and a warning): a second reactor over the same hub fails at runtime.
  Scale WebSockets with `LivePool(n)`, and split REST and live routes into two processes if REST needs more reactors.
- `examples/realtime` does not call `.secure`, so its routes are open; add it before exposing real data.
- State lives in the process (hub, replay buffer, rooms). TLS terminates in nginx; see the deployment recipe for the
  proxy settings streams need (`proxy_buffering off`, long `proxy_read_timeout`).
- Graceful shutdown closes SSE streams and waits for open WebSocket sessions (bounded by `WsRoute.idle_ms`).
