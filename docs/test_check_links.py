import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_links  # noqa: E402

DATA = Path(__file__).resolve().parent / "testdata" / "links"


class SlugTest(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(check_links.slug("Quick start"), "quick-start")

    def test_punctuation(self):
        self.assertEqual(check_links.slug("What's new?"), "whats-new")

    def test_code_span(self):
        self.assertEqual(check_links.slug("`hemotype doctor`"), "hemotype-doctor")


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def page(self, text, name="a.md"):
        p = self.dir / name
        p.write_text(text)
        return str(p)

    def test_fixture_is_clean(self):
        files = [str(DATA / "README.md"), str(DATA / "other.md")]
        self.assertEqual(check_links.check(files, False), [])

    def test_duplicate_heading_gets_suffix(self):
        p = self.page("# T\n\n## Same\n\n## Same\n\n[x](#same) [y](#same-1)\n")
        self.assertEqual(check_links.check([p], False), [])

    def test_missing_file(self):
        p = self.page("# T\n\n[x](nope.md)\n")
        errs = check_links.check([p], False)
        self.assertEqual(len(errs), 1)
        self.assertTrue(errs[0].startswith(p + ":3:"), errs[0])

    def test_missing_anchor(self):
        p = self.page("# T\n\n[x](#nowhere)\n")
        errs = check_links.check([p], False)
        self.assertEqual(len(errs), 1)
        self.assertTrue(errs[0].startswith(p + ":3:"), errs[0])

    def test_markdown_image_without_alt(self):
        (self.dir / "x.png").write_bytes(b"png")
        p = self.page("# T\n\n![](x.png)\n")
        errs = check_links.check([p], False)
        self.assertEqual(len(errs), 1)
        self.assertTrue(errs[0].startswith(p + ":3:"), errs[0])

    def test_html_image_without_alt(self):
        (self.dir / "x.png").write_bytes(b"png")
        p = self.page('# T\n\n<img src="x.png">\n')
        errs = check_links.check([p], False)
        self.assertEqual(len(errs), 1)
        self.assertTrue(errs[0].startswith(p + ":3:"), errs[0])

    def test_html_image_with_alt_ok(self):
        (self.dir / "x.png").write_bytes(b"png")
        p = self.page('# T\n\n<img src="x.png" alt="a chart">\n')
        self.assertEqual(check_links.check([p], False), [])

    def test_oversized_png(self):
        (self.dir / "big.png").write_bytes(b"0" * (301 * 1024))
        p = self.page("# T\n\n![big](big.png)\n")
        errs = check_links.check([p], False)
        self.assertEqual(len(errs), 1)
        self.assertTrue(errs[0].startswith(p + ":3:"), errs[0])

    def test_external_skipped_offline(self):
        p = self.page("# T\n\n[x](https://example.invalid/page)\n")
        self.assertEqual(check_links.check([p], False), [])

    def test_rooted_link_ok(self):
        check_links.ROOT = self.dir
        (self.dir / "docs").mkdir()
        (self.dir / "docs" / "x.md").write_text("# X\n")
        p = self.page("# T\n\n[x](/docs/x.md)\n", "docs/a.md")
        self.assertEqual(check_links.check([p], False), [])

    def test_rooted_link_missing(self):
        check_links.ROOT = self.dir
        (self.dir / "docs").mkdir()
        p = self.page("# T\n\n[x](/docs/nope.md)\n", "docs/a.md")
        errs = check_links.check([p], False)
        self.assertEqual(len(errs), 1)
        self.assertTrue(errs[0].startswith(p + ":3:"), errs[0])

    def test_nested_outer_missing(self):
        (self.dir / "i.png").write_bytes(b"png")
        p = self.page("# T\n\n[![alt](i.png)](gone.md)\n")
        errs = check_links.check([p], False)
        self.assertEqual(len(errs), 1)
        self.assertIn("gone.md", errs[0])

    def test_nested_inner_still_checked(self):
        p = self.page("# T\n\n[![alt](missing.png)](https://x.example/y)\n")
        errs = check_links.check([p], False)
        self.assertEqual(len(errs), 1)
        self.assertIn("missing.png", errs[0])

    def test_nested_inner_alt_checked(self):
        (self.dir / "i.png").write_bytes(b"png")
        p = self.page("# T\n\n[![](i.png)](https://x.example/y)\n")
        self.assertEqual(len(check_links.check([p], False)), 1)

    def test_reference_definition_missing(self):
        p = self.page("# T\n\n[a][ref]\n\n[ref]: nope.md\n")
        errs = check_links.check([p], False)
        self.assertEqual(len(errs), 1)
        self.assertTrue(errs[0].startswith(p + ":5:"), errs[0])

    def test_reference_definition_in_fence_ignored(self):
        p = self.page("# T\n\n```\n[ref]: nope.md\n```\n")
        self.assertEqual(check_links.check([p], False), [])

    def test_code_fence_ignored(self):
        p = self.page("# T\n\n```\n[x](nope.md)\n```\n")
        self.assertEqual(check_links.check([p], False), [])


if __name__ == "__main__":
    unittest.main()
