"""The "cozy POV" look: a pale round-headed character in moody, softly lit rooms (relatable moments).

character(ctx, x, y, R, pose, expr, t, m, doctor=False)  head centred at (x, y), head radius R
room(ctx, w, h, setting, seed)                          static background for a setting
foreground(ctx, w, h, setting, t)                       things in front of the character (blanket...)
lighting(ctx, w, h, setting, t, face=None, phone=False) lamp / moon / phone glow and grain
top_text(ctx, w, h, text, k)                            the one-line POV caption at the top
"""
from __future__ import annotations

import math
import random

import cairo

INK = (0.07, 0.07, 0.09)
CREAM, CREAM_HI, CREAM_LO = (0.95, 0.93, 0.83), (1.0, 0.99, 0.93), (0.80, 0.78, 0.68)
HAIR = (0.40, 0.26, 0.16)
SETTINGS = ("bedroom_night", "bedroom_morning", "living_night", "kitchen_night", "bathroom", "office", "street_night")
ALIASES = {"bedroom": "bedroom_night", "night": "bedroom_night", "bed": "bedroom_night", "morning": "bedroom_morning",
           "living_room": "living_night", "couch": "living_night", "sofa": "living_night", "kitchen": "kitchen_night",
           "fridge": "kitchen_night", "toilet": "bathroom", "mirror": "bathroom", "desk": "office", "work": "office",
           "outside": "street_night", "street": "street_night", "clinic": "office", "gym": "office", "park": "street_night"}
POSES = ("stand", "phone", "bed", "bed_phone", "sit", "point", "shrug", "think", "hold_head", "hold_belly",
         "drink", "yawn", "shocked", "wave", "talk")
EXPRS = ("neutral", "tired", "annoyed", "sad", "shocked", "happy", "sleepy", "sick", "smug", "worried", "talk")
BED_POSES = ("bed", "bed_phone")
SIT_POSES = ("sit",)


def setting_name(v) -> str:
    v = str(v or "").strip().lower().replace(" ", "_")
    return v if v in SETTINGS else ALIASES.get(v, "bedroom_night")


def _c(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)


def _ink(ctx, fill, lw, alpha=1.0, ink=INK):
    if fill is not None:
        if isinstance(fill, cairo.Pattern):
            ctx.set_source(fill)
        else:
            _c(ctx, fill, alpha)
        ctx.fill_preserve()
    _c(ctx, ink)
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def _rrect(ctx, x, y, w, h, r):
    r = max(0.1, min(r, w / 2, h / 2))
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def _ellipse(ctx, x, y, rx, ry):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(rx, ry)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


def _lin(x0, y0, x1, y1, a, b):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    g.add_color_stop_rgb(0, *a)
    g.add_color_stop_rgb(1, *b)
    return g


def _glow(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, a)
    g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


def _shade(c, k):
    return tuple(max(0.0, min(1.0, v * k)) for v in c)


