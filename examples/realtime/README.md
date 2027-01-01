# realtime

One port serves REST, live SSE, a pull stream and a WebSocket with `hemotype.Live` + `hemotype.run_live_with`.

- `POST /messages` (validated by `hemotype.App`: 1..200 bytes, else 422) stores the message in `Board` and publishes it to the `messages` `http.SseHub` topic. `GET /messages?limit=N` lists recent ones.
- `GET /events`: SSE; every connected client receives each posted message (`event: message`, `id`, JSON `data`).
- `GET /feed.jsonl`: pull stream (`Streamer`), the newest 50 messages as JSON lines, then the stream ends.
- `WS /chat`: each text frame is validated, posted (SSE subscribers see it) and answered `{"ack":ID}` or `{"error":".."}`; the posted message `{"id":..,"text":..}` is broadcast to every other chat session through `hemotype.WsHub`.
- `GET /`: a small demo page (`page.blood`, vanilla JavaScript, no external resources) with a form that posts to `/messages` and a list fed by `/events`. The route is hidden from OpenAPI (`@hemotype.op(hidden: true)`) because it is HTML, not part of the JSON API. Like the other routes it is open.
- OpenAPI documents all of it (`Spec.document_live`, `Spec.document_websocket`).

Open `http://127.0.0.1:8000/` in a browser, type a message and press Send; open a second tab to see it arrive live.

```sh
blood run -- --port 8000      # or: hemotype dev
curl -N localhost:8000/events &
curl -XPOST -H 'Content-Type: application/json' -d '{"text":"hi"}' localhost:8000/messages
curl localhost:8000/feed.jsonl
blood test examples/realtime
```

Code: `board.blood` (models, `Board`), `api.blood` (`Messages`), `page.blood` (`PAGE`), `live.blood` (`FeedStreamer`, `Chat`, `spec`, `main`).

Limits: state is in memory (newest messages, lost on restart); chat broadcast reaches the sessions of this process only and drops the oldest queued message of a slow client (queue 64); one reactor; `LivePool(4)` allows four sessions at once. `Last-Event-ID` replay: see `hemotype.SseReplay`.
