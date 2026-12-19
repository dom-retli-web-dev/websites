#!/usr/bin/env python3
"""Draws the site's map and diagrams as SVG, in the same hand lettering as the pages (hand.py).

    python3 drawings.py diagrams
    python3 drawings.py brand          logo, favicon and share image
    python3 drawings.py map <folder>   folder holds two zips from www2.census.gov/geo/tiger/GENZ2023/shp/:
                                       cb_2023_26_place_500k.zip and cb_2023_us_county_5m.zip

Census boundaries stop at the shoreline. Highways are sketched by eye, so the caption says so.
"""
import math
import random
import re
import struct
import sys
import zipfile
from pathlib import Path

import hand

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools/site-kit"))
import make_brand_images as kit   # its Canvas writes PNGs with the standard library alone

OUT = Path(__file__).resolve().parent / "public/assets/images"
PEN, RED, CANARY, CREAM, SOFT, PINK = "#1a3296", "#b8230f", "#ffdf4d", "#fff8d9", "#8d99c9", "#ffdbe2"


def letter(text, x, y, size=18, color=PEN, anchor="start", weight=15, seed=None, halo=""):
    """Lettering with its baseline at y. halo is a color drawn thick behind it, to lift it off lines it crosses."""
    out = []
    for i, line in enumerate(text.split("|")):
        d, w = hand.strokes(line, seed or i)
        s = size / 100
        left = x - (w * s if anchor == "end" else w * s / 2 if anchor == "middle" else 0)
        for ink, wide in ([(halo, 62)] if halo else []) + [(color, weight)]:
            out.append(f'<path transform="translate({left:.1f} {y - size + i * size * 1.55:.1f}) scale({s:.3f})" '
                       f'stroke="{ink}" stroke-width="{wide}" d="{d}"/>')
    return "".join(out)


def wobble(pts, rnd, by=.7):
    return [(x + rnd.uniform(-by, by), y + rnd.uniform(-by, by)) for x, y in pts]


def pen(pts, rnd, color=PEN, width=2.6, fill="none", close=False, dash="", by=.8, step=26):
    """A ruler-free line: long straight runs get extra points so they waver a little."""
    run = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + (pts[:1] if close else [])):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) // step))
        run += [(x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n) for i in range(n)]
    if not close:
        run.append(pts[-1])
    d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in wobble(run, rnd, by)) + ("Z" if close else "")
    return (f'<path d="{d}" stroke="{color}" stroke-width="{width}" fill="{fill}"'
            f'{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')


def box(x, y, w, h, rnd, **kw):
    return pen([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], rnd, close=True, **kw)


def arrow(pts, rnd, color, width=3.4, head=11):
    (x1, y1), (x2, y2) = pts[-2], pts[-1]
    a = math.atan2(y2 - y1, x2 - x1)
    tips = [(x2 - head * math.cos(a + s), y2 - head * math.sin(a + s)) for s in (.5, -.5)]
    return pen(pts, rnd, color, width, by=.6) + \
        f'<path d="M{tips[0][0]:.1f} {tips[0][1]:.1f}L{x2:.1f} {y2:.1f}L{tips[1][0]:.1f} {tips[1][1]:.1f}" stroke="{color}" stroke-width="{width}" fill="none"/>'


def flame(x, y, s=1.0):
    return (f'<path transform="translate({x} {y}) scale({s})" d="M0 0C-9 -6 -8 -16 -1 -25C0 -18 8 -15 7 -6C6 -2 3 0 0 0Z" '
            f'fill="{CANARY}" stroke="{RED}" stroke-width="2.4"/>')


def save(name, w, h, body, title):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
           f'<title>{title}</title><g fill="none" stroke-linecap="round" stroke-linejoin="round">{body}</g></svg>\n')
    (OUT / name).write_text(svg, encoding="utf-8")
    print(f"{name}: {len(svg) // 1024} KB")


# ---------- map ----------

W, H = 640, 800
LON0, LAT0, LAT1 = -84.12, 43.135, 41.80
K = H / (LAT0 - LAT1)
COS = math.cos(math.radians(42.45))


def xy(lon, lat):
    return (lon - LON0) * COS * K, (LAT0 - lat) * K


