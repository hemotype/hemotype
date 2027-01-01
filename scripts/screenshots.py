"""Browser screenshots and the realtime GIF for the Hemotype documentation.

Run through scripts/docs-media.sh (uv run --with playwright --with pillow python scripts/screenshots.py ...).
Starts examples/notes (SQLite) and examples/realtime on free ports from 18580 to 18599, captures
/docs and /reference of the notes API in light and dark, records the realtime demo page in two browser
contexts and stops the servers it started. Output: docs/assets/screens/*.png and realtime.gif.
"""

import argparse
import io
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

PNG_BUDGET = 300 * 1024
GIF_BUDGET = 3 * 1024 * 1024
MAX_CLIP_HEIGHT = 1100
PORT_RANGE = range(18580, 18600)

procs = []
ports = []


def free_port():
    for port in PORT_RANGE:
        if port in ports:
            continue
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                ports.append(port)
                return port
    sys.exit("screenshots: no free port in 18580-18599")


def start(binary, port, env_extra=None):
    env = dict(os.environ)
    env.update(env_extra or {})
    proc = subprocess.Popen(
        [str(binary), "--port", str(port)],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    procs.append(proc)
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1).read()
            return proc
        except Exception:
            time.sleep(0.5)
    sys.exit(f"screenshots: {binary} did not answer on port {port}")


def stop_all():
    for proc in procs:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(5)
            except subprocess.TimeoutExpired:
                proc.kill()
    for port in ports:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                print(f"screenshots: port {port} is still busy", file=sys.stderr)


def build(root, name, out):
    r = subprocess.run(
        ["blood", "build", f"examples/{name}", "-o", str(out)],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        sys.exit(f"screenshots: cannot build examples/{name}\n{r.stdout}{r.stderr}")


def shrink(png_bytes, path):
    """Quantizes (and when needed downsizes) a PNG until it fits the budget, then writes it."""
    img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    scale = 1.0
    while True:
        cur = (
            img
            if scale == 1.0
            else img.resize(
                (int(img.width * scale), int(img.height * scale)), Image.LANCZOS
            )
        )
        for colors in (128, 64, 32):
            q = cur.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE)
            buf = io.BytesIO()
            q.save(buf, "PNG", optimize=True)
            if buf.tell() <= PNG_BUDGET:
                path.write_bytes(buf.getvalue())
                return buf.tell(), colors, scale
        scale *= 0.85
        if scale < 0.4:
            sys.exit(f"screenshots: cannot fit {path.name} in the PNG budget")


def settle(page):
    """Waits for two animation frames, so a scroll or a resize has been painted."""
    page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")


def shot(page, path, selector=None, bottom=None):
    """Screenshots the viewport. With a selector the viewport is resized to that block (down to the bottom of the
    last `bottom` element inside it, when given) and scrolled to it, so the sticky sidebar stays at the top."""
    if selector:
        top, height = page.evaluate(
            """([s, b]) => {
                const el = document.querySelector(s);
                const r = el.getBoundingClientRect();
                let h = r.height;
                if (b) { const all = el.querySelectorAll(b); h = all[all.length - 1].getBoundingClientRect().bottom - r.top; }
                return [r.top + window.scrollY, h];
            }""",
            [selector, bottom],
        )
        page.set_viewport_size({"width": 1280, "height": int(min(height + 16, MAX_CLIP_HEIGHT))})
        page.evaluate("y => window.scrollTo(0, y - 8)", top)
        settle(page)
    size, colors, scale = shrink(page.screenshot(type="png"), path)
    print(f"  {path.name}: {size // 1024} KB, {Image.open(path).size}, {colors} colors, scale {scale:.2f}")


