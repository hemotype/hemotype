#!/usr/bin/env python3
"""Check relative links, anchors and images in the repo's Markdown files.

Scans `git ls-files '*.md'` minus docs/plans/, docs/spikes/ and docs/research/. Reports broken relative links,
missing `#anchors` (GitHub slug rules), missing images, images without alt text and images over budget
(PNG/JPG 300 KB, GIF 3 MB, SVG 150 KB). External links are skipped unless `--online` is given.
Usage: python3 docs/check_links.py [--online]. Standard library only; exit 1 on any error.
"""
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
SKIP = ("docs/plans/", "docs/spikes/", "docs/research/")
BUDGETS = {".png": 300, ".jpg": 300, ".jpeg": 300, ".gif": 3072, ".svg": 150}
MD_LINK = re.compile(r"(!?)\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
NESTED = re.compile(r"\[(!\[[^\]]*\]\([^)]*\))\]\(\s*<?([^)\s>]+)>?[^)]*\)")
REF_DEF = re.compile(r"^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)>?")
HTML_IMG = re.compile(r"<img\b[^>]*>", re.I)
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$")
STATS = {"files": 0, "links": 0}


def slug(heading: str) -> str:
    """GitHub-style anchor for a heading."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = text.replace("`", "").strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def anchors(path: Path) -> set:
    seen, out, fenced = {}, set(), False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line):
            fenced = not fenced
            continue
        m = None if fenced else HEADING.match(line)
        if m:
            s = slug(m.group(1))
            n = seen.get(s, 0)
            seen[s] = n + 1
            out.add(s if n == 0 else f"{s}-{n}")
    return out


def strip_code_spans(line: str) -> str:
    return re.sub(r"`[^`]*`", lambda m: " " * len(m.group(0)), line)


def check_image(path: Path, file_ref: Path, where: str, errors: list) -> None:
    budget = BUDGETS.get(file_ref.suffix.lower())
    if budget is not None and file_ref.is_file():
        kb = file_ref.stat().st_size / 1024
        if kb > budget:
            errors.append(f"{where}: image {file_ref.name} is {kb:.0f} KB, budget {budget} KB")


def check_online(url: str) -> str:
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "hemotype-link-check"})
        with urllib.request.urlopen(req, timeout=15):
            return ""
    except Exception as exc:  # noqa: BLE001
        return str(exc)


def check(paths: list, online: bool) -> list:
    """Return errors as `path:line: message`."""
    errors, cache = [], {}
    STATS["files"] = STATS["links"] = 0
    for raw in paths:
        path = Path(raw)
        STATS["files"] += 1
        fenced = False
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if FENCE.match(line):
                fenced = not fenced
                continue
            if fenced:
                continue
            line = strip_code_spans(line)
            where = f"{raw}:{no}"
            targets = []
            ref = REF_DEF.match(line)
            if ref:
                targets.append((ref.group(1), False))
            for m in NESTED.finditer(line):
                targets.append((m.group(2), False))
            line = NESTED.sub(lambda m: m.group(1), line)
            for m in MD_LINK.finditer(line):
                if m.group(1) and not m.group(2).strip():
                    errors.append(f"{where}: image {m.group(3)} has no alt text")
                targets.append((m.group(3), bool(m.group(1))))
            for m in HTML_IMG.finditer(line):
                tag = m.group(0)
                src = re.search(r"src\s*=\s*[\"']([^\"']+)[\"']", tag)
                alt = re.search(r"alt\s*=\s*[\"']([^\"']*)[\"']", tag)
                if src and not (alt and alt.group(1).strip()):
                    errors.append(f"{where}: image {src.group(1)} has no alt text")
                if src:
                    targets.append((src.group(1), True))
            for target, is_img in targets:
                STATS["links"] += 1
                parts = urlsplit(target)
                if parts.scheme in ("http", "https"):
                    if online:
                        err = cache.setdefault(target, check_online(target))
                        if err:
                            errors.append(f"{where}: {target} unreachable ({err})")
                    continue
                if parts.scheme:
                    continue
                if not parts.path:
                    dest = path
                elif parts.path.startswith("/"):
                    dest = ROOT / unquote(parts.path).lstrip("/")
                else:
                    dest = path.parent / unquote(parts.path)
                if not dest.exists():
                    errors.append(f"{where}: {target} does not exist")
                    continue
                if is_img:
                    check_image(path, dest, where, errors)
                if parts.fragment and dest.suffix.lower() == ".md" and dest.is_file():
                    if dest not in cache:
                        cache[dest] = anchors(dest)
                    if parts.fragment.lower() not in cache[dest]:
                        errors.append(f"{where}: anchor #{parts.fragment} not found in {dest.name}")
    return errors


def repo_files() -> list:
    out = subprocess.run(["git", "ls-files", "*.md"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [str(ROOT / f) for f in out.splitlines() if f and not f.startswith(SKIP) and (ROOT / f).exists()]


def main() -> int:
    errors = check(repo_files(), "--online" in sys.argv)
    for e in errors:
        print(e.replace(str(ROOT) + "/", ""))
    if errors:
        print(f"error: {len(errors)} link problems")
        return 1
    print(f"ok: {STATS['files']} files, {STATS['links']} links")
    return 0


if __name__ == "__main__":
    sys.exit(main())
