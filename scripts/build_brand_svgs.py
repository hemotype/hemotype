"""Build the brand SVGs with text converted to outlines.

Needs fonttools and two OFL fonts in FONT_DIR (default: a temp folder):
JetBrainsMono-Bold.ttf and Inter-Medium.otf (see docs/assets/brand/README.md).
Usage: uv run --with fonttools python3 scripts/build_brand_svgs.py
"""
import os
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

OUT = Path(__file__).resolve().parent.parent / "docs" / "assets" / "brand"
FONT_DIR = Path(os.environ.get("FONT_DIR", "/private/var/folders/2h/qtn6y2yx2pg9qh8qhhtq3xzh0000gp/T/opencode/fonts"))

RED_DARK, RED_LIGHT = "#F2493B", "#C62A1D"
INK_LIGHT, INK_DARK = "#1C1917", "#FAFAF9"
BG_DARK, BG_LIGHT = "#0d1117", "#ffffff"
MUTED_LIGHT, MUTED_DARK = "#57534E", "#A8A29E"
TAGLINE = "Typed web APIs for Blood."


def text_path(font_file, text, size, x, y):
    font = TTFont(str(font_file))
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    s = size / upm
    pen = SVGPathPen(gs, ntos=lambda v: ("%.2f" % v).rstrip("0").rstrip("."))
    cx = x
    for ch in text:
        name = cmap[ord(ch)]
        tp = TransformPen(pen, (s, 0, 0, -s, cx, y))
        gs[name].draw(tp)
        cx += gs[name].width * s
    return pen.getCommands(), cx - x


BODY = "M60 8C48 28 22 50 22 76C22 98 39 112 60 112C81 112 98 98 98 76C98 50 72 28 60 8Z"
EYES = "M52 62L41 72L52 82M68 62L79 72L68 82"
MOUTH = "M50 92Q60 101 70 92"
HL = '<ellipse cx="40" cy="62" rx="6" ry="11" fill="#fff" opacity=".28" transform="rotate(20 40 62)"/>'


def hemo(red, eye, extra=""):
    return (
        '<path d="%s" fill="%s"/>%s%s'
        '<path d="%s" fill="none" stroke="%s" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="%s" fill="none" stroke="%s" stroke-width="5" stroke-linecap="round"/>'
        % (BODY, red, HL, extra, EYES, eye, MOUTH, eye)
    )


def mark(red, eye, x, y, h):
    """Hemo placed with its top-left of the drop box at (x, y), drop height h."""
    s = h / 104.0
    return '<g transform="translate(%.2f %.2f) scale(%.4f)">%s</g>' % (x - 22 * s, y - 8 * s, s, hemo(red, eye))


def svg(w, h, body, title, bg=None):
    r = '<rect width="%s" height="%s" fill="%s"/>' % (w, h, bg) if bg else ""
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" width="%s" height="%s" role="img">'
        "<title>%s</title>%s%s</svg>\n" % (w, h, w, h, title, r, body)
    )


def mascot(red, eye):
    extra = '<ellipse cx="46" cy="42" rx="3" ry="5" fill="#fff" opacity=".22" transform="rotate(30 46 42)"/>'
    return svg(120, 120, hemo(red, eye, extra), "Hemo, the Hemotype mascot: a friendly blood drop")


def lockup(w, h, dh, dx, dy, word_size, wx, wy, red, eye, ink, tag=None, tag_size=0, tx=0, ty=0, tag_color=None, bg=None, title=""):
    wp, _ = text_path(FONT_DIR / "JetBrainsMono-Bold.ttf", "hemotype", word_size, wx, wy)
    body = mark(red, eye, dx, dy, dh) + '<path d="%s" fill="%s"/>' % (wp, ink)
    if tag:
        tp, _ = text_path(FONT_DIR / "Inter-Medium.otf", tag, tag_size, tx, ty)
        body += '<path d="%s" fill="%s"/>' % (tp, tag_color)
    return svg(w, h, body, title, bg)


def main():
    for f in ("JetBrainsMono-Bold.ttf", "Inter-Medium.otf"):
        if not (FONT_DIR / f).exists():
            sys.exit("missing font %s in %s" % (f, FONT_DIR))
    OUT.mkdir(parents=True, exist_ok=True)
    T = "Hemotype logo"
    for name, ink, red, eye in (("logo.svg", INK_LIGHT, RED_LIGHT, "#ffffff"), ("logo-dark.svg", INK_DARK, RED_DARK, BG_DARK)):
        (OUT / name).write_text(lockup(290, 64, 56, 0, 4, 44, 58, 47, red, eye, ink, title=T))
    for name, red, eye in (("mark.svg", RED_LIGHT, "#ffffff"), ("mark-dark.svg", RED_DARK, BG_DARK)):
        (OUT / name).write_text(svg(76, 104, mark(red, eye, 0, 0, 104), "Hemotype mark: Hemo the blood drop"))
    fav = (
        '<g transform="translate(-6.4 -4.6) scale(.5769)"><path d="%s" fill="%s"/>'
        '<path d="%s" fill="none" stroke="%s" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/></g>'
        % (BODY, RED_DARK, EYES.replace("52 62L41 72L52 82", "50 60L36 73L50 86").replace("68 62L79 72L68 82", "70 60L84 73L70 86"), BG_DARK)
    )
    (OUT / "favicon.svg").write_text(svg(64, 64, fav, "Hemotype favicon"))
    for name, ink, red, eye, bg, muted in (("banner-light.svg", INK_LIGHT, RED_LIGHT, "#ffffff", BG_LIGHT, MUTED_LIGHT),
                                           ("banner-dark.svg", INK_DARK, RED_DARK, BG_DARK, BG_DARK, MUTED_DARK)):
        (OUT / name).write_text(lockup(1280, 320, 200, 110, 60, 128, 330, 168, red, eye, ink,
                                       TAGLINE, 40, 334, 236, muted, bg, "Hemotype: " + TAGLINE))
    (OUT / "social-preview.svg").write_text(lockup(1280, 640, 220, 215, 210, 128, 445, 340, RED_DARK, BG_DARK, INK_DARK,
                                       TAGLINE, 40, 449, 410, MUTED_DARK, BG_DARK, "Hemotype: " + TAGLINE))
    (OUT / "mascot.svg").write_text(mascot(RED_LIGHT, "#ffffff"))
    (OUT / "mascot-dark.svg").write_text(mascot(RED_DARK, BG_DARK))

main()
