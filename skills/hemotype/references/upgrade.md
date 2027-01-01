# Upgrading a Hemotype app

Blood is pre-alpha and ships breaking releases often. A Hemotype release pins one Blood version
(`toolchain` in `workspace.blood`); upgrades are deliberate. v0.1.0 pins Blood 0.0.28.

## Moving to a newer Blood

1. Commit your work. Run `blood check`, `BLOOD_NO_VERDICT_CACHE=1 blood test` and `blood lint` first, so you know
   the starting state.
2. Read `blood guide upgrading`.
3. Preview the rewrite, then apply it: `blood rewrite --to VERSION --in DIR` prints diffs;
   add `--apply` to write them. It runs the bundled migrations in `(from, VERSION]` and updates the toolchain pin.
   An unpinned workspace needs `--from VERSION` too. `blood rewrite --list` shows the built-in passes
   (`namespace-semicolon`, `explicit-visibility`, `bare-match-variant`, `leading-dot`, `callable-type`,
   `attribute-syntax`, `drop-batches`).
4. Run the three checks again and fix what the rewrite could not.

## Moving to a newer Hemotype

1. Read `CHANGELOG.md` of the release you move to, and the "Honest limits" section of the README.
2. Change the dependency (`workspace` member, `git:URL@TAG` or `path:DIR`; `hemotype new --source ..` shows the
   `Dep` and `Grant` lines your `package.blood` needs, and `blood pkg lock` refreshes the lock).
3. Reinstall this skill so it matches the CLI: `hemotype skill install --force`.
4. `blood check`, then tests, then lint.

## What v0.1.0 is (first version)

First Hemotype release, Blood 0.0.28, local only. Core: derivers `hemotype.Model`, `hemotype.Problem`, `hemotype.ApiMeta`;
`Spec`, `App`, `SecureApp`; parameters, JSON/form/multipart bodies, uploads; validation with all errors in one
`422 application/problem+json`; OpenAPI 3.1 with one response per typed failure; own `/docs` and `/reference`
without a CDN; MCP at `/mcp`; auth (unaudited); middleware layers; jobs, lifecycle and settings; SSE and WebSockets;
metrics and opt-in OpenTelemetry; CLI `new|dev|run|openapi|routes|gen ts|skill`. There is nothing older to migrate
from; later versions list their breaking changes in `CHANGELOG.md`.
