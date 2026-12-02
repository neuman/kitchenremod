#!/usr/bin/env python3
"""Shop drawings of the recorded design, in Pius Kitchen and Bath cabinet codes.

Four sheets in the manner of the contractor's (inputs/sketches/contractor-*.jpg):
a plan of the room, an elevation of each wall, and one of the island from the range. Every cabinet is named by its
code in the Pius cabinet guide, and its fronts are drawn the way that guide draws
that code. Unlike the contractor's sheets these are to scale.

Everything is read from model/kitchen.py (CONFIG, the recorded design), so the
drawings move when the model does. A cabinet the guide has no code for stops the
script: the drawing never names a part Pius does not make.

Writes site/marketing/drawings/{plan,wall1,wall2,island}.svg and schedule.json. The
marketing page shows them; tools/build_site.sh runs this after the site build.
Standard library only.

    python3 tools/drawings.py
"""
from __future__ import annotations

import json
import math
import os
import sys
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "model"))
import kitchen as k  # noqa: E402

OUT = os.path.join(ROOT, "site", "marketing", "drawings")
S = 5.0                     # px per inch on every sheet
TOE = k.TOE
RAIL = 1.25                 # in, the slim shaker's rail and stile, as the model draws it
INK, PAPER, TONE, DARK = "#111", "#fff", "#d9d9d9", "#3a3a3a"
FONT = "Arial, Helvetica, sans-serif"


# ----------------------------------------------------------------------------
# The Pius cabinet guide (pius_cabinet_guide.pdf, five pages), transcribed: each
# code, its width, depth and height in inches and what the guide says it includes.
# Only the kitchen pages; the vanity page is left out.
def _guide() -> dict:
    g = {}

    def add(code, w, d, h, inc):
        g[code] = {"code": code, "w": w, "d": d, "h": h, "includes": inc}

    for w in (12, 15, 18, 21):
        add(f"B{w}", w, 24, 34.5, "1 door, 1 drawer, adjustable shelf")
    for w in (24, 27, 30):
        add(f"B{w}", w, 24, 34.5, "2 doors, 1 drawer, adjustable shelf")
    for w in (33, 36, 42):
        add(f"B{w}", w, 24, 34.5, "2 doors, 2 drawers, adjustable shelf")
    for w in (12, 15, 18, 21, 24, 27, 30):
        add(f"DB{w}", w, 24, 34.5, "3 drawers, the bottom two of equal height")
    for w in (18, 24, 30, 36):
        add(f"2DB{w}", w, 24, 34.5, "2 drawers")
    for w in (24, 27, 30, 33, 36, 42):
        add(f"SB{w}", w, 24, 34.5, "2 doors, top face panel, plumbing cut-out")
    for w in (33, 36):
        add(f"ERB{w}", w, 24, 34.5, "bi-folding door, centre shelf")
        add(f"LSB{w}", w, 24, 34.5, "bi-folding door, 2 lazy susans")
    for w in (9, 24, 30, 36):
        add(f"FHB{w:02d}", w, 24, 34.5, "full-height doors")
    for w in (24, 30):
        add(f"BMW{w}", w, 24, 34.5, "1 drawer, 1 appliance opening")
    for w in (9, 12):
        add(f"BSR{w:02d}", w, 24, 34.5, "1 pull-out panel, 3-tier spice rack")
    add("BRC18", 18, 24, 34.5, "1 drawer, 1 pull-out panel, 2 trash bins")
    for w in (9, 12, 15, 18, 21):
        for h in (30, 36, 40):
            add(f"W{w:02d}{h}", w, 12, h, "1 door, adjustable shelves")
        add(f"W{w:02d}15", w, 12, 15, "1 door")
    for w in (24, 27, 30, 33, 36, 42):
        for h in (30, 36, 40):
            add(f"W{w}{h}", w, 12, h, "2 doors, adjustable shelves")
    for w in (24, 27):
        add(f"W{w}15", w, 12, 15, "2 doors")
    for w in (30, 33, 36):
        for h in (12, 15, 18, 21):
            add(f"W{w}{h}", w, 12, h, "2 doors")
            add(f"W{w}{h}24", w, 24, h, "2 doors, 24 in deep")
    for h in (15, 30, 36, 40):
        add(f"WDC24{h}", 24, 12, h, "1 door, adjustable shelves, full corner access")
    for code, w, h in (("WBC2730", 27, 30), ("WBC2736", 27, 36), ("WBC2440", 27, 40)):
        add(code, w, 12, h, "1 door, adjustable shelves, blind side open")
    for h in (84, 90, 94):
        add(f"PC18{h}", 18, 24, h, "1 upper door, 1 lower door, adjustable shelves")
        for w in (24, 30, 36):
            add(f"PC{w}{h}", w, 24, h, "2 upper doors, 2 lower doors, adjustable shelves")
    return g


GUIDE = _guide()


def face_w(b) -> float:
    return b["dy"] if b["face"] in ("E", "W") else b["dx"]


def pius_code(b) -> str | None:
    """The Pius code for one model box, or None when the guide has none."""
    w, h, f = face_w(b), b["dz"], b["fronts"]
    if abs(w - round(w)) > 0.01:
        return None
    w = int(round(w))
    code = None
    if b["kind"] == "base":
        code = {"corner": f"LSB{w}", "drawer3": f"DB{w}", "door2+drawer": f"B{w}",
                "door2+false": f"SB{w}", "door2+apron": f"SB{w}", "microwave": f"BMW{w}",
                "trash": f"BRC{w}", "spice": f"BSR{w:02d}"}.get(f)
    elif b["kind"] == "upper":
        deep = b["dx"] if b["face"] == "E" else b["dy"]
        if f == "diag":
            code = f"WDC24{int(h)}"
        elif f in ("door1", "door2"):
            code = f"W{w:02d}{int(h)}" + ("24" if deep >= 20 else "")
    elif b["kind"] == "tall":
        code = f"PC{w}{int(h)}"
    if code in GUIDE:
        g = GUIDE[code]
        if (b["kind"] == "base" and h != g["h"]) or (b["kind"] != "base" and int(h) != g["h"]):
            return None
        return code
    return None


def frac(v: float) -> str:
    """34.5 -> 34½, the way a tape is read."""
    eighths = round(v * 8)
    whole, part = divmod(eighths, 8)
    glyph = {1: "⅛", 2: "¼", 3: "⅜", 4: "½", 5: "⅝", 6: "¾", 7: "⅞"}.get(part, "")
    return (f"{whole}" if whole or not glyph else "") + glyph


def _clip(ax, ay, bx, by, x0, y0, x1, y1):
    """The part of segment a-b inside the rectangle (Liang-Barsky), or None."""
    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if abs(p) < 1e-12:
            if q < 0:
                return None
            continue
        r = q / p
        if p < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return None
    return (ax + t0 * dx, ay + t0 * dy, ax + t1 * dx, ay + t1 * dy)


