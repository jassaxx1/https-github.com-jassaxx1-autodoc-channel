"""Illustrated cartoon backgrounds (flat colours + ink outlines), drawn once per scene.

`draw(ctx, name, w, h, floor_y, u)` paints the set and returns anchors, e.g. {"bed": (x, y, width)}.
"""
from __future__ import annotations

import math
import random

import cairo

from .cartoon import INK, WHITE, col, ink_fill, line, oval, rrect

SETS = ("bedroom", "bedroom_night", "kitchen", "street", "clinic", "gym", "office", "park", "living_room",
        "bathroom", "restaurant", "christmas_dinner", "christmas_living")
ALIASES = {"bed": "bedroom", "night": "bedroom_night", "home": "living_room", "house": "living_room",
           "hospital": "clinic", "doctor": "clinic", "doctors office": "clinic", "lab": "clinic", "outside": "street",
           "city": "street", "road": "street", "garden": "park", "outdoors": "park", "work": "office",
           "school": "office", "classroom": "office", "toilet": "bathroom", "cafe": "restaurant",
           "diner": "restaurant", "dining room": "christmas_dinner", "christmas": "christmas_living",
           "holiday dinner": "christmas_dinner", "christmas dinner": "christmas_dinner", "christmas living room": "christmas_living", "fitness": "gym", "couch": "living_room", "sofa": "living_room"}


def normalise(name) -> str:
    n = str(name or "").strip().lower().replace("-", "_")
    n = ALIASES.get(n.replace("_", " "), n)
    return n if n in SETS else ""


def _wall(ctx, w, floor_y, c, lw):
    ctx.rectangle(0, 0, w, floor_y)
    col(ctx, c)
    ctx.fill()


def _floor(ctx, w, h, floor_y, c, lw, boards=True):
    ctx.rectangle(0, floor_y, w, h - floor_y)
    col(ctx, c)
    ctx.fill()
    line(ctx, [(0, floor_y), (w, floor_y)], INK, lw)
    if boards:
        for k in range(1, 6):
            y = floor_y + (h - floor_y) * (k / 6) ** 1.4
            line(ctx, [(0, y), (w, y)], tuple(x * 0.9 for x in c), lw * 0.4)


def _frame(ctx, x, y, fw, fh, lw, kind="guitar"):
    rrect(ctx, x, y, fw, fh, 3)
    ink_fill(ctx, (0.6, 0.35, 0.18), lw)
    rrect(ctx, x + fw * 0.1, y + fh * 0.1, fw * 0.8, fh * 0.8, 2)
    ink_fill(ctx, (0.93, 0.93, 0.9), lw * 0.6)
    if kind == "mountain":
        ctx.move_to(x + fw * 0.15, y + fh * 0.85)
        ctx.line_to(x + fw * 0.42, y + fh * 0.35)
        ctx.line_to(x + fw * 0.6, y + fh * 0.6)
        ctx.line_to(x + fw * 0.72, y + fh * 0.45)
        ctx.line_to(x + fw * 0.88, y + fh * 0.85)
        ctx.close_path()
        ink_fill(ctx, (0.45, 0.65, 0.5), lw * 0.5)
        ctx.arc(x + fw * 0.75, y + fh * 0.28, fw * 0.07, 0, 2 * math.pi)
        ink_fill(ctx, (1.0, 0.8, 0.3), lw * 0.4)
    else:
        oval(ctx, x + fw * 0.4, y + fh * 0.6, fw * 0.14, fh * 0.13)
        ink_fill(ctx, (0.75, 0.45, 0.2), lw * 0.5)
        line(ctx, [(x + fw * 0.45, y + fh * 0.55), (x + fw * 0.75, y + fh * 0.25)], (0.45, 0.25, 0.1), lw)


def _window(ctx, x, y, ww, wh, lw, night=False):
    rrect(ctx, x, y, ww, wh, 4)
    ink_fill(ctx, (0.15, 0.2, 0.42) if night else (0.65, 0.85, 0.98), lw)
    if night:
        ctx.arc(x + ww * 0.7, y + wh * 0.3, ww * 0.12, 0, 2 * math.pi)
        col(ctx, (0.98, 0.95, 0.8))
        ctx.fill()
    else:
        oval(ctx, x + ww * 0.35, y + wh * 0.35, ww * 0.2, wh * 0.07)
        col(ctx, WHITE)
        ctx.fill()
    line(ctx, [(x + ww / 2, y), (x + ww / 2, y + wh)], INK, lw)
    line(ctx, [(x, y + wh / 2), (x + ww, y + wh / 2)], INK, lw)
    rrect(ctx, x - ww * 0.06, y + wh, ww * 1.12, wh * 0.07, 2)
    ink_fill(ctx, (0.95, 0.95, 0.95), lw)


