#!/usr/bin/env python3
"""news-image-20261127 v1 (morning edition) — broadsheet renderer.
Reads stories.json beside this file, paints one 1024x1024 front page.
Layout is driven by a single BUDGET table; every text box is logged
for verify.py when DRAW_LOG=1. Deterministic: no time, no randomness.
"""
import json
import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W = 1024
MARGIN = 12
GUTTER = 8
PAPER = (247, 242, 231)
INK = (17, 17, 17)
FAINT = (90, 86, 76)
RED = (179, 38, 30)
NAVY_A = (18, 30, 52)
NAVY_B = (36, 62, 92)
RULE = (60, 58, 50)

# One budget table rules every y position. Sum must equal 1024.
BUDGET = [
    ("kicker", 16),
    ("masthead", 84),
    ("regions", 16),
    ("heroes", 318),
    ("minis", 168),
    ("alsoon", 150),
    ("maprow", 132),
    ("timeline", 26),
    ("datecheck", 64),
    ("ticker", 22),
    ("footer", 28),
]
assert sum(h for _, h in BUDGET) == W, "budget must sum to 1024"
YS = {}
_y = 0
for _name, _h in BUDGET:
    YS[_name] = (_y, _y + _h)
    _y += _h

FONT_DIR = "/usr/share/fonts/truetype/noto"
F = {
    "mast": os.path.join(FONT_DIR, "NotoSerifDisplay-Black.ttf"),
    "serif_b": os.path.join(FONT_DIR, "NotoSerif-Bold.ttf"),
    "serif": os.path.join(FONT_DIR, "NotoSerif-Regular.ttf"),
    "sans_b": os.path.join(FONT_DIR, "NotoSans-Bold.ttf"),
    "sans": os.path.join(FONT_DIR, "NotoSans-Regular.ttf"),
    "mono_b": os.path.join(FONT_DIR, "NotoSansMono-Bold.ttf"),
    "mono": os.path.join(FONT_DIR, "NotoSansMono-Regular.ttf"),
}
_cache = {}


def font(key, size):
    k = (key, size)
    if k not in _cache:
        _cache[k] = ImageFont.truetype(F[key], size)
    return _cache[k]


BOXES = []  # (kind, x0, y0, x1, y1) text boxes for overlap checks
ART = []    # (x0, y0, x1, y1) art regions for text-vs-art checks


def text_w(draw, s, key, size):
    return draw.textlength(s, font=font(key, size))


def wrap(draw, s, key, size, width):
    """Greedy wrap by measured width; never silently truncates."""
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if text_w(draw, trial, key, size) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_lines(draw, s, key, size, width, max_lines):
    lines = wrap(draw, s, key, size, width)
    assert len(lines) <= max_lines, "TEXT DOES NOT FIT (%d>%d): %r" % (
        len(lines), max_lines, s)
    return lines


def put_text(draw, x, y, s, key, size, fill=INK, anchor="la"):
    draw.text((x, y), s, font=font(key, size), fill=fill, anchor=anchor)
    bb = draw.textbbox((x, y), s, font=font(key, size), anchor=anchor)
    BOXES.append(("text", bb[0], bb[1], bb[2], bb[3]))
    return bb


def put_para(draw, x, y, lines, key, size, leading, fill=INK):
    top = y
    for ln in lines:
        put_text(draw, x, y, ln, key, size, fill=fill)
        y += leading
    return y - top


def rule(draw, x0, x1, y, w=1, fill=RULE):
    draw.line([(x0, y), (x1, y)], fill=fill, width=w)


def tag_bar(draw, x, y, w, label, fill=RED):
    draw.rectangle([x, y, x + w, y + 14], fill=fill)
    put_text(draw, x + 4, y + 2, label, "sans_b", 9, fill=(255, 255, 255))
    return y + 14


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vgrad(draw, box, top, bottom):
    x0, y0, x1, y1 = box
    h = max(1, y1 - y0)
    for i in range(h):
        draw.line([(x0, y0 + i), (x1, y0 + i)], fill=lerp(top, bottom, i / h))