# ── the character ───────────────────────────────────────────────
def head(ctx, x, y, R, expr="neutral", t=0.0, m=0.0, doctor=False, look=0.0, blink=True):
    lw = R * 0.075
    ctx.arc(x, y, R, 0, 2 * math.pi)
    g = cairo.RadialGradient(x - R * 0.35, y - R * 0.4, R * 0.1, x, y, R * 1.1)
    g.add_color_stop_rgb(0, *CREAM_HI)
    g.add_color_stop_rgb(0.7, *CREAM)
    g.add_color_stop_rgb(1, *CREAM_LO)
    _ink(ctx, g, lw)
    if doctor:   # Dr. Bean: a little swept tuft of hair
        ctx.move_to(x - R * 0.25, y - R * 0.96)
        ctx.curve_to(x - R * 0.1, y - R * 1.35, x + R * 0.35, y - R * 1.3, x + R * 0.3, y - R * 1.05)
        ctx.curve_to(x + R * 0.15, y - R * 1.15, x + R * 0.05, y - R * 1.05, x - R * 0.25, y - R * 0.96)
        _ink(ctx, HAIR, lw * 0.8)
    if expr in ("sick",):
        for sx in (-1, 1):
            _glow(ctx, x + sx * R * 0.5, y + R * 0.35, R * 0.28, (0.95, 0.35, 0.3), 0.6)
    if expr in ("happy", "smug", "talk"):
        for sx in (-1, 1):
            _glow(ctx, x + sx * R * 0.55, y + R * 0.35, R * 0.22, (1.0, 0.55, 0.5), 0.35)
    # eyes: big white ovals side by side
    ew, eh = R * 0.27, R * (0.40 if expr == "shocked" else 0.34)
    ey = y - R * 0.08
    cyc = (t * 0.37 + (x % 7) * 0.13) % 1.0
    blinking = blink and cyc > 0.965
    for sx in (-1, 1):
        ex = x + sx * R * 0.29
        if expr in ("happy", "sleepy") or blinking:
            ctx.new_path()
            if expr == "happy":
                ctx.arc(ex, ey + eh * 0.25, ew * 0.75, math.pi * 1.15, math.pi * 1.85)
            else:
                ctx.arc(ex, ey - eh * 0.2, ew * 0.8, math.pi * 0.2, math.pi * 0.8)
            _c(ctx, INK)
            ctx.set_line_width(lw)
            ctx.stroke()
            continue
        _ellipse(ctx, ex, ey, ew, eh)
        _ink(ctx, (1, 1, 1), lw * 0.85)
        pr = R * (0.05 if expr == "shocked" else 0.075)
        px = ex + look * ew * 0.45 + (ew * 0.25 if expr in ("annoyed", "smug") else 0)
        py = ey + (eh * 0.25 if expr in ("tired", "annoyed", "smug") else eh * 0.05)
        ctx.arc(px, py, pr, 0, 2 * math.pi)
        _c(ctx, INK)
        ctx.fill()
        # heavy upper lids: the signature tired look
        lid = {"tired": 0.48, "annoyed": 0.55, "smug": 0.5, "sad": 0.3, "sick": 0.45, "worried": 0.12,
               "neutral": 0.22, "talk": 0.2}.get(expr, 0.0)
        if lid > 0:
            ctx.save()
            _ellipse(ctx, ex, ey, ew, eh)
            ctx.clip()
            top = ey - eh
            ctx.rectangle(ex - ew * 1.2, top - 2, ew * 2.4, eh * 2 * lid + 2)
            _c(ctx, CREAM_LO if expr != "sick" else (0.85, 0.75, 0.65))
            ctx.fill()
            ctx.restore()
            ctx.move_to(ex - ew * 1.05, top + eh * 2 * lid + (sx * eh * 0.12 if expr == "sad" else 0))
            ctx.line_to(ex + ew * 1.05, top + eh * 2 * lid - (sx * eh * 0.12 if expr == "sad" else 0))
            _c(ctx, INK)
            ctx.set_line_width(lw)
            ctx.stroke()
            _ellipse(ctx, ex, ey, ew, eh)
            _c(ctx, INK)
            ctx.set_line_width(lw * 0.85)
            ctx.stroke()
        if expr in ("worried", "sad", "shocked"):   # brows
            by = ey - eh - R * 0.12
            tilt = {"worried": -0.12, "sad": -0.14, "shocked": 0.0}[expr]   # inner ends up = sad
            if expr == "shocked":   # raised, arched
                ctx.arc(ex, by + R * 0.02, ew * 0.85, 1.2 * math.pi, 1.8 * math.pi)
            else:
                ctx.move_to(ex - ew * 0.8, by + sx * R * tilt)
                ctx.line_to(ex + ew * 0.8, by - sx * R * tilt)
            _c(ctx, INK)
            ctx.set_line_width(lw)
            ctx.stroke()
    if doctor:   # round glasses
        for sx in (-1, 1):
            ctx.arc(x + sx * R * 0.29, ey, R * 0.32, 0, 2 * math.pi)
            _c(ctx, INK)
            ctx.set_line_width(lw * 0.75)
            ctx.stroke()
        ctx.move_to(x - R * 0.04, ey - R * 0.05)
        ctx.line_to(x + R * 0.04, ey - R * 0.05)
        ctx.stroke()
    # mouth
    my = y + R * 0.47
    if m > 0.08 or expr in ("shocked", "yawn"):
        o = max(m, 0.7 if expr == "shocked" else 0)
        _ellipse(ctx, x + R * 0.04, my, R * (0.09 + 0.05 * o), R * (0.04 + 0.13 * o))
        _ink(ctx, (0.35, 0.1, 0.12), lw * 0.7)
    elif expr in ("happy", "smug", "talk"):
        ctx.arc(x + R * 0.04, my - R * 0.12, R * 0.15, 0.25 * math.pi, 0.75 * math.pi)
        _c(ctx, INK)
        ctx.set_line_width(lw * 0.85)
        ctx.stroke()
    elif expr in ("sad", "worried", "annoyed", "sick", "tired"):
        ctx.arc(x + R * 0.04, my + R * 0.1, R * 0.12, 1.25 * math.pi, 1.75 * math.pi)
        _c(ctx, INK)
        ctx.set_line_width(lw * 0.85)
        ctx.stroke()
    else:
        ctx.move_to(x - R * 0.06, my)
        ctx.line_to(x + R * 0.12, my - R * 0.01)
        _c(ctx, INK)
        ctx.set_line_width(lw * 0.85)
        ctx.stroke()


def _limb(ctx, x1, y1, x2, y2, bend, lw):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / L * bend, my + dx / L * bend
    ctx.move_to(x1, y1)
    ctx.curve_to(cx, cy, cx, cy, x2, y2)
    _c(ctx, INK)
    ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def _hand(ctx, x, y, R):
    ctx.arc(x, y, R * 0.12, 0, 2 * math.pi)
    _ink(ctx, CREAM, R * 0.06)