def shapes(path, keep):
    """{name: [rings]} from a zipped shapefile, for records where keep(fields) gives a name."""
    with zipfile.ZipFile(path) as z:
        base = next(n[:-4] for n in z.namelist() if n.endswith(".shp"))
        shp, dbf = z.read(base + ".shp"), z.read(base + ".dbf")
    count, head, size = struct.unpack("<IHH", dbf[4:12])
    fields, at = [], 32
    while dbf[at] != 0x0D:
        fields.append((dbf[at:at + 11].split(b"\0")[0].decode(), dbf[at + 16]))
        at += 32
    rows = []
    for i in range(count):
        pos, row = head + i * size + 1, {}
        for name, length in fields:
            row[name] = dbf[pos:pos + length].decode("utf-8", "replace").strip()
            pos += length
        rows.append(row)
    out, at = {}, 100
    for row in rows:
        length = struct.unpack(">i", shp[at + 4:at + 8])[0] * 2
        rec = shp[at + 8:at + 8 + length]
        at += 8 + length
        name = keep(row)
        if not name or struct.unpack("<i", rec[:4])[0] != 5:
            continue
        parts, points = struct.unpack("<ii", rec[36:44])
        starts = list(struct.unpack(f"<{parts}i", rec[44:44 + 4 * parts])) + [points]
        flat = struct.unpack(f"<{points * 2}d", rec[44 + 4 * parts:44 + 4 * parts + 16 * points])
        pts = [xy(flat[i], flat[i + 1]) for i in range(0, len(flat), 2)]
        out[name] = [pts[a:b] for a, b in zip(starts, starts[1:])]
    return out


