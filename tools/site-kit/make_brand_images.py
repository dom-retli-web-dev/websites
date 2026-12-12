#!/usr/bin/env python3
"""Draws a site's logo mark, icons and social share image from its site.json colors and words.
Python 3 standard library only (no Pillow, no ImageMagick).

    python3 tools/site-kit/make_brand_images.py example.com

Writes into <site>/public:
  assets/images/logo-mark.svg   header logo and SVG favicon (monogram badge: roofline over the initials)
  assets/images/logo.png        512 x 512, the schema "logo"
  apple-touch-icon.png          180 x 180
  favicon.ico                   32 x 32
  assets/images/og.png          1200 x 630 share image: mark, "{TRADE} IN" and "{CITY}, {ST}"
Use --line1 / --line2 to change the share image text. Existing files are replaced.
The initials come from the brand, leaving out the state ("Cypress Roofing TX" gives CR); set "monogram"
in site.json to choose them.
"""
import argparse
import json
import math
import re
import struct
import sys
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent

# Monogram badge on a 64 x 64 grid: rounded square, a roofline chevron, the brand's initials under it.
ROOF = [(9, 27), (32, 10), (55, 27), (50.5, 31.5), (32, 18), (13.5, 31.5)]
LETTER_TOP, LETTER_CAP, LETTER_WIDTH = 36, 17, 44   # initials: top row, tallest cap height, widest width
SMALL_WORDS = {"and", "of", "the", "co", "inc", "llc"}

