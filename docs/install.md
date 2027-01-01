# Install Hemotype

From a clean machine to a running API takes about ten minutes, most of it downloads. This page installs the Blood
compiler, builds the `hemotype` command, checks the setup with `hemotype doctor`, and explains the one step that
surprises people: capability grants.

> **Pre-alpha.** Hemotype is 0.1.0 and runs on Blood, a pre-alpha language that changes without back-compat.
> Hemotype is pinned to Blood **0.0.28**; other versions are not tested. Blood's cryptography and TLS are
> unaudited (`std.crypto`, `tls`, `jwt`, and anything built on them; see
> [Blood's package list](https://blood-lang.org)). Do not use them to protect real data. Terminate TLS in a
> reverse proxy (see [deployment](guide/recipes/deployment.md)). A trap in a handler exits the process: run under a
> supervisor. See [Honest limits](../README.md#honest-limits).

## Requirements

Checked on 2026-12-31. Source: the installer served at `https://blood-lang.org/install.sh`, which stops with
`supported: macOS arm64, Linux x86_64, Linux arm64` on any other machine.

| Need | Value | Notes |
|---|---|---|
| Operating system | macOS arm64, Linux x86_64, Linux arm64 | The platforms Blood's installer lists. Windows and macOS Intel are not listed there. |
| Blood compiler | 0.0.28 | Pinned by `workspace.blood` in this repository. |
| C toolchain | `clang` | On macOS, `xcode-select --install`. On Debian or Ubuntu, `sudo apt-get install clang`. `hemotype doctor` reports the version it finds. |
| `git` | any recent | Clones the source, and `blood` fetches Git dependencies with it. |
| `curl`, `sh` | any | Used by the installer. |
| Free port | one, default 8000 | Pass `--port N` to use another. |
| Podman | optional | Only for the container demo of `examples/notes`. |

Hemotype itself was exercised on macOS arm64 only. The Linux rows come from Blood's installer, not from a Hemotype run.

## 1. Install Blood

<!-- rehearse -->
```sh
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.28
```

The last lines of the output:

```text
Installed blood 0.0.28 to /Users/you/.blood/toolchains/v0.0.28
Set default toolchain to 0.0.28 (/Users/you/.blood/bin/blood)
...
Add Blood to your PATH:
  export PATH="/Users/you/.blood/bin:$PATH"
```

Per the installer script (read on 2026-12-31): it verifies the archive's SHA-256 against `SHA256SUMS.txt` before
extracting, installs under `~/.blood` (the root changes with `--root` or `BLOOD_HOME`), and uses a temporary folder
under `$TMPDIR` while it works. It also warns if a `~/.local/bin/blood` exists that could shadow the install.

## 2. Put Blood on your PATH

For the current shell, in any shell:

<!-- rehearse -->
```sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version
```

Expected:

```text
blood 0.0.28 (#43475fb3, store vintage #b6a0044a)
```

Make it permanent:

| Shell | Line to add | File |
|---|---|---|
| zsh | `export PATH="$HOME/.blood/bin:$PATH"` | `~/.zshrc` |
| bash | `export PATH="$HOME/.blood/bin:$PATH"` | `~/.bashrc` (Linux) or `~/.bash_profile` (macOS) |
| fish | `fish_add_path $HOME/.blood/bin` | run once; fish stores it |

Open a new terminal and run `blood --version` again. Without the line, a new interactive zsh prints
`zsh: command not found: blood` (a `zsh -c` script prints `zsh:1: command not found: blood`, which was reproduced here; bash: `blood: command not found`); see [troubleshooting](troubleshooting.md#blood-command-not-found).

The pin: check that 0.0.28 is the default toolchain.

<!-- rehearse -->
```sh
blood toolchain list
```

```text
* 0.0.28 (default)
```

The `*` marks the version you are running. Inside the Hemotype repository, `workspace.blood` pins `toolchain: "0.0.28"`,
so `blood` switches to that version before it loads anything.

## 3. Build the `hemotype` command

Hemotype is a source dependency, not a binary download: you build the command line tool from the tagged source.

<!-- rehearse -->
```sh
git clone -c advice.detachedHead=false --branch v0.1.0 https://github.com/hemotype/hemotype hemotype-src
cd hemotype-src
mkdir -p ~/.local/bin
blood build hemotype.cli.main -o ~/.local/bin/hemotype
cd ..
```

Expected last line (the path is yours):

```text
ok: built hemotype.cli.main -> /Users/you/.local/bin/hemotype
```

Put `~/.local/bin` on your PATH the same way as in step 2 (`export PATH="$HOME/.local/bin:$PATH"`; fish:
`fish_add_path $HOME/.local/bin`). You can delete `hemotype-src` afterwards; the tool does not need it.

<!-- rehearse -->
```sh
export PATH="$HOME/.local/bin:$PATH"
hemotype --version
```

```text
hemotype 0.1.0
```

## 4. Check the setup: `hemotype doctor`

<!-- rehearse -->
```sh
hemotype doctor --port 18570
```

Output on a healthy macOS arm64 machine, run outside any project (your versions and cache path will differ; `--port` is the port to test,
default 8000):

```text
ok   blood        blood 0.0.28
skip toolchain    no toolchain pin found in workspace.blood
ok   platform     macos arm64 27.2.1
ok   build-tools  Apple clang version 21.0.0 (clang-2100.4.1.1)
ok   cache        /Users/you/.cache/blood is writable
ok   port         127.0.0.1:18570 is free
skip project      no package.blood in this folder
ok   optional:podman found
skip optional:docker not found; runs the container demos when podman is absent
ok   optional:uv  found
skip optional:oha not found; load generator for the benchmarks
doctor: 7 ok, 0 warn, 0 fail, 4 skipped
```

`ok` and `skip` need nothing. `warn` is worth reading and does not change the exit code. `fail` makes the exit code 1
and prints a `fix:` line. Add `--json` for machine-readable output. When Blood is not on PATH:

```text
FAIL blood        blood is not on PATH
  fix: curl -fsSL https://blood-lang.org/install.sh | sh, then add export PATH="$HOME/.blood/bin:$PATH" to your shell profile
```

When the port is taken:

```text
warn port         127.0.0.1:18571 is in use
  fix: pass another port: hemotype dev --port N
```

![Terminal capture of hemotype doctor: one line per check, each marked ok or skip, ending with the summary line.](assets/term/doctor.svg)

*Example output; yours will differ by machine.*

Run `hemotype doctor` inside a project to also check that `package.blood` lists the grants (next section).

## Rehearsal and offline installs

This is how the documentation itself is tested; it is not a step to follow on a normal install. The published
repository URL is replaced by a local copy:

```text
git clone --bare <path to a Hemotype checkout> hemotype.git
git --git-dir=hemotype.git tag v0.1.0 <commit>
BLOOD_PKG_ALLOW_LOCAL=1 HEMOTYPE_SOURCE=git:file://<absolute path to hemotype.git>@v0.1.0 hemotype new hello
```

Keep `BLOOD_PKG_ALLOW_LOCAL=1` set for every later `blood` command in that project. Blood allows `file://` URLs only
with it (see [troubleshooting](troubleshooting.md#local-git-url-in-dependencies)).

## Grants

Blood limits what a package may do to the host. Each package declares `caps` (capabilities such as `.Fs`, `.Net`,
`.Process`, `.Env`, `.Clock`, `.Random`, `.Scheduler`, `.Stdio`). A package fetched from Git or the Blood release gets
**no** capabilities unless the project that depends on it grants them. `blood check` refuses ungranted access.
This is the Blood language rule, described in `blood guide packages`.

Two kinds of approval exist:

- **Direct dependency:** `Dep { name, source, caps: [...] }` in `package.blood`. Hemotype is a Git dependency; its
  subfolder is chosen with `path`.
- **Transitive dependency** (a package your dependency uses): a `Grant { via: [...], source, caps }`. `via` is the
  chain from a direct dependency to the package; `source` says where the package comes from.

`hemotype new` writes all of this for you. This is the real manifest it generates (the repository URL here is the
published one; `hello` is the project name):

```blood
Package {
    name: "hello"
    version: "0.1.0"
    entry: "hello.main"
    caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio, .Tty]
    deps: [
        Dep { name: "http", source: .Blood, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Dep { name: "hemotype", source: .Git { url: "https://github.com/hemotype/hemotype", tag: "v0.1.0", path: "pkg/hemotype" }, caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio] }
    ]
    grants: [
        Grant { via: ["http", "schedule"], source: .Blood, caps: [.Clock] }
        Grant { via: ["http", "tls"], source: .Blood, caps: [.Fs] }
        Grant { via: ["http", "tls.io"], source: .Blood, caps: [.Fs, .Net] }
        Grant { via: ["hemotype", "config"], source: .Blood, caps: [.Env, .Fs] }
        Grant { via: ["hemotype", "otel"], source: .Blood, caps: [.Clock, .Env, .Random] }
        Grant { via: ["hemotype", "otel.http"], source: .Blood, caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio] }
        Grant { via: ["hemotype", "otel.http", "log"], source: .Blood, caps: [.Clock, .Env, .Fs, .Stdio] }
        Grant { via: ["hemotype", "hemotype.auth"], source: .Git { url: "https://github.com/hemotype/hemotype", path: "pkg/auth" }, caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
    ]
}
```

Run `blood pkg lock` once after `hemotype new`: it resolves the dependencies, checks the grants and writes
`package.lock` (see the [quick start](quickstart.md)).

### Adding Hemotype to an existing package

A package in a subfolder of a Git repository is added with `--path`; the capabilities are `--caps`:

```sh
blood pkg add https://github.com/hemotype/hemotype --tag v0.1.0 --path pkg/hemotype --name hemotype \
  --caps Clock,Env,Fs,Net,Process,Random,Scheduler,Stdio
```

Without the grants, `blood pkg add` changes nothing and lists what it needs (checked here against a local clone; the
list continues with one `Grant` per transitive package):

```text
pkg: authority approval required (no files modified)
  transitive dependency 'config' (via hemotype -> config) requires caps: [.Env, .Fs]
    grants:   Grant { via: ["hemotype", "config"], source: .Blood, caps: [.Env, .Fs] }
  direct dependency 'hemotype' requires caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
    manifest: Dep { name: "hemotype", source: .Git { url: "...", tag: "v0.1.0", path: "pkg/hemotype" }, caps: [...] }
    flags:    --caps Clock,Env,Fs,Net,Process,Random,Scheduler,Stdio
```

Copy the `Dep` and the `Grant` lines into `package.blood`, then run `blood pkg lock`. A direct dependency cannot
have a `Grant`; fetched packages' own `grants` are ignored. Grants are the reason a new project looks long: nothing
is hidden, and the list is what the framework's dependencies are allowed to do.

## Editor setup

Blood ships a language server: `blood lsp --stdio`. Point your editor's LSP client at that command for `.blood`
files. This was not tested with a specific editor here; Blood's own guide (`blood guide`) is the reference.

## Container path (not rehearsed)

`examples/notes` has a dev-only compose file that builds the app in a container: it installs Blood 0.0.28 with the
same installer, builds `notes.main`, and serves on host port 8461 against PostgreSQL on an external network. Read
[`examples/notes/compose.yaml`](../examples/notes/compose.yaml), [`Containerfile`](../examples/notes/Containerfile)
and [the example README](../examples/notes/README.md). This path was **not run**. You need Podman and a `trackhub-net` network that holds a PostgreSQL named `postgres_db`;
the example README shows how to create both.

## Upgrade

Upgrade Blood by following `blood guide upgrading`: `blood update --check`, then `blood update`. Do that only when a
Hemotype release names the new version; Hemotype 0.1.0 is tested with 0.0.28. To upgrade Hemotype, rebuild the tool
from a newer tag (step 3) and change the `tag` in your `package.blood`, then run `blood pkg update`.

## Uninstall

Not rehearsed on this machine.

```sh
rm ~/.local/bin/hemotype      # the command line tool
rm -rf ~/.blood               # Blood toolchains (also removes every pinned version)
rm -rf ~/.cache/blood         # downloaded packages
```

Then remove the `PATH` lines from your shell profile.
