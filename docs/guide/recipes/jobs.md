# Recipe: jobs and work after the response

`hemotype.Jobs` is a retrying queue; your job code is the `hemotype.Work` service (`run(name, payload)`, dispatching on
`name`). FastAPI's [`BackgroundTasks`](https://fastapi.tiangolo.com/tutorial/background-tasks/) is the nearest idea.
What differs: retries with backoff, cancellation, status and a concurrency limit come with the queue, and a job's
dependencies are ordinary services.

Fixture of the excerpts: `pkg/hemotype/jobs_tests.blood` and `pkg/hemotype/after_send_tests.blood`.

## Enqueue and run

`Jobs.enqueue(name, payload)` returns an id (0 = queue full); `Jobs.status(id)` is `Queued`, `Running`,
`Retrying`, `Done`, `Failed`, `Cancelled`. A job fails with `JobFailed { reason, retry }`; `retry: false` ends it at
once, otherwise it backs off (`base * 2^(attempt-1)`, capped, jittered; defaults: 5 attempts, 200 ms, 30 s).

`Jobs.Inline` runs jobs on the caller's thread inside `drain()` and never sleeps: use it in tests and tiny apps.
`Jobs.Pool` keeps a shared queue that `run_jobs(cfg)` serves with `cfg.concurrency` workers; start it in a `fork`:

From `pkg/hemotype/jobs_tests.blood`:

```blood
    provide { Probe.Memory, std.tasks.Tasks = std.tasks.PoolTasks, Work.Test, Jobs.Pool(cfg0()) } {
        scope {
            let w = fork { run_jobs(cfg0().with_concurrency(3)) }
            for _i in 0..9 { let _ = Jobs.enqueue("slow", "") }
            assert Jobs.drain() == 9
            assert Probe.peak() <= 3
            Jobs.stop()
            w.join_ok()
        }
    }
```

## `AfterResponse`: after the handler, before the write

A handler calls `Jobs.after_response(name, payload)`. With the `AfterResponse` layer (an `http.App` wrapper) the
jobs run when the inner handler has returned **and before pkg/http writes the reply**, so the client waits for
them. Use it with `Jobs.Inline`; it works with every entry point, including the multi-reactor `run`.

From `pkg/hemotype/jobs_tests.blood`:

```blood
    provide { Probe.Memory, std.tasks.Tasks = std.tasks.PoolTasks, Work.Test, Jobs.Inline(cfg0()), Orders.Impl,
        Orders.Http.App, AfterResponse } {
        let r = http.call(http.Method.Post, "/orders")
        assert r.status == 201u16
        assert Probe.log() == ["handler", "run:receipt"]
```

## `AfterSend`: after the reply is queued

`AfterSend` is a wrapper over `http.Exchange`. Jobs queued with `Jobs.after_response` are **held** until
`Exchange.on_close`, that is once the reply is written, and then released to the queue. It needs the live entry point
(`run_live`, one reactor) and `Jobs.Pool` with `run_jobs` running in a `fork`, so the work happens on its own
threads and does not delay the flush. With `Jobs.Inline` the job would run on the reactor inside `on_close`: only
for jobs of microseconds.

From `pkg/hemotype/after_send_tests.blood`:

```blood
        AsLog.Memory, AsWork, Jobs.Pool(JobsConfig.new().with_concurrency(2)), AsOrders.Impl, AsOrders.Http.App, App(move Spec.new("As")),
        NoStreams, NoWs, LiveInline, http.Exchange.FromApp, AfterSend,
```

In that test a 300 ms job is queued by `POST /orders`; the client has the whole reply in a few milliseconds and the
job finishes afterwards (`marks == ["handler", "job:slow:receipt"]`).

### The held list

Two ops sit behind it: `Jobs.hold_after_response(on)` starts holding, and `Jobs.release_after_response()` returns how
many it released. `AfterSend` calls them around each request; `drain()` also releases. A request is handled and closed
in one reactor step, so a release takes that request's jobs. With several reactors a job could be released by a
neighbour's reply, never twice. Held jobs are lost if the process stops before the reply closes.

Typical use: free a per-request resource after the reply (`Jobs.after_response("release", id)`, and `Work.run`
frees it; test `after_send: a per-request resource is released after the reply`). A `defer` in the handler runs
**before** the reply.

## Choosing

| Need | Use |
|---|---|
| Deterministic tests, tiny app | `Jobs.Inline` + `drain()` |
| Run after the handler, reply may wait | `AfterResponse` + `Jobs.Inline` (any entry point) |
| Reply must not wait for the job | `AfterSend` + `Jobs.Pool` + `run_jobs` + `run_live` |
| Work independent of a request | `Jobs.enqueue` + `Jobs.Pool` |

## Limits

Everything is in process memory: no persistence, no scheduling at a future time, jobs are lost on restart or a
trap (a trap in `Work.run` exits the process). `Work` and `Jobs` are `shareable`: services a job needs must hold
shareable state (atomics, mutexes). Failed jobs stay in memory. For durable or scheduled work, use an external queue.