def _phone(ctx, x, y, R, t, glow=True):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-0.25)
    _rrect(ctx, -R * 0.13, -R * 0.23, R * 0.26, R * 0.46, R * 0.05)
    _ink(ctx, (0.12, 0.12, 0.15), R * 0.04)
    _rrect(ctx, -R * 0.1, -R * 0.19, R * 0.2, R * 0.38, R * 0.03)
    _c(ctx, (0.75, 0.88, 1.0))
    ctx.fill()
    ctx.restore()


def _mug(ctx, x, y, R):
    _rrect(ctx, x - R * 0.14, y - R * 0.16, R * 0.28, R * 0.32, R * 0.05)
    _ink(ctx, (0.85, 0.42, 0.32), R * 0.05)
    ctx.arc(x + R * 0.18, y, R * 0.08, -1.3, 1.3)
    _c(ctx, INK)
    ctx.set_line_width(R * 0.05)
    ctx.stroke()
    for i in range(2):   # steam
        ctx.move_to(x - R * 0.05 + i * R * 0.1, y - R * 0.22)
        ctx.curve_to(x - R * 0.1 + i * R * 0.1, y - R * 0.32, x + i * R * 0.1, y - R * 0.38, x - R * 0.05 + i * R * 0.1, y - R * 0.48)
        _c(ctx, (1, 1, 1), 0.5)
        ctx.set_line_width(R * 0.03)
        ctx.stroke()


def character(ctx, x, y, R, pose="stand", expr="neutral", t=0.0, m=0.0, doctor=False, item=""):
    """Head centred at (x, y). Body below; for bed poses only the head and hands (the blanket covers the rest)."""
    lw = R * 0.07
    sway = math.sin(t * 1.6) * R * 0.02
    if pose in BED_POSES:
        if pose == "bed_phone":
            for hx in (-0.05, 0.3):
                _hand(ctx, x + R * (0.9 + hx), y + R * 0.55, R)
            _phone(ctx, x + R * 1.0, y + R * 0.3, R, t)
        head(ctx, x, y, R, expr, t, m, doctor, look=0.6 if pose == "bed_phone" else 0)
        return
    bx, by = x, y + R * 1.62
    sit = pose in SIT_POSES
    # legs
    hip_y = by + R * 0.7
    if sit:
        for sx in (-1, 1):
            kx, ky = bx + sx * R * 0.25 + R * 0.55, hip_y + R * 0.05
            _limb(ctx, bx + sx * R * 0.25, hip_y, kx, ky, 0, lw)
            _limb(ctx, kx, ky, kx + R * 0.05, ky + R * 0.85, 0, lw)
            _ellipse(ctx, kx + R * 0.15, ky + R * 0.9, R * 0.2, R * 0.1)
            _ink(ctx, (1, 1, 1), lw * 0.6)
    else:
        step = math.sin(t * 2) * R * 0.03
        for sx in (-1, 1):
            fx, fy = bx + sx * R * 0.45, hip_y + R * 1.25
            _limb(ctx, bx + sx * R * 0.22, hip_y - R * 0.1, fx, fy + sx * step, sx * R * 0.08, lw)
            _ellipse(ctx, fx + sx * R * 0.1, fy + R * 0.06, R * 0.22, R * 0.1)
            _ink(ctx, (1, 1, 1), lw * 0.6)
    # arms (behind the body)
    sh = by - R * 0.45
    w = math.sin(t * 6) * R * 0.15
    targets = {
        "stand": ((-0.75, 1.0), (0.75, 1.0)), "talk": ((-0.8, 0.75 + 0.05 * math.sin(t * 3)), (0.85, 0.55 + 0.1 * math.sin(t * 2.3))),
        "phone": ((0.05, 0.25), (0.35, 0.3)), "point": ((-0.75, 1.0), (1.35, -0.75)), "shrug": ((-1.2, -0.05), (1.2, -0.05)),
        "think": ((-0.75, 1.0), (0.25, -0.75)), "hold_head": ((-1.0, -1.55), (1.0, -1.55)),
        "hold_belly": ((-0.35, 0.65), (0.35, 0.7)), "drink": ((-0.75, 1.0), (0.35, -1.05)),
        "yawn": ((-0.75, 1.0), (0.15, -1.1)), "shocked": ((-1.1, -1.4), (1.1, -1.4)),
        "wave": ((-0.75, 1.0), (1.25 + w / R, -1.25)), "sit": ((-0.6, 0.85), (0.6, 0.85)),
    }
    (lx, ly), (rx, ry) = targets.get(pose, targets["stand"])
    hands = [(bx + lx * R, by + ly * R + sway), (bx + rx * R, by + ry * R + sway)]
    for sx, (hx, hy) in zip((-1, 1), hands):
        _limb(ctx, bx + sx * R * 0.48, sh, hx, hy, -sx * R * 0.15, lw)
    # body: an egg
    ctx.save()
    ctx.translate(bx, by + sway * 0.5)
    ctx.move_to(0, -R * 0.75)
    ctx.curve_to(R * 0.75, -R * 0.75, R * 0.72, R * 0.85, 0, R * 0.85)
    ctx.curve_to(-R * 0.72, R * 0.85, -R * 0.75, -R * 0.75, 0, -R * 0.75)
    ctx.close_path()
    ctx.restore()
    _ink(ctx, _lin(bx - R, by - R, bx + R, by + R, CREAM_HI, CREAM_LO), lw)
    if doctor:   # a tiny stethoscope
        ctx.arc(bx, by - R * 0.35, R * 0.35, 0.15 * math.pi, 0.85 * math.pi)
        _c(ctx, (0.25, 0.3, 0.35))
        ctx.set_line_width(lw * 0.6)
        ctx.stroke()
        ctx.arc(bx + R * 0.1, by + R * 0.05, R * 0.07, 0, 2 * math.pi)
        _ink(ctx, (0.7, 0.75, 0.8), lw * 0.4)
    # head on top
    head(ctx, x, y + sway * 0.3, R, "sleepy" if pose == "yawn" else expr, t, max(m, 0.9 if pose == "yawn" else 0),
         doctor, look=0.5 if pose == "phone" else 0)
    for i, (hx, hy) in enumerate(hands):
        if i == 1 and pose == "drink" or item in ("coffee", "mug") and i == 1:
            _mug(ctx, hx, hy - R * 0.1, R)
        _hand(ctx, hx, hy, R)
    if pose == "phone" or item == "phone":
        _phone(ctx, (hands[0][0] + hands[1][0]) / 2, (hands[0][1] + hands[1][1]) / 2 - R * 0.15, R, t)


