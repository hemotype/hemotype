# Blood traps for Hemotype users

All verified on Blood 0.0.28. If the compiler disagrees, the compiler wins.

## Syntax and language

- No imports and no `::`; no `;`. `let` is mutable (no `let mut`). `.len()` has parentheses. No `as`: use `x.to_u64()`.
- Strings: `"$name"`, `"${a.b}"`; a literal dollar is `$$` (`"$ref"` must be `"$$ref"`). `"\u00e9"` is a syntax
  error: write `"\u{e9}"`. A raw string containing `"#` needs `r##"..."##`. There is no `+` on strings: `s.push(t)`.
- `test` is a keyword, also as a field name. `s[a..b]` is already a `str`; use `.clone()` when it escapes a fn.
- Literals: `i64` and `f64` literals need a suffix when the type is not inferred (`-1i64`, `0.0f64`).
- `dbg(x)` moves `x` and returns it: call it last, or write `let _ = dbg(x)` as a test's last line.

## Failures

- `try f()` builds a `Result` only when `f` has ONE failure type; with several write
  `let r: Option<T> = try f()` or a `try { .. } catch { .. }` block.
- A catch-all arm `_ => ..` trips lint `silent_catch`: name the failure types in the arms.
- `fn` signature order: `needs { .. }` comes before `fails { .. }`.
- `x?` on an `Option` inside a `-> ()` fn is a type mismatch.

## Services, layers and provide

- In `provide { Base, L1, L2 }` the LAST wrapping layer is the outermost (the Blood guide says the opposite).
- `provide { X.Of(v) } { http.App.handle(mut req) }` inside a wrapper does not rebind the inner app's needs.
- A layer `let` step needs an explicit type, and must be a closed value, a parameter or one direct `fn` call:
  move nested calls into a helper `fn`. It cannot call a failing fn.
- A layer `defer` must call a plain fn, not a service op.
- Two `{T}.Http.App` layers cannot be stacked; use one root service with `@http.mount`.
- Tasks (`fork`, `for_n_unordered`) capture only `shareable service`s; a layer with `Option<fn(..)>` state is not
  portable to tasks.
- A non-entry fn cannot provide `std.tasks.PoolTasks`; capability layers come from `main` or a `test`.
- `provide { std.sys.Host, std.sys.Random.Live }` is ambiguous (Host already provides Random). In tests provide
  `std.sys.Random.Live` and `std.sys.Clock.Live` instead of `Host`.
- `std.sys.Stdio` is not available in `test` blocks.

## Derived HTTP

- Derived handlers render a typed failure as `{"title","status"}` only; a full problem body needs
  `fails { http.Answered }` and `fail http.Answered { .. }` (`hemotype.problem(status, detail)`).
- A derived op returning `str` answers bare text, not a JSON string.
- Every route in one router needs its own `route_id`; a reused id answers 500 at startup.
- `http.Response` bodies are buffered: no incremental streaming from `http.App` layers.
- A trap in a handler (an out-of-range index, a failed proof) exits the whole process with status 101:
  run under a supervisor.
- Two derive traits with the same short name on one type clash (`http.Api` and another `Api`).
- Attribute values are string, bool, unsuffixed int, `.Variant` or path only: no lists, no floats.
- The same attribute twice on one op or service is `duplicate_definition`.

## Names and tests

- `priv fn` is invisible from another namespace of the same package, and `priv fn` names share ONE namespace across
  the files of a namespace (two files with `priv fn raw_list` clash). The same holds for test fixtures: give them
  file-specific names. A test named like a pub fn of the namespace is `duplicate_definition`.
- `blood test` caches verdicts: force a full run with `BLOOD_NO_VERDICT_CACHE=1 blood test`.
- `blood test` does not compile code no test reaches: run `blood check` too.
- `std.Json`: `None` is `null` (a missing key also decodes to `None`); a missing non-Option key is refused; unit
  enums are strings; `std.Set` and tuples have no `std.Json` impl.
- `std.text.parse_u64` fails two types: wrap it with `catch { std.Malformed { .. } | std.Overflow { .. } => .None }`.
- macOS `sed -i` needs `sed -i ''`.