# ----------------------------------------------------------------------------
# A sheet: an SVG in px, with the contractor's furniture: a title block, hatched
# walls cut in section, dimension strings with open arrowheads.
class Sheet:
    def __init__(self, w, h, title, subtitle):
        self.w, self.h, self.el = w, h, []
        self.title, self.subtitle = title, subtitle

    def add(self, s):
        self.el.append(s)

    def rect(self, x, y, w, h, fill="none", stroke=INK, sw=1.0, dash=None, extra=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{max(w, 0):.2f}" height="{max(h, 0):.2f}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}{extra}/>')

    def line(self, x1, y1, x2, y2, sw=1.0, dash=None, stroke=INK, extra=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                 f'stroke="{stroke}" stroke-width="{sw}"{d}{extra}/>')

    def poly(self, pts, fill="none", sw=1.0, dash=None, closed=True):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        tag = "polygon" if closed else "polyline"
        p = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        self.add(f'<{tag} points="{p}" fill="{fill}" stroke="{INK}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, s, size=11, weight="normal", anchor="middle", halo=True, fill=INK):
        a = f'x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}"'
        if halo:        # a white copy behind, so a label reads across the lines it sits on
            self.add(f'<text {a} fill="#fff" stroke="#fff" stroke-width="4" stroke-linejoin="round">{escape(s)}</text>')
        self.add(f'<text {a} fill="{fill}">{escape(s)}</text>')

    def hatch(self, x0, y0, x1, y1, step=6.0, stroke="#777", sw=0.8, both=False, fill="#f4f4f4"):
        """Diagonal lines inside a rectangle, each cut to it (no patterns or clip
        paths, so the sheet draws the same in any viewer)."""
        if fill:
            self.rect(x0, y0, x1 - x0, y1 - y0, fill=fill, sw=0)
        h = y1 - y0
        out = []
        for slope in ((1, -1) if both else (1,)):
            t = -h
            while t < (x1 - x0) + h:
                # the line through (x0 + t, y1) rising (slope 1) or falling (slope -1) at 45 degrees
                ax, ay, bx, by = x0 + t, y1, x0 + t + h, y0
                if slope == -1:
                    ax, ay, bx, by = x0 + t, y0, x0 + t + h, y1
                seg = _clip(ax, ay, bx, by, x0, y0, x1, y1)
                if seg:
                    out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % seg)
                t += step
        self.add(f'<g stroke="{stroke}" stroke-width="{sw}">' + "".join(out) + "</g>")

    def arrow(self, x, y, dx, dy):
        """An open arrowhead at (x, y) pointing along (dx, dy)."""
        n = math.hypot(dx, dy) or 1
        ux, uy = dx / n, dy / n
        a, b = 7.0, 3.0
        self.poly([(x - ux * a - uy * b, y - uy * a + ux * b), (x, y), (x - ux * a + uy * b, y - uy * a - ux * b)],
                  closed=False, sw=0.9)

    def tag(self, x, y, s, size=11):
        """A code in a box, as the contractor's plan tags its cabinets."""
        w = len(s) * size * 0.62 + 8
        self.rect(x - w / 2, y - size * 0.8, w, size * 1.6, fill=PAPER, sw=0.8)
        self.text(x, y + size * 0.36, s, size, "bold", halo=False)

    def dim_h(self, x1, x2, y, label, ext_from=None, size=10):
        if ext_from is not None:
            for x in (x1, x2):
                self.line(x, ext_from, x, y + (3 if y > ext_from else -3), sw=0.5)
        small = (x2 - x1) < 22
        self.line(x1, y, x2, y, sw=0.7)
        if small:
            for x in (x1, x2):
                self.line(x - 3, y + 3, x + 3, y - 3, sw=0.9)
        else:
            self.arrow(x1, y, -1, 0)
            self.arrow(x2, y, 1, 0)
        if label:
            self.text((x1 + x2) / 2, y - 3.5, label, size)

    def dim_v(self, y1, y2, x, label, ext_from=None, side="left", size=10):
        if ext_from is not None:
            for y in (y1, y2):
                self.line(ext_from, y, x + (3 if x > ext_from else -3), y, sw=0.5)
        small = abs(y2 - y1) < 22
        self.line(x, y1, x, y2, sw=0.7)
        if small:
            for y in (y1, y2):
                self.line(x - 3, y + 3, x + 3, y - 3, sw=0.9)
        else:
            self.arrow(x, min(y1, y2), 0, -1)
            self.arrow(x, max(y1, y2), 0, 1)
        dx = -5 if side == "left" else 5
        self.text(x + dx, (y1 + y2) / 2 + 3.5, label, size, anchor="end" if side == "left" else "start")

    def svg(self, note) -> str:
        w, h = self.w, self.h
        head = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" '
            f'font-family="{FONT}" role="img" aria-label="{escape(self.title)}">',
            f"<title>{escape(self.title)}</title>",
            f'<rect width="{w:.0f}" height="{h:.0f}" fill="{PAPER}"/>',
        ]
        # the title block: a rule across the top, the design at left, the sheet in the middle
        tb = [
            f'<line x1="24" y1="70" x2="{w - 24:.0f}" y2="70" stroke="{INK}" stroke-width="1.2"/>',
            f'<text x="30" y="30" font-size="15" font-weight="bold" fill="{INK}">PIUS SLIM SHAKER</text>',
            f'<text x="30" y="48" font-size="11.5" fill="{INK}">{escape(self.subtitle)}</text>',
            f'<text x="30" y="63" font-size="11.5" fill="{INK}">Recorded design, Edmonds kitchen</text>',
            f'<text x="{w / 2:.0f}" y="40" font-size="17" font-weight="bold" text-anchor="middle" fill="{INK}">{escape(self.title)}</text>',
            f'<text x="{w - 30:.0f}" y="40" font-size="11.5" text-anchor="end" fill="{INK}">To scale · inches</text>',
            f'<text x="{w - 30:.0f}" y="56" font-size="11.5" text-anchor="end" fill="{INK}">Codes: Pius cabinet guide</text>',
            f'<text x="30" y="{h - 14:.0f}" font-size="10" fill="#555">{escape(note)}</text>',
        ]
        return "\n".join(head + tb + self.el + ["</svg>"]) + "\n"


