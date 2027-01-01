#!/bin/sh
# Rebuilds every documentation image: terminal captures (docs/media/captures/*.txt -> docs/assets/term/*.svg)
# and the browser screenshots and GIF (scripts/screenshots.py). Run from anywhere: sh scripts/docs-media.sh
#
# Needs: blood 0.0.28 (~/.blood/bin), curl, jq, python3, uv (playwright, pillow), ffmpeg. Browser: `uv run --with playwright python -m playwright install chromium` once.
# Servers use ports 18580-18599 and are stopped by the trap. Nothing here touches containers.
# Machine-specific text is rewritten by the sed rules marked NORMALISE below, so reruns give the same text.
# DOCS_MEDIA_TEST_TARGET picks what `blood test` runs for the tests-summary capture (default: examples/notes).
set -u
export PATH="$HOME/.blood/bin:$PATH"
cd "$(dirname "$0")/.." || exit 2
ROOT=$(pwd)
BASE="${TMPDIR:-/private/var/folders/2h/qtn6y2yx2pg9qh8qhhtq3xzh0000gp/T/opencode}"
BASE="${BASE%/}"
case "$BASE" in */opencode) ;; *) BASE="/private/var/folders/2h/qtn6y2yx2pg9qh8qhhtq3xzh0000gp/T/opencode" ;; esac
W="$BASE/docs-media"
CAP="$ROOT/docs/media/captures"
TERM_DIR="$ROOT/docs/assets/term"
TEST_TARGET="${DOCS_MEDIA_TEST_TARGET:-examples/notes}"
PIDS=""
PORTS=""

die() { echo "docs-media: $*" >&2; exit 1; }

# Kills only the processes this run started (their PIDs are in PIDS, every server is started with `exec` so $! is
# the server itself). Ports are only reported, never used to find a victim. Deletes only paths under $W.
cleanup() {
  for p in $PIDS; do stop_tree "$p"; done
  sleep 1
  for port in $PORTS; do
    if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then echo "docs-media: warning: port $port still busy" >&2; fi
  done
  [ -n "${SCAFFOLDED:-}" ] && rm -rf "$ROOT/examples/demo"
  rm -rf "$W"
}
trap cleanup EXIT INT TERM

for tool in blood curl jq python3 uv ffmpeg lsof; do
  command -v "$tool" >/dev/null 2>&1 || die "missing tool: $tool"
done
[ -e "$ROOT/examples/demo" ] && die "examples/demo exists; remove it first (the script scaffolds there)"
[ -e "$ROOT/notes.db" ] && die "notes.db exists in the repository root; move it away first"
rm -rf "$W"; mkdir -p "$W" "$CAP" "$TERM_DIR"
export DATABASE_URL="sqlite:$W/notes.db"

# `hemotype run` starts the app as a child process: stop the children of our PID first, then the PID itself.
stop_tree() {
  pkill -P "$1" 2>/dev/null
  kill "$1" 2>/dev/null
}

kill_last() { # stops the most recently started server (its PID is the last word of PIDS)
  last=${PIDS##* }
  stop_tree "$last"
  sleep 1
}

pick_port() {
  p=18580
  while [ "$p" -le 18599 ]; do
    case " $PORTS " in *" $p "*) p=$((p + 1)); continue ;; esac
    lsof -nP -iTCP:"$p" -sTCP:LISTEN >/dev/null 2>&1
    if [ $? -ne 0 ]; then PORTS="$PORTS $p"; PORT=$p; return 0; fi
    p=$((p + 1))
  done
  die "no free port in 18580-18599"
}

wait_http() { # url
  i=0
  while [ "$i" -lt 60 ]; do
    curl -sf "$1" >/dev/null 2>&1 && return 0
    sleep 1; i=$((i + 1))
  done
  die "server did not answer at $1"
}

# NORMALISE: home folder -> ~, scratch folder -> TMP, ANSI colours removed.
clean() {
  sed -e "s|$HOME|~|g" -e "s|$BASE|TMP|g" -e "s|$W|TMP|g" -e 's/\x1b\[[0-9;]*m//g'
}