def thin(pts, tol):
    """Douglas-Peucker."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    base = math.hypot(x2 - x1, y2 - y1)
    far, at = 0, 0
    for i, (x, y) in enumerate(pts[1:-1], 1):
        d = abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / base if base else math.hypot(x - x1, y - y1)
        if d > far:
            far, at = d, i
    return thin(pts[:at + 1], tol)[:-1] + thin(pts[at:], tol) if far > tol else [pts[0], pts[-1]]


def ring_path(ring, tol):
    half = len(ring) // 2
    pts = thin(ring[:half + 1], tol)[:-1] + thin(ring[half:], tol)
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z" if len(pts) > 3 else ""


def size(ring):
    """Area in square pixels. Ann Arbor has dozens of township islands too small to draw."""
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:]))) / 2


def in_view(ring):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    return max(xs) > 0 and min(xs) < W and max(ys) > 0 and min(ys) < H


ROADS = {
    "I-75": [(41.75, -83.47), (41.92, -83.36), (42.01, -83.28), (42.10, -83.235), (42.21, -83.215), (42.29, -83.13), (42.34, -83.07),
             (42.46, -83.10), (42.57, -83.16), (42.68, -83.25), (42.75, -83.42), (42.90, -83.62), (42.95, -83.71), (43.03, -83.75), (43.16, -83.77)],
    "US-23": [(41.75, -83.69), (41.96, -83.67), (42.08, -83.68), (42.25, -83.685), (42.32, -83.70), (42.53, -83.76), (42.79, -83.735), (42.95, -83.71)],
    "I-94": [(42.29, -84.16), (42.30, -84.02), (42.24, -83.76), (42.23, -83.61), (42.22, -83.38), (42.26, -83.25), (42.31, -83.16), (42.37, -83.05), (42.47, -82.92), (42.62, -82.85)],
    "I-275": [(42.03, -83.275), (42.12, -83.36), (42.22, -83.425), (42.38, -83.43), (42.48, -83.47)],
}
# town: (label x, label baseline, anchor, leader line end or None)
LABELS = {
    "Flint": (43.025, -83.60, "start", None), "Livonia": (42.425, -83.275, "start", None), "Westland": (42.335, -83.48, "end", None),
    "Ann Arbor": (42.265, -83.83, "end", None), "Taylor": (42.195, -83.36, "end", None),
    "Wyandotte": (42.225, -83.06, "start", (42.212, -83.145)), "Trenton": (42.125, -83.06, "start", (42.135, -83.18)),
    "Flat Rock": (42.085, -83.345, "end", None), "Monroe": (41.905, -83.47, "end", None),
}


def draw_map(folder):
    rnd = random.Random(7)
    counties = shapes(folder / "cb_2023_us_county_5m.zip", lambda r: r["GEOID"] if r["STATEFP"] in ("26", "39") else None)
    towns = shapes(folder / "cb_2023_26_place_500k.zip", lambda r: r["NAME"] if r["NAME"] in LABELS else None)
    assert set(towns) == set(LABELS), set(LABELS) - set(towns)
    land = "".join(ring_path(r, 1.1) for rings in counties.values() for r in rings if in_view(r))
    body = f'<rect width="{W}" height="{H}" fill="#fff"/><path d="{land}" fill="{CREAM}" stroke="{SOFT}" stroke-width="1.6"/>'
    body += "".join(f'<path d="{"".join(ring_path(r, .6) for r in rings if size(r) > 30)}" fill="{CANARY}" fill-rule="evenodd" stroke="{PEN}" stroke-width="2.4"/>'
                    for rings in towns.values())
    for pts in ROADS.values():
        body += pen([xy(lon, lat) for lat, lon in pts], rnd, RED, 2.4, dash="9 7", by=1, step=40)
    for name, (lat, lon, anchor, lead) in LABELS.items():
        x, y = xy(lon, lat)
        if lead:
            a, b = xy(lead[1], lead[0]), (x - 8, y - 9)
            body += pen([b, a], rnd, PEN, 1.8)
        body += letter(name.upper(), x, y, 19, PEN, anchor, 16, halo="#fff" if lead else CREAM)
    for text, lat, lon, high, color in (("LAKE ERIE", 41.89, -83.09, 15, SOFT), ("ONTARIO", 42.03, -82.86, 13, SOFT), ("LAKE|ST. CLAIR", 42.475, -82.765, 11, SOFT)):
        body += letter(text, *xy(lon, lat), high, color, "middle", 14)
    for text, lat, lon in (("I-75", 42.79, -83.36), ("US-23", 42.64, -83.86), ("I-94", 42.325, -84.08), ("I-275", 42.49, -83.44)):
        body += letter(text, *xy(lon, lat), 11, RED, "start", 17)
    for x, y in ((430, 772), (498, 766), (372, 786), (576, 742)):
        body += f'<path d="M{x} {y}q5 -6 10 0t10 0t10 0" stroke="{SOFT}" stroke-width="1.8"/>'
    save("hvac-service-area-map.svg", W, H, body, "Towns Joe Therm covers in Southeast Michigan")


# ---------- diagrams ----------

def venting():
    rnd = random.Random(3)
    b = f'<rect width="760" height="430" fill="#fff"/>'
    for left, title, color in ((20, "80 PERCENT", RED), (400, "95 PERCENT", PEN)):
        b += letter(title, left + 170, 40, 24, color, "middle", 15)
        # house: roof, walls, floor line, basement
        b += pen([(left, 160), (left + 170, 72), (left + 340, 160)], rnd, PEN, 3)
        b += pen([(left + 22, 152), (left + 22, 400), (left + 318, 400), (left + 318, 152)], rnd, PEN, 3)
        b += pen([(left + 22, 236), (left + 318, 236)], rnd, SOFT, 2.4)
        b += box(left + 70, 292, 72, 104, rnd, color=PEN, width=3, fill=CREAM)
        b += flame(left + 94, 380, .95) + flame(left + 118, 380, .95)
        b += letter("FURNACE", left + 106, 318, 10, PEN, "middle", 17)
    # 80: metal flue into chimney, water heater shares it
    b += pen([(250, 400), (250, 60), (286, 60), (286, 400)], rnd, PEN, 2.8, fill="#f2d9d4")
    b += pen([(126, 292), (126, 268), (250, 256)], rnd, RED, 8)
    b += arrow([(268, 246), (268, 78)], rnd, RED, 4)
    b += box(186, 330, 42, 66, rnd, color=PEN, width=2.6, fill="#fff")
    b += letter("WATER|HEATER", 207, 356, 8, PEN, "middle", 18)
    b += pen([(207, 330), (207, 306), (250, 300)], rnd, RED, 5)
    b += letter("METAL FLUE,|HOT EXHAUST", 136, 188, 14, RED, "middle", 16)
    # 95: two plastic pipes through the wall, drain
    b += pen([(490, 292), (490, 262), (422, 262)], rnd, SOFT, 8)
    b += pen([(516, 292), (516, 276), (516, 250), (422, 250)], rnd, RED, 8)
    b += arrow([(420, 250), (384, 250)], rnd, RED, 3.6)
    b += arrow([(384, 270), (418, 264)], rnd, PEN, 3.2)
    b += letter("PLASTIC PIPE|OUT THE SIDE", 570, 188, 14, PEN, "middle", 16)
    b += pen([(542, 372), (590, 378), (640, 392)], rnd, PEN, 3.2)
    b += f'<circle cx="650" cy="396" r="9" fill="{PEN}"/>'
    b += letter("DRAIN FOR|THE WATER|IT MAKES", 640, 318, 12, PEN, "middle", 16)
    save("furnace-venting-80-vs-95-diagram.svg", 760, 430, b, "How an 80 percent and a 95 percent furnace vent")


def mobile():
    rnd = random.Random(5)
    b = '<rect width="760" height="470" fill="#fff"/>'
    # home shell on piers, with belly and ground
    b += pen([(30, 120), (380, 92), (730, 120)], rnd, PEN, 3.2)
    b += pen([(46, 119), (46, 340), (714, 340), (714, 119)], rnd, PEN, 3.2)
    b += box(50, 344, 660, 34, rnd, color=PEN, width=2.4, fill=CANARY)
    b += pen([(0, 430), (760, 430)], rnd, SOFT, 2.6)
    for x in (90, 244, 516, 670):
        b += box(x - 14, 382, 28, 46, rnd, color=SOFT, width=2.4, fill="#fff")
    # closet and furnace
    b += pen([(318, 100), (318, 340)], rnd, PEN, 2.6) + pen([(442, 100), (442, 340)], rnd, PEN, 2.6)
    b += box(338, 178, 84, 160, rnd, color=PEN, width=3.2, fill=CREAM)
    b += flame(366, 262, 1.15) + flame(392, 262, 1.15)
    b += letter("FURNACE", 380, 206, 11, PEN, "middle", 17)
    # double roof pipe
    b += pen([(362, 178), (362, 46)], rnd, PEN, 2.6) + pen([(398, 178), (398, 46)], rnd, PEN, 2.6)
    b += pen([(373, 178), (373, 34)], rnd, RED, 2.6) + pen([(387, 178), (387, 34)], rnd, RED, 2.6)
    b += arrow([(380, 160), (380, 18)], rnd, RED, 3.4)
    b += arrow([(346, 40), (366, 60), (367, 120)], rnd, PEN, 2.8, 9)
    b += arrow([(414, 40), (394, 60), (393, 120)], rnd, PEN, 2.8, 9)
    # warm air down and along the belly duct, up the registers
    b += arrow([(380, 282), (380, 360)], rnd, RED, 4.4, 13)
    b += arrow([(366, 362), (180, 362)], rnd, RED, 4, 12) + arrow([(394, 362), (580, 362)], rnd, RED, 4, 12)
    for x in (110, 220, 540, 650):
        b += arrow([(x, 356), (x, 304)], rnd, RED, 3.6, 10)
    b += letter("OUTSIDE AIR IN", 330, 46, 14, PEN, "end", 16)
    b += letter("EXHAUST OUT", 430, 34, 14, RED, "start", 16)
    b += letter("YOUR ROOMS", 180, 200, 16, PEN, "middle", 15) + letter("YOUR ROOMS", 580, 200, 16, PEN, "middle", 15)
    b += letter("SEALED OFF|FROM THE BURNER", 180, 232, 11, PEN, "middle", 16) + letter("HEAT COMES UP|THROUGH THE FLOOR", 580, 232, 11, RED, "middle", 16)
    b += letter("DUCT UNDER THE FLOOR", 380, 414, 14, PEN, "middle", 16)
    save("mobile-home-furnace-diagram.svg", 760, 470, b, "How a mobile home furnace breathes and where the heat goes")


# ---------- logo, favicon, share image ----------

def mark(size, corner):
    """JT in blue marker on canary, with the red strike from the estimate under it."""
    s = size / 64
    return (f'<rect width="{size}" height="{size}" rx="{corner * s:.0f}" fill="{CANARY}" stroke="none"/>'
            + letter("JT", 32.5 * s, 43 * s, 31 * s, PEN, "middle", 24)
            + f'<path d="M{12 * s:.1f} {53 * s:.1f}Q{32 * s:.1f} {49.5 * s:.1f} {52 * s:.1f} {52 * s:.1f}" stroke="{RED}" stroke-width="{4.6 * s:.1f}"/>')


def ink(canvas, d, x, y, scale, width, color):
    """Draws SVG path data (M, L, C, Q only) onto a kit Canvas."""
    segs, at = [], None
    for op, nums in re.findall(r"([MLCQ])([^MLCQ]*)", d):
        n = [float(v) for v in re.findall(r"-?[\d.]+", nums)]
        pts = [(x + n[i] * scale, y + n[i + 1] * scale) for i in range(0, len(n), 2)]
        step = {"M": 1, "L": 1, "Q": 2, "C": 3}[op]
        for i in range(0, len(pts), step):
            run = pts[i:i + step]
            if op in "ML" and not (op == "M" and i == 0):
                segs.append((at, run[0]))
            elif op in "QC":
                ctl, prev = [at] + run, at
                for k in range(1, 13):
                    u, level = k / 12, ctl
                    while len(level) > 1:
                        level = [(p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u) for p, q in zip(level, level[1:])]
                    segs.append((prev, level[0]))
                    prev = level[0]
            at = run[-1]
    alpha = {}
    kit.strokes(alpha, segs, width / 2)
    canvas.layer(alpha, kit.hex_rgb(color))


def words(canvas, text, x, y, size, color, weight=15, middle=False):
    for i, line in enumerate(text.split("|")):
        d, w = hand.strokes(line, i)
        s = size / 100
        ink(canvas, d, x - (w * s / 2 if middle else 0), y - size + i * size * 1.55, s, weight * s, color)


def mark_png(size, corner=0):
    s = size / 64
    c = kit.Canvas(size, size)
    kit.rounded_rect(c, 0, 0, size, size, corner * s, kit.hex_rgb(CANARY))
    words(c, "JT", 32.5 * s, 43 * s, 31 * s, PEN, 24, middle=True)
    ink(c, "M12 53Q32 49.5 52 52", 0, 0, s, 4.6 * s, RED)
    return c.png(rgba=bool(corner))


def brand():
    public = OUT.parent.parent
    save("logo-mark.svg", 64, 64, mark(64, 10), "Joe Therm Heating and Cooling")
    (OUT / "logo.png").write_bytes(mark_png(512))
    (public / "apple-touch-icon.png").write_bytes(mark_png(180))
    (public / "favicon.ico").write_bytes(kit.ico(mark_png(32, 10), 32))
    og = kit.Canvas(1200, 630, kit.hex_rgb(CANARY))
    words(og, "NO MIDDLE MAN.|JUST JOE.", 78, 222, 124, PEN)
    ink(og, "M84 470L1110 462", 0, 0, 1, 5, PEN)
    words(og, "FURNACES AND AC. HOUSES AND MOBILE HOMES.|SOUTHEAST MICHIGAN.", 80, 522, 31, "#12172b", 14)
    ink(og, hand.signature().split('<path d="')[1].split('"')[0], 770, 262, 1.08, 8, RED)
    (OUT / "og.png").write_bytes(og.png(rgba=False))
    print("wrote logo.png, apple-touch-icon.png, favicon.ico and og.png")


if __name__ == "__main__":
    if sys.argv[1:2] == ["map"] and len(sys.argv) == 3:
        draw_map(Path(sys.argv[2]))
    elif sys.argv[1:] == ["diagrams"]:
        venting()
        mobile()
    elif sys.argv[1:] == ["brand"]:
        brand()
    else:
        sys.exit(__doc__)