def docs_screens(browser, port, out):
    base = f"http://127.0.0.1:{port}"
    for scheme in ("light", "dark"):
        ctx = browser.new_context(
            viewport={"width": 1280, "height": 860},
            device_scale_factor=2,
            color_scheme=scheme,
        )
        page = ctx.new_page()
        suffix = "" if scheme == "light" else "-dark"
        page.goto(f"{base}/docs", wait_until="networkidle")
        shot(page, out / f"docs-overview{suffix}.png")
        page.goto(f"{base}/docs#op-list", wait_until="networkidle")
        shot(page, out / f"docs-operation{suffix}.png", "#op-list")
        page.goto(f"{base}/docs#op-create_note", wait_until="networkidle")
        # Crop: from the POST /notes header down to the end of the responses table (the request example is whole).
        shot(page, out / f"docs-create-note{suffix}.png", "#op-create_note", ".tw")
        page.goto(f"{base}/reference", wait_until="networkidle")
        page.set_viewport_size({"width": 1280, "height": 1000})
        shot(page, out / f"reference{suffix}.png")
        ctx.close()


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def realtime_gif(browser, port, out, work):
    base = f"http://127.0.0.1:{port}/"
    w, h = 520, 340
    sender_ctx = browser.new_context(
        viewport={"width": w, "height": h}, device_scale_factor=1
    )
    reader_ctx = browser.new_context(
        viewport={"width": w, "height": h}, device_scale_factor=1
    )
    sender, reader = sender_ctx.new_page(), reader_ctx.new_page()
    for page in (sender, reader):
        page.goto(base, wait_until="networkidle")
        page.wait_for_function(
            "document.getElementById('status').textContent === 'live'"
        )
    frames = work / "frames"
    frames.mkdir(parents=True, exist_ok=True)
    label_font, bar = font(15), 30
    count = [0]

    def snap():
        a = Image.open(io.BytesIO(sender.screenshot())).convert("RGB")
        b = Image.open(io.BytesIO(reader.screenshot())).convert("RGB")
        frame = Image.new("RGB", (w * 2 + 8, h + bar), (30, 41, 59))
        frame.paste(a, (0, bar))
        frame.paste(b, (w + 8, bar))
        d = ImageDraw.Draw(frame)
        d.text(
            (10, 6), "Window A: sends messages", fill=(226, 232, 240), font=label_font
        )
        d.text(
            (w + 18, 6),
            "Window B: receives them live",
            fill=(226, 232, 240),
            font=label_font,
        )
        frame.save(frames / f"f{count[0]:03d}.png")
        count[0] += 1

    for _ in range(4):
        snap()
    for text in ("Hello from window A", "Messages arrive live", "Hemotype serves SSE"):
        for i in range(2, len(text) + 1, 3):
            sender.fill("#text", text[:i])
            snap()
        sender.fill("#text", text)
        snap()
        sender.click("button[type=submit]")
        reader.wait_for_function(
            f"[...document.querySelectorAll('#list li')].some(li => li.textContent.endsWith({text!r}))"
        )
        for _ in range(4):
            snap()
    sender_ctx.close()
    reader_ctx.close()
    return frames, count[0]


def frames_to_gif(frames, total, out):
    still_path = out / "realtime.png"
    # realtime.png is the LAST frame (all three messages shown in both windows), not the first (empty list).
    last = Image.open(frames / f"f{total - 1:03d}.png")
    last.quantize(colors=64, dither=Image.NONE).save(still_path, optimize=True)
    palette = frames.parent / "palette.png"
    gif = out / "realtime.gif"
    fps = max(8, min(12, total // 6))
    common = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-framerate",
        str(fps),
        "-i",
        str(frames / "f%03d.png"),
    ]
    subprocess.run(
        common + ["-vf", "palettegen=max_colors=64", str(palette)], check=True
    )
    subprocess.run(
        common
        + [
            "-i",
            str(palette),
            "-lavfi",
            "paletteuse=dither=none",
            "-loop",
            "0",
            str(gif),
        ],
        check=True,
    )
    size = gif.stat().st_size
    if size > GIF_BUDGET:
        sys.exit(f"screenshots: realtime.gif is {size} bytes, over the budget")
    print(
        f"  realtime.gif: {size // 1024} KB, {total} frames at {fps} fps ({total / fps:.1f} s)"
    )
    print(f"  realtime.png: {still_path.stat().st_size // 1024} KB, 64 colors; gif palette 64 colors")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--work", required=True)
    args = ap.parse_args()
    root, work = Path(args.root), Path(args.work)
    out = root / "docs" / "assets" / "screens"
    out.mkdir(parents=True, exist_ok=True)
    for stale in (out / "realtime.gif", out / "realtime.png"):
        stale.unlink(missing_ok=True)
    bins = work / "bins"
    bins.mkdir(parents=True, exist_ok=True)
    try:
        build(root, "notes", bins / "notes")
        build(root, "realtime", bins / "realtime")
        notes_port, rt_port = free_port(), free_port()
        start(
            bins / "notes", notes_port, {"DATABASE_URL": f"sqlite:{work / 'shots.db'}"}
        )
        start(bins / "realtime", rt_port)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            docs_screens(browser, notes_port, out)
            frames, total = realtime_gif(browser, rt_port, out, work)
            browser.close()
        frames_to_gif(frames, total, out)
    finally:
        stop_all()
        (work / "shots.db").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