# ----------------------------------------------------------------------------
# Fronts, the way the Pius guide draws each code. u runs along the face in inches.
def fronts_for(code: str, w: float, z0: float, z1: float) -> list:
    """[u0, u1, z0, z1, kind] for each door and drawer of a code on a face w wide
    from z0 to z1 (the box's face, above the toe kick for a base)."""
    def doors(a, c, n):
        return [[i * w / n, (i + 1) * w / n, a, c, "door"] for i in range(n)]

    top = z1 - 6.0                                    # a 6 in drawer or false front across the top
    if code.startswith("BRC"):                        # a drawer over the bins' pull-out
        return [[0, w, z0, top, "drawer"], [0, w, top, z1, "drawer"]]
    if code.startswith("BSR"):                        # one tall front on the spice rack's pull-out
        return [[0, w, z0, z1, "drawer"]]
    if code.startswith("DB"):
        mid = (top - z0) / 2
        return [[0, w, z0, z0 + mid, "drawer"], [0, w, z0 + mid, top, "drawer"], [0, w, top, z1, "drawer"]]
    if code.startswith("2DB"):
        m = (z1 - z0) / 2
        return [[0, w, z0, z0 + m, "drawer"], [0, w, z0 + m, z1, "drawer"]]
    if code.startswith("SB"):
        return doors(z0, top, 2) + [[0, w, top, z1, "false"]]
    if code.startswith("B") and not code.startswith(("BMW", "BBC")):
        n = int(code[1:])
        if n <= 21:
            return doors(z0, top, 1) + [[0, w, top, z1, "drawer"]]
        if n <= 30:
            return doors(z0, top, 2) + [[0, w, top, z1, "drawer"]]
        return doors(z0, top, 2) + [[0, w / 2, top, z1, "drawer"], [w / 2, w, top, z1, "drawer"]]
    if code.startswith("W") and not code.startswith(("WDC", "WBC")):
        n = int(code[1:3])
        return doors(z0, z1, 1 if n <= 21 else 2)
    return doors(z0, z1, 1)


def contents(code: str, fronts: list) -> str:
    """What one base's code includes, in a few words: '2 doors · 2 drawers'."""
    if code.startswith("LSB"):
        return "bi-fold · 2 susans"
    if code.startswith("BRC"):
        return "drawer · 2-bin pull-out"
    if code.startswith("BSR"):
        return "spice · pull-out"
    n = {"door": 0, "drawer": 0, "false": 0}
    for f in fronts:
        n[f[4]] = n.get(f[4], 0) + 1
    out = []
    if n["door"]:
        out.append(f"{n['door']} door{'s' if n['door'] > 1 else ''}")
    if n["drawer"]:
        out.append(f"{n['drawer']} drawer{'s' if n['drawer'] > 1 else ''}")
    if n["false"]:
        out.append("false front")
    if code.startswith("SB") and not n["false"]:
        out.append("apron sink")
    return " · ".join(out)


def draw_front(sh: Sheet, X, Z, u0, u1, z0, z1, kind, glass=False, lattice=False):
    """One shaker door or drawer front: the frame, then the panel inside it."""
    g = 0.15                                           # in, the reveal between fronts
    x0, x1, y0, y1 = X(u0 + g), X(u1 - g), Z(z1 - g), Z(z0 + g)
    sh.rect(x0, y0, x1 - x0, y1 - y0, fill=PAPER, sw=1.0)
    hgt = z1 - z0
    if kind == "false" or (kind == "drawer" and hgt < 8):
        return                                         # a slab: a false front or a shallow drawer
    r = RAIL * S
    ix0, ix1, iy0, iy1 = x0 + r, x1 - r, y0 + r, y1 - r
    if ix1 - ix0 < 4 or iy1 - iy0 < 4:
        return
    sh.rect(ix0, iy0, ix1 - ix0, iy1 - iy0, fill="#eef4f7" if glass else PAPER, sw=0.8)
    if lattice:
        # a diamond wine lattice behind the glass
        sh.hatch(ix0, iy0, ix1, iy1, step=4.0 * S, stroke="#555", sw=0.7, both=True, fill=None)
    if glass:
        # two glints, the drafting sign for glass
        for o in (0.18, 0.30):
            ax, ay = ix0 + (ix1 - ix0) * o, iy0 + (iy1 - iy0) * 0.12
            sh.line(ax, ay + 18, ax + 12, ay, sw=0.6, stroke="#888")


def draw_cab(sh: Sheet, X, Z, p: dict, labels: list):
    """One cabinet in elevation: toe kick, box, its fronts, the heavy outline, and its
    code and contents queued in `labels` (drawn last, over everything)."""
    u0, u1, z0, z1 = p["u0"], p["u1"], p["z0"], p["z1"]
    w = u1 - u0
    code = p["code"]
    fz0 = z0 + TOE if p.get("base") else z0
    if p.get("base"):
        sh.rect(X(u0), Z(TOE), w * S, TOE * S, fill=DARK, sw=0.8)
    sh.rect(X(u0), Z(z1), w * S, (z1 - fz0) * S, fill=PAPER, sw=1.1)
    if "leaf" in p:
        a, b = p["leaf"]
        draw_front(sh, X, Z, a, b, fz0, z1, "door", glass=p.get("glass"))
        fr = []
    else:
        fr = p.get("rects") or fronts_for(code, w, fz0, z1)
        for f in fr:
            draw_front(sh, X, Z, u0 + f[0], u0 + f[1], f[2], f[3], f[4],
                       glass=p.get("glass"), lattice=p.get("lattice"))
    cx = (u0 + u1) / 2
    # the box drawn heavy over its fronts: one code is one box, its doors and drawers included
    sh.rect(X(u0), Z(z1), w * S, (z1 - fz0) * S, fill="none", sw=2.4)
    ly = (fz0 + z1) / 2 if not p.get("base") else fz0 + (z1 - 6 - fz0) / 2
    labels.append((X(cx), Z(ly) + 4.5, code, 13 if w >= 18 else 11.5, "bold"))
    if p.get("glass"):
        labels.append((X(cx), Z(ly) + 18, "glass", 9.5, "normal"))
    elif p.get("base"):
        words = contents(code, fr)
        if w < 21 and " · " in words:                 # too narrow for one line: a line per part
            for j, part in enumerate(words.split(" · ")):
                labels.append((X(cx), Z(ly) + 18 + 12 * j, part, 9.5, "normal"))
        else:
            labels.append((X(cx), Z(ly) + 18, words, 9.5, "normal"))