# ── rooms ───────────────────────────────────────────────────────
def _planks(ctx, w, y0, y1, col):
    ctx.rectangle(0, y0, w, y1 - y0)
    _c(ctx, col)
    ctx.fill()
    n = 9
    for i in range(n):
        yy = y0 + (y1 - y0) * (i / n) ** 1.5
        ctx.move_to(0, yy)
        ctx.line_to(w, yy)
        _c(ctx, (0, 0, 0), 0.18)
        ctx.set_line_width(2)
        ctx.stroke()


def _window(ctx, x, y, ww, wh, night=True, seed=0):
    rng = random.Random(seed)
    _rrect(ctx, x - 10, y - 10, ww + 20, wh + 20, 6)
    _c(ctx, (0.85, 0.85, 0.88) if not night else (0.55, 0.57, 0.65))
    ctx.fill()
    ctx.rectangle(x, y, ww, wh)
    ctx.set_source(_lin(0, y, 0, y + wh, (0.06, 0.09, 0.22), (0.20, 0.24, 0.42)) if night
                   else _lin(0, y, 0, y + wh, (0.45, 0.70, 0.95), (0.80, 0.90, 0.98)))
    ctx.fill()
    ctx.save()
    ctx.rectangle(x, y, ww, wh)
    ctx.clip()
    if night:
        for _ in range(26):
            ctx.arc(x + rng.random() * ww, y + rng.random() * wh * 0.55, rng.random() * 1.8 + 0.6, 0, 2 * math.pi)
            _c(ctx, (1, 1, 0.9), 0.8)
            ctx.fill()
        _glow(ctx, x + ww * 0.75, y + wh * 0.22, ww * 0.25, (1, 1, 0.9), 0.35)
        ctx.arc(x + ww * 0.75, y + wh * 0.22, ww * 0.07, 0, 2 * math.pi)
        _c(ctx, (1, 0.98, 0.88))
        ctx.fill()
    else:
        _glow(ctx, x + ww * 0.75, y + wh * 0.25, ww * 0.35, (1, 0.95, 0.6), 0.8)
        ctx.arc(x + ww * 0.75, y + wh * 0.25, ww * 0.08, 0, 2 * math.pi)
        _c(ctx, (1, 0.9, 0.4))
        ctx.fill()
    # distant hills with houses
    ctx.move_to(x, y + wh)
    for i in range(9):
        ctx.line_to(x + ww * i / 8, y + wh * (0.62 + 0.08 * math.sin(i * 1.7 + seed)))
    ctx.line_to(x + ww, y + wh)
    ctx.close_path()
    _c(ctx, (0.08, 0.10, 0.18) if night else (0.45, 0.62, 0.45))
    ctx.fill()
    for _ in range(12):
        hx, hy = x + rng.random() * ww, y + wh * (0.72 + rng.random() * 0.22)
        ctx.rectangle(hx, hy, 6, 5)
        _c(ctx, (1.0, 0.85, 0.45) if night else (0.9, 0.85, 0.8), 0.9)
        ctx.fill()
    ctx.restore()
    ctx.rectangle(x + ww / 2 - 4, y, 8, wh)
    ctx.rectangle(x, y + wh / 2 - 4, ww, 8)
    _c(ctx, (0.55, 0.57, 0.65) if night else (0.88, 0.88, 0.9))
    ctx.fill()


