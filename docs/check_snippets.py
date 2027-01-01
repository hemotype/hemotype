#!/usr/bin/env python3
"""Check that every ```blood block of README.md and docs/guide/**/*.md is an excerpt of a real file.

Convention: a line that starts a sentence with `From`, `Source` or `Fixture` and names a file in backticks
(`From `examples/hello/hello.blood` (models and service):`), or a line holding only `` `path`: `` sets the source for the blood blocks below it, until
the next such line. A block is fresh when its non-blank lines, trimmed, appear in that file in the same order
(other lines may sit between them: it is an excerpt). A blood block with no source in force is an error.
Standard library only; exit 1 and a list of stale blocks otherwise.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NAMING = re.compile(r"^\s*(?:>\s*)?(?:(?:From|Source|Fixture)s?:?\s.*?|)`([^`\s]+\.[a-z]+)`:?\s*$|^\s*(?:>\s*)?(?:From|Source|Fixture)s?:?\s.*?`([^`\s]+\.[a-z]+)`")


def norm(lines):
    return [ln.strip() for ln in lines if ln.strip()]


def is_excerpt(block, source_lines):
    at = 0
    for want in block:
        while at < len(source_lines) and source_lines[at] != want:
            at += 1
        if at == len(source_lines):
            return want
        at += 1
    return None


def check(doc):
    problems = []
    source = None
    fence = None
    block = []
    start = 0
    for i, line in enumerate(doc.read_text().splitlines(), 1):
        if fence is None:
            m = NAMING.match(line)
            if m:
                source = m.group(1) or m.group(2)
            if line.startswith("```"):
                fence = line[3:].strip()
                block = []
                start = i
            continue
        if line.startswith("```"):
            if fence == "blood":
                where = f"{doc.relative_to(ROOT)}:{start}"
                if source is None:
                    problems.append(f"{where}: blood block with no `From `file`` line before it")
                elif not (ROOT / source).is_file():
                    problems.append(f"{where}: source file {source} does not exist")
                else:
                    src = norm((ROOT / source).read_text().splitlines())
                    miss = is_excerpt(norm(block), src)
                    if miss is not None:
                        problems.append(f"{where}: not in {source} (or out of order): {miss!r}")
            fence = None
        else:
            block.append(line)
    if fence is not None:
        problems.append(f"{doc.relative_to(ROOT)}:{start}: unterminated fence")
    return problems


def main():
    docs = [ROOT / "README.md"] + sorted((ROOT / "docs" / "guide").rglob("*.md"))
    problems = []
    for d in docs:
        problems += check(d)
    if problems:
        print("stale or unnamed snippets:")
        print("\n".join(problems))
        return 1
    print(f"ok: {len(docs)} documents, every blood block is an excerpt of its source")
    return 0


sys.exit(main())
