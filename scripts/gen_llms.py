#!/usr/bin/env python3
"""Generate llms-full.txt: the README, then the manual in the order of docs/README.md, then the package READMEs.

Usage: python3 scripts/gen_llms.py [--check] [--root DIR] [--out PATH]
Each part starts with `Source: <repo-relative path>`. Images and HTML comments are removed; nothing else is
changed. Pages under docs/plans/, docs/research/, docs/spikes/ and PLAN.md are never included. `--check` writes
nothing and exits 1 when the output is missing or stale. Standard library only; the output has no timestamps.
"""
import argparse
import re
import sys
from pathlib import Path, PurePosixPath

REPO_URL = "https://github.com/hemotype/hemotype"
DEFAULT_ROOT = Path(__file__).resolve().parent.parent
EXCLUDED = ("docs/plans/", "docs/research/", "docs/spikes/", "PLAN.md")
SECTIONS = ("learning path", "map of the manual")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>#]+\.md)(?:#[^)\s>]*)?>?[^)]*\)")
FENCE = re.compile(r"(^```.*?^```[^\n]*$)", re.M | re.S)
LINKED_IMAGE = re.compile(r"\[\s*!\[[^\]]*\]\([^)]*\)\s*\]\([^)]*\)")
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
HTML_IMG = re.compile(r"<img\b[^>]*>", re.I)
COMMENT = re.compile(r"<!--.*?-->", re.S)


def excluded(rel: str) -> bool:
    return any(rel == p or rel.startswith(p) for p in EXCLUDED)


def clean(text: str) -> str:
    """Drop images and HTML comments outside code fences."""
    parts = FENCE.split(text)
    for i in range(0, len(parts), 2):
        seg = parts[i]
        for rx in (COMMENT, LINKED_IMAGE, IMAGE, HTML_IMG):
            seg = rx.sub("", seg)
        parts[i] = seg
    return re.sub(r"\n{3,}", "\n\n", "".join(parts)).strip("\n") + "\n"


def manual_order(root: Path) -> list:
    """Pages linked from the learning path and the map table of docs/README.md, in order of appearance."""
    home = root / "docs" / "README.md"
    if not home.is_file():
        return []
    out, active = [], False
    for line in home.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            active = line[3:].strip().lower() in SECTIONS
            continue
        if not active:
            continue
        for target in LINK.findall(line):
            if "://" in target:
                continue
            rel = PurePosixPath("docs", target)
            parts = []
            for seg in rel.parts:
                if seg == "..":
                    if parts:
                        parts.pop()
                elif seg != ".":
                    parts.append(seg)
            rel = "/".join(parts)
            if rel in out or excluded(rel) or not (root / rel).is_file():
                continue
            out.append(rel)
    return out


def sources(root: Path) -> list:
    """Repo-relative paths in output order."""
    order = ["README.md"]
    if (root / "docs" / "README.md").is_file():
        order.append("docs/README.md")
    order += manual_order(root)
    pkgs = sorted(p.relative_to(root).as_posix() for p in (root / "pkg").glob("*/README.md"))
    order += pkgs
    seen, result = set(), []
    for rel in order:
        if rel in seen or excluded(rel) or not (root / rel).is_file():
            continue
        seen.add(rel)
        result.append(rel)
    return result


def build(root: Path) -> str:
    chunks = []
    for rel in sources(root):
        body = clean((root / rel).read_text(encoding="utf-8"))
        chunks.append(f"Source: {rel}\n\n{body}")
    return "\n---\n\n".join(chunks)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 when the output file is missing or stale")
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    out = args.out or args.root / "llms-full.txt"
    text = build(args.root)
    if args.check:
        if not out.is_file() or out.read_text(encoding="utf-8") != text:
            print(f"stale: {out.name}; run python3 scripts/gen_llms.py", file=sys.stderr)
            return 1
        print(f"ok: {out.name} is up to date")
        return 0
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out.name}: {len(sources(args.root))} parts, {len(text)} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