def _frame(ctx, x, y, fw, fh, col):
    ctx.rectangle(x, y, fw, fh)
    _c(ctx, (0.12, 0.12, 0.15))
    ctx.fill()
    ctx.rectangle(x + fw * 0.12, y + fh * 0.12, fw * 0.76, fh * 0.76)
    _c(ctx, col)
    ctx.fill()


def _plant(ctx, x, y, s):
    _rrect(ctx, x - s * 0.3, y - s * 0.4, s * 0.6, s * 0.4, s * 0.06)
    _c(ctx, (0.45, 0.32, 0.25))
    ctx.fill()
    for i in range(7):
        a = -math.pi / 2 + (i - 3) * 0.35
        ctx.move_to(x, y - s * 0.4)
        ctx.curve_to(x + math.cos(a) * s * 0.3, y - s * 0.4 + math.sin(a) * s * 0.4,
                     x + math.cos(a) * s * 0.6, y - s * 0.4 + math.sin(a) * s * 0.6,
                     x + math.cos(a) * s * 0.75, y - s * 0.4 + math.sin(a) * s * 0.85)
        _c(ctx, (0.25, 0.45, 0.32))
        ctx.set_line_width(s * 0.12)
        ctx.stroke()


def _shelf(ctx, x, y, sw, s):
    ctx.rectangle(x, y, sw, s * 0.08)
    _c(ctx, (0.30, 0.22, 0.18))
    ctx.fill()
    _plant(ctx, x + sw * 0.15, y, s)
    for i, col in enumerate(((0.25, 0.3, 0.45), (0.45, 0.25, 0.25), (0.3, 0.4, 0.35), (0.5, 0.45, 0.3))):
        ctx.rectangle(x + sw * 0.55 + i * s * 0.17, y - s * (0.55 + 0.05 * (i % 2)), s * 0.14, s * (0.55 + 0.05 * (i % 2)))
        _c(ctx, col)
        ctx.fill()


def _bed(ctx, w, h, night=True):
    """Bed seen from the front-side: headboard, pillow, mattress. Returns the pillow centre."""
    hb_y = h * 0.44
    _rrect(ctx, w * 0.04, hb_y, w * 0.72, h * 0.2, 18)
    _ink(ctx, (0.33, 0.24, 0.20) if night else (0.55, 0.40, 0.30), 4, ink=(0.15, 0.1, 0.08))
    for i in range(3):
        _rrect(ctx, w * (0.08 + i * 0.225), hb_y + h * 0.025, w * 0.2, h * 0.1, 10)
        _c(ctx, (0, 0, 0), 0.12)
        ctx.fill()
    ctx.move_to(w * 0.0, h * 0.60)
    ctx.line_to(w * 0.80, h * 0.60)
    ctx.line_to(w * 0.92, h * 0.96)
    ctx.line_to(w * -0.05, h * 0.96)
    ctx.close_path()
    _ink(ctx, (0.62, 0.66, 0.78) if night else (0.85, 0.86, 0.92), 4, ink=(0.15, 0.15, 0.2))
    px, py = w * 0.30, h * 0.585
    _rrect(ctx, px - w * 0.2, py - h * 0.04, w * 0.4, h * 0.07, 40)
    _ink(ctx, (0.78, 0.80, 0.88) if night else (0.96, 0.96, 0.98), 4, ink=(0.2, 0.2, 0.25))
    return px, py - h * 0.035


def _nightstand(ctx, x, y, s, night=True, clock=""):
    ctx.rectangle(x, y, s, s * 0.85)
    _ink(ctx, (0.28, 0.21, 0.18), 3, ink=(0.12, 0.08, 0.06))
    ctx.rectangle(x + s * 0.1, y + s * 0.15, s * 0.8, s * 0.25)
    _c(ctx, (0, 0, 0), 0.15)
    ctx.fill()
    # lamp
    lx = x + s * 0.3
    ctx.move_to(lx - s * 0.18, y - s * 0.55)
    ctx.line_to(lx + s * 0.18, y - s * 0.55)
    ctx.line_to(lx + s * 0.25, y - s * 0.25)
    ctx.line_to(lx - s * 0.25, y - s * 0.25)
    ctx.close_path()
    _c(ctx, (0.92, 0.88, 0.78) if night else (0.85, 0.85, 0.82))
    ctx.fill()
    ctx.rectangle(lx - s * 0.03, y - s * 0.25, s * 0.06, s * 0.2)
    ctx.arc(lx, y - s * 0.03, s * 0.1, math.pi, 2 * math.pi)
    _c(ctx, (0.25, 0.25, 0.28))
    ctx.fill()
    if clock:
        cx = x + s * 0.72
        _rrect(ctx, cx - s * 0.24, y - s * 0.22, s * 0.48, s * 0.22, 6)
        _c(ctx, (0.08, 0.08, 0.09))
        ctx.fill()
        ctx.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(s * 0.15)
        e = ctx.text_extents(clock)
        ctx.move_to(cx - e.width / 2 - e.x_bearing, y - s * 0.11 - e.height / 2 - e.y_bearing)
        _c(ctx, (1.0, 0.25, 0.2))
        ctx.show_text(clock)
        _glow(ctx, cx, y - s * 0.11, s * 0.35, (1, 0.2, 0.15), 0.25)
    return lx, y - s * 0.4