# ----------------------------------------------------------------------------
# The elevations. Each wall is a list of parts in elevation coordinates:
# u along the wall from the viewer's left, z up from the floor, in inches.
def wall_parts(c, which: str) -> tuple[list, float]:
    W1, W2 = c.wall1_len, c.wall2_len
    w1, w2, tops = k.wall1(c), k.wall2(c), k.counters(c)
    parts = []

    def P(**kw):
        parts.append(kw)

    if which == "wall1":
        L = W1

        def U(b):
            return L - (b["y"] + b["dy"]), L - b["y"]

        for b in w1:
            u0, u1 = U(b)
            z0, z1 = b["z"], b["z"] + b["dz"]
            if b["kind"] in ("base", "upper"):
                code = pius_code(b)
                if b["fronts"] == "corner":
                    P(t="cab", code=code, u0=u0, u1=u1, z0=z0, z1=z1, leaf=(u0, u0 + 12), base=True)
                elif b["fronts"] == "diag":
                    # the diagonal door seen square-on spans 12 in of this wall; the 12 by the corner is its side
                    P(t="cab", code=code, u0=u0, u1=u1, z0=z0, z1=z1, leaf=(u0, u0 + k.WDC_D), glass=b.get("glass"))
                else:
                    P(t="cab", code=code, u0=u0, u1=u1, z0=z0, z1=z1, base=b["kind"] == "base",
                      glass=b.get("glass"), lattice=b.get("insert") == "wine")
            elif b["kind"] in ("filler", "panel"):
                P(t="filler", u0=u0, u1=u1, z0=z0, z1=z1, label=b["label"])
            elif b["id"] in ("fridge", "range"):
                P(t=b["id"], u0=u0, u1=u1, z0=z0, z1=z1)
            elif b["id"] == "hood":
                flue = next(x for x in w1 if x["id"] == "hood_flue")
                f0, f1 = U(flue)
                P(t="hood", u0=u0, u1=u1, z0=z0, z1=z1, f0=f0, f1=f1, top=flue["z"] + flue["dz"])
        for b in tops:
            if b["id"].startswith("top_w1"):
                u0, u1 = U(b)
                P(t="counter", u0=u0, u1=u1, z0=b["z"], z1=b["z"] + b["dz"])
            if b["id"] == "microwave":
                u0, u1 = U(b)
                P(t="mw", u0=u0, u1=u1, z0=b["z"], z1=b["z"] + b["dz"])
        return parts, L

    L = W2
    corner = next(b for b in w1 if b["id"] == "w1_corner")
    wdc = next(b for b in w1 if b["fronts"] == "diag")
    P(t="cab", code=pius_code(corner), u0=0, u1=k.CORNER, z0=0, z1=c.base_h, leaf=(k.CORNER - 12, k.CORNER), base=True)
    P(t="cab", code=pius_code(wdc), u0=0, u1=k.WDC_W, z0=wdc["z"], z1=wdc["z"] + wdc["dz"],
      leaf=(k.WDC_W - k.WDC_D, k.WDC_W), glass=wdc.get("glass"))
    for b in w2:
        u0, u1, z0, z1 = b["x"], b["x"] + b["dx"], b["z"], b["z"] + b["dz"]
        if b["id"] == "w2_corner_return":
            continue                                   # drawn above, as part of the corner cabinet
        if b["kind"] in ("base", "upper"):
            extra = {}
            if b["fronts"] == "door2+apron":
                # the model's own fronts: doors under the sink's apron
                extra["rects"] = [[r[0], r[1], r[2], r[3], r[4]] for r in k.front_rects(b) if r[4] != "apron"]
                extra["apron"] = True
            P(t="cab", code=pius_code(b), u0=u0, u1=u1, z0=z0, z1=z1, base=b["kind"] == "base", **extra)
        elif b["kind"] == "filler":
            P(t="filler", u0=u0, u1=u1, z0=z0, z1=z1, label=b["label"])
        elif b["id"] == "dishwasher":
            P(t="dw", u0=u0, u1=u1, z0=z0, z1=z1)
        elif b["kind"] == "openshelf":
            P(t="shelf", u0=u0, u1=u1, z0=z0, z1=z1)
        elif b["id"] == "window":
            P(t="window", u0=u0, u1=u1, z0=z0, z1=z1)
    P(t="counter", u0=0, u1=L, z0=c.base_h, z1=c.base_h + c.counter_t)
    for b in tops:
        if b["id"] == "faucet":
            P(t="faucet", u0=b["x"], u1=b["x"] + b["dx"], z0=b["z"], z1=b["z"] + b["dz"])
        if b["id"] == "sink" and k.CATALOG["sink"][c.sink].get("style") == "apron":
            top = c.base_h + c.counter_t
            P(t="apron", u0=b["x"], u1=b["x"] + b["dx"], z0=top - k.CATALOG["sink"][c.sink].get("apron_h", 9.4), z1=top)
        if b["id"] == "microwave":
            P(t="mwside", u0=b["x"], u1=b["x"] + b["dx"], z0=b["z"], z1=b["z"] + b["dz"])
    return parts, L


