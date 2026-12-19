"""Joe's hand lettering: block capitals drawn as marker strokes, so the site needs no web font.

    hand("NO MIDDLE MAN", size=40)  ->  an inline <svg> that takes the text color around it

Letters are strokes on a 10-unit-tall grid (0 is the top). "l" strokes are straight pen moves, "c" strokes are
smoothed into curves. A seeded wobble makes repeated letters differ, and the same text always comes out the
same, so a rebuild never changes a page by accident.
"""
import html
import random

GLYPHS = {
    "A": (6, [("l", [(0, 10), (3.1, 0), (6, 10)]), ("l", [(1, 6.6), (5.2, 6.3)])]),
    "B": (5, [("l", [(0, 0), (0.1, 10)]), ("c", [(0, 0.2), (3.6, 0.5), (4.2, 2.6), (3, 4.4), (0.3, 4.9)]),
              ("c", [(0.3, 4.9), (4, 5.2), (5, 7.4), (3.6, 9.5), (0, 10)])]),
    "C": (5.4, [("c", [(5.3, 1.5), (3.5, 0), (1.1, 1.3), (0, 4.8), (0.9, 8.6), (3.2, 10), (5.4, 8.7)])]),
    "D": (5.4, [("l", [(0.1, 0), (0, 10)]), ("c", [(-0.3, 0.2), (3.4, 0.6), (5.4, 4.2), (4.2, 8.4), (-0.2, 10)])]),
    "E": (4.6, [("l", [(4.5, 0.1), (0, 0), (0.1, 10), (4.7, 9.8)]), ("l", [(0.1, 4.9), (3.8, 4.7)])]),
    "F": (4.4, [("l", [(4.5, 0), (0, 0.2), (0.1, 10.2)]), ("l", [(0.1, 5), (3.6, 4.7)])]),
    "G": (5.8, [("c", [(5.3, 1.5), (3.4, 0), (1, 1.4), (0, 5), (1, 8.8), (3.4, 10), (5.6, 8.4)]),
                ("l", [(5.6, 8.6), (5.7, 5.7), (3.2, 5.8)])]),
    "H": (5.4, [("l", [(0, 0), (0.1, 10)]), ("l", [(5.3, 0), (5.4, 10)]), ("l", [(0.1, 5.1), (5.3, 4.7)])]),
    "I": (0.6, [("l", [(0.3, 0), (0.3, 10)])]),
    "J": (4.4, [("c", [(4.3, 0), (4.4, 6.5), (3.4, 9.6), (1.4, 10), (0, 8)])]),
    "K": (5.2, [("l", [(0, 0), (0.1, 10)]), ("l", [(4.8, 0.2), (0.2, 5.6)]), ("l", [(1.6, 4.4), (5.3, 10)])]),
    "L": (4.4, [("l", [(0.1, 0), (0, 10), (4.5, 9.8)])]),
    "M": (7, [("l", [(0, 10), (0.4, 0), (3.5, 6.8), (6.6, 0), (7, 10)])]),
    "N": (5.6, [("l", [(0, 10), (0.1, 0), (5.5, 10), (5.6, 0)])]),
    "O": (6, [("c", [(3.4, 0), (0.8, 1.4), (0, 5.2), (1.1, 9), (3.3, 10), (5.4, 8), (6, 4.6), (4.9, 1), (2.8, 0.1)])]),
    "P": (4.8, [("l", [(0, 0), (0.1, 10.2)]), ("c", [(-0.1, 0.2), (3.6, 0.3), (4.8, 2.8), (3.4, 5.2), (0.2, 5.7)])]),
    "Q": (6, [("c", [(3.4, 0), (0.8, 1.4), (0, 5.2), (1.1, 9), (3.3, 10), (5.4, 8), (6, 4.6), (4.9, 1), (2.8, 0.1)]),
              ("l", [(3.6, 7.2), (6.4, 10.8)])]),
    "R": (5.2, [("l", [(0, 0), (0.1, 10)]), ("c", [(-0.1, 0.2), (3.6, 0.3), (4.6, 2.6), (3.2, 4.8), (0.2, 5.3)]),
                ("l", [(1.8, 5.2), (5.2, 10)])]),
    "S": (4.8, [("c", [(4.7, 1.3), (2.8, 0), (0.6, 1.1), (0.5, 3.2), (2.5, 4.8), (4.6, 6.6), (4.4, 9), (2.2, 10), (0, 8.8)])]),
    "T": (5.4, [("l", [(0, 0.2), (5.5, 0)]), ("l", [(2.7, 0.1), (2.8, 10)])]),
    "U": (5.4, [("c", [(0, 0), (0, 6.4), (0.9, 9.3), (2.8, 10), (4.7, 9), (5.4, 6), (5.4, 0)])]),
    "V": (5.6, [("l", [(0, 0), (2.9, 10), (5.7, 0)])]),
    "W": (8, [("l", [(0, 0), (1.9, 10), (4.1, 3.2), (6.1, 10), (8.1, 0)])]),
    "X": (5.4, [("l", [(0, 0), (5.4, 10)]), ("l", [(5.2, 0), (0, 10)])]),
    "Y": (5.4, [("l", [(0, 0), (2.7, 5)]), ("l", [(5.4, 0), (2, 10)])]),
    "Z": (5.2, [("l", [(0, 0.2), (5, 0), (0, 10), (5.3, 9.8)])]),
    "0": (5.2, [("c", [(3, 0), (0.7, 1.6), (0, 5.2), (1, 9), (2.8, 10), (4.6, 8), (5.2, 4.6), (4.2, 1), (2.4, 0.2)])]),
    "1": (1.8, [("l", [(0, 2), (1.7, 0), (1.8, 10)])]),
    "2": (5, [("c", [(0.2, 2), (2, 0), (4.6, 1.4), (3.9, 4.6), (0, 10)]), ("l", [(0, 10), (5.1, 9.7)])]),
    "3": (4.6, [("c", [(0.2, 0.8), (3.2, 0), (4.2, 2.2), (1.6, 4.6)]), ("c", [(1.6, 4.6), (4.6, 5.8), (4.2, 9), (1.9, 10), (0, 8.9)])]),
    "4": (5.2, [("l", [(3.8, 10), (4, 0), (0, 6.7), (5.4, 6.4)])]),
    "5": (4.8, [("l", [(4.7, 0), (0.6, 0.2), (0.3, 4.4)]), ("c", [(0.3, 4.5), (3, 3.8), (4.8, 6.2), (3.9, 9.4), (1.6, 10), (0, 9)])]),
    "6": (4.8, [("c", [(4, 0), (1.2, 3), (0, 7), (1.6, 10), (4.2, 9.2), (4.6, 6.4), (2.6, 5), (0.4, 6.6)])]),
    "7": (5, [("l", [(0, 0.2), (5, 0), (1.6, 10)])]),
    "8": (4.8, [("c", [(4.2, 1.2), (2.2, 0), (0.6, 1.8), (2.2, 4.6), (4.6, 7), (3.2, 9.9), (0.8, 9.4), (0.3, 7), (2.4, 4.6), (4.3, 2.2), (4, 0.9)])]),
    "9": (4.8, [("c", [(4.5, 2.2), (2.6, 0), (0.3, 1.8), (0.8, 4.4), (3, 5), (4.6, 2.4), (4.4, 6), (3.2, 10)])]),
    ".": (0.6, [("l", [(0.2, 9.7), (0.45, 10)])]),
    ",": (0.8, [("l", [(0.7, 9.2), (0, 11.6)])]),
    "'": (0.8, [("l", [(0.6, 0), (0.2, 2.2)])]),
    "-": (3, [("l", [(0, 5.4), (3, 5.2)])]),
    "/": (4, [("l", [(4, 0), (0, 10)])]),
    "+": (4.4, [("l", [(0, 5.6), (4.4, 5.4)]), ("l", [(2.2, 3.2), (2.1, 7.8)])]),
    "=": (4.4, [("l", [(0, 4), (4.4, 3.8)]), ("l", [(0, 6.8), (4.4, 6.6)])]),
    ":": (0.6, [("l", [(0.2, 4.2), (0.45, 4.5)]), ("l", [(0.2, 9.2), (0.45, 9.5)])]),
    "$": (4.8, [("c", [(4.7, 2), (2.8, 0.9), (0.6, 1.8), (0.5, 3.6), (2.5, 5), (4.6, 6.4), (4.4, 8.4), (2.2, 9.2), (0, 8)]),
                ("l", [(2.6, -0.8), (2.3, 11)])]),
    "?": (4.4, [("c", [(0, 1.8), (1.8, 0), (4.4, 1.2), (3.8, 3.8), (2.1, 5.2), (2, 7)]), ("l", [(1.9, 9.6), (2.1, 10)])]),
    "&": (6, [("c", [(6, 10), (2.2, 4), (1.4, 1.6), (2.8, 0), (4.2, 1.4), (3, 3.8), (0.3, 6.6), (0.6, 9.4), (3, 10), (5.6, 6.6)])]),
}
SPACE, GAP = 3.4, 1.9