# Stroke font: polylines on a grid 6 units tall (y down), drawn with round caps and joins.
O = [[(1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5), (0, 1), (1, 0)]]
P = [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)]]
GLYPHS = {
    "A": [[(0, 6), (2, 0), (4, 6)], [(0.7, 4), (3.3, 4)]],
    "B": [[(0, 6), (0, 0), (2.8, 0), (3.6, 0.8), (3.6, 2.2), (2.8, 3), (0, 3)], [(2.8, 3), (3.9, 3.9), (3.9, 5.1), (3, 6), (0, 6)]],
    "C": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5)]],
    "D": [[(0, 0), (2.5, 0), (4, 1.5), (4, 4.5), (2.5, 6), (0, 6), (0, 0)]],
    "E": [[(3.6, 0), (0, 0), (0, 6), (3.6, 6)], [(0, 3), (3, 3)]],
    "F": [[(3.6, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "G": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 3.5), (2.2, 3.5)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "I": [[(0, 0), (0, 6)]],
    "J": [[(4, 0), (4, 5), (3, 6), (1, 6), (0, 5)]],
    "K": [[(0, 0), (0, 6)], [(4, 0), (0, 3.6)], [(1.4, 2.4), (4, 6)]],
    "L": [[(0, 0), (0, 6), (3.6, 6)]],
    "M": [[(0, 6), (0, 0), (2.5, 4), (5, 0), (5, 6)]],
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": O,
    "P": P,
    "Q": O + [[(2.6, 4.6), (4.2, 6.2)]],
    "R": P + [[(2, 3), (4, 6)]],
    "S": [[(4, 1), (3, 0), (1, 0), (0, 1), (0, 2), (1, 3), (3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)]],
    "T": [[(0, 0), (4, 0)], [(2, 0), (2, 6)]],
    "U": [[(0, 0), (0, 5), (1, 6), (3, 6), (4, 5), (4, 0)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "W": [[(0, 0), (1.25, 6), (2.5, 2), (3.75, 6), (5, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
    "0": O,
    "1": [[(0, 1), (1, 0), (1, 6)]],
    "2": [[(0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (0, 6), (4, 6)]],
    "3": [[(0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (1.5, 3)], [(3, 3), (4, 4), (4, 5), (3, 6), (1, 6), (0, 5)]],
    "4": [[(3, 6), (3, 0), (0, 4), (4, 4)]],
    "5": [[(4, 0), (0, 0), (0, 3), (3, 3), (4, 4), (4, 5), (3, 6), (0, 6)]],
    "6": [[(3.5, 0), (1, 0), (0, 1), (0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3), (0, 3)]],
    "7": [[(0, 0), (4, 0), (1.5, 6)]],
    "8": [[(1, 3), (0, 2), (0, 1), (1, 0), (3, 0), (4, 1), (4, 2), (3, 3), (1, 3), (0, 4), (0, 5), (1, 6), (3, 6), (4, 5), (4, 4), (3, 3)]],
    "9": [[(4, 3), (1, 3), (0, 2), (0, 1), (1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (0.5, 6)]],
    ",": [[(0.5, 5.7), (0, 7)]],
    ".": [[(0, 6), (0, 6)]],
    "'": [[(0, 0), (0, 1.6)]],
    "-": [[(0, 3.5), (2.5, 3.5)]],
    "&": [[(4, 6), (1, 2), (1, 1), (2, 0), (3, 1), (3, 2), (0, 4.5), (0, 5.2), (1, 6), (2.5, 6), (4, 4)]],
}
SPACE = 2.2
GAP = 1.6


def hex_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    def __init__(self, w, h, bg=None):
        self.w, self.h = w, h
        self.px = bytearray((list(bg) + [255]) * (w * h)) if bg else bytearray(4 * w * h)

    def blend(self, x, y, color, a):
        if a <= 0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        i = 4 * (y * self.w + x)
        da = self.px[i + 3] / 255
        out_a = a + da * (1 - a)
        for c in range(3):
            self.px[i + c] = round((color[c] * a + self.px[i + c] * da * (1 - a)) / out_a) if out_a else 0
        self.px[i + 3] = round(out_a * 255)

    def layer(self, alpha, color):
        for (x, y), a in alpha.items():
            self.blend(x, y, color, a)

    def png(self, rgba=True):
        rows = []
        for y in range(self.h):
            row = self.px[4 * y * self.w:4 * (y + 1) * self.w]
            if not rgba:
                row = bytes(b for i, b in enumerate(row) if i % 4 != 3)
            rows.append(b"\x00" + bytes(row))
        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 6 if rgba else 2, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b"")


def inside(poly, x, y):
    hit = False
    j = len(poly) - 1
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def fill_poly(canvas, poly, color, ss=3):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    alpha = {}
    for y in range(int(min(ys)), int(math.ceil(max(ys))) + 1):
        for x in range(int(min(xs)), int(math.ceil(max(xs))) + 1):
            n = sum(inside(poly, x + (i + 0.5) / ss, y + (j + 0.5) / ss) for i in range(ss) for j in range(ss))
            if n:
                alpha[(x, y)] = n / (ss * ss)
    canvas.layer(alpha, color)


def rounded_rect(canvas, x0, y0, x1, y1, r, color):
    alpha = {}
    for y in range(int(y0), int(math.ceil(y1))):
        for x in range(int(x0), int(math.ceil(x1))):
            cx, cy = x + 0.5, y + 0.5
            qx = max(abs(cx - (x0 + x1) / 2) - ((x1 - x0) / 2 - r), 0)
            qy = max(abs(cy - (y0 + y1) / 2) - ((y1 - y0) / 2 - r), 0)
            a = min(max(r + 0.5 - math.hypot(qx, qy), 0), 1)
            if a:
                alpha[(x, y)] = a
    canvas.layer(alpha, color)


def strokes(alpha, segs, r):
    for (ax, ay), (bx, by) in segs:
        dx, dy = bx - ax, by - ay
        ll = dx * dx + dy * dy
        for y in range(int(min(ay, by) - r - 1), int(max(ay, by) + r + 2)):
            for x in range(int(min(ax, bx) - r - 1), int(max(ax, bx) + r + 2)):
                px, py = x + 0.5, y + 0.5
                t = 0 if ll == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / ll))
                d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
                a = min(max(r + 0.5 - d, 0), 1)
                if a > alpha.get((x, y), 0):
                    alpha[(x, y)] = a


def text_width(text):
    total = 0
    for ch in text:
        if ch == " ":
            total += SPACE
            continue
        pts = [p for line in GLYPHS[ch] for p in line]
        total += max(p[0] for p in pts) + GAP
    return total - GAP


def text_lines(text, cx, top, cap):
    """The text as polylines in canvas coordinates, centered on cx."""
    unit = cap / 6
    x = cx - text_width(text) * unit / 2
    lines = []
    for ch in text:
        if ch == " ":
            x += SPACE * unit
            continue
        glyph = GLYPHS[ch]
        lines += [[(x + px * unit, top + py * unit) for px, py in line] for line in glyph]
        x += (max(p[0] for line in glyph for p in line) + GAP) * unit
    return lines


def segments(lines):
    return [seg for pts in lines for seg in (list(zip(pts, pts[1:])) if len(pts) > 1 else [(pts[0], pts[0])])]


def draw_text(canvas, text, cx, top, cap, color, weight=0.075):
    alpha = {}
    strokes(alpha, segments(text_lines(text, cx, top, cap)), cap * weight)
    canvas.layer(alpha, color)


def initials(cfg):
    if cfg.get("monogram"):
        return cfg["monogram"].upper()
    skip = SMALL_WORDS | {cfg.get("state_abbr", "").lower()} | {w.lower() for w in cfg.get("state", "").split()}
    words = [w for w in re.findall(r"[A-Za-z0-9]+", cfg["brand"]) if w.lower() not in skip]
    return "".join(w[0] for w in words[:3]).upper()


def letter_cap(letters):
    return min(LETTER_CAP, LETTER_WIDTH * 6 / text_width(letters))


def draw_mark(canvas, x0, y0, size, colors, letters, square=False):
    s = size / 64
    def tr(poly):
        return [(x0 + x * s, y0 + y * s) for x, y in poly]
    if square:
        rounded_rect(canvas, x0, y0, x0 + size, y0 + size, 0.5, colors["brand"])
    else:
        rounded_rect(canvas, x0, y0, x0 + size, y0 + size, 14 * s, colors["brand"])
    fill_poly(canvas, tr(ROOF), colors["accent"])
    cap = letter_cap(letters)
    lines = [tr(line) for line in text_lines(letters, 32, LETTER_TOP, cap)]
    alpha = {}
    strokes(alpha, segments(lines), cap * 0.11 * s)
    canvas.layer(alpha, colors["cream"])


def mark_svg(c, letters):
    pts = lambda poly: " ".join(f"{x:g},{y:g}" for x, y in poly)
    cap = letter_cap(letters)
    path = " ".join("M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in (line if len(line) > 1 else line * 2))
                    for line in text_lines(letters, 32, LETTER_TOP, cap))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="{c["brand"]}"/>'
            f'<polygon points="{pts(ROOF)}" fill="{c["accent"]}"/>'
            f'<path d="{path}" fill="none" stroke="{c["cream"]}" stroke-width="{cap * 0.22:.2f}" '
            f'stroke-linecap="round" stroke-linejoin="round"/></svg>\n')


def ico(png_bytes, size):
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(png_bytes), 22)
    return header + entry + png_bytes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("site")
    ap.add_argument("--line1", help='share image first line (default: "{TRADE} IN")')
    ap.add_argument("--line2", help='share image second line (default: "{CITY}, {ST}")')
    args = ap.parse_args()
    site = Path(args.site)
    if not site.exists():
        site = REPO / args.site
    cfg = json.loads((site / "site.json").read_text())
    hexes = cfg["colors"]
    colors = {k: hex_rgb(v) for k, v in hexes.items()}
    line1 = (args.line1 or f"{cfg['trade_title']} in").upper()
    line2 = (args.line2 or f"{cfg['city']}, {cfg['state_abbr']}").upper()
    letters = initials(cfg)
    if not 1 <= len(letters) <= 3 or any(ch not in GLYPHS for ch in letters):
        sys.exit(f'Initials {letters!r} do not fit the badge. Set "monogram" in site.json to 1 to 3 letters or digits.')
    for ch in line1 + line2:
        if ch != " " and ch not in GLYPHS:
            sys.exit(f"The share image font has no {ch!r}. Use --line1/--line2 with letters, digits and , . ' - &")
    images = site / "public" / "assets" / "images"
    images.mkdir(parents=True, exist_ok=True)

    (images / "logo-mark.svg").write_text(mark_svg(hexes, letters))

    big = Canvas(512, 512, colors["brand"])
    draw_mark(big, 0, 0, 512, colors, letters, square=True)
    (images / "logo.png").write_bytes(big.png(rgba=False))

    touch = Canvas(180, 180, colors["brand"])
    draw_mark(touch, 0, 0, 180, colors, letters, square=True)
    (site / "public" / "apple-touch-icon.png").write_bytes(touch.png(rgba=False))

    fav = Canvas(32, 32)
    draw_mark(fav, 0, 0, 32, colors, letters)
    (site / "public" / "favicon.ico").write_bytes(ico(fav.png(), 32))

    og = Canvas(1200, 630, colors["brand"])
    cap1 = min(92, 1080 / max(text_width(line1) / 6, 1))
    cap2 = min(132, 1100 / max(text_width(line2) / 6, 1))
    size = 190
    block = size + 50 + cap1 + 40 + cap2 * 7 / 6   # 7/6 leaves room for a comma's tail
    top = (630 - block) / 2
    x0 = 600 - size / 2
    rounded_rect(og, x0 - 4, top - 4, x0 + size + 4, top + size + 4, 14 * size / 64 + 4, colors["brand_2"])  # edge, so the badge shows on the same color
    draw_mark(og, x0, top, size, colors, letters)
    draw_text(og, line1, 600, top + size + 50, cap1, colors["cream"])
    draw_text(og, line2, 600, top + size + 50 + cap1 + 40, cap2, colors["accent"])
    (images / "og.png").write_bytes(og.png(rgba=False))
    print(f"Wrote logo-mark.svg, logo.png, og.png, apple-touch-icon.png and favicon.ico for {cfg['domain']}")


if __name__ == "__main__":
    main()