def _plant(ctx, x, floor_y, s, lw):
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.4
        oval(ctx, x + math.cos(a) * s * 0.35, floor_y - s * 0.75 + math.sin(a) * s * 0.35, s * 0.12, s * 0.28)
        ink_fill(ctx, (0.35, 0.7, 0.35), lw * 0.7)
    ctx.move_to(x - s * 0.22, floor_y - s * 0.5)
    ctx.line_to(x + s * 0.22, floor_y - s * 0.5)
    ctx.line_to(x + s * 0.16, floor_y)
    ctx.line_to(x - s * 0.16, floor_y)
    ctx.close_path()
    ink_fill(ctx, (0.8, 0.45, 0.3), lw)


def _bed(ctx, x, floor_y, bw, lw, sheet=(0.35, 0.5, 0.75)):
    """Side-on bed; returns the pillow anchor."""
    hb = bw * 0.42
    rrect(ctx, x, floor_y - hb, bw * 0.08, hb, 4)               # headboard post
    ink_fill(ctx, (0.65, 0.38, 0.18), lw)
    ctx.arc(x + bw * 0.04, floor_y - hb - bw * 0.03, bw * 0.035, 0, 2 * math.pi)
    ink_fill(ctx, (0.75, 0.45, 0.22), lw)
    rrect(ctx, x + bw * 0.92, floor_y - hb * 0.6, bw * 0.08, hb * 0.6, 4)   # foot post
    ink_fill(ctx, (0.65, 0.38, 0.18), lw)
    rrect(ctx, x + bw * 0.06, floor_y - hb * 0.42, bw * 0.88, hb * 0.18, 4)  # mattress
    ink_fill(ctx, sheet, lw)
    rrect(ctx, x + bw * 0.06, floor_y - hb * 0.25, bw * 0.88, hb * 0.1, 3)   # frame
    ink_fill(ctx, (0.65, 0.38, 0.18), lw)
    for lx in (x + bw * 0.1, x + bw * 0.86):
        rrect(ctx, lx, floor_y - hb * 0.15, bw * 0.04, hb * 0.15, 2)
        ink_fill(ctx, (0.55, 0.3, 0.15), lw * 0.7)
    rrect(ctx, x + bw * 0.08, floor_y - hb * 0.55, bw * 0.22, hb * 0.15, hb * 0.07)   # pillow
    ink_fill(ctx, (0.75, 0.88, 0.88), lw)
    return (x + bw * 0.2, floor_y - hb * 0.5, bw)


def _nightstand(ctx, x, floor_y, s, lw, lamp=True, night=False):
    rrect(ctx, x, floor_y - s * 0.6, s, s * 0.6, 4)
    ink_fill(ctx, (0.92, 0.72, 0.3), lw)
    rrect(ctx, x + s * 0.1, floor_y - s * 0.5, s * 0.8, s * 0.2, 3)
    ink_fill(ctx, WHITE, lw * 0.7)
    rrect(ctx, x + s * 0.1, floor_y - s * 0.26, s * 0.8, s * 0.2, 3)
    ink_fill(ctx, WHITE, lw * 0.7)
    if lamp:
        line(ctx, [(x + s * 0.5, floor_y - s * 0.6), (x + s * 0.5, floor_y - s * 0.95)], INK, lw)
        ctx.move_to(x + s * 0.3, floor_y - s * 0.95)
        ctx.line_to(x + s * 0.7, floor_y - s * 0.95)
        ctx.line_to(x + s * 0.6, floor_y - s * 1.2)
        ctx.line_to(x + s * 0.4, floor_y - s * 1.2)
        ctx.close_path()
        ink_fill(ctx, (1.0, 0.9, 0.6), lw)
        if night:
            g = cairo.RadialGradient(x + s * 0.5, floor_y - s, 0, x + s * 0.5, floor_y - s, s * 2.5)
            g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.35)
            g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0)
            ctx.set_source(g)
            ctx.arc(x + s * 0.5, floor_y - s, s * 2.5, 0, 2 * math.pi)
            ctx.fill()


def _cloud(ctx, x, y, s):
    for dx, dy, r in ((0, 0, 0.5), (0.45, 0.1, 0.4), (-0.45, 0.1, 0.4), (0.2, -0.25, 0.4)):
        ctx.arc(x + dx * s, y + dy * s, r * s, 0, 2 * math.pi)
        ctx.new_sub_path()
    col(ctx, WHITE, 0.95)
    ctx.fill()