def _curve(pts):
    """Catmull-Rom through the points, written as cubic Beziers."""
    out = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        a = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        b = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        out.append(f"C{a[0]:.1f} {a[1]:.1f} {b[0]:.1f} {b[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}")
    return "".join(out)


def _line(pts):
    return "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)


def strokes(text, seed=None):
    """(path data, width) for one line of lettering on a grid ten times finer than GLYPHS."""
    rnd = random.Random(f"{text}{seed or ''}")
    x, paths, k = 0.0, [], 10
    for ch in text.upper():
        if ch == " ":
            x += SPACE
            continue
        if ch not in GLYPHS:
            raise ValueError(f"hand lettering has no {ch!r}: {text}")
        width, parts = GLYPHS[ch]
        drop, scale = rnd.uniform(-.35, .35), rnd.uniform(.94, 1.05)
        lean = rnd.uniform(.02, .09)
        for kind, pts in parts:
            moved = [((x + px + (10 - py) * lean + rnd.uniform(-.14, .14)) * k,
                      (10 - (10 - py) * scale + drop + rnd.uniform(-.14, .14)) * k) for px, py in pts]
            paths.append((_curve if kind == "c" else _line)(moved))
        x += width + GAP + rnd.uniform(-.2, .25)
    return "".join(paths), (x - GAP) * k


