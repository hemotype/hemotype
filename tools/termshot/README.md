# termshot

Turns terminal output into an SVG image for the Hemotype manual.

```sh
blood run tools/termshot -- in.txt out.svg --title "blood test"
```

Exit codes: 0 ok, 1 read or write error, 2 bad arguments.

## API (namespace `termshot`)

- `escape_xml(s: str) -> str`: escapes `& < > " '`.
- `line_class(line: str) -> str`: `prompt` (starts with `$ `), `error` (`error`, `rejected`), `warn` (`warning`,
  `WARNING`), `ok` (starts with `ok` or contains ` passed`), else `plain`, checked in that order.
- `render(text: str, title: str) -> str`: SVG text. Tabs become 4 spaces, trailing empty lines are dropped, at least
  one line is drawn. Font 14, char width 8.4, line height 20, padding 20, title bar 32.
  Width is `ceil(40 + max(60, cols) * 8.4)`, height `32 + 40 + lines * 20`.

Limits: no ANSI colour codes (strip them first), no line wrapping, monospace metrics are approximate.

Tests: `blood test tools/termshot`.