def _tree(ctx, x, ground, s, lw):
    rrect(ctx, x - s * 0.08, ground - s * 0.9, s * 0.16, s * 0.9, 4)
    ink_fill(ctx, (0.55, 0.35, 0.2), lw)
    for dx, dy, r in ((0, -1.15, 0.45), (-0.3, -0.95, 0.35), (0.3, -0.95, 0.35)):
        ctx.arc(x + dx * s, ground + dy * s, r * s, 0, 2 * math.pi)
        ink_fill(ctx, (0.35, 0.65, 0.3), lw)


LIGHT_COLORS = [(1.0, 0.3, 0.3), (1.0, 0.85, 0.25), (0.35, 0.75, 1.0), (0.45, 0.95, 0.45), (1.0, 0.55, 0.9)]


def _xmas_tree(ctx, x, floor_y, s, lw):
    """Christmas tree; returns the light positions for the per-frame twinkle."""
    rrect(ctx, x - s * 0.06, floor_y - s * 0.16, s * 0.12, s * 0.16, 3)
    ink_fill(ctx, (0.5, 0.3, 0.15), lw)
    lights = []
    for k, (y0, wid) in enumerate(((0.16, 0.5), (0.42, 0.4), (0.64, 0.3))):
        top = floor_y - s * (y0 + 0.36)
        ctx.move_to(x, top)
        ctx.line_to(x + s * wid, floor_y - s * y0)
        ctx.line_to(x - s * wid, floor_y - s * y0)
        ctx.close_path()
        ink_fill(ctx, (0.18, 0.55, 0.3), lw)
        for j in range(4 - k):
            f = (j + 0.5) / (4 - k)
            lights.append((x - s * wid * 0.8 + f * s * wid * 1.6, floor_y - s * (y0 + 0.05) - (j % 2) * s * 0.06))
    from .cartoon import star
    star(ctx, x, floor_y - s * 1.02, s * 0.09)
    from .cartoon import prop
    for k, gx in enumerate((-0.45, -0.2, 0.3)):   # presents
        ctx.save()
        ctx.translate(x + gx * s, floor_y - s * 0.07)
        prop(ctx, "gift", s * (0.3 if k != 1 else 0.24))
        ctx.restore()
    return lights


def _garland(ctx, w, y, lw, u):
    ctx.move_to(0, y)
    x = 0.0
    while x < w:
        ctx.curve_to(x + 60 * u, y + 40 * u, x + 120 * u, y + 40 * u, x + 180 * u, y)
        x += 180 * u
    col(ctx, (0.15, 0.5, 0.28))
    ctx.set_line_width(14 * u)
    ctx.stroke()
    pts = []
    x = 90 * u
    while x < w:
        pts.append((x, y + 30 * u))
        x += 90 * u
    return pts


def overlay(ctx, anchors, t, u):
    """Per-frame life in a set: twinkling lights, falling snow."""
    if "window" in anchors:
        x, y, ww, wh = anchors["window"]
        ctx.save()
        ctx.rectangle(x, y, ww, wh)
        ctx.clip()
        rng = random.Random(7)
        for k in range(40):
            fx, sp, sz = rng.random(), 0.04 + rng.random() * 0.06, 1.5 + rng.random() * 3
            px = x + (fx * ww + math.sin(t * 1.3 + k) * 10 * u) % ww
            py = y + ((rng.random() + t * sp) % 1.0) * wh
            ctx.arc(px, py, sz * u, 0, 2 * math.pi)
            col(ctx, WHITE, 0.9)
            ctx.fill()
        ctx.restore()
        line(ctx, [(x + ww / 2, y), (x + ww / 2, y + wh)], INK, 4.2 * u)
        line(ctx, [(x, y + wh / 2), (x + ww, y + wh / 2)], INK, 4.2 * u)
    for k, (lx, ly) in enumerate(anchors.get("lights", [])):
        c = LIGHT_COLORS[k % len(LIGHT_COLORS)]
        on = 0.55 + 0.45 * math.sin(t * 3 + k * 1.7)
        g = cairo.RadialGradient(lx, ly, 0, lx, ly, 22 * u)
        g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.55 * on)
        g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
        ctx.set_source(g)
        ctx.arc(lx, ly, 22 * u, 0, 2 * math.pi)
        ctx.fill()
        ctx.arc(lx, ly, 6 * u, 0, 2 * math.pi)
        ink_fill(ctx, tuple(0.5 + 0.5 * v * on for v in c), 1.5 * u)


