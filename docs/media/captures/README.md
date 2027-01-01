# Raw captures

Text behind the SVG images in `docs/assets/term/`, rebuilt by `sh scripts/docs-media.sh`.

- The `$ ...` header lines (the typed command) are written by the script; everything below them is real output.
- `doctor.txt` depends on the machine: OS, clang version and optional tools. It is run in an empty folder on
  purpose, so the `project` line is about a folder without `package.blood`.
- Normalised text: home and scratch folders, ANSI colours, wrapping at 100 characters, and the port in
  `new-and-run.txt` (shown as the default 8000).
- `tests-summary.txt` runs `blood test examples/notes`, not the whole suite.
