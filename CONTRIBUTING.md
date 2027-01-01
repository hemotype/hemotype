# Contributing to Hemotype

Thanks for looking. Hemotype is pre-alpha and maintained by one person, so reviews can be slow. Small, focused pull
requests with a test are the easiest to merge.

By taking part you agree to the [Code of Conduct](CODE_OF_CONDUCT.md). To report a security problem, use
[SECURITY.md](SECURITY.md) and not a public issue.

## Set up

1. Install Blood 0.0.28 and build the CLI: [docs/install.md](docs/install.md). Run `hemotype doctor` to check the setup.
2. Clone the repository and run every command from its root, with Blood on the path:
   `export PATH="$HOME/.blood/bin:$PATH"`.
3. Blood is pre-alpha and not in most training data or memory. Read `blood guide` (and `blood guide language`,
   `effects`, `traps`, `testing`) before you write Blood. When the compiler and a doc disagree, the compiler wins.
   [AGENTS.md](AGENTS.md) lists verified Blood facts and applies to people as much as to agents.

## Run the gates

```sh
blood check
BLOOD_NO_VERDICT_CACHE=1 blood test
blood lint
python3 docs/check_snippets.py
python3 docs/check_links.py
python3 scripts/gen_feature_matrix.py --check
python3 scripts/gen_llms.py --check
```

`blood check` must print `ok: check`, `blood test` must pass with 0 refused, and `blood lint` must print
`ok: 0 lint findings`. You can run one package with `BLOOD_NO_VERDICT_CACHE=1 blood test pkg/hemotype`. Tests that
start a server use port 0.

## Write the test first

Write a failing test, see it fail, write the smallest code that makes it pass, then run the gates. Tests live in
`*_tests.blood` files next to the code. A bug fix starts with a test that reproduces the bug. Every public item gets a
`///` doc comment; helpers are `priv fn`.

## Commit messages

English, one line, `area: what changed` (`hemotype: reject unknown query keys`, `docs: explain AfterSend`). Say
why in the body when it is not obvious. One topic per commit.

## A good pull request

- Does one thing and says what and why in a few lines.
- Has a test that failed before the change and passes now, and the output of the gates.
- Updates the docs it touches: the package README, the manual page, the [feature matrix](docs/feature-matrix.md)
  row if a feature changed status. Every code block in a doc is an excerpt of a compiled file; `check_snippets.py`
  enforces it.
- Adds no runtime dependency to the framework packages without a discussion first.
- Makes no performance claim without a reproducible benchmark in [bench/](bench/README.md).

## Generated files

Do not edit these by hand; rerun the script and commit the result.

| File | Command |
|---|---|
| `docs/feature-matrix.md` | `python3 scripts/gen_feature_matrix.py` |
| `llms-full.txt` | `python3 scripts/gen_llms.py` (after any change to the README, the manual or a package README) |
| `pkg/cli/skill_data.blood` | `python3 scripts/gen_skill.py` (source: `skills/hemotype/`) |
| `docs/assets/term/*.svg`, `docs/assets/screens/*` | `sh scripts/docs-media.sh` (needs `curl`, `jq`, `uv`, `ffmpeg`; see the header of the script) |

## Original work

Write your code and your prose yourself. Do not copy code or text from FastAPI, Starlette, Pydantic or any other
framework, and do not paste output from a tool that did. Comparisons are welcome when they are factual and link to
the other project's own documentation. Hemotype is similar to FastAPI in what it offers; do not describe it as a copy,
clone, replica or port of it. Do not use another project's logo.

## Crypto and TLS need extra care

Blood's crypto and TLS are unaudited, and so is the JWT, session and Digest code in `pkg/auth`. Changes there need
tests for the failure cases (bad signature, expired, wrong audience, truncated input), a note in the package README
about what is not covered, and a maintainer's explicit review. Never add a feature that makes it easier to put TLS
termination or secrets handling in the framework; production TLS terminates in a reverse proxy.

## Language and name

Code, comments, docs and commit messages are in English. Write **Hemotype** in prose and `hemotype` in code, commands,
package names and URLs.