def elevation(c, which: str) -> str:
    parts, L = wall_parts(c, which)
    H = k.WALL_H
    mx, top = 150.0, 150.0
    wpx = L * S + 2 * mx
    hpx = top + H * S + 130
    base_y = top + H * S
    name = "Room 1 – Wall 1" if which == "wall1" else "Room 1 – Wall 2"
    sub = f"Lowers {k.COLORS[c.lower_color]['name']} · uppers {k.COLORS[c.upper_color]['name']}"
    sh = Sheet(wpx, hpx, name, sub)

    def X(u):
        return mx + u * S

    def Z(z):
        return base_y - z * S

    # the walls cut in section at each end, the ceiling and the floor
    for u0 in (-7.0, L):
        sh.hatch(X(u0), Z(H), X(u0 + 7), Z(0))
        sh.rect(X(u0), Z(H), 7 * S, H * S, sw=1.0)
    sh.line(X(0), Z(H), X(L), Z(H), sw=1.0)
    sh.line(X(-12), Z(0), X(L + 12), Z(0), sw=1.4)

    for p in parts:                                   # the backgrounds first: window, flue
        if p["t"] == "window":
            u0, u1, z0, z1 = p["u0"], p["u1"], p["z0"], p["z1"]
            sh.rect(X(u0 - 2.5), Z(z1 + 2.5), (u1 - u0 + 5) * S, (z1 - z0 + 5) * S, fill=PAPER, sw=1.0)
            sh.rect(X(u0), Z(z1), (u1 - u0) * S, (z1 - z0) * S, fill="#f3f7f9", sw=1.0)
            mid = (z0 + z1) / 2
            for a, b in ((mid, z1), (z0, mid)):           # a double-hung window, each sash in six lights
                sh.rect(X(u0 + 1.5), Z(b - 1), (u1 - u0 - 3) * S, (b - a - 2) * S, fill="none", sw=1.0)
                for i in (1, 2):
                    xu = u0 + 1.5 + (u1 - u0 - 3) * i / 3
                    sh.line(X(xu), Z(b - 1), X(xu), Z(a + 1), sw=0.7)
                zm = (a + b) / 2
                sh.line(X(u0 + 1.5), Z(zm), X(u1 - 1.5), Z(zm), sw=0.7)
            sh.rect(X(u0 - 3.5), Z(z0 - 0.5), (u1 - u0 + 7) * S, 1.5 * S, fill=PAPER, sw=1.0)   # the sill
            sh.text(X((u0 + u1) / 2), Z(z1 + 2.5) - 6, f"window {frac(u1 - u0)}", 10)

    labels = []                                       # cabinet codes, drawn last so nothing covers them
    for p in parts:
        t, u0, u1, z0, z1 = p["t"], p["u0"], p["u1"], p["z0"], p["z1"]
        w = u1 - u0
        if t == "cab":
            draw_cab(sh, X, Z, p, labels)
        elif t == "filler":
            sh.rect(X(u0), Z(z1), w * S, (z1 - z0) * S, fill=PAPER, sw=0.9)
        elif t == "counter":
            sh.rect(X(u0), Z(z1), w * S, (z1 - z0) * S, fill=INK, sw=0)
        elif t == "fridge":
            sh.rect(X(u0 + 0.5), Z(z1), (w - 1) * S, z1 * S, fill=PAPER, sw=1.2)
            sh.rect(X(u0 + 1), Z(4), (w - 2) * S, 3.5 * S, fill=PAPER, sw=0.8)      # the grille
            for i in range(1, 12):
                gx = X(u0 + 1 + (w - 2) * i / 12)
                sh.line(gx, Z(3.6), gx, Z(0.9), sw=0.6)
            sh.line(X(u0 + 0.5), Z(22), X(u1 - 0.5), Z(22), sw=1.0)                  # the freezer drawer
            sh.rect(X(u0 + 6), Z(20), (w - 12) * S, 1.0 * S, fill=PAPER, sw=0.9)
            mid = (u0 + u1) / 2
            sh.line(X(mid), Z(z1), X(mid), Z(22), sw=1.0)                             # the French doors
            for hx in (mid - 1.4, mid + 0.6):
                sh.rect(X(hx), Z(60), 0.8 * S, 30 * S, fill="#bbb", sw=0.7)
            sh.text(X((u0 + mid) / 2), Z(45), "REF36", 12, "bold")
            sh.text(X((u0 + mid) / 2), Z(45) + 15, "kept, moved", 9.5)
        elif t == "range":
            sh.rect(X(u0), Z(z1), w * S, z1 * S, fill=PAPER, sw=1.2)
            sh.rect(X(u0), Z(z1), w * S, 1.0 * S, fill=INK, sw=0)                   # the cooktop
            for i, kx in enumerate((3.5, 7.5, w - 7.5, w - 3.5)):
                sh.add(f'<circle cx="{X(u0 + kx):.2f}" cy="{Z(z1 - 3):.2f}" r="{0.9 * S:.2f}" fill="none" stroke="{INK}"/>')
            sh.rect(X(u0 + 2), Z(29), (w - 4) * S, 20 * S, fill=PAPER, sw=1.0)         # the oven door
            sh.rect(X(u0 + 5), Z(26), (w - 10) * S, 11 * S, fill="#eee", sw=0.8)
            sh.rect(X(u0 + 2), Z(7.5), (w - 4) * S, 6 * S, fill=PAPER, sw=0.9)        # the drawer
            sh.text(X((u0 + u1) / 2), Z(21) , "range 30", 11, "bold")
            sh.text(X((u0 + u1) / 2), Z(21) + 13, "kept", 9.5)
        elif t == "dw":
            sh.rect(X(u0), Z(z1), w * S, z1 * S, fill=PAPER, sw=1.2)
            sh.line(X(u0), Z(z1 - 4.5), X(u1), Z(z1 - 4.5), sw=0.9)
            sh.rect(X(u0 + 3), Z(z1 - 6.5), (w - 6) * S, 0.9 * S, fill=PAPER, sw=0.8)
            for i in range(4):
                sh.rect(X(u0 + w - 9 + i * 1.8), Z(z1 - 1.5), 1.0 * S, 1.0 * S, fill=PAPER, sw=0.6)
            sh.text(X((u0 + u1) / 2), Z(17), "DW24", 12, "bold")
            sh.text(X((u0 + u1) / 2), Z(17) + 14, "kept", 9.5)
        elif t == "hood":
            f0, f1, tp = p["f0"], p["f1"], p["top"]
            sh.rect(X(f0), Z(tp), (f1 - f0) * S, (tp - z1) * S, fill=PAPER, sw=1.1)  # the flue cover
            lip = 2.5
            sh.rect(X(u0), Z(z0 + lip), w * S, lip * S, fill=PAPER, sw=1.1)
            sh.poly([(X(u0), Z(z0 + lip)), (X(f0 - 1), Z(z1)), (X(f1 + 1), Z(z1)), (X(u1), Z(z0 + lip))], fill=PAPER, sw=1.1)
            sh.text(X((u0 + u1) / 2), Z(z0 + lip) - 10, "chimney hood 30", 10.5, "bold")
        elif t == "shelf":
            sh.rect(X(u0), Z(z1), w * S, (z1 - z0) * S, fill="#e9e3d6", sw=1.0)
        elif t == "mw":
            sh.rect(X(u0), Z(z1), w * S, (z1 - z0) * S, fill=PAPER, sw=1.0)
            sh.rect(X(u0 + 1.2), Z(z1 - 1.2), (w - 6) * S, (z1 - z0 - 2.4) * S, fill="#eee", sw=0.8)
            sh.text(X(u0 + (w - 4.8) / 2 + 1.2), Z((z0 + z1) / 2) + 4, "MW", 10, "bold")
        elif t == "mwside":
            sh.rect(X(u0), Z(z1), w * S, (z1 - z0) * S, fill=PAPER, sw=0.9, dash="3 2")
        elif t == "apron":
            sh.add(f'<rect x="{X(u0):.2f}" y="{Z(z1):.2f}" width="{w * S:.2f}" height="{(z1 - z0) * S:.2f}" rx="7" '
                   f'fill="{PAPER}" stroke="{INK}" stroke-width="1.5"/>')
            sh.line(X(u0 + 1.2), Z(z1 - 1.0), X(u1 - 1.2), Z(z1 - 1.0), sw=0.6, stroke="#888")
            labels.append((X((u0 + u1) / 2), Z((z0 + z1) / 2) + 4, f"farmhouse sink {frac(w)}", 10, "bold"))
        elif t == "faucet":
            cx = X((u0 + u1) / 2)
            h = (z1 - z0) * S
            sh.add(f'<path d="M{cx:.2f},{Z(z0):.2f} v{-(h - 18):.2f} q0,-18 -18,-18 q-14,0 -14,14 v8" '
                   f'fill="none" stroke="{INK}" stroke-width="2.2"/>')

    for x, y, s_, size, weight in labels:
        sh.text(x, y, s_, size, weight)

    # dimension strings: the uppers along the top, the bases along the bottom, the wall overall
    def chain(items, y, ext):
        items = sorted(items)
        cur = 0.0
        for a, b in items + [(L, L)]:
            if a - cur > 0.05:
                sh.dim_h(X(cur), X(a), y, frac(a - cur), ext_from=None)
            if b - a > 0.05:
                sh.dim_h(X(a), X(b), y, frac(b - a), ext_from=ext)
            cur = max(cur, b)

    def spans(pred):
        out = []
        for p in parts:
            if pred(p):
                out.append((round(p["u0"], 2), round(p["u1"], 2)))
        merged = []
        for a, b in sorted(set(out)):
            if merged and a < merged[-1][1] - 0.05:
                merged[-1] = (merged[-1][0], max(merged[-1][1], b))
            else:
                merged.append((a, b))
        return merged

    upper = spans(lambda p: (p["t"] in ("cab", "filler", "shelf", "window", "hood") and p["z0"] >= 40)
                  or (p["t"] == "filler" and p["z1"] > 60))
    lower = spans(lambda p: p["t"] in ("cab", "filler", "fridge", "range", "dw") and p["z0"] < 10)
    chain(upper, Z(H) - 28, Z(H) - 4)
    chain(lower, Z(0) + 30, Z(0) + 4)
    sh.dim_h(X(0), X(L), Z(0) + 62, frac(L), ext_from=Z(0) + 4)

    # heights, at the left: base, top, the gap to the uppers, the uppers; at the right, the wall
    zs = [0, c.base_h, c.base_h + c.counter_t, c.base_h + c.counter_t + c.upper_gap, k.CAB_TOP]
    for a, b in zip(zs, zs[1:]):
        sh.dim_v(Z(b), Z(a), X(-7) - 26, frac(b - a), ext_from=X(-7) - 4)
    sh.dim_v(Z(k.CAB_TOP), Z(0), X(-7) - 80, frac(k.CAB_TOP), ext_from=X(-7) - 30)
    sh.dim_v(Z(H), Z(0), X(L + 7) + 62, frac(H), ext_from=X(L + 7) + 4, side="right")
    if which == "wall1":
        sh.dim_v(Z(k.UPPER_TALL_TOP), Z(0), X(L + 7) + 26, frac(k.UPPER_TALL_TOP), ext_from=X(L + 7) + 4, side="right")
    left = "hallway end" if which == "wall1" else "the corner"
    right = "the corner" if which == "wall1" else "return wall 3"
    sh.text(X(-3.5), Z(H) - 8, left, 9.5)
    sh.text(X(L + 3.5), Z(H) - 8, right, 9.5)
    return sh.svg("Drawn from model/kitchen.py (CONFIG). Each heavy outline is one Pius cabinet: its code covers every door "
                  "and drawer inside it. Fillers and panels are not in the Pius guide.")