PAL = {
    "bedroom_night": ((0.20, 0.24, 0.36), (0.14, 0.17, 0.27), (0.22, 0.17, 0.15)),
    "bedroom_morning": ((0.62, 0.70, 0.78), (0.52, 0.60, 0.68), (0.50, 0.38, 0.30)),
    "living_night": ((0.24, 0.24, 0.28), (0.17, 0.17, 0.21), (0.22, 0.17, 0.14)),
    "kitchen_night": ((0.22, 0.27, 0.32), (0.16, 0.20, 0.25), (0.30, 0.30, 0.33)),
    "bathroom": ((0.55, 0.65, 0.70), (0.45, 0.55, 0.60), (0.70, 0.72, 0.75)),
    "office": ((0.48, 0.50, 0.52), (0.38, 0.40, 0.43), (0.32, 0.26, 0.22)),
    "street_night": ((0.10, 0.12, 0.22), (0.18, 0.20, 0.32), (0.22, 0.22, 0.26)),
}


# The "daylight" look: the same rooms with the sun up. Only a bedroom at night stays (softly) blue.
DAY_PAL = {
    "bedroom_night": ((0.42, 0.50, 0.82), (0.58, 0.60, 0.90), (0.62, 0.46, 0.42)),
    "bedroom_morning": ((1.00, 0.86, 0.62), (1.00, 0.93, 0.78), (0.80, 0.58, 0.40)),
    "living_night": ((1.00, 0.72, 0.56), (1.00, 0.85, 0.70), (0.78, 0.55, 0.40)),
    "kitchen_night": ((0.52, 0.86, 0.80), (0.76, 0.95, 0.89), (0.90, 0.80, 0.66)),
    "bathroom": ((0.55, 0.82, 0.96), (0.78, 0.93, 1.00), (0.84, 0.90, 0.94)),
    "office": ((1.00, 0.82, 0.42), (1.00, 0.91, 0.66), (0.76, 0.56, 0.42)),
    "street_night": ((0.36, 0.72, 0.98), (0.80, 0.94, 1.00), (0.66, 0.68, 0.74)),
}


def anchor(setting, pose, w, h, day=False):
    """Where the character's head goes (x, y, R) for a setting and pose."""
    R = min(w, h * 0.5625) * (0.25 if day else 0.2)   # daylight: a bigger character that fills the phone
    if pose in BED_POSES:
        return w * 0.30, h * 0.53, R * 0.9
    if pose in SIT_POSES:
        return w * 0.42, h * 0.43, R
    if setting_name(setting) in ("bedroom_night", "bedroom_morning"):
        return w * 0.58, h * 0.42, R   # in front of the bed, nearer the camera
    return w * 0.5, h * 0.40, R


