#!/usr/bin/env python3
"""Generate the app icons: a framed lamed, line style, red-to-violet on the app's dark background.

Run once; output goes to public/icons/. If the design changes, change PREFIX too (here, in the
manifest, index.html and sw.js): phones only notice a new icon when its file name is new.
"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "public" / "icons"
PREFIX = "lamed"
BG, RED, VIOLET = (16, 19, 28), (255, 90, 110), (198, 43, 240)
# the drawing lives on a 192 x 192 grid; the frame's outer edge is at 9.5 and 182.5
STROKE = 13


def quad(a, b, c, n=60):
    return [tuple((1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r for p, q, r in zip(a, b, c)) for t in (i / n for i in range(n + 1))]


LAMED = [(65, 44)] + quad((65, 70), (65, 80), (75, 80)) + quad((117, 80), (129, 80), (126, 92)) + quad((126, 92), (119, 122), (88, 148))


def icon(size: int, scale: float, corner: float) -> Image.Image:
    """scale: width of the drawing relative to the icon; corner: background corner radius (0 = full square)."""
    S = size * 4  # draw large, downsample for smooth edges
    k = S * scale / 173
    P = lambda p: (S / 2 + (p[0] - 96) * k, S / 2 + (p[1] - 96) * k)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * corner), fill=BG)
    mask = Image.new("L", (S, S), 0)
    m = ImageDraw.Draw(mask)
    m.rounded_rectangle([*P((9.5, 9.5)), *P((182.5, 182.5))], radius=38.5 * k, outline=255, width=round(STROKE * k))
    pts = [P(p) for p in LAMED]
    r = STROKE * k / 2
    for a, b in zip(pts, pts[1:]):      # a round pen drawn along the letter
        n = int(max(abs(a[0] - b[0]), abs(a[1] - b[1]))) + 1
        for i in range(n + 1):
            x, y = (p + (q - p) * i / n for p, q in zip(a, b))
            m.ellipse([x - r, y - r, x + r, y + r], fill=255)
    # gradient from bottom left (red) to top right (violet), across the frame
    g = Image.new("RGB", (64, 64))
    for y in range(64):
        for x in range(64):
            u, v = (((c + .5) / 64 - .5) / scale + .5 for c in (x, y))
            t = min(1, max(0, (u + 1 - v) / 2 * 1.15 - .075))
            g.putpixel((x, y), tuple(round(a + (b - a) * t) for a, b in zip(RED, VIOLET)))
    img.paste(g.resize((S, S), Image.BICUBIC), (0, 0), mask)
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    icon(192, .66, .22).save(OUT / f"{PREFIX}-192.png")
    icon(512, .66, .22).save(OUT / f"{PREFIX}-512.png")
    icon(512, .56, 0).save(OUT / f"{PREFIX}-maskable-512.png")   # inside the safe zone: phones cut this one to their own shape
    icon(180, .66, 0).convert("RGB").save(OUT / f"{PREFIX}-apple-touch.png")   # iOS rounds the corners itself
    icon(48, .84, .22).save(OUT / f"{PREFIX}-favicon-48.png")
    print("icons written to", OUT)