# ----------------------------------------------------------------------------
# The island, seen from the range across the work aisle: its north end (the sink
# wall's side) at the left, the south end (toward the living room) at the right.
def island_elevation(c) -> str:
    isl = k.island(c)
    top = next(b for b in isl if b["id"] == "isl_top")
    y0, L = top["y"], top["dy"]
    H = c.base_h + c.counter_t
    wpx = max(L * S + 300.0, 980.0)                   # wide enough for the title block and the note
    mx, mt = (wpx - L * S) / 2, 130.0
    hpx = mt + H * S + 140
    base_y = mt + H * S
    sub = f"Lowers {k.COLORS[c.lower_color]['name']} · top {k.CATALOG['counter'][c.counter]['label'].split(',')[0].lower()}"
    sh = Sheet(wpx, hpx, "Room 1 – Island", sub)

    def X(u):
        return mx + u * S

    def Z(z):
        return base_y - z * S

    sh.line(X(-24), Z(0), X(L + 24), Z(0), sw=1.4)
    labels, cabs = [], []
    for b in isl:
        if b["kind"] != "base":
            continue
        code = pius_code(b)
        if code is None:
            raise SystemExit(f"tools/drawings.py: {b['id']} ({b['label']}) has no code in the Pius guide")
        p = {"t": "cab", "code": code, "u0": b["y"] - y0, "u1": b["y"] + b["dy"] - y0, "z0": 0, "z1": b["dz"], "base": True}
        cabs.append(p)
        draw_cab(sh, X, Z, p, labels)
    sh.rect(X(0), Z(H), L * S, c.counter_t * S, fill=INK, sw=0)            # the top
    for b in isl:
        if b["kind"] == "waterfall":
            u0 = b["y"] - y0
            sh.rect(X(u0), Z(b["dz"]), b["dy"] * S, b["dz"] * S, fill=INK, sw=0)
    for x, y, s_, size, weight in labels:
        sh.text(x, y, s_, size, weight)

    # along the bottom: the overhangs and each base, then the top overall
    edges = [0.0] + [p["u0"] for p in cabs] + [cabs[-1]["u1"], L]
    yd = Z(0) + 30
    for a, b in zip(edges, edges[1:]):
        if b - a > 0.05:
            sh.dim_h(X(a), X(b), yd, frac(b - a), ext_from=Z(0) + 4 if 0 < a or b < L else None)
    sh.dim_h(X(0), X(L), Z(0) + 62, f"island top {frac(L)}", ext_from=Z(H) + 2)
    # heights at the left: toe kick, the cabinet, the top
    zs = [0, TOE, c.base_h, H]
    for a, b in zip(zs, zs[1:]):
        sh.dim_v(Z(b), Z(a), X(0) - 26, frac(b - a), ext_from=X(cabs[0]["u0"]) - 4)
    sh.dim_v(Z(H), Z(0), X(0) - 80, frac(H), ext_from=X(0) - 30)
    sh.text(X(0), Z(H) - 14, "north end · sink wall", 9.5, anchor="start")
    sh.text(X(L), Z(H) - 14, "south end · living room", 9.5, anchor="end")
    return sh.svg("Drawn from model/kitchen.py (CONFIG), seen from the range across the aisle. Each heavy outline is one "
                  "Pius cabinet; the stools are on the far side.")


