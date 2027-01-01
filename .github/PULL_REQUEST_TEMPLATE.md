## What and why

<!-- A few lines: what changes and why. -->

## Checklist

- [ ] I wrote a failing test first and it passes now.
- [ ] `blood check` prints `ok: check`.
- [ ] `BLOOD_NO_VERDICT_CACHE=1 blood test` passes with 0 refused.
- [ ] `blood lint` prints `ok: 0 lint findings`.
- [ ] `python3 docs/check_snippets.py` and `python3 docs/check_links.py` pass.
- [ ] Docs are updated (package README, manual page, feature matrix row); generated files were regenerated
      (`python3 scripts/gen_feature_matrix.py`, `python3 scripts/gen_llms.py`).
- [ ] I wrote the code and the prose myself: nothing is copied from FastAPI, Starlette, Pydantic or another framework.
- [ ] No performance claim without a reproducible benchmark in `bench/`.
- [ ] Changes to crypto, TLS or `pkg/auth` have failure-case tests and a note on what is not covered.
