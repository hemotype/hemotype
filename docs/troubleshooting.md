# Troubleshooting

Each entry: the symptom, the exact message, the cause, the fix. Messages in code blocks were reproduced on
Blood 0.0.28 / Hemotype 0.1.0 on macOS arm64 (2026-12-31). Entries without a quote are described, not reproduced.
Start with `hemotype doctor` ([install](install.md#4-check-the-setup-hemotype-doctor)).

## blood: command not found

Message: `zsh: command not found: blood` in an interactive zsh (not reproduced here; a `zsh -c` script prints `zsh:1: command not found: blood`, which I did reproduce). bash and sh print `blood: command not found`, exit 127. The wording differs by shell.

Cause: `~/.blood/bin` is not on PATH in this terminal.

Fix: `export PATH="$HOME/.blood/bin:$PATH"` and add the line to your shell profile
([install, step 2](install.md#2-put-blood-on-your-path)). `hemotype doctor` reports it as
`FAIL blood        blood is not on PATH`.

## hemotype: command not found

Message: `zsh: command not found: hemotype` in an interactive zsh (a `zsh -c` script prints `zsh:1: ...`; wording differs by shell).

Cause: the tool is in `~/.local/bin`, which is not on PATH.

Fix: `export PATH="$HOME/.local/bin:$PATH"` ([install, step 3](install.md#3-build-the-hemotype-command)).

## The installer refuses the machine

Message: the installer ends with `supported: macOS arm64, Linux x86_64, Linux arm64` (from the installer's source;
not reproduced, this machine is supported).

Cause: Blood has no toolchain for your OS or CPU (for example Windows or macOS Intel).

Fix: use a supported machine or a Linux container. There is no workaround in Hemotype.

## needs blood pkg lock

Message: `error: package.lock: external dependency 'http' in package 'hello' (package.blood) needs blood pkg lock`
(`blood test` prints it as `refused request: ...`; `hemotype run` prints the `error:` form).

Cause: a new project has no `package.lock`.

Fix: `blood pkg lock`, then repeat the command.

## authority approval required

Message:

```text
pkg: authority approval required (no files modified)
  transitive dependency 'config' (via hemotype -> config) requires caps: [.Env, .Fs]
    grants:   Grant { via: ["hemotype", "config"], source: .Blood, caps: [.Env, .Fs] }
```

Cause: a dependency needs host access that your `package.blood` does not grant. `blood pkg add` (and
`blood pkg lock`) change nothing and print what to add.

Fix: copy the `Dep` and `Grant` lines it prints into `package.blood`, then run `blood pkg lock`. See
[Grants](install.md#grants).

## pkg: unable to access github.com: Could not resolve proxy

`blood pkg lock` runs `git`, and `git` uses your global `http.proxy` setting. If that proxy is not reachable from
where you are (for example a company proxy while you are off the network), the fetch fails with
`Could not resolve proxy`. Run the command with the global Git configuration ignored:

```sh
GIT_CONFIG_GLOBAL=/dev/null blood pkg lock
```

Or fix the setting: `git config --global --unset http.proxy` (and `https.proxy`).

## Local Git URL in dependencies

Message: `only direct root dependencies may use local paths or file:// URLs (use an https:// URL, or set BLOOD_PKG_ALLOW_LOCAL=1 for local testing)`

Cause: you pointed `HEMOTYPE_SOURCE` at a local clone (`file://...`); Blood allows that only for the direct
dependency, and Hemotype's own sub-packages come from the same URL.

Fix: use the `https://github.com/hemotype/hemotype` URL, or set `BLOOD_PKG_ALLOW_LOCAL=1` for local testing only.

## A dependency is missing: missing_provider

Message:

```text
[check] rejected missing_provider: layer `hello.Items.Http.App` needs `hello.Items`, which nothing provides here — add a layer for `hello.Items` to the same `provide { ... }`, or write `needs { hello.Items }` on the enclosing definition and provide it one level up (hello.main) at hello.blood:68:9 (expr 2)
```

(Your source position may differ.)

Cause: a service in a `provide { ... }` list has no layer. In the run above the first message may be
`rejected unreachable_catch_arm: no failure reaches this `catch`: ...`, which is a side effect of the same mistake.

Fix: add a layer for the service to the `provide` list, as the message says. In a new project, that is `Items.Memory`.

## The app exits right after start: cannot listen

Message (from `hemotype dev --port N` when the port is taken):

```text
{"event":"error","detail":"cannot listen"}
hemotype: the app exited; fix the code to restart it
```

Cause: another process listens on that address.

Fix: pass a free port (`--port N`) or stop the other process. `hemotype doctor --port N` tests a port first and prints
`warn port         127.0.0.1:N is in use`. Use `lsof -nP -iTCP:N -sTCP:LISTEN` to find the process.

## Tip: a leftover `app` process keeps the port busy

`hemotype dev` and `hemotype run` run your app as a child. Stop the server with Ctrl-C. If you stop `hemotype`
another way (for example `kill PID` on it alone, which left the child running here), check for a leftover `app`
process: `lsof -nP -iTCP:<port> -sTCP:LISTEN` shows it (command `app`, started as `.hemotype/app serve --port N`);
stop that PID.

## Slow first build

The first `blood pkg lock` and build download and compile dependencies: tens of seconds. Later builds are
incremental. Not an error.

## doctor: cache is not writable, or the toolchain differs

Described, not reproduced. `hemotype doctor` fails the `cache` check when the owner write bit of the Blood cache
folder is missing (fix: make `~/.cache/blood` writable by you). It reports the `toolchain` line when `workspace.blood`
pins a version other than the running compiler; run `blood toolchain list` and
`blood toolchain default 0.0.28`.

## Still stuck

Run `hemotype doctor --json` and `blood --version`, and include them in your report. The project is pre-alpha; some
failures are Blood's, not Hemotype's: `blood guide traps` lists known ones.