# ----------------------------------------------------------------------------
# The plan, turned as the contractor's sheet reads: wall 1 along the top with the
# hallway at the left, wall 2 down the right from the corner.
def plan(c) -> str:
    W1, W2 = c.wall1_len, c.wall2_len
    T = 5.0
    mx, my = 150.0, 190.0
    wpx = (W1 + 2 * T) * S + 2 * mx + 40
    hpx = my + (W2 + T + 10) * S + 120
    sub = f"Lowers {k.COLORS[c.lower_color]['name']} · uppers {k.COLORS[c.upper_color]['name']}"
    sh = Sheet(wpx, hpx, "Room 1 – Plan", sub)

    def SX(y):
        return mx + (W1 - y) * S

    def SY(x):
        return my + x * S

    def R(x, y, dx, dy, **kw):                         # a model rectangle on the sheet
        sh.rect(SX(y + dy), SY(x), dy * S, dx * S, **kw)

    w1, w2, isl, tops = k.wall1(c), k.wall2(c), k.island(c), k.counters(c)

    # walls, cut: wall 1, wall 2, return wall 4 at the hall end, return wall 3 past the sink run
    def wall(x, y, dx, dy):
        sh.hatch(SX(y + dy), SY(x), SX(y), SY(x + dx), step=5.0)
        R(x, y, dx, dy, sw=1.0)

    wall(-T, -T, T, W1 + 2 * T)
    wall(-T, -T, W2 + 2 * T, T)
    wall(0, W1, 30, T)
    wall(W2, 0, T, k.NICHE_Y0)
    win = next(b for b in w2 if b["id"] == "window")
    sh.rect(SX(0) - 0.5, SY(win["x"]), (T * S) + 1, win["dx"] * S, fill=PAPER, sw=0)
    for f in (0.2, 0.5, 0.8):
        sh.line(SX(-T * f), SY(win["x"]), SX(-T * f), SY(win["x"] + win["dx"]), sw=0.8)
    sh.line(SX(0), SY(win["x"]), SX(-T), SY(win["x"]), sw=1.0)
    sh.line(SX(0), SY(win["x"] + win["dx"]), SX(-T), SY(win["x"] + win["dx"]), sw=1.0)

    # counters, toned
    for b in tops:
        if b["id"].startswith("top_"):
            R(b["x"], b["y"], b["dx"], b["dy"], fill=TONE, sw=1.0)
    top = next(b for b in isl if b["id"] == "isl_top")
    R(top["x"], top["y"], top["dx"], top["dy"], fill=TONE, sw=1.0)

    # bases under the counter, dashed; the corner cabinet is an L
    tags = []
    for b in w1 + w2 + isl:
        if b["kind"] != "base" or b["id"] == "w2_corner_return":
            continue
        code = pius_code(b)
        if b["fronts"] == "corner":
            Cn, d = k.CORNER, c.base_d
            sh.poly([(SX(0), SY(0)), (SX(Cn), SY(0)), (SX(Cn), SY(d)), (SX(d), SY(d)), (SX(d), SY(Cn)), (SX(0), SY(Cn))],
                    dash="5 3", sw=1.0)
            tags.append((SX(Cn - 6), SY(d - 3), code))
            continue
        R(b["x"], b["y"], b["dx"], b["dy"], dash="5 3", sw=1.0)
        if b["face"] == "E":
            tags.append((SX(b["y"] + b["dy"] / 2), SY(b["x"] + b["dx"] - 3.5), code))
        elif b["face"] == "W":
            tags.append((SX(b["y"] + b["dy"] / 2), SY(b["x"] + 3.5), code))
        else:
            tags.append((SX(b["y"] + b["dy"] - 3.5), SY(b["x"] + b["dx"] / 2), code))
    for b in w1 + w2 + isl:
        if b["kind"] in ("filler", "panel") and b["z"] < 10:
            R(b["x"], b["y"], b["dx"], b["dy"], fill=PAPER, sw=0.8)

    # appliances
    for b in w1 + w2 + tops:
        if b["id"] == "range":
            R(b["x"], b["y"], b["dx"], b["dy"], fill=PAPER, sw=1.2)
            for bx, by, r in ((7, 7.5, 4.0), (7, 22.5, 3.2), (17.5, 7.5, 3.2), (17.5, 22.5, 4.0)):
                sh.add(f'<circle cx="{SX(b["y"] + by):.2f}" cy="{SY(b["x"] + bx):.2f}" r="{r * S:.2f}" fill="none" stroke="{INK}"/>')
            sh.text(SX(b["y"] + 15), SY(b["x"] + b["dx"] - 1.5), "range 30", 10, "bold")
        elif b["id"] == "fridge":
            R(b["x"], b["y"], b["dx"], b["dy"], fill=PAPER, sw=1.2)
            for o in (2.0, 3.0):
                sh.line(SX(b["y"]), SY(b["x"] + b["dx"] - o), SX(b["y"] + b["dy"]), SY(b["x"] + b["dx"] - o), sw=0.8)
            sh.text(SX(b["y"] + b["dy"] / 2), SY(b["x"] + 13), "REF36", 11, "bold")
            sh.text(SX(b["y"] + b["dy"] / 2), SY(b["x"] + 19), "W362124 above", 10)
        elif b["id"] == "dishwasher":
            R(b["x"], b["y"], b["dx"], b["dy"], dash="5 3", sw=1.0)
            tags.append((SX(b["y"] + b["dy"] - 3.5), SY(b["x"] + b["dx"] / 2), "DW24"))
        elif b["id"] == "sink":
            sh.add(f'<rect x="{SX(b["y"] + b["dy"]):.2f}" y="{SY(b["x"]):.2f}" width="{b["dy"] * S:.2f}" height="{b["dx"] * S:.2f}" '
                   f'rx="9" fill="{PAPER}" stroke="{INK}" stroke-width="1.2"/>')
            sh.add(f'<circle cx="{SX(b["y"] + b["dy"] / 2):.2f}" cy="{SY(b["x"] + b["dx"] / 2):.2f}" r="{1.6 * S:.2f}" fill="none" stroke="{INK}"/>')
        elif b["id"] == "microwave":
            R(b["x"], b["y"], b["dx"], b["dy"], fill=PAPER, sw=0.9)
            sh.text(SX(b["y"] + b["dy"] / 2), SY(b["x"] + b["dx"] / 2) + 4, "MW", 10, "bold")

    # uppers, solid, from the wall out
    for b in w1 + w2:
        if b["kind"] == "openshelf" and b["id"].endswith("0"):
            R(b["x"], b["y"], b["dx"], b["dy"], fill=PAPER, sw=0.9)
            sh.text(SX(b["y"] + b["dy"] / 2), SY(b["x"] + b["dx"] / 2), "open", 9.5, halo=False)
            sh.text(SX(b["y"] + b["dy"] / 2), SY(b["x"] + b["dx"] / 2) + 11, "shelves", 9.5, halo=False)
        if b["kind"] == "filler" and b["z"] > 40:
            R(b["x"], b["y"], b["dx"], b["dy"], fill=PAPER, sw=0.8)
        if b["kind"] != "upper" or b["id"] == "w1_u_fridge":
            continue
        code = pius_code(b)
        if b["fronts"] == "diag":
            Wd, D = k.WDC_W, k.WDC_D
            sh.poly([(SX(0), SY(0)), (SX(Wd), SY(0)), (SX(Wd), SY(D)), (SX(D), SY(Wd)), (SX(0), SY(Wd))], fill=PAPER, sw=1.2)
            sh.text(SX(8.5), SY(8.5) + 4, code, 10.5, "bold", halo=False)
            continue
        R(b["x"], b["y"], b["dx"], b["dy"], fill=PAPER, sw=1.2)
        sh.text(SX(b["y"] + b["dy"] / 2), SY(b["x"] + b["dx"] / 2) + 4, code, 10.5, "bold", halo=False)
    hood = next(b for b in w1 if b["id"] == "hood")
    R(hood["x"], hood["y"], hood["dx"], hood["dy"], dash="2 3", sw=1.0)

    # the island: bases on the range side, stools on the dining side
    for b in isl:
        if b["kind"] == "stool":
            sh.add(f'<circle cx="{SX(b["y"] + b["dy"] / 2):.2f}" cy="{SY(b["x"] + b["dx"] / 2 + 6):.2f}" r="{7.5 * S:.2f}" '
                   f'fill="none" stroke="{INK}" stroke-width="0.9" stroke-dasharray="4 3"/>')
    for x, y, s in tags:
        sh.tag(x, y, s)

    # dimensions: wall 1 along the top, wall 2 down the right, the island and its aisles
    run1 = sorted({(round(W1 - (b["y"] + b["dy"]), 2), round(W1 - b["y"], 2))
                   for b in w1 if b["z"] < 10 and b["kind"] in ("base", "filler", "panel", "appliance")})
    yr = SY(-T) - 26
    for a, b in run1:
        sh.dim_h(mx + a * S, mx + b * S, yr, frac(b - a), ext_from=SY(-T) - 3)
    sh.dim_h(SX(W1), SX(0), yr - 30, f"wall 1 · {frac(W1)}", ext_from=yr - 3)
    run2 = [(0.0, k.CORNER)] + sorted({(b["x"], b["x"] + b["dx"]) for b in w2
                                       if b["z"] < 10 and b["kind"] in ("base", "filler", "appliance") and b["id"] != "w2_corner_return"})
    xr = SX(-T) + 26
    for a, b in run2:
        sh.dim_v(SY(a), SY(b), xr, frac(b - a), ext_from=SX(-T) + 3, side="right")
    sh.dim_v(SY(0), SY(W2), xr + 44, f"wall 2 · {frac(W2)}", ext_from=xr + 3, side="right")
    sh.dim_v(SY(0), SY(30), SX(W1 + T) - 16, "30", ext_from=SX(W1 + T) - 3)
    sh.dim_h(SX(k.NICHE_Y0), SX(0), SY(W2 + T) + 22, "30", ext_from=SY(W2 + T) + 3)
    tx0, ty0 = top["x"], top["y"]
    sh.dim_h(SX(ty0 + top["dy"]), SX(ty0), SY(tx0 + top["dx"] + 16), f"island {frac(top['dy'])}", ext_from=SY(tx0 + top["dx"]) + 3)
    sh.dim_v(SY(tx0), SY(tx0 + top["dx"]), SX(ty0 + top["dy"]) - 22, frac(top["dx"]), ext_from=SX(ty0 + top["dy"]) - 3)
    rng = next(b for b in w1 if b["id"] == "range")
    sh.dim_v(SY(rng["dx"]), SY(tx0), SX(rng["y"] + rng["dy"] / 2), f"aisle {frac(tx0 - rng['dx'])}", side="right")
    sh.dim_h(SX(ty0), SX(c.counter_d), SY(tx0 + top["dx"] / 2), f"aisle {frac(ty0 - c.counter_d)}")
    sh.text(SX(W1 + T) - 30, SY(-T) - 8, "hallway", 9.5)
    codes = [pius_code(b) for b in isl if b["kind"] == "base"]
    names = ", ".join(codes[:-1]) + " and " + codes[-1] if len(codes) > 1 else codes[0]
    return sh.svg("Drawn from model/kitchen.py (CONFIG). Bases dashed under the counter; uppers solid; the hood dotted. "
                  f"Island bases {names} face the range.")