# ---------------------------------------------------------------- art: heroes
def art_europe(draw, box):
    """Brussels at night: dusk sky, Europa building, lit windows, flags."""
    x0, y0, x1, y1 = box
    ART.append(box)
    vgrad(draw, box, NAVY_A, NAVY_B)
    for sx, sy, r in [(30, 18, 2), (90, 30, 1), (150, 14, 2), (210, 26, 1),
                      (260, 20, 2), (300, 34, 1)]:
        draw.ellipse([x0 + sx - r, y0 + sy - r, x0 + sx + r, y0 + sy + r],
                     fill=(220, 220, 200))
    bw, bh = (x1 - x0) * 0.62, (y1 - y0) * 0.62
    bx0, by1 = x0 + (x1 - x0) * 0.19, y1 - 26
    draw.rounded_rectangle([bx0, by1 - bh, bx0 + bw, by1], radius=10,
                           fill=(12, 20, 36))
    draw.rounded_rectangle([bx0 + bw * 0.28, by1 - bh - 26,
                            bx0 + bw * 0.72, by1 - bh], radius=6,
                           fill=(12, 20, 36))
    for r in range(5):
        for c in range(9):
            wx = bx0 + 14 + c * (bw - 28) / 8
            wy = by1 - bh + 12 + r * (bh - 22) / 4
            lit = (r * 9 + c) % 3 != 0
            draw.rectangle([wx, wy, wx + 9, wy + 7],
                           fill=(255, 214, 130) if lit else (70, 90, 120))
    fy = y1 - 18
    for i in range(12):
        fx = x0 + 16 + i * ((x1 - x0 - 32) / 11)
        draw.rectangle([fx, fy, fx + 10, fy + 8],
                       fill=[(200, 40, 40), (40, 90, 200), (240, 200, 60),
                             (30, 130, 60)][i % 4])
    draw.rectangle([x0, y1 - 26, x1, y1 - 18], fill=(8, 14, 26))


def art_storm(draw, box):
    """Thanksgiving storm: layered cloud banks, rain, a tethered balloon."""
    x0, y0, x1, y1 = box
    ART.append(box)
    vgrad(draw, box, (24, 34, 56), (74, 96, 128))
    for cx, cy, rx, ry, col in [
            (60, 40, 90, 26, (52, 66, 92)), (180, 26, 110, 30, (44, 58, 84)),
            (280, 48, 80, 24, (58, 74, 100)), (120, 70, 120, 26, (66, 84, 112))]:
        draw.ellipse([x0 + cx - rx, y0 + cy - ry, x0 + cx + rx, y0 + cy + ry],
                     fill=col)
    for i in range(14):
        rx = x0 + 12 + i * 22
        draw.line([(rx, y0 + 84), (rx - 8, y0 + 112)], fill=(150, 170, 200),
                  width=2)
    # lightning
    draw.polygon([(x0 + 250, y0 + 60), (x0 + 238, y0 + 96), (x0 + 248, y0 + 96),
                  (x0 + 236, y0 + 128), (x0 + 262, y0 + 88), (x0 + 252, y0 + 88)],
                 fill=(255, 226, 120))
    # big balloon, tethered low
    bx, by = x0 + 150, y0 + 78
    draw.ellipse([bx - 52, by - 42, bx + 52, by + 42], fill=(214, 64, 48))
    draw.ellipse([bx - 52, by - 42, bx - 8, by + 42], fill=(240, 120, 80))
    draw.line([(bx - 52, by), (bx + 52, by)], fill=(160, 40, 30), width=2)
    draw.line([(bx - 30, by + 40), (bx - 18, by + 58)], fill=(220, 220, 220),
              width=2)
    draw.line([(bx + 30, by + 40), (bx + 18, by + 58)], fill=(220, 220, 220),
              width=2)
    draw.rectangle([bx - 18, by + 58, bx + 18, by + 72], fill=(120, 80, 40))
    draw.rectangle([x0, y1 - 12, x1, y1], fill=(20, 26, 40))
    # small plane crossing
    px, py = x0 + 262, y0 + 132
    draw.polygon([(px, py), (px + 34, py - 6), (px + 34, py + 2), (px, py + 6)],
                 fill=(230, 230, 230))