def hand(text, size=32, weight=13, label=None, cls=""):
    """Inline SVG of the lettering. size is the capital height in px at full scale. With label=False the svg is
    hidden from screen readers (use it when the same words are in the page as text)."""
    lines = text.split("|")
    drawn = [strokes(line, i) for i, line in enumerate(lines)]
    pad, lead = 14, 148
    w = max(width for _, width in drawn) + pad * 2 + 10
    h = 100 + lead * (len(lines) - 1) + pad * 2 + 8
    body = "".join(f'<path d="{d}"{f" transform={chr(34)}translate(0 {i * lead}){chr(34)}" if i else ""}/>'
                   for i, (d, _) in enumerate(drawn))
    scale = size / 100
    aria = 'aria-hidden="true"' if label is False else \
        f'role="img" aria-label="{html.escape(label or text.replace("|", " "), quote=True)}"'
    return (f'<svg class="hand{" " + cls if cls else ""}" viewBox="{-pad} {-pad} {w:.0f} {h:.0f}" width="{w * scale:.0f}" '
            f'height="{h * scale:.0f}" {aria} fill="none" stroke="currentColor" stroke-width="{weight}" '
            f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>')


def signature(cls="", width=190):
    """"Joe" signed in one go: J with a looped tail running into o and e, then a flick of the pen."""
    d = ("M52 34C64 12 104 6 118 16C112 52 100 104 84 138C74 158 52 162 46 146C40 128 74 108 104 98"
         "C122 92 132 84 138 74C146 60 164 62 166 78C168 96 144 106 136 92C130 80 146 64 162 70C176 76 184 84 196 80"
         "C212 76 224 62 216 54C206 46 190 64 192 82C194 102 220 104 246 88C276 70 300 74 336 64")
    return (f'<svg class="sig{" " + cls if cls else ""}" viewBox="30 0 318 172" width="{width}" height="{width * 172 // 318}" '
            f'role="img" aria-label="Signed, Joe" fill="none" stroke="currentColor" stroke-width="7" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="{d}"/></svg>')
