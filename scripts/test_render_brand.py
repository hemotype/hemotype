import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

BRAND = Path(__file__).resolve().parent.parent / "docs" / "assets" / "brand"
SVGS = ["logo", "logo-dark", "mark", "mark-dark", "banner-light", "banner-dark",
        "favicon", "mascot", "mascot-dark", "social-preview"]


class BrandAssets(unittest.TestCase):
    def test_files_exist(self):
        for n in [s + ".svg" for s in SVGS] + ["favicon-32.png", "social-preview.png", "tokens.json", "README.md"]:
            self.assertTrue((BRAND / n).is_file(), n)

    def test_png_sizes(self):
        self.assertEqual(Image.open(BRAND / "social-preview.png").size, (1280, 640))
        self.assertEqual(Image.open(BRAND / "favicon-32.png").size, (32, 32))

    def test_svgs_clean(self):
        for s in SVGS:
            f = BRAND / (s + ".svg")
            text = f.read_text()
            ET.fromstring(text)
            self.assertEqual(re.findall(r"https?://[^\"' ]+", text), ["http://www.w3.org/2000/svg"], s)
            self.assertNotIn("<image", text, s)
            self.assertNotIn("@import", text, s)
            self.assertNotIn("font-family", text, s)
            self.assertLessEqual(f.stat().st_size, 150 * 1024, s)

    def test_old_bracket_mark_is_gone(self):
        for s in SVGS:
            self.assertNotIn("M20 17L8 32", (BRAND / (s + ".svg")).read_text(), s)

    def test_png_budget(self):
        for n in ("social-preview.png", "favicon-32.png"):
            self.assertLessEqual((BRAND / n).stat().st_size, 300 * 1024, n)


if __name__ == "__main__":
    unittest.main()
