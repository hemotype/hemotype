# hemotype.cli

The `hemotype` command-line tool (`blood build hemotype.cli.main -o hemotype`). Depends only on `std`; it drives
`blood build` and the user's app binary (`.hemotype/app`) as child processes and does not link the framework.

Commands: `new NAME [--dir PATH] [--source workspace|git:URL@TAG|path:DIR]`, `dev [--port N] [--entry SYM]`,
`run [--host H] [--port N] [--workers N|auto] [--entry SYM]`, `openapi [--out FILE] [--pretty]`, `routes`,
`gen ts [--out DIR]`, `skill install [--dir DIR] [--claude] [--force]`, `skill print`, `doctor [--json] [--port N]`, `help`, `--version`. The entry is `--entry SYM` or the `entry` field of `./package.blood`.

## Pure functions (tested)

- `parse_cli(args: Vec<str>) -> CliCommand`: command line to command; bad input is `.Invalid { message }`.
- `parse_source(text: str) -> Option<Source>`; `valid_name(name: str) -> bool`; `usage() -> str`.
- `discover_entry(manifest_text: str, flag: str) -> str fails { CliError }`.
- `build_command(entry: str, release: bool) -> Vec<str>`: `blood build ENTRY -o .hemotype/app --dev|--release`.
- `app_args(cmd: CliCommand) -> Vec<str>`: subcommand arguments handed to the built app.
- `changed(before, after: Vec<(str, u64)>) -> bool`; `watched(path: str) -> bool`.
- `scaffold_files(name: str, source: Source) -> Vec<(str, str)>`; `package_text(name, source) -> str`.
- `resolve_source(source: Source, in_workspace: bool) -> Source` (Auto outside a workspace is `default_source()`); `lists_examples(text) -> bool`.

## Doctor and default source

- `doctor_checks(f: DoctorFacts) -> Vec<Check>`: ids `blood`, `toolchain`, `platform`, `build-tools`, `cache`, `port`, `project`, `optional:<tool>`.
- `doctor_text(checks) -> str`, `doctor_json(checks) -> str`, `exit_code(checks) -> u8` (1 when any check is `Fail`).
- `gather_facts(port: u16) -> DoctorFacts needs Env, Fs, Process, Net`: only detects tools (`<tool> --version`); the port check binds 127.0.0.1:PORT and closes.
- The cache check tests the owner write bit of the cache folder only, not who owns it.
- `default_source() -> Source`: `git:https://github.com/hemotype/hemotype@v0.1.0`, used by `new` outside a workspace.
- `source_from(flag, env_value) -> Option<Source>`: `--source` wins, then `HEMOTYPE_SOURCE`, else `Auto`.

## Bundled agent skill

- `skill_files() -> Vec<(str, str)>`: the skill (`SKILL.md`, `references/{patterns,traps,upgrade}.md`) embedded in the binary.
  The source of truth is `skills/hemotype/`; `python3 scripts/gen_skill.py` regenerates `skill_data.blood` (do not edit it). The test
  `skill: the embedded text equals skills/hemotype/` reads the files (workspace root) and fails when they drift.
- `install_skill(dir: str, opts: SkillOpts) -> Vec<str> needs Fs fails CliError`: writes `dir/.agents/skills/hemotype/` (and
  `.claude/skills/hemotype/` with `SkillOpts { claude: true }`); refuses to overwrite unless `SkillOpts { force: true }`.
- `new_done_message(target) -> str`: the last line of `hemotype new` (mentions `hemotype skill install`).

## Effectful shell

- `scan(root: str) -> Vec<(str, u64)>`: watched files with mtimes (skips `.*`, `node_modules`, `client`).
- `inside_workspace(dir: str) -> bool`, `write_scaffold(root, files) -> Vec<str> fails { CliError }` (never overwrites).
- `read_entry`, `build_app`, `run_app`, `dev_loop`, `execute(cmd) -> u8`, `main() -> u8`.

## Limits

- The scaffold template (`templates.blood`, the only place to edit) was compiled, tested and linted as a
  workspace member against the real framework (`hemotype.ApiMeta`, `Items.Api.meta()`, `hemotype.run_with`); the
  generated `openapi`, `routes`, `gen ts` and `run` work end to end. `--dir` is the PARENT folder of the project.
- `--source git:` adds the grants `blood pkg lock` asks for (checked against a local git repo with
  `BLOOD_PKG_ALLOW_LOCAL=1`). `--source path:` only works
  inside a workspace where both the project and the framework are members (the compiler refuses other paths).
- `dev` polls mtimes every 500 ms, runs the app through `env HEMOTYPE_ENV=dev`, and has no debounce.
- `dev`/`run`/`openapi`/`routes`/`gen ts` need the app to understand the CLI subcommands (`serve`, `openapi`, `routes`); only `dev`'s
  rebuild/restart was checked here, with a stand-in app.
- `doctor` reads `workspace.blood`/`package.blood` in the current folder; the grants check is a text heuristic.
- Unix only (uses `env`); `new` detects workspaces by `workspace.blood` text containing `examples/*`.