# Wraps long lines at 100 characters (continuation lines indented by two spaces) because termshot does not wrap.
wrap() {
  python3 -c '
import sys, textwrap
for line in sys.stdin.read().split("\n"):
    if len(line) <= 100:
        print(line)
    else:
        lead = len(line) - len(line.lstrip())
        print(textwrap.fill(line, width=100, subsequent_indent=" " * (lead + 2), break_long_words=False, break_on_hyphens=False))
'
}

need_text() { # file
  [ -s "$1" ] || die "empty capture: $1"
}

render() { # name title
  need_text "$CAP/$1.txt"
  blood run tools/termshot -- "$CAP/$1.txt" "$TERM_DIR/$1.svg" --title "$2" >/dev/null || die "termshot failed for $1"
  [ -s "$TERM_DIR/$1.svg" ] || die "empty svg: $1"
}

echo "== build hemotype =="
blood build hemotype.cli.main -o "$W/hemotype" >/dev/null || die "cannot build the hemotype tool"

echo "== compile-error =="
CE="$W/ce"
mkdir -p "$CE/app"
cat > "$CE/workspace.blood" <<'EOF'
Workspace {
    members: ["app"]
    toolchain: "0.0.28"
    grants: [
        Grant { via: ["http", "schedule"], source: .Blood, caps: [.Clock] }
        Grant { via: ["http", "tls"], source: .Blood, caps: [.Fs] }
        Grant { via: ["http", "tls.io"], source: .Blood, caps: [.Fs, .Net] }
    ]
}
EOF
cat > "$CE/app/package.blood" <<'EOF'
Package {
    name: "ce_app"
    version: "0.1.0"
    entry: "ce_app.main"
    caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio, .Tty]
    deps: [
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
}
EOF
cat > "$CE/app/main.blood" <<'EOF'
namespace ce_app

@derive(http.Api)
pub service S {
    @http.get(path: "/ping")
    fn ping() -> str
}

pub layer S.Impl: S {
    fn ping() -> str { "pong" }
}

pub fn main() -> u8 {
    provide { S.Http.App } {
        0
    }
}
EOF
( cd "$CE" && blood pkg lock >/dev/null 2>&1 ) || die "blood pkg lock failed in the throwaway package"
( cd "$CE" && blood check > "$W/ce.out" 2>&1 )
rc=$?
[ "$rc" -ne 0 ] || die "the throwaway package compiled; expected missing_provider"
grep -q "missing_provider" "$W/ce.out" || die "compile-error capture lacks missing_provider"
{ echo '$ blood check'; clean < "$W/ce.out" | wrap; } > "$CAP/compile-error.txt"
render compile-error "blood check"

echo "== new-and-run =="
# Users run `hemotype new` outside a workspace, so the shown output comes from a scaffold in $W/proj (default source,
# never built). The server that `hemotype run` shows needs a project that builds against this checkout, so a second
# scaffold goes into examples/demo as a workspace member (`--source workspace`; HEMOTYPE_SOURCE=path:... is refused by
# the compiler because grants only live in the root workspace). Both print the same last line.
mkdir -p "$W/proj"
( cd "$W/proj" && env -u HEMOTYPE_SOURCE "$W/hemotype" new demo > "$W/new.raw" 2>&1 ) || die "hemotype new failed"
{ echo '$ hemotype new demo'; clean < "$W/new.raw"; } > "$W/new.txt"
grep -q "project ready" "$W/new.txt" || die "hemotype new did not finish"
SCAFFOLDED=1
env -u HEMOTYPE_SOURCE "$W/hemotype" new demo --dir examples --source workspace > "$W/new2.raw" 2>&1 || die "workspace scaffold failed"
pick_port; RUN_PORT=$PORT
( cd examples/demo && exec "$W/hemotype" run --port "$RUN_PORT" > "$W/run.log" 2>&1 ) &
PIDS="$PIDS $!"
wait_http "http://127.0.0.1:$RUN_PORT/health"
{
  cat "$W/new.txt"
  echo '$ hemotype run --port 8000'
  # NORMALISE: the real run used a free port from 18580; the capture shows the default one.
  head -n 3 "$W/run.log" | clean | sed "s/$RUN_PORT/8000/g"
} > "$CAP/new-and-run.txt"
render new-and-run "hemotype new"
kill_last
rm -rf examples/demo
SCAFFOLDED=