# ----------------------------------------------------------------------------
NOTES = {
    "LSB36": "The corner base: 36 in along each wall, a bi-fold door, two lazy susans.",
    "B33": "Pius's B33 has two drawers side by side over its doors, as drawn here; the 3D model still shows one.",
    "WDC2430": "With a glass panel in its door: ask Pius whether they glaze it.",
    "W1540": "The wine cabinet: a stock W1540 with a glass panel and a diamond lattice from a cabinet shop. "
             "Pius's own wine racks (WR3018, WR3024) are 30 in wide and open.",
    "W362124": "Over the refrigerator, 24 in deep to meet its front.",
    "BRC18": "Beside the spice pull-out at the island's south end: a drawer over a pull-out with two bins.",
    "BSR12": "On the island's south end: a pull-out with a three-tier spice rack, across the aisle from the range.",
}
WHERE = {"w1": "Wall 1", "w2": "Wall 2", "isl": "Island"}


def schedule(c) -> dict:
    rows, extras = {}, []
    for b in k.wall1(c) + k.wall2(c) + k.island(c) + k.alcove(c):
        where = WHERE.get(b["id"].split("_")[0], "Alcove")
        if b["kind"] in ("base", "upper", "tall"):
            if b["id"] == "w2_corner_return":
                continue
            code = pius_code(b)
            if code is None:
                raise SystemExit(f"tools/drawings.py: {b['id']} ({b['label']}) has no code in the Pius guide")
            note = NOTES.get(code, "")
            if b["fronts"] == "door2+apron":
                note = ("Cut for the apron-front sink: its doors stop under the apron. Pius's guide has no 33 in farmhouse "
                        "base (only FSB36), so ask Pius for an FSB33, or this SB33 cut down, in Slim Shaker. The sink sits "
                        "on a support frame inside it.")
            r = rows.setdefault(code, {**GUIDE[code], "qty": 0, "where": [], "note": note})
            r["qty"] += 1
            if where not in r["where"]:
                r["where"].append(where)
        elif b["kind"] in ("filler", "panel"):
            w = face_w(b) if b["kind"] == "filler" else min(b["dx"], b["dy"])
            extras.append({"item": b["label"], "where": where,
                           "size": f"{frac(w)} × {frac(b['dz'])} in", "note": "Not in the Pius guide: ask for it with the order."})
    sk = k.CATALOG["sink"][c.sink]
    if c.sink.startswith("pius"):
        bw, bd, bh = sk["bowl"]
        extras.insert(0, {"item": sk["label"], "where": "Wall 2, in the SB33",
                          "size": f"{frac(sk['w'])} × {frac(sk['d'])} in; bowl {frac(bw)} × {frac(bd)} × {frac(bh)} deep",
                          "note": f"From Pius, not in the cabinet guide. Minimum cabinet {sk['min_cab']} in. Supports required; "
                                  "3 cm stone recommended. Have it on site before the base is cut and the counter templated."})
    shelves = [b for b in k.wall2(c) if b["kind"] == "openshelf"]
    if shelves:
        b = shelves[0]
        extras.append({"item": f"open shelf × {len(shelves)}", "where": "Wall 2",
                       "size": f"{frac(b['dx'])} × {frac(b['dy'])} × {frac(b['dz'])} in",
                       "note": "Solid oak on hidden brackets, from a cabinet shop."})
    order = {"B": 0, "D": 0, "S": 0, "L": 0, "W": 1, "P": 2}
    cab = sorted(rows.values(), key=lambda r: (order.get(r["code"][0], 3), r["code"]))
    return {"cabinets": cab, "other": extras,
            "count": sum(r["qty"] for r in cab),
            "source": "pius_cabinet_guide.pdf; sizes as listed there (width × depth × height, inches)"}


def main():
    c = k.CONFIG
    os.makedirs(OUT, exist_ok=True)
    sched = schedule(c)                                 # first: it stops on a cabinet Pius does not make
    files = {"plan.svg": plan(c), "wall1.svg": elevation(c, "wall1"), "wall2.svg": elevation(c, "wall2"),
             "island.svg": island_elevation(c),
             "schedule.json": json.dumps(sched, indent=1, ensure_ascii=False) + "\n"}
    for name, body in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(body)
    print(f"drawings: {sched['count']} Pius cabinets, {len(sched['cabinets'])} codes -> {os.path.relpath(OUT, ROOT)}/")


if __name__ == "__main__":
    main()