def room(ctx, w, h, setting, seed=0, clock="", day=False):
    """Paint the static room. Returns a dict of light positions for lighting()."""
    s = setting_name(setting)
    wall_hi, wall_lo, floor = (DAY_PAL if day else PAL)[s]
    night = s == "bedroom_night" if day else s not in ("bedroom_morning", "bathroom", "office")
    fy = h * 0.66
    ctx.rectangle(0, 0, w, fy)
    ctx.set_source(_lin(0, 0, 0, fy, wall_hi, wall_lo))
    ctx.fill()
    lights = {"night": night, "day": day}
    if s == "street_night":
        ctx.rectangle(0, 0, w, h)
        ctx.set_source(_lin(0, 0, 0, h, *((wall_hi, wall_lo) if day else ((0.05, 0.07, 0.16), (0.16, 0.18, 0.30)))))
        ctx.fill()
        rng = random.Random(seed)
        for i in range(5):   # buildings
            bx, bw_, bh = i * w * 0.22 - w * 0.05, w * 0.2, h * (0.3 + 0.12 * ((i * 7) % 3))
            ctx.rectangle(bx, fy - bh, bw_, bh)
            _c(ctx, ((0.98, 0.62, 0.48), (1.0, 0.80, 0.45), (0.62, 0.72, 0.95))[i % 3] if day else (0.10, 0.11, 0.18))
            ctx.fill()
            for _ in range(10):
                ctx.rectangle(bx + rng.random() * bw_ * 0.8 + 6, fy - bh + rng.random() * bh * 0.85 + 6, 10, 12)
                lit = rng.random() > 0.4
                _c(ctx, (1, 1, 1) if day else (1.0, 0.82, 0.45), 0.8 if lit else 0.15)
                ctx.fill()
        ctx.rectangle(0, fy, w, h - fy)
        _c(ctx, floor if day else (0.18, 0.18, 0.22))
        ctx.fill()
        if day:
            return lights
        lx = w * 0.82
        ctx.rectangle(lx - 5, fy - h * 0.38, 10, h * 0.38)
        _c(ctx, (0.1, 0.1, 0.12))
        ctx.fill()
        lights["lamp"] = (lx, fy - h * 0.38)
        return lights
    _planks(ctx, w, fy, h, floor)
    # skirting
    ctx.rectangle(0, fy - h * 0.012, w, h * 0.012)
    _c(ctx, (0, 0, 0), 0.25)
    ctx.fill()
    if s in ("bedroom_night", "bedroom_morning"):
        _window(ctx, w * 0.56, h * 0.13, w * 0.36, h * 0.2, night, seed)
        _shelf(ctx, w * 0.05, h * 0.25, w * 0.4, w * 0.12)
        _frame(ctx, w * 0.1, h * 0.31, w * 0.14, w * 0.18, (0.35, 0.42, 0.55))
        _bed(ctx, w, h, night)
        lights["lamp"] = _nightstand(ctx, w * 0.74, h * 0.56, w * 0.24, night, clock)
    elif s == "living_night":
        _window(ctx, w * 0.6, h * 0.14, w * 0.32, h * 0.2, night, seed)
        _frame(ctx, w * 0.12, h * 0.16, w * 0.3, w * 0.22, (0.40, 0.35, 0.30))
        # couch
        _rrect(ctx, w * 0.02, h * 0.47, w * 0.8, h * 0.13, 30)
        _ink(ctx, (0.20, 0.62, 0.62) if day else (0.32, 0.32, 0.36), 4, ink=(0.1, 0.1, 0.12))
        _rrect(ctx, w * 0.0, h * 0.54, w * 0.86, h * 0.13, 30)
        _ink(ctx, (0.26, 0.72, 0.70) if day else (0.38, 0.38, 0.42), 4, ink=(0.1, 0.1, 0.12))
        lights["lamp"] = _nightstand(ctx, w * 0.78, h * 0.58, w * 0.2, night, clock)
    elif s == "kitchen_night":
        for i in range(4):   # cabinets
            _rrect(ctx, w * (0.04 + i * 0.24), h * 0.12, w * 0.22, h * 0.16, 8)
            _ink(ctx, (0.98, 0.98, 0.94) if day else (0.30, 0.34, 0.38), 3, ink=(0.1, 0.12, 0.14))
        ctx.rectangle(0, h * 0.5, w, h * 0.16)
        _c(ctx, (0.95, 0.62, 0.42) if day else (0.26, 0.29, 0.33))
        ctx.fill()
        ctx.rectangle(0, h * 0.49, w, h * 0.02)
        _c(ctx, (0.55, 0.57, 0.6))
        ctx.fill()
        # open fridge on the right, glowing
        _rrect(ctx, w * 0.72, h * 0.28, w * 0.26, h * 0.4, 10)
        _ink(ctx, (0.85, 0.88, 0.9), 4, ink=(0.2, 0.2, 0.22))
        _rrect(ctx, w * 0.75, h * 0.31, w * 0.2, h * 0.33, 6)
        _c(ctx, (1.0, 0.98, 0.85))
        ctx.fill()
        lights["fridge"] = (w * 0.85, h * 0.45)
        if clock:
            ctx.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(w * 0.035)
            ctx.move_to(w * 0.08, h * 0.46)
            _c(ctx, (0.3, 1.0, 0.6))
            ctx.show_text(clock)
    elif s == "bathroom":
        for i in range(8):   # tiles
            for j in range(10):
                ctx.rectangle(i * w / 8 + 2, h * 0.30 + j * h * 0.036 + 2, w / 8 - 4, h * 0.036 - 4)
                _c(ctx, (0.75, 0.82, 0.86) if (i + j) % 2 else (0.70, 0.78, 0.82))
                ctx.fill()
        _rrect(ctx, w * 0.3, h * 0.1, w * 0.4, h * 0.2, 20)
        _ink(ctx, (0.80, 0.90, 0.95), 5, ink=(0.4, 0.45, 0.5))
        _rrect(ctx, w * 0.25, h * 0.52, w * 0.5, h * 0.08, 20)
        _ink(ctx, (0.95, 0.96, 0.98), 4, ink=(0.4, 0.45, 0.5))
    else:   # office
        _window(ctx, w * 0.55, h * 0.12, w * 0.38, h * 0.22, False, seed)
        _shelf(ctx, w * 0.06, h * 0.22, w * 0.38, w * 0.12)
        ctx.rectangle(w * 0.0, h * 0.56, w * 1.0, h * 0.03)
        _c(ctx, (0.45, 0.33, 0.25))
        ctx.fill()
        _rrect(ctx, w * 0.62, h * 0.42, w * 0.3, h * 0.14, 8)   # monitor
        _ink(ctx, (0.6, 0.75, 0.9), 4, ink=(0.1, 0.1, 0.12))
        lights["screen"] = (w * 0.77, h * 0.49)
    return lights


