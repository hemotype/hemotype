"""Render social-preview.png (1280x640) and favicon-32.png (32x32) from the brand SVGs.

Usage: python3 scripts/render_brand.py   (re-executes itself through uv)
"""
import os
import subprocess
import sys
from pathlib import Path

BRAND = Path(__file__).resolve().parent.parent / "docs" / "assets" / "brand"
JOBS = [("social-preview.svg", "social-preview.png", 1280, 640),
        ("favicon.svg", "favicon-32.png", 32, 32),
        ("favicon.svg", "favicon-16.preview.png", 16, 16)]


def render():
    from PIL import Image
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch()
        for src, dst, w, h in JOBS:
            pg = b.new_page(viewport={"width": w, "height": h})
            svg = (BRAND / src).read_text()
            pg.set_content('<body style="margin:0;background:transparent">'
                           + svg.replace('width="%s"' % "1280", 'width="%d"' % w, 1) + "</body>")
            pg.evaluate("""([w,h])=>{const s=document.querySelector('svg');s.setAttribute('width',w);s.setAttribute('height',h)}""", [w, h])
            pg.screenshot(path=str(BRAND / dst), omit_background=True)
        b.close()
    for _, dst, w, h in JOBS:
        f = BRAND / dst
        im = Image.open(f)
        assert im.size == (w, h), (dst, im.size)
        im.save(f, optimize=True)
        assert f.stat().st_size <= 300 * 1024, dst
        print("ok", dst, im.size, f.stat().st_size)
    (BRAND / "favicon-16.preview.png").unlink()


if __name__ == "__main__":
    if os.environ.get("BRAND_INNER"):
        render()
    else:
        sys.exit(subprocess.call(["uv", "run", "--with", "playwright==1.59.0", "--with", "pillow", "python3", __file__],
                                 env={**os.environ, "BRAND_INNER": "1"}))