def foreground(ctx, name, anchors, w, h, floor_y, u, t):
    """Things in front of the characters (the dinner table)."""
    if "table" not in anchors or name != "christmas_dinner":
        return
    from .cartoon import prop
    lw = max(2.0, 4.2 * u)
    ty = anchors["table"][1]
    ctx.rectangle(-lw, ty, w + 2 * lw, h * 0.05)
    ink_fill(ctx, (0.92, 0.92, 0.88), lw)
    ctx.rectangle(-lw, ty + h * 0.05, w + 2 * lw, floor_y - ty + (h - floor_y) * 0.3)
    ink_fill(ctx, (0.85, 0.2, 0.25), lw)
    for k in range(int(w / (60 * u)) + 1):   # tablecloth scallops
        ctx.arc(k * 60 * u + 30 * u, ty + h * 0.05, 30 * u, 0, math.pi)
        ink_fill(ctx, (0.92, 0.92, 0.88), lw * 0.6)
    s = min(w, h) * 0.24
    ctx.save()
    ctx.translate(w * 0.5, ty - s * 0.26)
    prop(ctx, "turkey", s, t)
    ctx.restore()
    for px, nm in ((0.16, "plate"), (0.84, "pie")):
        ctx.save()
        ctx.translate(w * px, ty - s * 0.06)
        prop(ctx, nm, s * 0.6, t)
        ctx.restore()
    for cx in (w * 0.32, w * 0.68):   # candles
        rrect(ctx, cx - 7 * u, ty - 60 * u, 14 * u, 60 * u, 3)
        ink_fill(ctx, WHITE, lw * 0.7)
        fl = 1 + 0.15 * math.sin(t * 11 + cx)
        oval(ctx, cx, ty - 72 * u, 7 * u * fl, 13 * u * fl)
        ink_fill(ctx, (1.0, 0.75, 0.2), lw * 0.5)


