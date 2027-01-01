import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_llms  # noqa: E402

REPO = Path(__file__).resolve().parent.parent

HOME = """# Manual

## Learning path

1. [Install](install.md): setup.
2. [Tutorial](guide/tutorial.md): a tour.

## Map of the manual

| Page | What it covers |
|---|---|
| [Install](install.md) | Setup |
| [FAQ](faq.md) | Answers |
| [Tutorial](guide/tutorial.md) | Tour |
| [Plans](plans/secret.md) | Internal |
| [Root](../README.md) | Root readme |

## API reference

| [pkg](../pkg/core/README.md) | ref |
"""


def make_repo(root: Path) -> None:
    files = {
        "README.md": "# Root\n\n![logo](docs/assets/logo.png)\n\n<!-- hidden -->\ntext\n",
        "docs/README.md": HOME,
        "docs/install.md": "# Install\n",
        "docs/faq.md": "# FAQ\n",
        "docs/guide/tutorial.md": "# Tutorial\n\n[![badge](a.svg)](x.md)\n\n```html\n<!-- keep -->\n```\n",
        "docs/plans/secret.md": "# Secret\n",
        "PLAN.md": "# Plan\n",
        "pkg/core/README.md": "# core\n",
        "pkg/zeta/README.md": "# zeta\n",
        "pkg/empty/x.txt": "no readme\n",
    }
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


class GenLlmsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        make_repo(self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def sources(self, text):
        return [l[len("Source: "):] for l in text.splitlines() if l.startswith("Source: ")]

    def test_header_format(self):
        text = gen_llms.build(self.root)
        self.assertTrue(text.startswith("Source: README.md\n\n"))
        self.assertIn("\n---\n\nSource: docs/install.md\n\n# Install", text)

    def test_order_follows_docs_readme(self):
        got = self.sources(gen_llms.build(self.root))
        self.assertEqual(got, [
            "README.md", "docs/README.md", "docs/install.md", "docs/guide/tutorial.md", "docs/faq.md",
            "pkg/core/README.md", "pkg/zeta/README.md",
        ])

    def test_never_includes_internal_paths(self):
        text = gen_llms.build(self.root)
        for bad in ("docs/plans/", "docs/research/", "docs/spikes/", "PLAN.md"):
            self.assertNotIn("Source: " + bad, text)

    def test_images_and_comments_dropped_but_code_kept(self):
        text = gen_llms.build(self.root)
        self.assertNotIn("![", text)
        self.assertNotIn("hidden", text)
        self.assertNotIn("badge", text)
        self.assertIn("<!-- keep -->", text)
        self.assertIn("text", text)

    def test_deterministic(self):
        self.assertEqual(gen_llms.build(self.root), gen_llms.build(self.root))

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(REPO / "scripts" / "gen_llms.py"), "--root", str(self.root), *args],
            capture_output=True, text=True)

    def test_check_missing_and_stale_and_fresh(self):
        self.assertEqual(self.run_cli("--check").returncode, 1)
        self.assertEqual(self.run_cli().returncode, 0)
        self.assertEqual(self.run_cli("--check").returncode, 0)
        (self.root / "docs/faq.md").write_text("# FAQ changed\n", encoding="utf-8")
        r = self.run_cli("--check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("stale", r.stdout + r.stderr)

    def test_real_repo_headers_are_unambiguous(self):
        text = gen_llms.build(REPO)
        lines = [l for l in text.splitlines() if l.startswith("Source: ")]
        self.assertEqual(len(lines), len(gen_llms.sources(REPO)))
        for l in lines:
            self.assertTrue((REPO / l[len("Source: "):]).is_file(), l)

    def test_llms_txt_has_no_internal_links(self):
        text = (REPO / "llms.txt").read_text(encoding="utf-8")
        for bad in ("docs/plans", "docs/research", "docs/spikes", "PLAN.md"):
            self.assertNotIn(bad, text)
        self.assertTrue(text.startswith("# Hemotype\n"))

    def test_llms_txt_links_point_at_real_files(self):
        text = (REPO / "llms.txt").read_text(encoding="utf-8")
        prefix = gen_llms.REPO_URL + "/blob/main/"
        urls = re.findall(r"\]\((https?://[^)]+)\)", text)
        self.assertTrue(urls)
        for url in urls:
            self.assertTrue(url.startswith(prefix), url)
            rel = url[len(prefix):]
            if rel != "llms-full.txt":
                self.assertTrue((REPO / rel).is_file(), rel)


if __name__ == "__main__":
    unittest.main()