def art_batumi(draw, box):
    """Batumi night match: floodlit stands, pitch, spray haze, score bar."""
    x0, y0, x1, y1 = box
    ART.append(box)
    vgrad(draw, box, NAVY_A, (28, 48, 78))
    for tx in (x0 + 26, x0 + (x1 - x0) // 2, x1 - 26):
        draw.line([(tx, y0 + 8), (tx, y0 + 30)], fill=(200, 200, 200), width=3)
        draw.ellipse([tx - 16, y0 + 2, tx + 16, y0 + 22], fill=(255, 240, 180))
    draw.rectangle([x0, y0 + 34, x1, y0 + 96], fill=(30, 42, 66))
    for r in range(3):
        for c in range(22):
            cx = x0 + 10 + c * ((x1 - x0 - 20) / 21)
            cy = y0 + 44 + r * 16
            col = (200, 60, 50) if (r + c) % 7 == 0 else (
                (240, 230, 210) if (r * 3 + c) % 4 else (90, 110, 140))
            draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=col)
    # pitch
    draw.rectangle([x0, y0 + 100, x1, y1 - 8], fill=(28, 110, 52))
    draw.line([(x0, y0 + 100), (x1, y0 + 100)], fill=(230, 230, 230), width=2)
    draw.ellipse([x0 + (x1 - x0) // 2 - 26, y0 + 108, x0 + (x1 - x0) // 2 + 26,
                  y0 + 138], outline=(230, 230, 230), width=2)
    # pepper-spray haze drifting over the stands
    for hx, hy, hr in [(70, 78, 30), (120, 66, 38), (180, 80, 28)]:
        draw.ellipse([x0 + hx - hr, y0 + hy - hr // 2, x0 + hx + hr,
                      y0 + hy + hr // 2], fill=(214, 222, 228))
    for px, py in [(150, 122), (190, 130), (230, 120)]:
        draw.ellipse([x0 + px - 4, y0 + py - 4, x0 + px + 4, y0 + py + 4],
                     fill=(240, 240, 240))


# ---------------------------------------------------------------- art: minis
def art_football(draw, box):
    x0, y0, x1, y1 = box
    ART.append(box)
    draw.rectangle(box, fill=(24, 96, 48))
    for i in range(6):
        lx = x0 + (i + 1) * (x1 - x0) / 7
        draw.line([(lx, y0), (lx, y1)], fill=(220, 230, 220), width=1)
    draw.ellipse([x0 + (x1 - x0) // 2 - 26, y0 + (y1 - y0) // 2 - 12,
                  x0 + (x1 - x0) // 2 + 26, y0 + (y1 - y0) // 2 + 12],
                 fill=(122, 72, 32))
    draw.line([(x0 + (x1 - x0) // 2 - 14, y0 + (y1 - y0) // 2),
               (x0 + (x1 - x0) // 2 + 14, y0 + (y1 - y0) // 2)],
              fill=(255, 255, 255), width=2)
    draw.text((x0 + 6, y0 + 4), "39–35", font=font("sans_b", 15),
              fill=(255, 255, 255))


def art_chess(draw, box):
    x0, y0, x1, y1 = box
    ART.append(box)
    draw.rectangle(box, fill=(232, 220, 196))
    sq = min(x1 - x0, y1 - y0) / 8
    ox = x0 + ((x1 - x0) - sq * 8) / 2
    oy = y0 + ((y1 - y0) - sq * 8) / 2
    for r in range(8):
        for c in range(8):
            if (r + c) % 2:
                draw.rectangle([ox + c * sq, oy + r * sq,
                                ox + (c + 1) * sq, oy + (r + 1) * sq],
                               fill=(70, 70, 78))
    for cx, cy, col in [(2, 6, (20, 20, 20)), (5, 1, (245, 245, 245)),
                        (3, 3, (20, 20, 20)), (4, 4, (245, 245, 245))]:
        draw.ellipse([ox + cx * sq + 1, oy + cy * sq + 1,
                      ox + (cx + 1) * sq - 1, oy + (cy + 1) * sq - 1],
                     fill=col, outline=(120, 100, 60), width=1)


def art_market(draw, box):
    x0, y0, x1, y1 = box
    ART.append(box)
    draw.rectangle(box, fill=(16, 28, 44))
    bars = [(0.12, 0.40, 0.62), (0.26, 0.30, 0.55), (0.40, 0.42, 0.55),
            (0.54, 0.28, 0.42), (0.68, 0.20, 0.34), (0.82, 0.12, 0.26)]
    bw = (x1 - x0) * 0.09
    for fx, top, bot in bars:
        bx = x0 + fx * (x1 - x0)
        draw.rectangle([bx, y0 + top * (y1 - y0), bx + bw,
                        y0 + bot * (y1 - y0)], fill=(40, 160, 90))
        draw.line([(bx + bw / 2, y0 + (top - 0.08) * (y1 - y0)),
                   (bx + bw / 2, y0 + (bot + 0.08) * (y1 - y0))],
                  fill=(40, 160, 90), width=2)
    draw.line([(x0 + 8, y0 + (y1 - y0) * 0.62),
               (x1 - 8, y0 + (y1 - y0) * 0.18)], fill=(255, 210, 60), width=3)
    draw.polygon([(x1 - 8, y0 + (y1 - y0) * 0.18), (x1 - 20, y0 + (y1 - y0) * 0.18),
                  (x1 - 8, y0 + (y1 - y0) * 0.30)], fill=(255, 210, 60))


def art_balloon(draw, box):
    x0, y0, x1, y1 = box
    ART.append(box)
    vgrad(draw, box, (52, 82, 122), (150, 180, 210))
    for cx, cy, rx, ry in [(40, 22, 34, 10), (150, 16, 44, 12), (230, 30, 30, 9)]:
        draw.ellipse([x0 + cx - rx, y0 + cy - ry, x0 + cx + rx, y0 + cy + ry],
                     fill=(225, 232, 240))
    bx, by = x0 + (x1 - x0) // 2, y0 + (y1 - y0) // 2 - 4
    draw.ellipse([bx - 34, by - 22, bx + 34, by + 22], fill=(214, 64, 48))
    draw.ellipse([bx - 34, by - 22, bx - 6, by + 22], fill=(240, 120, 80))
    draw.line([(bx - 18, by + 20), (bx - 10, by + 30)], fill=(255, 255, 255),
              width=2)
    draw.line([(bx + 18, by + 20), (bx + 10, by + 30)], fill=(255, 255, 255),
              width=2)
    draw.rectangle([bx - 10, by + 30, bx + 10, by + 36], fill=(120, 80, 40))
    draw.rectangle([x0, y1 - 8, x1, y1], fill=(30, 60, 40))


MINI_ART = {"football": art_football, "chess": art_chess,
            "market": art_market, "balloon": art_balloon}
HERO_ART = {"europe": art_europe, "storm": art_storm, "batumi": art_batumi}


# ---------------------------------------------------------------- map
CONTINENTS = [
    # North America
    [(0.03, 0.10), (0.10, 0.04), (0.20, 0.05), (0.26, 0.12), (0.24, 0.20),
     (0.27, 0.28), (0.20, 0.34), (0.14, 0.30), (0.10, 0.22), (0.04, 0.18)],
    # South America
    [(0.22, 0.44), (0.28, 0.42), (0.33, 0.50), (0.30, 0.64), (0.25, 0.72),
     (0.22, 0.58)],
    # Europe
    [(0.46, 0.10), (0.52, 0.06), (0.58, 0.10), (0.57, 0.18), (0.50, 0.20),
     (0.45, 0.16)],
    # Africa
    [(0.46, 0.30), (0.53, 0.26), (0.60, 0.30), (0.60, 0.44), (0.54, 0.56),
     (0.49, 0.48), (0.45, 0.38)],
    # Asia
    [(0.60, 0.06), (0.72, 0.04), (0.86, 0.08), (0.94, 0.14), (0.90, 0.26),
     (0.82, 0.34), (0.74, 0.30), (0.68, 0.36), (0.62, 0.28), (0.58, 0.16)],
    # Australia
    [(0.82, 0.62), (0.90, 0.60), (0.94, 0.66), (0.90, 0.74), (0.82, 0.72)],
    # New Zealand
    [(0.925, 0.72), (0.945, 0.74), (0.94, 0.86), (0.925, 0.84)],
]


def draw_map(draw, box, pins):
    x0, y0, x1, y1 = box
    draw.rectangle(box, fill=(222, 232, 238), outline=RULE, width=1)
    w, h = x1 - x0, y1 - y0
    for poly in CONTINENTS:
        pts = [(x0 + px * w, y0 + py * h) for px, py in poly]
        draw.polygon(pts, fill=(196, 190, 168), outline=(120, 114, 96))
    for pin in pins:
        px, py = x0 + pin["x"] * w, y0 + pin["y"] * h
        r = 8
        draw.ellipse([px - r, py - r, px + r, py + r], fill=RED,
                     outline=(255, 255, 255), width=1)
        put_text(draw, px, py - 6, str(pin["n"]), "sans_b", 9,
                 fill=(255, 255, 255), anchor="mm")
        dy = pin.get("dy", 0)
        if pin.get("side", "r") == "l":
            lx = px - 11
            anch = "ra"
        else:
            lx = px + 11
            anch = "la"
        put_text(draw, lx, py - 5 + dy, pin["city"], "sans", 8, fill=INK,
                 anchor=anch)


# ---------------------------------------------------------------- assembly
def render(data):
    img = Image.new("RGB", (W, W), PAPER)
    draw = ImageDraw.Draw(img)
    xL, xR = MARGIN, W - MARGIN
    inner = xR - xL

    # kicker
    y0, y1 = YS["kicker"]
    draw.rectangle([0, y0, W, y1], fill=INK)
    put_text(draw, W // 2, y0 + 3, data["kicker"], "mono_b", 10,
             fill=(255, 255, 255), anchor="ma")

    # masthead
    y0, y1 = YS["masthead"]
    put_text(draw, W // 2, y0 + 2, data["masthead"], "mast", 46,
             fill=INK, anchor="ma")
    put_text(draw, W // 2, y0 + 58, data["dateline"], "serif_b", 15,
             fill=RED, anchor="ma")
    rule(draw, xL, xR, y1 - 2, w=2)

    # region strip
    y0, y1 = YS["regions"]
    parts = ["%s %d" % (r["name"], r["n"]) for r in data["regions"]
             if r["n"] > 0]
    put_text(draw, xL, y0 + 3, "  ·  ".join(parts), "sans_b", 9, fill=INK)
    put_text(draw, xR, y0 + 3, "NO VERIFIED AFRICA / LATIN AM. STORY",
             "sans_b", 9, fill=RED, anchor="ra")

    # heroes: 3 columns, art 170 + text
    y0, y1 = YS["heroes"]
    col_w = (inner - 2 * GUTTER) // 3
    art_h = 170
    for i, hero in enumerate(data["heroes"]):
        cx0 = xL + i * (col_w + GUTTER)
        cx1 = cx0 + col_w
        HERO_ART[hero["art"]](draw, (cx0, y0, cx1, y0 + art_h))
        by = y0 + art_h
        # red banner headline bar inside art bottom? banner below art:
        tag_bar(draw, cx0, by + 4, col_w, hero["section"] + "  ·  " +
                hero["status"])
        ty = by + 22
        hl = fit_lines(draw, hero["headline"], "serif_b", 17, col_w, 2)
        put_para(draw, cx0, ty, hl, "serif_b", 17, 20)
        ty += len(hl) * 20 + 3
        dk = fit_lines(draw, hero["deck"], "serif", 11, col_w, 3)
        put_para(draw, cx0, ty, dk, "serif", 11, 14)
        ty += len(dk) * 14 + 3
        put_text(draw, cx0, ty, "Source: " + hero["source"], "sans", 9,
                 fill=FAINT)
        put_text(draw, cx1, ty, hero["banner"], "mono_b", 9, fill=RED,
                 anchor="ra")

    # minis: 4 columns, art 74 + text
    y0, y1 = YS["minis"]
    mcol = (inner - 3 * GUTTER) // 4
    mart = 74
    for i, mini in enumerate(data["minis"]):
        cx0 = xL + i * (mcol + GUTTER)
        cx1 = cx0 + mcol
        MINI_ART[mini["art"]](draw, (cx0, y0, cx1, y0 + mart))
        ty = y0 + mart + 4
        put_text(draw, cx0, ty, mini["tag"] + "  ·  " + mini["status"],
                 "sans_b", 8, fill=RED)
        ty += 12
        hl = fit_lines(draw, mini["headline"], "serif_b", 12, mcol, 2)
        put_para(draw, cx0, ty, hl, "serif_b", 12, 14)
        ty += len(hl) * 14 + 2
        dk = fit_lines(draw, mini["deck"], "serif", 10, mcol, 3)
        put_para(draw, cx0, ty, dk, "serif", 10, 12)
        ty += len(dk) * 12 + 2
        put_text(draw, cx0, ty, "Source: " + mini["source"], "sans", 8,
                 fill=FAINT)

    # also-on: header + 2 columns x 7 briefs
    y0, y1 = YS["alsoon"]
    rule(draw, xL, xR, y0, w=2)
    put_text(draw, xL, y0 + 3, "ALSO ON — FRIDAY 27 NOVEMBER",
             "sans_b", 11, fill=INK)
    put_text(draw, xR, y0 + 3, "14 MORE STORIES  ·  NUMBERED 8–21",
             "sans_b", 9, fill=RED, anchor="ra")
    bcol = (inner - GUTTER) // 2
    row_h = 19
    for j, b in enumerate(data["briefs"]):
        col = j // 7
        row = j % 7
        bx0 = xL + col * (bcol + GUTTER)
        by = y0 + 20 + row * row_h
        put_text(draw, bx0, by, "%2d." % b["n"], "mono_b", 10, fill=RED)
        tag = b["tag"] + ": "
        put_text(draw, bx0 + 24, by, tag, "sans_b", 10, fill=INK)
        tw = text_w(draw, tag, "sans_b", 10)
        rest_w = bcol - 24 - tw - 150
        hl = fit_lines(draw, b["headline"], "serif", 10, rest_w, 1)
        put_text(draw, bx0 + 24 + tw + 3, by, hl[0], "serif", 10, fill=INK)
        put_text(draw, bx0 + bcol, by, b["status"] + " · " + b["source"],
                 "sans", 8, fill=FAINT, anchor="ra")

    # map row: map left + numbers box right
    y0, y1 = YS["maprow"]
    map_w = 620
    draw_map(draw, (xL, y0 + 16, xL + map_w, y1), data["map_pins"])
    put_text(draw, xL, y0 + 2, "WHERE IT HAPPENED", "sans_b", 11, fill=INK)
    nx0 = xL + map_w + GUTTER
    put_text(draw, nx0, y0 + 2, "THE DAY IN NUMBERS", "sans_b", 11, fill=INK)
    draw.rectangle([nx0, y0 + 16, xR, y1], outline=RULE, width=1)
    nrow = (y1 - (y0 + 16)) // len(data["numbers"])
    for k, num in enumerate(data["numbers"]):
        ny = y0 + 16 + k * nrow
        put_text(draw, nx0 + 8, ny + 3, num["v"], "serif_b", 14, fill=RED)
        vw = text_w(draw, num["v"], "serif_b", 14)
        lab = fit_lines(draw, num["l"], "sans", 9, xR - nx0 - vw - 22, 1)
        put_text(draw, nx0 + 16 + vw, ny + 6, lab[0], "sans", 9, fill=INK)
        if k:
            rule(draw, nx0, xR, ny, w=1)

    # timeline
    y0, y1 = YS["timeline"]
    rule(draw, xL, xR, y0, w=1)
    put_text(draw, xL, y0 + 4, "FRIDAY, IN LOCAL TIME:", "sans_b", 10,
             fill=RED)
    tx = xL + 168
    for item in data["timeline"]:
        s = "%s %s" % (item["t"], item["x"])
        put_text(draw, tx, y0 + 4, s, "sans", 9, fill=INK)
        tx += text_w(draw, s, "sans", 9) + 16

    # date check
    y0, y1 = YS["datecheck"]
    draw.rectangle([xL, y0 + 2, xR, y1 - 2], outline=RED, width=1)
    put_text(draw, xL + 6, y0 + 6, "DATE CHECK — NOT FRIDAY, SO NOT HEADLINES",
             "sans_b", 10, fill=RED)
    put_text(draw, xR - 6, y0 + 6, data["legend"], "sans", 8, fill=FAINT,
             anchor="ra")
    half = (inner - 12) // 2
    put_text(draw, xL + 6, y0 + 22, "LEFT OUT (26 NOV OR EARLIER):",
             "sans_b", 9, fill=INK)
    # left column items, two per line pair
    ly = y0 + 34
    for k in range(0, len(data["datecheck_leftout"]), 2):
        pair = data["datecheck_leftout"][k:k + 2]
        put_text(draw, xL + 6, ly, " · ".join(pair), "sans", 8, fill=INK)
        ly += 11
    put_text(draw, xL + 6 + half + 6, y0 + 22, "NOT YET (RESULTS DUE LATER):",
             "sans_b", 9, fill=INK)
    ry = y0 + 34
    for k in range(0, len(data["datecheck_notyet"]), 2):
        pair = data["datecheck_notyet"][k:k + 2]
        put_text(draw, xL + 6 + half + 6, ry, " · ".join(pair), "sans", 8,
                 fill=INK)
        ry += 11

    # ticker
    y0, y1 = YS["ticker"]
    draw.rectangle([0, y0, W, y1], fill=INK)
    tk = fit_lines(draw, data["ticker"], "mono", 10, inner, 1)
    put_text(draw, xL, y0 + 5, tk[0], "mono", 10, fill=(255, 255, 255))

    # footer
    y0, y1 = YS["footer"]
    fl = fit_lines(draw, data["footer"], "sans", 8, inner, 2)
    put_para(draw, xL, y0 + 4, fl, "sans", 8, 11, fill=FAINT)

    return img


def main():
    with open(os.path.join(HERE, "stories.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    img = render(data)
    assert img.size == (1024, 1024)
    out = os.path.join(HERE, "entry.png")
    img.save(out, optimize=True)
    if os.environ.get("DRAW_LOG") == "1":
        with open(os.path.join(HERE, "boxes.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({"text": BOXES, "art": ART}, fh)
    print("wrote", out, img.size)


if __name__ == "__main__":
    main()