def draw(ctx, name, w, h, floor_y, u, seed=0):
    lw = max(2.0, 4.2 * u)
    rng = random.Random(seed)
    anchors = {}
    vertical = h > w
    name = normalise(name) or "living_room"
    if name in ("bedroom", "bedroom_night"):
        night = name == "bedroom_night"
        _wall(ctx, w, floor_y, (0.17, 0.2, 0.32) if night else (0.87, 0.75, 0.6), lw)
        _floor(ctx, w, h, floor_y, (0.25, 0.22, 0.25) if night else (0.8, 0.65, 0.5), lw)
        _window(ctx, w * (0.62 if not vertical else 0.58), floor_y * 0.18, w * (0.2 if not vertical else 0.34),
                floor_y * 0.3, lw, night)
        _frame(ctx, w * 0.12, floor_y * 0.2, w * (0.14 if not vertical else 0.26), floor_y * 0.2, lw)
        bw = w * (0.5 if not vertical else 0.86)
        bx = w * (0.08 if not vertical else 0.1)
        _nightstand(ctx, bx - w * 0.07 if not vertical else w * 0.0 - w * 0.08, floor_y, w * (0.1 if not vertical else 0.17),
                    lw, night=night)
        anchors["bed"] = _bed(ctx, bx, floor_y, bw, lw)
        if night:
            ctx.rectangle(0, 0, w, h)
            col(ctx, (0.05, 0.05, 0.2), 0.25)
            ctx.fill()
    elif name == "kitchen":
        _wall(ctx, w, floor_y, (0.93, 0.9, 0.82), lw)
        step = 40 * u   # tiles behind the counter
        y = floor_y * 0.45
        while y < floor_y * 0.72:
            line(ctx, [(0, y), (w, y)], (0.82, 0.8, 0.72), lw * 0.4)
            y += step
        _window(ctx, w * 0.35, floor_y * 0.12, w * (0.22 if not vertical else 0.3), floor_y * 0.26, lw)
        ctop = floor_y * 0.72
        rrect(ctx, -lw, ctop, w + 2 * lw, floor_y - ctop, 2)
        ink_fill(ctx, (0.55, 0.72, 0.75), lw)
        rrect(ctx, -lw, ctop - 16 * u, w + 2 * lw, 18 * u, 3)
        ink_fill(ctx, (0.95, 0.95, 0.95), lw)
        x = w * 0.04
        while x < w - 60 * u:
            rrect(ctx, x, ctop + 14 * u, w * 0.16, floor_y - ctop - 26 * u, 4)
            ink_fill(ctx, (0.6, 0.78, 0.8), lw * 0.7)
            x += w * 0.2
        fx = w * (0.78 if not vertical else 0.72)   # fridge
        rrect(ctx, fx, floor_y * 0.15, w * (0.16 if not vertical else 0.25), floor_y * 0.85, 8)
        ink_fill(ctx, (0.93, 0.95, 0.97), lw)
        line(ctx, [(fx, floor_y * 0.45), (fx + w * (0.16 if not vertical else 0.25), floor_y * 0.45)], INK, lw)
        line(ctx, [(fx + 12 * u, floor_y * 0.3), (fx + 12 * u, floor_y * 0.4)], INK, lw * 1.3)
        _floor(ctx, w, h, floor_y, (0.75, 0.72, 0.68), lw)
        anchors["counter"] = (w * 0.2, ctop - 16 * u)
    elif name == "street":
        g = cairo.LinearGradient(0, 0, 0, floor_y)
        g.add_color_stop_rgb(0, 0.55, 0.78, 0.95)
        g.add_color_stop_rgb(1, 0.82, 0.92, 0.98)
        ctx.set_source(g)
        ctx.rectangle(0, 0, w, floor_y)
        ctx.fill()
        for k in range(3):
            _cloud(ctx, rng.uniform(0.1, 0.9) * w, rng.uniform(0.06, 0.25) * floor_y, 50 * u)
        x = -20 * u
        while x < w:
            bw = rng.uniform(0.18, 0.3) * w
            bh = rng.uniform(0.35, 0.65) * floor_y
            c = rng.choice([(0.85, 0.75, 0.65), (0.75, 0.6, 0.55), (0.7, 0.75, 0.82), (0.9, 0.85, 0.7)])
            rrect(ctx, x, floor_y - bh, bw, bh, 3)
            ink_fill(ctx, c, lw)
            for wy in range(int(bh // (60 * u)) - 1):
                for wx in range(max(1, int(bw // (55 * u)) - 1)):
                    rrect(ctx, x + 18 * u + wx * 55 * u, floor_y - bh + 20 * u + wy * 60 * u, 28 * u, 32 * u, 2)
                    ink_fill(ctx, (0.65, 0.82, 0.95), lw * 0.5)
            x += bw + 8 * u
        sw = (h - floor_y) * 0.35   # sidewalk then road
        ctx.rectangle(0, floor_y, w, sw)
        col(ctx, (0.82, 0.82, 0.8))
        ctx.fill()
        line(ctx, [(0, floor_y), (w, floor_y)], INK, lw)
        ctx.rectangle(0, floor_y + sw, w, h - floor_y - sw)
        col(ctx, (0.42, 0.43, 0.46))
        ctx.fill()
        line(ctx, [(0, floor_y + sw), (w, floor_y + sw)], INK, lw)
        y = floor_y + sw + (h - floor_y - sw) * 0.5
        x = 0
        while x < w:
            line(ctx, [(x, y), (x + 60 * u, y)], WHITE, lw * 1.5)
            x += 120 * u
    elif name == "clinic":
        _wall(ctx, w, floor_y, (0.82, 0.92, 0.95), lw)
        line(ctx, [(0, floor_y * 0.62), (w, floor_y * 0.62)], (0.6, 0.78, 0.85), lw * 1.5)
        cx = w * (0.12 if not vertical else 0.08)   # eye chart
        rrect(ctx, cx, floor_y * 0.12, w * (0.12 if not vertical else 0.22), floor_y * 0.35, 4)
        ink_fill(ctx, WHITE, lw)
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for k, (txt, fs) in enumerate((("E", 0.09), ("F P", 0.06), ("T O Z", 0.04), ("L P E D", 0.03))):
            ctx.set_font_size(floor_y * fs)
            ext = ctx.text_extents(txt)
            ctx.move_to(cx + w * (0.06 if not vertical else 0.11) - ext.width / 2, floor_y * (0.22 + k * 0.07))
            col(ctx, INK)
            ctx.show_text(txt)
        crx = w * (0.82 if not vertical else 0.78)   # red cross sign
        rrect(ctx, crx, floor_y * 0.12, w * 0.1, w * 0.1, 6)
        ink_fill(ctx, WHITE, lw)
        s = w * 0.1
        ctx.rectangle(crx + s * 0.38, floor_y * 0.12 + s * 0.18, s * 0.24, s * 0.64)
        ctx.rectangle(crx + s * 0.18, floor_y * 0.12 + s * 0.38, s * 0.64, s * 0.24)
        col(ctx, (0.9, 0.25, 0.3))
        ctx.fill()
        ex = w * (0.62 if not vertical else 0.55)   # exam bed
        rrect(ctx, ex, floor_y - floor_y * 0.22, w * (0.3 if not vertical else 0.45), floor_y * 0.06, 6)
        ink_fill(ctx, (0.55, 0.75, 0.85), lw)
        for lx in (ex + 10 * u, ex + w * (0.3 if not vertical else 0.45) - 22 * u):
            rrect(ctx, lx, floor_y - floor_y * 0.16, 12 * u, floor_y * 0.16, 2)
            ink_fill(ctx, (0.7, 0.7, 0.72), lw * 0.7)
        _plant(ctx, w * 0.95, floor_y, 120 * u, lw)
        _floor(ctx, w, h, floor_y, (0.85, 0.87, 0.88), lw, boards=False)
    elif name == "gym":
        _wall(ctx, w, floor_y, (0.62, 0.65, 0.7), lw)
        line(ctx, [(0, floor_y * 0.5), (w, floor_y * 0.5)], (0.95, 0.55, 0.2), lw * 3)
        rx = w * 0.06   # dumbbell rack
        rrect(ctx, rx, floor_y - floor_y * 0.3, w * (0.3 if not vertical else 0.5), floor_y * 0.05, 3)
        ink_fill(ctx, (0.3, 0.3, 0.35), lw)
        for k in range(5):
            ctx.save()
            ctx.translate(rx + (k + 0.5) * w * (0.06 if not vertical else 0.1), floor_y - floor_y * 0.33)
            from .cartoon import prop
            prop(ctx, "dumbbell", 70 * u)
            ctx.restore()
        _window(ctx, w * 0.6, floor_y * 0.1, w * (0.3 if not vertical else 0.36), floor_y * 0.25, lw)
        _floor(ctx, w, h, floor_y, (0.25, 0.27, 0.3), lw, boards=False)
        rrect(ctx, w * 0.25, floor_y + (h - floor_y) * 0.15, w * 0.5, (h - floor_y) * 0.25, 6)
        ink_fill(ctx, (0.3, 0.55, 0.85), lw)
    elif name == "office":
        _wall(ctx, w, floor_y, (0.86, 0.88, 0.9), lw)
        _window(ctx, w * 0.08, floor_y * 0.12, w * (0.3 if not vertical else 0.4), floor_y * 0.32, lw)
        _frame(ctx, w * 0.72, floor_y * 0.15, w * (0.13 if not vertical else 0.2), floor_y * 0.18, lw, "mountain")
        dx = w * (0.58 if not vertical else 0.45)   # desk with monitor
        dw = w * (0.36 if not vertical else 0.55)
        dy = floor_y - floor_y * 0.28
        rrect(ctx, dx + dw * 0.3, dy - floor_y * 0.16, dw * 0.4, floor_y * 0.13, 4)
        ink_fill(ctx, (0.2, 0.22, 0.28), lw)
        rrect(ctx, dx + dw * 0.33, dy - floor_y * 0.145, dw * 0.34, floor_y * 0.1, 2)
        col(ctx, (0.55, 0.8, 0.95))
        ctx.fill()
        line(ctx, [(dx + dw * 0.5, dy - floor_y * 0.03), (dx + dw * 0.5, dy)], INK, lw * 1.5)
        rrect(ctx, dx, dy, dw, floor_y * 0.04, 3)
        ink_fill(ctx, (0.75, 0.55, 0.35), lw)
        for lx in (dx + 8 * u, dx + dw - 22 * u):
            rrect(ctx, lx, dy + floor_y * 0.04, 14 * u, floor_y * 0.24, 2)
            ink_fill(ctx, (0.6, 0.42, 0.25), lw * 0.7)
        _plant(ctx, w * 0.05, floor_y, 110 * u, lw)
        _floor(ctx, w, h, floor_y, (0.6, 0.62, 0.68), lw, boards=False)
    elif name == "park":
        g = cairo.LinearGradient(0, 0, 0, floor_y)
        g.add_color_stop_rgb(0, 0.5, 0.78, 0.97)
        g.add_color_stop_rgb(1, 0.82, 0.93, 0.98)
        ctx.set_source(g)
        ctx.rectangle(0, 0, w, floor_y)
        ctx.fill()
        ctx.arc(w * 0.85, floor_y * 0.15, 45 * u, 0, 2 * math.pi)
        ink_fill(ctx, (1.0, 0.85, 0.3), lw)
        for k in range(3):
            _cloud(ctx, rng.uniform(0.1, 0.7) * w, rng.uniform(0.08, 0.3) * floor_y, 45 * u)
        ctx.move_to(0, floor_y * 0.75)
        ctx.curve_to(w * 0.3, floor_y * 0.6, w * 0.6, floor_y * 0.85, w, floor_y * 0.7)
        ctx.line_to(w, floor_y)
        ctx.line_to(0, floor_y)
        ctx.close_path()
        ink_fill(ctx, (0.55, 0.78, 0.45), lw)
        for tx in (0.1, 0.88) if vertical else (0.08, 0.3, 0.9):
            _tree(ctx, w * tx, floor_y + 5 * u, 190 * u, lw)
        ctx.rectangle(0, floor_y, w, h - floor_y)
        col(ctx, (0.45, 0.72, 0.38))
        ctx.fill()
        line(ctx, [(0, floor_y), (w, floor_y)], INK, lw)
        ctx.move_to(w * 0.35, floor_y)
        ctx.line_to(w * 0.65, floor_y)
        ctx.line_to(w * 0.85, h)
        ctx.line_to(w * 0.15, h)
        ctx.close_path()
        ink_fill(ctx, (0.85, 0.78, 0.62), lw)
    elif name == "bathroom":
        _wall(ctx, w, floor_y, (0.85, 0.93, 0.95), lw)
        step = 60 * u
        y = 0.0
        while y < floor_y:
            line(ctx, [(0, y), (w, y)], (0.72, 0.84, 0.88), lw * 0.4)
            y += step
        mx = w * 0.55
        rrect(ctx, mx, floor_y * 0.15, w * (0.22 if not vertical else 0.35), floor_y * 0.32, 10)
        ink_fill(ctx, (0.8, 0.92, 0.98), lw)
        line(ctx, [(mx + 20 * u, floor_y * 0.2), (mx + 60 * u, floor_y * 0.3)], WHITE, lw * 1.5)
        sx = mx + w * (0.11 if not vertical else 0.175)
        rrect(ctx, sx - w * 0.1, floor_y * 0.6, w * 0.2, floor_y * 0.07, 8)
        ink_fill(ctx, WHITE, lw)
        rrect(ctx, sx - w * 0.03, floor_y * 0.67, w * 0.06, floor_y * 0.33, 4)
        ink_fill(ctx, WHITE, lw)
        _floor(ctx, w, h, floor_y, (0.75, 0.82, 0.85), lw, boards=False)
    elif name == "restaurant":
        _wall(ctx, w, floor_y, (0.75, 0.35, 0.3), lw)
        line(ctx, [(0, floor_y * 0.55), (w, floor_y * 0.55)], (0.95, 0.85, 0.6), lw * 2)
        _frame(ctx, w * 0.1, floor_y * 0.15, w * (0.14 if not vertical else 0.25), floor_y * 0.2, lw, "mountain")
        for k, x in enumerate((0.55, 0.8) if not vertical else (0.55,)):
            ctx.arc(w * x, floor_y * 0.1, 20 * u, 0, math.pi)
            ink_fill(ctx, (1, 0.85, 0.4), lw)
            line(ctx, [(w * x, 0), (w * x, floor_y * 0.1)], INK, lw * 0.6)
        tx, tw = w * (0.55 if not vertical else 0.35), w * (0.35 if not vertical else 0.55)
        rrect(ctx, tx, floor_y - floor_y * 0.27, tw, floor_y * 0.04, 3)
        ink_fill(ctx, WHITE, lw)
        rrect(ctx, tx + tw / 2 - 8 * u, floor_y - floor_y * 0.23, 16 * u, floor_y * 0.23, 2)
        ink_fill(ctx, (0.4, 0.25, 0.15), lw * 0.7)
        _floor(ctx, w, h, floor_y, (0.55, 0.35, 0.22), lw)
        anchors["table"] = (tx + tw / 2, floor_y - floor_y * 0.27)
    elif name == "christmas_dinner":
        _wall(ctx, w, floor_y, (0.55, 0.16, 0.2), lw)
        for k in range(int(w / (70 * u)) + 1):   # wallpaper stripes
            ctx.rectangle(k * 70 * u, 0, 22 * u, floor_y)
            col(ctx, (0.6, 0.2, 0.24))
            ctx.fill()
        anchors["lights"] = _garland(ctx, w, floor_y * 0.06, lw, u)
        win = (w * (0.62 if not vertical else 0.56), floor_y * 0.16, w * (0.2 if not vertical else 0.34), floor_y * 0.3)
        _window(ctx, *win, lw, night=True)
        anchors["window"] = win
        _frame(ctx, w * 0.1, floor_y * 0.2, w * (0.13 if not vertical else 0.24), floor_y * 0.18, lw, "mountain")
        anchors["lights"] += _xmas_tree(ctx, w * (0.12 if not vertical else 0.14), floor_y,
                                        floor_y * (0.75 if not vertical else 0.55), lw)
        _floor(ctx, w, h, floor_y, (0.5, 0.32, 0.2), lw)
        anchors["table"] = (w / 2, floor_y - floor_y * (0.2 if not vertical else 0.14))
    elif name == "christmas_living":
        _wall(ctx, w, floor_y, (0.25, 0.42, 0.35), lw)
        anchors["lights"] = _garland(ctx, w, floor_y * 0.06, lw, u)
        win = (w * (0.4 if not vertical else 0.36), floor_y * 0.14, w * (0.2 if not vertical else 0.3), floor_y * 0.28)
        _window(ctx, *win, lw, night=True)
        anchors["window"] = win
        sx, sw = w * (0.3 if not vertical else 0.08), w * (0.45 if not vertical else 0.84)
        sy = floor_y - floor_y * 0.3
        rrect(ctx, sx, sy - floor_y * 0.12, sw, floor_y * 0.2, 14)
        ink_fill(ctx, (0.75, 0.3, 0.25), lw)
        rrect(ctx, sx, sy + floor_y * 0.05, sw, floor_y * 0.17, 10)
        ink_fill(ctx, (0.82, 0.36, 0.3), lw)
        for ax in (sx - 15 * u, sx + sw - 35 * u):
            rrect(ctx, ax, sy - floor_y * 0.02, 50 * u, floor_y * 0.24, 12)
            ink_fill(ctx, (0.7, 0.27, 0.22), lw)
        anchors["lights"] += _xmas_tree(ctx, w * (0.12 if not vertical else 0.86), floor_y,
                                        floor_y * (0.75 if not vertical else 0.5), lw)
        _floor(ctx, w, h, floor_y, (0.55, 0.38, 0.28), lw)
        oval(ctx, w * 0.5, floor_y + (h - floor_y) * 0.3, w * 0.35, (h - floor_y) * 0.15)
        ink_fill(ctx, (0.8, 0.75, 0.55), lw)
        anchors["sofa"] = (sx + sw / 2, sy + floor_y * 0.05, sw)
    else:   # living_room
        _wall(ctx, w, floor_y, (0.8, 0.85, 0.72), lw)
        _frame(ctx, w * 0.5, floor_y * 0.15, w * (0.18 if not vertical else 0.3), floor_y * 0.2, lw, "mountain")
        sx, sw = w * (0.08 if not vertical else 0.05), w * (0.45 if not vertical else 0.75)
        sy = floor_y - floor_y * 0.3
        rrect(ctx, sx, sy - floor_y * 0.12, sw, floor_y * 0.2, 14)   # sofa back
        ink_fill(ctx, (0.85, 0.45, 0.35), lw)
        rrect(ctx, sx, sy + floor_y * 0.05, sw, floor_y * 0.17, 10)
        ink_fill(ctx, (0.9, 0.5, 0.4), lw)
        for ax in (sx - 15 * u, sx + sw - 35 * u):
            rrect(ctx, ax, sy - floor_y * 0.02, 50 * u, floor_y * 0.24, 12)
            ink_fill(ctx, (0.8, 0.4, 0.32), lw)
        lx = w * 0.9   # floor lamp
        line(ctx, [(lx, floor_y), (lx, floor_y * 0.35)], INK, lw * 1.2)
        ctx.move_to(lx - 40 * u, floor_y * 0.35)
        ctx.line_to(lx + 40 * u, floor_y * 0.35)
        ctx.line_to(lx + 25 * u, floor_y * 0.25)
        ctx.line_to(lx - 25 * u, floor_y * 0.25)
        ctx.close_path()
        ink_fill(ctx, (1.0, 0.9, 0.6), lw)
        _plant(ctx, w * 0.72, floor_y, 110 * u, lw)
        _floor(ctx, w, h, floor_y, (0.7, 0.55, 0.42), lw)
        oval(ctx, w * 0.5, floor_y + (h - floor_y) * 0.3, w * 0.35, (h - floor_y) * 0.15)
        ink_fill(ctx, (0.55, 0.65, 0.8), lw)
        anchors["sofa"] = (sx + sw / 2, sy + floor_y * 0.05, sw)
    return anchors