echo "== notes server: validation-422 =="
blood build examples/notes -o "$W/notes" >/dev/null || die "cannot build examples/notes"
pick_port; NP=$PORT
( exec "$W/notes" --port "$NP" > "$W/notes.log" 2>&1 ) &
NPID=$!
PIDS="$PIDS $NPID"
wait_http "http://127.0.0.1:$NP/health"
BODY='{"title":"","body":"2 litres","tags":["home"]}'
code=$(curl -s -o "$W/422.json" -w '%{http_code}' -X POST "http://127.0.0.1:$NP/notes" -H 'Content-Type: application/json' -d "$BODY") || die "curl failed"
python3 -m json.tool "$W/422.json" > "$W/422.pretty" || die "the 422 body is not JSON"
[ "$code" = "422" ] || die "expected 422, got $code"
{
  echo "\$ curl -s -X POST localhost:8000/notes -H 'Content-Type: application/json' -d '$BODY'"
  echo "HTTP $code"
  wrap < "$W/422.pretty"
} > "$CAP/validation-422.txt"
render validation-422 "curl"
kill_last

echo "== mcp-tools-list =="
blood build examples/agent -o "$W/agent" >/dev/null || die "cannot build examples/agent"
pick_port; AP=$PORT
( exec "$W/agent" --port "$AP" > "$W/agent.log" 2>&1 ) &
PIDS="$PIDS $!"
wait_http "http://127.0.0.1:$AP/health"
curl -sf "http://127.0.0.1:$AP/mcp" -H 'Content-Type: application/json' -H 'Accept: application/json' -H 'X-API-Key: agent-key' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' > "$W/tools.json" || die "tools/list failed"
jq -r '.result.tools[] | "\(.name): \(.description | split("\n")[0])"' "$W/tools.json" > "$W/tools.lines" || die "jq failed"
[ -s "$W/tools.lines" ] || die "no MCP tools listed"
{
  echo "\$ curl -s localhost:8000/mcp -H 'X-API-Key: agent-key' -d '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}' \\"
  cat <<'EOF'
    | jq -r '.result.tools[] | "\(.name): \(.description | split("\n")[0])"'
EOF
  wrap < "$W/tools.lines"
} > "$CAP/mcp-tools-list.txt"
render mcp-tools-list "tools/list"

echo "== tests-summary =="
BLOOD_NO_VERDICT_CACHE=1 blood test "$TEST_TARGET" > "$W/test.out" 2>&1 || die "blood test $TEST_TARGET failed"
last=$(clean < "$W/test.out" | grep -v '^$' | tail -n 1)
[ -n "$last" ] || die "blood test printed nothing"
{
  echo "\$ blood test $TEST_TARGET"
  echo "$last"
} > "$CAP/tests-summary.txt"
render tests-summary "blood test"

echo "== doctor =="
mkdir -p "$W/empty"
( cd "$W/empty" && "$W/hemotype" doctor > "$W/doctor.raw" 2>&1 ) || die "hemotype doctor failed"
{ echo '$ hemotype doctor'; clean < "$W/doctor.raw"; } > "$CAP/doctor.txt"
render doctor "hemotype doctor"

cat > "$CAP/README.md" <<'EOF'
# Raw captures

Text behind the SVG images in `docs/assets/term/`, rebuilt by `sh scripts/docs-media.sh`.

- The `$ ...` header lines (the typed command) are written by the script; everything below them is real output.
- `doctor.txt` depends on the machine: OS, clang version and optional tools. It is run in an empty folder on
  purpose, so the `project` line is about a folder without `package.blood`.
- Normalised text: home and scratch folders, ANSI colours, wrapping at 100 characters, and the port in
  `new-and-run.txt` (shown as the default 8000).
- `tests-summary.txt` runs `blood test examples/notes`, not the whole suite.
EOF

echo "== screenshots and gif =="
uv run --with playwright --with pillow python scripts/screenshots.py --root "$ROOT" --work "$W" || die "screenshots failed"

echo "ok: docs media rebuilt"