def foreground(ctx, w, h, setting, pose, t):
    """Blanket over a character in bed."""
    if pose not in BED_POSES:
        return
    ctx.move_to(w * -0.05, h * 0.62)
    ctx.curve_to(w * 0.2, h * 0.585 + math.sin(t * 1.3) * 3, w * 0.5, h * 0.6, w * 0.84, h * 0.6)
    ctx.line_to(w * 0.96, h * 0.97)
    ctx.line_to(w * -0.05, h * 0.97)
    ctx.close_path()
    _ink(ctx, _lin(0, h * 0.6, 0, h, (0.48, 0.48, 0.58), (0.34, 0.34, 0.44)), 4, ink=(0.12, 0.12, 0.16))
    for i in range(6):   # folds
        x0 = w * (0.1 + i * 0.13)
        ctx.move_to(x0, h * 0.65)
        ctx.curve_to(x0 + w * 0.05, h * 0.72, x0 - w * 0.03, h * 0.8, x0 + w * 0.04, h * 0.9)
        _c(ctx, (0.15, 0.15, 0.2), 0.55)
        ctx.set_line_width(3)
        ctx.stroke()


def lighting(ctx, w, h, lights, t, face=None, phone=False):
    """Mood: a soft darkening, warm lamp pools, a cold phone glow on the face, film grain."""
    night, day = lights.get("night", True), lights.get("day", False)
    if night and not day:
        ctx.rectangle(0, 0, w, h)
        _c(ctx, (0.02, 0.03, 0.10), 0.28)
        ctx.fill()
    flick = 1 + 0.02 * math.sin(t * 9)
    if "lamp" in lights:
        x, y = lights["lamp"]
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        _glow(ctx, x, y, w * 0.55, (0.55, 0.38, 0.15), 0.45 * flick)
        ctx.restore()
    if "fridge" in lights:
        x, y = lights["fridge"]
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        _glow(ctx, x, y, w * 0.7, (0.5, 0.48, 0.35), 0.5)
        ctx.restore()
    if "screen" in lights:
        x, y = lights["screen"]
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        _glow(ctx, x, y, w * 0.35, (0.2, 0.3, 0.45), 0.4)
        ctx.restore()
    if phone and face:
        x, y, R = face
        ctx.save()
        ctx.set_operator(cairo.OPERATOR_ADD)
        _glow(ctx, x + R * 0.4, y, R * 2.3, (0.25, 0.35, 0.55), 0.55 * (1 + 0.05 * math.sin(t * 3)))
        ctx.restore()
    g = cairo.RadialGradient(w / 2, h * 0.45, min(w, h) * 0.3, w / 2, h * 0.45, max(w, h) * 0.72)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.12 if day else (0.55 if night else 0.3))
    ctx.set_source(g)
    ctx.paint()


_GRAIN = {}


def grain(ctx, w, h, t, amount=0.06):
    key = (w, h)
    if key not in _GRAIN:
        import numpy as np
        rng = np.random.default_rng(7)
        surfs = []
        for _ in range(3):
            a = (rng.random((h // 2, w // 2)) * 255).astype("uint8")
            buf = np.zeros((h // 2, w // 2, 4), dtype="uint8")
            buf[..., 0] = buf[..., 1] = buf[..., 2] = a
            buf[..., 3] = 255
            s = cairo.ImageSurface.create_for_data(memoryview(buf.copy()), cairo.FORMAT_ARGB32, w // 2, h // 2)
            surfs.append(s)
        _GRAIN[key] = surfs
    s = _GRAIN[key][int(t * 12) % 3]
    ctx.save()
    ctx.scale(2, 2)
    ctx.set_source_surface(s, 0, 0)
    ctx.set_operator(cairo.OPERATOR_OVERLAY)
    ctx.paint_with_alpha(amount)
    ctx.restore()


def top_text(ctx, w, h, text, k=1.0, scale=1.0):
    """The POV line at the top: white bold sentence case with a soft dark outline, like a phone caption."""
    if not text or k <= 0:
        return
    size = w * 0.052 * scale
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if ctx.text_extents(trial).width > w * 0.8 and cur:
            lines.append(cur)
            cur = wd
        else:
            cur = trial
    lines.append(cur)
    y = h * 0.17 - (len(lines) - 1) * size * 0.6
    for ln in lines:
        e = ctx.text_extents(ln)
        x = w / 2 - e.width / 2 - e.x_bearing
        ctx.move_to(x, y)
        ctx.text_path(ln)
        ctx.set_source_rgba(0, 0, 0, 0.85 * k)
        ctx.set_line_width(size * 0.16)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
        ctx.set_source_rgba(1, 1, 1, k)
        ctx.fill()
        y += size * 1.25
