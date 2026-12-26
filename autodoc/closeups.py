"""Big animated close-ups that show exactly what the narration says (same warm-outline style as Dr. Bean).

`draw(ctx, subject, cx, cy, S, t, p)` paints one subject centred on (cx, cy); S is the half-size of the
drawing area in pixels, t the scene time and p the 0..1 intro progress. Subjects:

    wrist           hand touches thumb to ring finger, flexes, and the palmaris longus tendon pops up
    eye             eyeball cross-section: light hits the retina, the blind spot (optic nerve) flashes
    blindspot_test  a real blind-spot test on the phone screen (close left eye, stare at +, the dot vanishes)
    sneeze          a face looks into bright sunlight and sneezes
    ear             a finger touches the ear canal; a nerve lights up to the throat: cough
    cold_face       a face held under icy water while a heart icon slows down
    heart           a big beating heart with an ECG trace (rate: slow | normal | fast)
    brain           a glowing brain with firing sparks
    stomach         a churning stomach with acid bubbles
    blister, bruise, scab, splinter, skin   a slice through the skin, with that injury growing in it
    toenail         a big toe whose nail edge digs into the skin (label "black" = blood under the nail)
    mouth           an open mouth with a sore inside the lip
    tonsils         an open mouth, throat in view, white lumps on the tonsils
    calf            a lower leg whose muscle knots up in a cramp
"""
from __future__ import annotations

import math

import cairo

from .narrator import OUT, SKIN, SKIN_HI, SKIN_LO, HAIR, HAIR_HI, HAIR_LO, EYE, _radial

SUBJECTS = ("wrist", "eye", "blindspot_test", "sneeze", "ear", "cold_face", "heart", "brain", "stomach",
            "blister", "bruise", "scab", "splinter", "skin", "toenail", "mouth", "tonsils", "calf")
ALIASES = {"hand": "wrist", "tendon": "wrist", "forearm": "wrist", "palmaris": "wrist", "eyes": "eye",
           "retina": "eye", "blind spot": "eye", "blind_spot": "eye", "nose": "sneeze", "sun": "sneeze",
           "ears": "ear", "vagus": "ear", "face": "cold_face", "water": "cold_face", "diving": "cold_face",
           "dive": "cold_face", "pulse": "heart", "heartbeat": "heart", "mind": "brain", "gut": "stomach",
           "belly": "stomach", "test": "blindspot_test", "nail": "toenail", "toe": "toenail", "ulcer": "mouth",
           "mouth ulcer": "mouth", "canker sore": "mouth", "tongue": "mouth", "throat": "tonsils", "tonsil": "tonsils",
           "tonsil stones": "tonsils", "cramp": "calf", "leg": "calf", "muscle": "calf", "wound": "scab", "cut": "scab",
           "ingrown toenail": "toenail", "black toenail": "toenail", "goosebumps": "skin"}

YEL = (1.0, 0.82, 0.18)
RED = (0.93, 0.25, 0.25)
WHITE = (1, 1, 1)


def subject_name(v) -> str:
    v = str(v or "").strip().lower().replace("-", " ")
    if v in SUBJECTS:
        return v
    v2 = v.replace(" ", "_")
    if v2 in SUBJECTS:
        return v2
    return ALIASES.get(v, ALIASES.get(v2, ""))


# ── helpers ─────────────────────────────────────────────────────
def _c(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)


def _ink(ctx, fill, lw, alpha=1.0):
    if fill is not None:
        if isinstance(fill, cairo.Pattern):
            ctx.set_source(fill)
        else:
            _c(ctx, fill, alpha)
        ctx.fill_preserve()
    _c(ctx, OUT)
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def _capsule(ctx, x1, y1, x2, y2, r):
    a = math.atan2(y2 - y1, x2 - x1)
    ctx.new_sub_path()
    ctx.arc(x2, y2, r, a - math.pi / 2, a + math.pi / 2)
    ctx.arc(x1, y1, r, a + math.pi / 2, a + 3 * math.pi / 2)
    ctx.close_path()


def _rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def _glow(ctx, x, y, r, col, a):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, *col, a)
    g.add_color_stop_rgba(1, *col, 0)
    ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.fill()


def _text(ctx, txt, x, y, size, col=WHITE, outline=True, bold=True):
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    e = ctx.text_extents(txt)
    ctx.move_to(x - e.width / 2 - e.x_bearing, y - e.height / 2 - e.y_bearing)
    ctx.text_path(txt)
    if outline:
        _c(ctx, OUT)
        ctx.set_line_width(size * 0.18)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve()
    _c(ctx, col)
    ctx.fill()


def _burst(ctx, x, y, r, t, label, size, col=YEL):
    """Comic 'POW' burst with a word, wobbling."""
    n = 14
    ctx.new_path()
    for i in range(n * 2):
        a = i * math.pi / n + t * 0.6
        rr = r * (1.0 if i % 2 == 0 else 0.68)
        ctx.line_to(x + math.cos(a) * rr, y + math.sin(a) * rr)
    ctx.close_path()
    _ink(ctx, col, r * 0.05)
    _text(ctx, label, x, y, size, (0.85, 0.15, 0.15), outline=False)


def _arrow(ctx, x1, y1, x2, y2, lw, col=YEL):
    ctx.move_to(x1, y1)
    ctx.line_to(x2, y2)
    _c(ctx, OUT)
    ctx.set_line_width(lw * 1.9)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke_preserve()
    _c(ctx, col)
    ctx.set_line_width(lw)
    ctx.stroke()
    a = math.atan2(y2 - y1, x2 - x1)
    h = lw * 3.2
    ctx.move_to(x2 + math.cos(a) * h * 0.4, y2 + math.sin(a) * h * 0.4)
    ctx.line_to(x2 - math.cos(a - 0.6) * h, y2 - math.sin(a - 0.6) * h)
    ctx.line_to(x2 - math.cos(a + 0.6) * h, y2 - math.sin(a + 0.6) * h)
    ctx.close_path()
    _ink(ctx, col, lw * 0.45)


def _ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def _seg(t, a, b):
    return max(0.0, min(1.0, (t - a) / (b - a))) if b > a else float(t >= a)


STYLE = {"cozy": False, "day": False}
COZY_SKIN = ((1.0, 0.99, 0.93), (0.95, 0.93, 0.83), (0.80, 0.78, 0.68))


def set_style(name: str) -> None:
    """'cozy' draws skin and faces like the cozy POV character (cream, bald, big eyes)."""
    STYLE["cozy"], STYLE["day"] = name in ("cozy", "daylight"), name == "daylight"


def _skin(x, y, r):
    if STYLE["day"]:   # warm real-skin tones: an injury has to look like it is on skin
        return _radial(x, y, r, (1.0, 0.87, 0.74), (0.98, 0.76, 0.60), (0.86, 0.58, 0.44))
    if STYLE["cozy"]:
        return _radial(x, y, r, *COZY_SKIN)
    return _radial(x, y, r, SKIN_HI, SKIN, SKIN_LO)


def _face(ctx, x, y, R, t, eyes="open", mouth="o", cheeks=False, look=0.0):
    """A big friendly face (the viewer, 'you'): skin, short brown hair, eyes, nose, mouth."""
    if STYLE["cozy"]:
        from . import cozy as Z
        expr = "sleepy" if eyes in ("closed", "squeeze") else ("sick" if cheeks else "neutral")
        Z.head(ctx, x, y, R, expr, t, {"big": 1.0, "o": 0.5}.get(mouth, 0.0), look=look, blink=False)
        return
    lw = R * 0.06
    for sx in (-1, 1):   # ears
        ctx.arc(x + sx * R * 0.97, y + R * 0.08, R * 0.17, 0, 2 * math.pi)
        _ink(ctx, SKIN, lw)
    ctx.arc(x, y, R, 0, 2 * math.pi)
    _ink(ctx, _skin(x, y, R), lw)
    # hair cap
    ctx.new_path()
    ctx.arc(x, y - R * 0.05, R * 1.04, math.pi * 1.05, math.pi * 1.95)
    ctx.curve_to(x + R * 0.7, y - R * 0.55, x + R * 0.1, y - R * 0.38, x - R * 0.2, y - R * 0.62)
    ctx.curve_to(x - R * 0.5, y - R * 0.45, x - R * 0.85, y - R * 0.5, x - R * 1.0, y - R * 0.25)
    ctx.close_path()
    _ink(ctx, _radial(x, y - R * 0.6, R, HAIR_HI, HAIR, HAIR_LO), lw)
    if cheeks:
        for sx in (-1, 1):
            _glow(ctx, x + sx * R * 0.55, y + R * 0.32, R * 0.22, (1.0, 0.45, 0.45), 0.55)
    ex, ey = R * 0.36, y + R * 0.02
    for sx in (-1, 1):
        cx = x + sx * ex
        if eyes == "closed":
            ctx.arc(cx, ey, R * 0.12, 0.15 * math.pi, 0.85 * math.pi)
            _c(ctx, EYE)
            ctx.set_line_width(lw * 0.9)
            ctx.stroke()
        elif eyes == "squeeze":
            ctx.move_to(cx - sx * R * 0.13, ey - R * 0.09)
            ctx.line_to(cx + sx * R * 0.08, ey)
            ctx.line_to(cx - sx * R * 0.13, ey + R * 0.09)
            _c(ctx, EYE)
            ctx.set_line_width(lw * 0.9)
            ctx.stroke()
        else:
            ctx.save()
            ctx.translate(cx, ey)
            ctx.scale(1, 1.25)
            ctx.arc(0, 0, R * 0.1, 0, 2 * math.pi)
            ctx.restore()
            _c(ctx, EYE)
            ctx.fill()
            ctx.arc(cx + R * 0.03 + look * R * 0.03, ey - R * 0.05, R * 0.035, 0, 2 * math.pi)
            _c(ctx, WHITE)
            ctx.fill()
    # nose
    ctx.move_to(x - R * 0.04, y + R * 0.14)
    ctx.curve_to(x + R * 0.08, y + R * 0.2, x + R * 0.06, y + R * 0.28, x - R * 0.03, y + R * 0.27)
    _c(ctx, SKIN_LO)
    ctx.set_line_width(lw * 0.8)
    ctx.stroke()
    my = y + R * 0.5
    if mouth == "o":
        ctx.save()
        ctx.translate(x, my)
        ctx.scale(1, 1.2)
        ctx.arc(0, 0, R * 0.12, 0, 2 * math.pi)
        ctx.restore()
        _ink(ctx, (0.45, 0.12, 0.12), lw * 0.8)
    elif mouth == "big":
        ctx.save()
        ctx.translate(x, my)
        ctx.scale(1.3, 1)
        ctx.arc(0, 0, R * 0.17, 0, 2 * math.pi)
        ctx.restore()
        _ink(ctx, (0.45, 0.12, 0.12), lw * 0.8)
    elif mouth == "puff":
        ctx.move_to(x - R * 0.14, my)
        ctx.line_to(x + R * 0.14, my)
        _c(ctx, OUT)
        ctx.set_line_width(lw)
        ctx.stroke()
    else:   # smile
        ctx.arc(x, my - R * 0.12, R * 0.2, 0.2 * math.pi, 0.8 * math.pi)
        _c(ctx, OUT)
        ctx.set_line_width(lw)
        ctx.stroke()


# ── subjects ────────────────────────────────────────────────────
def _wrist(ctx, cx, cy, S, t, p):
    lw = S * 0.028
    touch = _ease(_seg(t, 0.4, 1.3))      # thumb moves to the ring finger
    flex = _ease(_seg(t, 1.3, 2.0))       # wrist bends: the tendon rises
    ctx.save()
    ctx.translate(cx, cy + S * 0.15)
    # forearm from the bottom
    fw = S * 0.42
    ctx.move_to(-fw * 0.62, S * 1.25)
    ctx.curve_to(-fw * 0.6, S * 0.6, -fw * 0.55, S * 0.25, -fw * 0.5, 0)
    ctx.line_to(fw * 0.5, 0)
    ctx.curve_to(fw * 0.55, S * 0.25, fw * 0.6, S * 0.6, fw * 0.62, S * 1.25)
    ctx.close_path()
    _ink(ctx, _skin(0, S * 0.5, S), lw)
    # wrist creases
    for k in (0.06, 0.12):
        ctx.move_to(-fw * 0.3, S * k)
        ctx.curve_to(-fw * 0.1, S * (k + 0.02), fw * 0.1, S * (k + 0.02), fw * 0.3, S * k)
        _c(ctx, SKIN_LO)
        ctx.set_line_width(lw * 0.5)
        ctx.stroke()
    # the tendon: a raised ridge down the middle of the wrist
    if flex > 0:
        ridge = flex * (1 + 0.08 * math.sin(t * 6))
        ctx.move_to(0, S * 0.02)
        ctx.curve_to(fw * 0.04, S * 0.25, -fw * 0.03, S * 0.5, 0, S * 0.78)
        _c(ctx, SKIN_LO)
        ctx.set_line_width(S * 0.075 * ridge)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke_preserve()
        _c(ctx, SKIN_HI)
        ctx.set_line_width(S * 0.035 * ridge)
        ctx.stroke()
        _glow(ctx, 0, S * 0.4, S * 0.45, YEL, 0.35 * flex * (0.7 + 0.3 * math.sin(t * 5)))
    # palm tilts back a little as the wrist flexes (seen as a shorter palm)
    ctx.save()
    ctx.scale(1, 1 - 0.12 * flex)
    pw, ph = S * 0.62, S * 0.6
    _rrect(ctx, -pw / 2, -ph, pw, ph * 1.02, S * 0.16)
    _ink(ctx, _skin(0, -ph * 0.5, S * 0.6), lw)
    # fingers: index, middle, ring, little
    fx = [-pw * 0.36, -pw * 0.12, pw * 0.12, pw * 0.36]
    fl = [S * 0.5, S * 0.56, S * 0.52, S * 0.4]
    tips = []
    for i, (x, l) in enumerate(zip(fx, fl)):
        bend = touch * (0.62 if i == 2 else 0.0)
        tipx = x + (-pw * 0.25) * bend
        tipy = -ph - l * (1 - bend * 1.25)
        _capsule(ctx, x, -ph + S * 0.05, tipx, tipy, S * 0.085)
        _ink(ctx, _skin(x, tipy, S * 0.3), lw)
        tips.append((tipx, tipy))
    # thumb from the left side, sweeping across to the ring finger tip
    bx, by = -pw * 0.5, -ph * 0.35
    rx, ry = tips[2]
    tx = (-pw * 0.95) * (1 - touch) + (rx - S * 0.06) * touch
    ty = (-ph * 0.75) * (1 - touch) + (ry + S * 0.05) * touch
    mx, my = (bx + tx) / 2 - S * 0.12 * (1 - touch), (by + ty) / 2
    _capsule(ctx, bx, by, mx, my, S * 0.1)
    _ink(ctx, _skin(bx, by, S * 0.3), lw)
    _capsule(ctx, mx, my, tx, ty, S * 0.09)
    _ink(ctx, _skin(tx, ty, S * 0.3), lw)
    if touch > 0.95:
        _glow(ctx, tx, ty, S * 0.18, WHITE, 0.6 * (0.6 + 0.4 * math.sin(t * 8)))
    ctx.restore()
    ctx.restore()
    if flex > 0.4:
        a = _ease(_seg(t, 1.8, 2.3))
        _arrow(ctx, cx + S * 0.95, cy + S * 0.35, cx + S * 0.12, cy + S * 0.55, S * 0.035)
        ctx.save()
        ctx.translate(cx + S * 0.62, cy + S * 0.15)
        ctx.scale(max(a, 1e-3), max(a, 1e-3))
        _text(ctx, "TENDON!", 0, 0, S * 0.13, YEL)
        ctx.restore()


def _eye(ctx, cx, cy, S, t, p):
    lw = S * 0.025
    R = S * 0.62
    ex, ey = cx + S * 0.12, cy
    # light rays coming in from the left
    for k in (-1, 0, 1):
        ph = (t * 0.8 + k * 0.3) % 1.0
        ctx.move_to(cx - S * 1.05, ey + k * R * 0.32)
        ctx.line_to(ex - R * 0.85, ey + k * R * 0.12)
        ctx.line_to(ex + R * 0.82, ey - k * R * 0.42)
        _c(ctx, YEL, 0.5)
        ctx.set_line_width(S * 0.022)
        ctx.stroke()
        x = ex - R * 0.85 + (R * 1.67) * ph
        _glow(ctx, x, ey + (k * R * 0.12) + (-k * R * 0.54) * ph, S * 0.06, YEL, 0.9)
    # optic nerve leaving the back
    ny = ey + R * 0.22
    ctx.move_to(ex + R * 0.9, ny - R * 0.16)
    ctx.curve_to(ex + R * 1.3, ny - R * 0.14, ex + R * 1.45, ny + R * 0.2, ex + R * 1.75, ny + R * 0.5)
    ctx.line_to(ex + R * 1.6, ny + R * 0.62)
    ctx.curve_to(ex + R * 1.3, ny + R * 0.34, ex + R * 1.2, ny + R * 0.16, ex + R * 0.9, ny + R * 0.16)
    ctx.close_path()
    _ink(ctx, (1.0, 0.85, 0.45), lw)
    # eyeball (sclera) with retina lining
    ctx.arc(ex, ey, R, 0, 2 * math.pi)
    _ink(ctx, _radial(ex, ey, R, (1, 1, 1), (0.96, 0.95, 0.94), (0.82, 0.80, 0.82)), lw)
    ctx.arc(ex, ey, R * 0.9, -0.62 * math.pi, 0.62 * math.pi)
    _c(ctx, (0.95, 0.45, 0.45))
    ctx.set_line_width(R * 0.09)
    ctx.stroke()
    # cornea, iris, lens at the front (left)
    ctx.arc(ex - R * 0.88, ey, R * 0.36, 0.55 * math.pi, 1.45 * math.pi)
    _c(ctx, (0.75, 0.9, 1.0), 0.7)
    ctx.fill()
    for s in (-1, 1):
        _capsule(ctx, ex - R * 0.8, ey + s * R * 0.22, ex - R * 0.8, ey + s * R * 0.5, R * 0.05)
        _ink(ctx, (0.3, 0.55, 0.85), lw * 0.6)
    ctx.save()
    ctx.translate(ex - R * 0.66, ey)
    ctx.scale(0.45, 1)
    ctx.arc(0, 0, R * 0.26, 0, 2 * math.pi)
    ctx.restore()
    _ink(ctx, (0.85, 0.93, 1.0), lw * 0.7, 0.9)
    # blind spot: the gap in the retina where the nerve leaves
    on = _seg(t, 0.8, 1.2)
    bxp, byp = ex + R * 0.86, ny
    if on > 0:
        pulse = 0.6 + 0.4 * math.sin(t * 7)
        _glow(ctx, bxp, byp, R * 0.45, RED, 0.75 * on * pulse)
        ctx.arc(bxp, byp, R * 0.12, 0, 2 * math.pi)
        _ink(ctx, (0.15, 0.1, 0.1), lw)
        _arrow(ctx, bxp + R * 0.1, ey + R * 1.45, bxp, byp + R * 0.2, S * 0.03, RED)
        s = _ease(_seg(t, 1.0, 1.4))
        ctx.save()
        ctx.translate(bxp, ey + R * 1.62)
        ctx.scale(max(s, 1e-3), max(s, 1e-3))
        _text(ctx, "BLIND SPOT", 0, 0, S * 0.13, (1, 0.45, 0.45))
        ctx.restore()


def _blindspot_test(ctx, cx, cy, S, t, p, w=None):
    """A real test: the + and the dot are ~65% of the screen width apart, right for arm's length."""
    W = (w or S * 2.3)
    cw, ch = W * 0.9, S * 1.15
    _rrect(ctx, cx - cw / 2, cy - ch / 2, cw, ch, S * 0.08)
    _ink(ctx, (1, 1, 1), S * 0.02)
    gx, dx = cx - cw * 0.33, cx + cw * 0.33
    a = S * 0.09
    ctx.rectangle(gx - a, cy - a * 0.22, 2 * a, a * 0.44)
    ctx.rectangle(gx - a * 0.22, cy - a, a * 0.44, 2 * a)
    _c(ctx, (0.08, 0.08, 0.1))
    ctx.fill()
    ctx.arc(dx, cy, S * 0.09, 0, 2 * math.pi)
    _c(ctx, RED)
    ctx.fill()
    steps = ["1. CLOSE YOUR LEFT EYE", "2. STARE AT THE +", "3. MOVE CLOSER SLOWLY"]
    for i, st in enumerate(steps):
        k = _ease(_seg(t, 0.2 + i * 0.6, 0.45 + i * 0.6))
        if k > 0:
            _text(ctx, st, cx, cy + ch * 0.5 + S * 0.2 + i * S * 0.19, S * 0.11 * k + 1, YEL)


def _sneeze(ctx, cx, cy, S, t, p):
    # sun in the corner
    sx, sy = cx + S * 0.78, cy - S * 0.85
    for i in range(12):
        a = i * math.pi / 6 + t * 0.8
        ctx.move_to(sx + math.cos(a) * S * 0.28, sy + math.sin(a) * S * 0.28)
        ctx.line_to(sx + math.cos(a) * S * 0.46, sy + math.sin(a) * S * 0.46)
        _c(ctx, YEL)
        ctx.set_line_width(S * 0.05)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    _glow(ctx, sx, sy, S * 0.9, (1, 0.95, 0.6), 0.5)
    ctx.arc(sx, sy, S * 0.22, 0, 2 * math.pi)
    _ink(ctx, YEL, S * 0.025)
    # build-up then sneeze
    phase = t % 3.2
    pre, hit = _seg(phase, 0.6, 1.5), phase > 1.5
    R = S * 0.6
    fx, fy = cx - S * 0.1, cy + S * 0.15
    if hit:
        k = math.exp(-(phase - 1.5) * 4)
        fx -= S * 0.1 * k
        fy += S * 0.06 * k
    _face(ctx, fx, fy, R, t, eyes="squeeze" if (pre > 0.3 or hit) else "open",
          mouth="big" if hit else ("o" if pre > 0.5 else "smile"), cheeks=pre > 0.2, look=1)
    # light beam into the eyes
    ctx.move_to(sx, sy)
    ctx.line_to(fx + R * 0.1, fy - R * 0.12)
    ctx.line_to(fx + R * 0.5, fy + R * 0.12)
    ctx.close_path()
    _c(ctx, (1, 0.95, 0.6), 0.25)
    ctx.fill()
    if hit:
        k = _ease((phase - 1.5) / 0.4)
        for i in range(16):   # spray
            a = math.pi * (0.55 + 0.35 * ((i * 37) % 16) / 16)
            d = R * (0.5 + 1.0 * k * (0.5 + ((i * 53) % 10) / 20))
            ctx.arc(fx + math.cos(a) * d * 0.3 - d * 0.6, fy + R * 0.5 + math.sin(a) * d * 0.25, S * 0.025, 0, 2 * math.pi)
            _c(ctx, (0.75, 0.9, 1.0), 1 - 0.6 * k)
            ctx.fill()
        _burst(ctx, cx - S * 0.62, cy - S * 0.62, S * 0.36 * (0.6 + 0.4 * k), t, "ACHOO!", S * 0.13)


def _ear(ctx, cx, cy, S, t, p):
    lw = S * 0.03
    # side of the head
    ctx.arc(cx - S * 0.25, cy, S * 0.95, -0.35 * math.pi, 0.62 * math.pi)
    ctx.line_to(cx - S * 1.3, cy + S * 1.0)
    ctx.line_to(cx - S * 1.3, cy - S * 1.0)
    ctx.close_path()
    _ink(ctx, _skin(cx - S * 0.3, cy, S), lw)
    # big ear
    ex, ey = cx + S * 0.25, cy - S * 0.05
    ctx.move_to(ex - S * 0.1, ey - S * 0.5)
    ctx.curve_to(ex + S * 0.55, ey - S * 0.7, ex + S * 0.6, ey + S * 0.05, ex + S * 0.25, ey + S * 0.3)
    ctx.curve_to(ex + S * 0.1, ey + S * 0.45, ex + S * 0.15, ey + S * 0.65, ex - S * 0.05, ey + S * 0.62)
    ctx.curve_to(ex - S * 0.25, ey + S * 0.55, ex - S * 0.2, ey - S * 0.2, ex - S * 0.1, ey - S * 0.5)
    _ink(ctx, _skin(ex, ey, S * 0.6), lw)
    ctx.move_to(ex - S * 0.02, ey - S * 0.32)
    ctx.curve_to(ex + S * 0.35, ey - S * 0.42, ex + S * 0.35, ey + S * 0.05, ex + S * 0.12, ey + S * 0.18)
    _c(ctx, SKIN_LO)
    ctx.set_line_width(lw * 0.9)
    ctx.stroke()
    canal = (ex + S * 0.02, ey + S * 0.05)
    ctx.arc(*canal, S * 0.07, 0, 2 * math.pi)
    _c(ctx, (0.45, 0.25, 0.2))
    ctx.fill()
    # a finger comes in
    reach = _ease(_seg(t, 0.3, 1.1))
    fx = canal[0] + S * 0.12 + S * 0.9 * (1 - reach)
    fy = canal[1] + S * 0.08
    _capsule(ctx, fx, fy, fx + S * 1.2, fy + S * 0.35, S * 0.1)
    _ink(ctx, _skin(fx, fy, S * 0.4), lw)
    if reach > 0.95:
        # nerve lights up from the ear down to the throat
        k = _ease(_seg(t, 1.1, 1.8))
        pts = [(canal[0] - S * 0.05, canal[1] + S * 0.1), (cx - S * 0.1, cy + S * 0.45),
               (cx - S * 0.35, cy + S * 0.8), (cx - S * 0.55, cy + S * 1.05)]
        ctx.move_to(*pts[0])
        ctx.curve_to(*pts[1], *pts[2], *pts[3])
        ctx.set_dash([S * 0.06 * k + 0.01, S * 0.03])
        _c(ctx, YEL)
        ctx.set_line_width(S * 0.04)
        ctx.stroke()
        ctx.set_dash([])
        _glow(ctx, pts[3][0], pts[3][1], S * 0.3 * k, YEL, 0.7 * k)
        if t > 1.8:
            kk = _ease(_seg(t, 1.8, 2.1))
            _burst(ctx, cx - S * 0.62, cy - S * 0.7, S * 0.34 * kk + 1, t, "COUGH!", S * 0.12 * kk + 1)


def _heart_shape(ctx, x, y, s):
    ctx.move_to(x, y + s * 0.9)
    ctx.curve_to(x - s * 1.6, y - s * 0.1, x - s * 0.8, y - s * 1.25, x, y - s * 0.45)
    ctx.curve_to(x + s * 0.8, y - s * 1.25, x + s * 1.6, y - s * 0.1, x, y + s * 0.9)
    ctx.close_path()


def _beat(t, bpm):
    ph = (t * bpm / 60.0) % 1.0
    return 1 + 0.12 * math.exp(-ph * 9) + 0.05 * math.exp(-max(0, ph - 0.18) * 12) * (ph > 0.18)


def _heart(ctx, cx, cy, S, t, p, rate="normal"):
    bpm = {"slow": 45, "normal": 75, "fast": 130}.get(rate, 75)
    s = S * 0.42 * _beat(t, bpm)
    _glow(ctx, cx, cy - S * 0.1, S * 0.9, (1, 0.4, 0.4), 0.35)
    _heart_shape(ctx, cx, cy - S * 0.15, s)
    _ink(ctx, _radial(cx, cy - S * 0.2, s, (1, 0.55, 0.55), RED, (0.6, 0.1, 0.15)), S * 0.03)
    ctx.arc(cx - s * 0.55, cy - s * 0.75, s * 0.16, 0, 2 * math.pi)
    _c(ctx, WHITE, 0.6)
    ctx.fill()
    # ECG trace scrolling underneath
    y0, x0, x1 = cy + S * 0.72, cx - S * 1.0, cx + S * 1.0
    period = S * 2.0 * 60 / bpm / 1.6
    ctx.move_to(x0, y0)
    x = x0
    off = (t * S * 1.2) % period
    while x < x1:
        q = ((x - x0 + off) % period) / period
        yy = y0
        if 0.40 < q < 0.44:
            yy = y0 - S * 0.35 * (q - 0.40) / 0.04
        elif 0.44 <= q < 0.48:
            yy = y0 - S * 0.35 + S * 0.5 * (q - 0.44) / 0.04
        elif 0.48 <= q < 0.51:
            yy = y0 + S * 0.15 - S * 0.15 * (q - 0.48) / 0.03
        ctx.line_to(x, yy)
        x += S * 0.01
    _c(ctx, (0.3, 1.0, 0.6))
    ctx.set_line_width(S * 0.025)
    ctx.stroke()


def _cold_face(ctx, cx, cy, S, t, p):
    R = S * 0.55
    fx, fy = cx - S * 0.12, cy + S * 0.05
    _face(ctx, fx, fy, R, t, eyes="closed", mouth="puff", cheeks=True)
    # water up to the nose, with ice cubes and bubbles
    wl = fy + R * 0.05 + R * 0.03 * math.sin(t * 2)
    ctx.rectangle(cx - S * 1.2, wl, S * 2.4, S * 1.2)
    g = cairo.LinearGradient(0, wl, 0, wl + S)
    g.add_color_stop_rgba(0, 0.45, 0.8, 1.0, 0.75)
    g.add_color_stop_rgba(1, 0.15, 0.4, 0.85, 0.85)
    ctx.set_source(g)
    ctx.fill()
    ctx.move_to(cx - S * 1.2, wl)
    for i in range(25):
        x = cx - S * 1.2 + i * S * 0.1
        ctx.line_to(x, wl + S * 0.015 * math.sin(i * 1.3 + t * 5))
    _c(ctx, WHITE, 0.9)
    ctx.set_line_width(S * 0.02)
    ctx.stroke()
    for i, (ix, rot) in enumerate(((-0.9, 0.3), (0.55, -0.2), (0.95, 0.5))):
        ctx.save()
        ctx.translate(cx + ix * S, wl - S * 0.02 + S * 0.02 * math.sin(t * 2 + i))
        ctx.rotate(rot + 0.05 * math.sin(t + i))
        _rrect(ctx, -S * 0.11, -S * 0.11, S * 0.22, S * 0.22, S * 0.04)
        _ink(ctx, (0.85, 0.95, 1.0), S * 0.015, 0.9)
        ctx.restore()
    for i in range(8):
        by = wl + S * 0.9 - ((t * 0.35 + i / 8) % 1.0) * S * 0.85
        ctx.arc(fx + R * (0.1 * math.sin(i * 2.1 + t * 3)) + (i % 3 - 1) * R * 0.25, by, S * 0.02 + (i % 3) * S * 0.01, 0, 2 * math.pi)
        _c(ctx, WHITE, 0.8)
        ctx.set_line_width(S * 0.008)
        ctx.stroke()
    # heart icon slowing down
    hx, hy = cx + S * 0.78, cy - S * 0.72
    slow = _seg(t, 0.5, 3.0)
    bpm = 80 - 30 * slow
    s = S * 0.17 * _beat(t, bpm)
    _glow(ctx, hx, hy, S * 0.35, (1, 0.4, 0.4), 0.4)
    _heart_shape(ctx, hx, hy, s)
    _ink(ctx, RED, S * 0.02)
    _arrow(ctx, hx + S * 0.27, hy - S * 0.1, hx + S * 0.27, hy + S * 0.18, S * 0.03, (0.4, 0.85, 1.0))
    _text(ctx, "SLOWER", hx, hy + S * 0.33, S * 0.085, (0.6, 0.9, 1.0))


def _brain(ctx, cx, cy, S, t, p):
    R = S * 0.62
    _glow(ctx, cx, cy, S * 1.0, (1.0, 0.6, 0.85), 0.35)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(1.15, 0.92)
    ctx.arc(0, 0, R, 0, 2 * math.pi)
    ctx.restore()
    _ink(ctx, _radial(cx, cy, R, (1, 0.8, 0.88), (0.98, 0.62, 0.74), (0.8, 0.4, 0.55)), S * 0.03)
    for i in range(7):   # folds
        a = -0.9 + i * 0.3
        ctx.move_to(cx + math.cos(a + 3.6) * R * 0.2, cy + math.sin(a) * R * 0.6)
        ctx.curve_to(cx + R * (0.3 - i * 0.12), cy - R * 0.4 + i * R * 0.15, cx + R * (0.6 - i * 0.1),
                     cy + R * 0.1, cx + R * (0.9 - i * 0.25), cy + math.sin(i) * R * 0.5)
        ctx.set_source_rgba(0.6, 0.25, 0.4, 0.8)
        ctx.set_line_width(S * 0.02)
        ctx.stroke()
    ctx.move_to(cx, cy - R * 0.92)
    ctx.curve_to(cx + R * 0.05, cy - R * 0.3, cx - R * 0.05, cy + R * 0.3, cx, cy + R * 0.85)
    _c(ctx, OUT)
    ctx.set_line_width(S * 0.025)
    ctx.stroke()
    for i in range(9):   # firing sparks
        ph = (t * 1.3 + i * 0.37) % 1.0
        a = i * 2.4
        x, y = cx + math.cos(a) * R * 0.75 * ph * 1.1, cy + math.sin(a) * R * 0.6 * ph
        _glow(ctx, x, y, S * 0.08, YEL, 1 - ph)


def _stomach(ctx, cx, cy, S, t, p):
    sq = 1 + 0.05 * math.sin(t * 3)
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(sq, 2 - sq)
    ctx.move_to(-S * 0.35, -S * 0.8)
    ctx.curve_to(-S * 0.25, -S * 0.3, -S * 0.9, -S * 0.2, -S * 0.75, S * 0.35)
    ctx.curve_to(-S * 0.55, S * 0.95, S * 0.55, S * 0.85, S * 0.7, S * 0.25)
    ctx.curve_to(S * 0.8, -S * 0.1, S * 0.45, -S * 0.25, S * 0.25, -S * 0.15)
    ctx.curve_to(S * 0.05, -S * 0.05, -S * 0.05, -S * 0.4, -S * 0.1, -S * 0.8)
    ctx.close_path()
    ctx.restore()
    _ink(ctx, _radial(cx, cy, S * 0.8, (1, 0.75, 0.7), (0.95, 0.5, 0.5), (0.7, 0.3, 0.35)), S * 0.03)
    for i in range(10):
        ph = (t * 0.5 + i / 10) % 1.0
        x = cx - S * 0.45 + (i * 0.11 % 0.9) * S
        y = cy + S * 0.55 - ph * S * 0.7
        ctx.arc(x, y, S * (0.025 + 0.02 * (i % 3)), 0, 2 * math.pi)
        _c(ctx, (0.75, 1.0, 0.45), 0.85 * (1 - ph))
        ctx.fill()


# ── everyday injuries ───────────────────────────────────────────
def _curve(ctx, pts, close=False):
    """A smooth line through points (Catmull-Rom)."""
    n = len(pts)
    ctx.new_path()
    ctx.move_to(*pts[0])
    for i in range(n if close else n - 1):
        a, b, c, d = ((pts[(i + k) % n] if close else pts[max(0, min(n - 1, i + k))]) for k in (-1, 0, 1, 2))
        ctx.curve_to(b[0] + (c[0] - a[0]) / 6, b[1] + (c[1] - a[1]) / 6,
                     c[0] - (d[0] - b[0]) / 6, c[1] - (d[1] - b[1]) / 6, c[0], c[1])
    if close:
        ctx.close_path()


def _cells(ctx, x, y, w, h, t, n, col, r, a=1.0):
    """Round cells drifting inside a box."""
    for i in range(n):
        px = x + w * ((i * 0.618) % 1.0) + math.sin(t * 1.3 + i * 2.1) * r * 0.5
        py = y + h * ((i * 0.755 + 0.13) % 1.0) + math.cos(t * 1.1 + i) * r * 0.5
        ctx.arc(px, py, r * (0.8 + 0.3 * (i % 3) / 2), 0, 2 * math.pi)
        _c(ctx, col, a)
        ctx.fill_preserve()
        _c(ctx, [v * 0.6 for v in col], a)
        ctx.set_line_width(r * 0.22)
        ctx.stroke()


def _skin_slice(ctx, cx, cy, S, t, p, kind="skin"):
    """A thick block of skin cut open: outer layer, deeper layer with blood vessels, fat."""
    L, R_, top, bot = cx - S, cx + S, cy - S * 0.25, cy + S * 0.95
    grow = _ease(_seg(t, 0.2, 1.8))
    bump = {"blister": 0.62, "bruise": 0.05, "scab": 0.0, "splinter": 0.08}.get(kind, 0.0) * grow

    def surf(x, k=1.0):
        u = (x - cx) / (S * 0.62)
        return top - S * k * bump * max(0.0, 1 - u * u) ** 0.8

    ctx.save()
    _rrect(ctx, L, top - S, 2 * S, bot - top + S, S * 0.12)
    ctx.clip()
    ctx.rectangle(L, top, 2 * S, bot - top)   # deeper layer
    _c(ctx, (0.98, 0.52, 0.50))
    ctx.fill()
    ctx.rectangle(L, cy + S * 0.58, 2 * S, S)   # fat
    _c(ctx, (1.0, 0.84, 0.42))
    ctx.fill()
    for i in range(14):
        ctx.arc(L + S * 0.15 * i, cy + S * (0.68 + 0.17 * (i % 2)), S * 0.11, 0, 2 * math.pi)
        _ink(ctx, (1.0, 0.90, 0.56), S * 0.012)
    for col, dy, ph in (((0.88, 0.16, 0.20), 0.36, 0.0), ((0.30, 0.40, 0.85), 0.50, 1.4)):   # vessels
        pts = [(L + 2 * S * i / 8, cy + S * dy + math.sin(i * 1.3 + ph) * S * 0.035) for i in range(9)]
        _curve(ctx, pts)
        _c(ctx, OUT)
        ctx.set_line_width(S * 0.10)
        ctx.stroke_preserve()
        _c(ctx, col)
        ctx.set_line_width(S * 0.07)
        ctx.stroke()
    for i in range(7):   # blood moving
        x = L + ((t * 0.35 + i / 7) % 1.0) * 2 * S
        ctx.arc(x, cy + S * 0.36, S * 0.02, 0, 2 * math.pi)
        _c(ctx, (1, 0.75, 0.75))
        ctx.fill()
    if kind == "bruise":   # leaked blood, changing colour in rings as it is cleared
        ctx.save()
        ctx.rectangle(L, top, 2 * S, bot - top)
        ctx.clip()
        for r, c, d in ((0.80, (0.93, 0.80, 0.25), 1.6), (0.62, (0.35, 0.62, 0.36), 1.0),
                        (0.46, (0.42, 0.22, 0.62), 0.5), (0.26, (0.55, 0.06, 0.20), 0.1)):
            k = _ease(_seg(t, d, d + 0.9))
            _glow(ctx, cx, top + S * 0.18, S * r * 1.5 * k + 1, c, 0.95)
        ctx.restore()
        _cells(ctx, cx - S * 0.45, top + S * 0.15, S * 0.9, S * 0.4, t, 14, (0.85, 0.12, 0.18), S * 0.045, grow)
    xs = [L + 2 * S * i / 40 for i in range(41)]
    if kind == "blister":   # fluid between the lifted roof and the raw floor
        ctx.new_path()
        ctx.move_to(L, top + S * 0.12)
        for x in xs:
            ctx.line_to(x, surf(x) + S * 0.10)
        ctx.line_to(R_, top + S * 0.12)
        ctx.close_path()
        ctx.set_source(_radial(cx, top - S * 0.1, S * 0.8, (0.90, 0.98, 1.0), (0.62, 0.86, 1.0), (0.38, 0.68, 0.95)))
        ctx.fill()
        for i in range(9):
            q = (t * 0.25 + i / 9) % 1.0
            ctx.arc(cx + math.sin(i * 2.4) * S * 0.38, top + S * 0.05 - q * S * 0.45 * bump / 0.62,
                    S * (0.015 + 0.01 * (i % 3)), 0, 2 * math.pi)
            _c(ctx, WHITE, 0.8 * (1 - q))
            ctx.fill()
        for i in range(int(9 * _seg(t, 1.0, 3.0) + 0.5)):   # new skin cells laid along the floor
            ctx.arc(cx + (i - 4) * S * 0.13, top + S * 0.09, S * 0.06, 0, 2 * math.pi)
            _ink(ctx, (1.0, 0.80, 0.62), S * 0.014)
    ctx.new_path()   # outer layer
    for x in xs:
        ctx.line_to(x, surf(x))
    for x in reversed(xs):
        ctx.line_to(x, surf(x) + S * (0.10 if kind == "blister" else 0.15))
    ctx.close_path()
    _ink(ctx, _skin(cx, top - S * bump, S * 1.6), S * 0.035)
    if kind in ("scab", "splinter"):   # a wound through the outer layer
        ctx.move_to(cx - S * 0.34, top - S * 0.02)
        ctx.curve_to(cx - S * 0.15, top + S * 0.05, cx - S * 0.1, top + S * 0.42, cx, top + S * 0.44)
        ctx.curve_to(cx + S * 0.1, top + S * 0.42, cx + S * 0.15, top + S * 0.05, cx + S * 0.34, top - S * 0.02)
        ctx.close_path()
        _ink(ctx, (0.72, 0.08, 0.12), S * 0.025)
    if kind == "scab":
        for i in range(8):   # sticky threads trapping blood cells
            ctx.move_to(cx - S * 0.26 + i * S * 0.07, top + S * 0.02)
            ctx.line_to(cx + S * 0.10 - i * S * 0.03, top + S * 0.36)
            _c(ctx, (1.0, 0.88, 0.62), grow)
            ctx.set_line_width(S * 0.014)
            ctx.stroke()
        _cells(ctx, cx - S * 0.13, top + S * 0.05, S * 0.26, S * 0.24, t, 9, (0.92, 0.20, 0.22), S * 0.04)
        k = _ease(_seg(t, 0.8, 2.2))
        pts = [(cx - S * 0.46 * k, top), (cx - S * 0.3 * k, top - S * 0.13 * k), (cx - S * 0.08, top - S * 0.10 * k),
               (cx + S * 0.12, top - S * 0.16 * k), (cx + S * 0.32 * k, top - S * 0.10 * k), (cx + S * 0.46 * k, top),
               (cx, top + S * 0.07 * k)]
        _curve(ctx, pts, True)
        _ink(ctx, (0.45, 0.14, 0.10), S * 0.03)
    if kind == "splinter":
        ctx.save()
        ctx.translate(cx + S * 0.02, top + S * 0.34 - (1 - _ease(_seg(t, 0.1, 0.5))) * S)
        ctx.rotate(0.45)
        ctx.move_to(-S * 0.07, -S * 0.95)
        ctx.line_to(S * 0.08, -S * 0.90)
        ctx.line_to(0, S * 0.04)
        ctx.close_path()
        _ink(ctx, (0.72, 0.46, 0.22), S * 0.03)
        ctx.restore()
        for i in range(9):   # white blood cells close in
            a = math.pi * (0.05 + 0.9 * i / 8)
            d = S * (0.75 - 0.36 * _ease(_seg(t, 0.6, 2.4)))
            ctx.arc(cx + math.cos(a) * d, top + S * 0.24 + math.sin(a) * d * 0.55, S * 0.06, 0, 2 * math.pi)
            _ink(ctx, (0.97, 0.97, 1.0), S * 0.014)
    if kind == "skin":   # hairs standing up
        for i in range(6):
            x = L + S * (0.2 + 0.32 * i)
            ctx.move_to(x, top + S * 0.3)
            ctx.line_to(x + S * 0.16 * (1 - grow), top - S * (0.2 + 0.2 * grow))
            _c(ctx, OUT)
            ctx.set_line_width(S * 0.025)
            ctx.stroke()
    ctx.restore()


def _toenail(ctx, cx, cy, S, t, p, black=False):
    k = 0.5 + 0.5 * math.sin(t * 5)
    ctx.move_to(cx - S * 0.62, cy + S * 1.15)   # the big toe, seen from above
    ctx.curve_to(cx - S * 0.72, cy + S * 0.2, cx - S * 0.86, cy - S * 0.95, cx, cy - S * 0.98)
    ctx.curve_to(cx + S * 0.86, cy - S * 0.95, cx + S * 0.72, cy + S * 0.2, cx + S * 0.62, cy + S * 1.15)
    ctx.close_path()
    _ink(ctx, _skin(cx, cy, S * 1.3), S * 0.045)
    if not black:
        _glow(ctx, cx + S * 0.52, cy - S * 0.30, S * (0.42 + 0.06 * k), (0.95, 0.12, 0.15), 0.85)
    ctx.move_to(cx - S * 0.44, cy + S * 0.18)   # nail
    ctx.curve_to(cx - S * 0.52, cy - S * 0.35, cx - S * 0.48, cy - S * 0.80, cx, cy - S * 0.80)
    ctx.curve_to(cx + S * 0.48, cy - S * 0.80, cx + S * 0.52, cy - S * 0.35, cx + S * 0.44, cy + S * 0.18)
    ctx.curve_to(cx + S * 0.2, cy + S * 0.32, cx - S * 0.2, cy + S * 0.32, cx - S * 0.44, cy + S * 0.18)
    ctx.close_path()
    _ink(ctx, _radial(cx, cy - S * 0.3, S * 0.8, (1.0, 0.93, 0.90), (1.0, 0.80, 0.78), (0.93, 0.62, 0.62)), S * 0.04)
    if black:   # blood trapped under the nail
        _curve(ctx, [(cx - S * 0.3, cy - S * 0.1), (cx - S * 0.2, cy - S * 0.55), (cx + S * 0.12, cy - S * 0.62),
                     (cx + S * 0.33, cy - S * 0.28), (cx + S * 0.18, cy + S * 0.08), (cx - S * 0.1, cy + S * 0.12)], True)
        _c(ctx, (0.26, 0.04, 0.16), 0.92 * _ease(_seg(t, 0.2, 1.6)))
        ctx.fill()
    else:   # the corner that digs in, under a swollen fold
        ctx.move_to(cx + S * 0.40, cy - S * 0.62)
        ctx.line_to(cx + S * 0.62, cy - S * 0.40)
        ctx.line_to(cx + S * 0.44, cy - S * 0.22)
        ctx.close_path()
        _ink(ctx, (1.0, 0.95, 0.90), S * 0.035)
        _curve(ctx, [(cx + S * 0.52, cy - S * 0.66), (cx + S * (0.72 + 0.03 * k), cy - S * 0.38),
                     (cx + S * 0.56, cy - S * 0.02), (cx + S * 0.50, cy - S * 0.32)], True)
        _ink(ctx, (0.93, 0.25, 0.27), S * 0.035)
    ctx.save()   # shine
    ctx.translate(cx - S * 0.22, cy - S * 0.5)
    ctx.rotate(0.35)
    ctx.scale(0.35, 1)
    ctx.arc(0, 0, S * 0.18, 0, 2 * math.pi)
    ctx.restore()
    _c(ctx, WHITE, 0.55)
    ctx.fill()


def _open_mouth(ctx, cx, cy, S, t, p, throat=False):
    k = 1 + 0.03 * math.sin(t * 2.2)
    grow = _ease(_seg(t, 0.4, 1.8))

    def oval(rx, ry, dy=0.0):
        ctx.save()
        ctx.translate(cx, cy + dy)
        ctx.scale(rx, ry * k)
        ctx.new_sub_path()
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
    oval(S, S * 0.98)
    _ink(ctx, _radial(cx, cy, S, (1.0, 0.62, 0.60), (0.93, 0.36, 0.40), (0.78, 0.22, 0.30)), S * 0.045)   # lips
    oval(S * 0.78, S * 0.74)
    _ink(ctx, (0.55, 0.08, 0.14), S * 0.035)
    ctx.save()
    oval(S * 0.78, S * 0.74)
    ctx.clip()
    for i in range(-3, 4):   # upper teeth
        _rrect(ctx, cx + i * S * 0.2 - S * 0.095, cy - S * (0.86 - 0.02 * i * i), S * 0.19, S * 0.32, S * 0.06)
        _ink(ctx, (1.0, 0.99, 0.95), S * 0.018)
    if throat:
        for sx in (-1, 1):
            _curve(ctx, [(cx + sx * S * 0.62, cy - S * 0.42), (cx + sx * S * 0.34, cy - S * 0.20),
                         (cx + sx * S * 0.30, cy + S * 0.14), (cx + sx * S * 0.66, cy + S * 0.36)], True)
            _ink(ctx, (0.96, 0.46, 0.48), S * 0.03)
            for i in range(3):
                ctx.arc(cx + sx * S * (0.44 + 0.05 * (i % 2)), cy + S * (-0.16 + 0.16 * i),
                        S * (0.05 + 0.015 * (i % 2)) * grow + 0.1, 0, 2 * math.pi)
                _ink(ctx, (1.0, 0.95, 0.68), S * 0.014)
        ctx.move_to(cx - S * 0.10, cy - S * 0.52)   # uvula
        sw = math.sin(t * 3) * S * 0.02
        ctx.curve_to(cx - S * 0.08, cy - S * 0.2, cx - S * 0.1 + sw, cy - S * 0.08, cx + sw, cy - S * 0.08)
        ctx.curve_to(cx + S * 0.1 + sw, cy - S * 0.08, cx + S * 0.08, cy - S * 0.2, cx + S * 0.10, cy - S * 0.52)
        _ink(ctx, (0.98, 0.55, 0.56), S * 0.03)
    ctx.save()
    ctx.translate(cx, cy + S * (0.66 if throat else 0.44))
    ctx.scale(1.25, 0.85)
    ctx.arc(0, 0, S * 0.42, 0, 2 * math.pi)
    ctx.restore()
    _ink(ctx, _radial(cx, cy + S * 0.4, S * 0.5, (1.0, 0.68, 0.70), (0.96, 0.48, 0.54), (0.80, 0.32, 0.40)), S * 0.03)
    ctx.restore()
    if not throat:   # the sore on the lower lip: white crater, angry red ring
        x, y = cx + S * 0.30, cy + S * 0.78
        _glow(ctx, x, y, S * (0.34 + 0.04 * math.sin(t * 5)), (0.95, 0.05, 0.10), 0.9)
        for r, c in ((0.17, (0.86, 0.08, 0.14)), (0.115, (1.0, 0.96, 0.80))):
            ctx.save()
            ctx.translate(x, y)
            ctx.scale(1.25, 0.85)
            ctx.arc(0, 0, S * r * grow + 0.1, 0, 2 * math.pi)
            ctx.restore()
            _ink(ctx, c, S * 0.018)


def _calf(ctx, cx, cy, S, t, p):
    knot = _ease(_seg(t, 0.5, 1.1)) * (1 + 0.05 * math.sin(t * 22))   # the cramp grips and trembles
    b = S * (0.62 + 0.10 * knot)
    ctx.move_to(cx - S * 0.36, cy - S * 1.1)
    ctx.curve_to(cx - S * 0.40, cy - S * 0.3, cx - S * 0.34, cy + S * 0.5, cx - S * 0.28, cy + S * 1.1)
    ctx.line_to(cx + S * 0.14, cy + S * 1.1)
    ctx.curve_to(cx + S * 0.16, cy + S * 0.5, cx + b * 1.1, cy + S * 0.25, cx + b, cy - S * 0.25)
    ctx.curve_to(cx + b * 0.95, cy - S * 0.7, cx + S * 0.40, cy - S * 0.8, cx + S * 0.38, cy - S * 1.1)
    ctx.close_path()
    _ink(ctx, _skin(cx, cy, S * 1.2), S * 0.045)
    ctx.move_to(cx + S * 0.18, cy - S * 0.85)   # the muscle, seen through the skin
    ctx.curve_to(cx + b * 1.0, cy - S * 0.65, cx + b * 1.0, cy + S * 0.1, cx + S * 0.10, cy + S * 0.55)
    ctx.curve_to(cx - S * 0.18, cy + S * 0.1, cx - S * 0.16, cy - S * 0.5, cx + S * 0.18, cy - S * 0.85)
    ctx.close_path()
    _ink(ctx, _radial(cx + S * 0.2, cy - S * 0.2, S * 0.7, (1.0, 0.50, 0.46), (0.88, 0.22, 0.25), (0.62, 0.10, 0.16)), S * 0.035)
    for i in range(5):   # fibres bunching up
        x = cx + S * (0.0 + 0.10 * i)
        ctx.move_to(cx + S * 0.17, cy - S * 0.75)
        ctx.curve_to(x + S * 0.1 * knot, cy - S * 0.4, x + S * 0.1 * knot, cy, cx + S * 0.10, cy + S * 0.46)
        _c(ctx, (1.0, 0.72, 0.68), 0.8)
        ctx.set_line_width(S * 0.02)
        ctx.stroke()
    ctx.move_to(cx + S * 0.10, cy + S * 0.52)   # tendon
    ctx.line_to(cx + S * 0.0, cy + S * 1.05)
    _c(ctx, (1.0, 0.95, 0.85))
    ctx.set_line_width(S * 0.07)
    ctx.stroke()
    for i in range(6):   # pain marks
        a = -1.0 + i * 0.36
        r0, r1 = S * 0.86, S * (0.98 + 0.06 * math.sin(t * 12 + i))
        ctx.move_to(cx + math.cos(a) * r0, cy - S * 0.2 + math.sin(a) * r0)
        ctx.line_to(cx + math.cos(a) * r1, cy - S * 0.2 + math.sin(a) * r1)
        _c(ctx, (0.93, 0.15, 0.18), min(1.0, knot))
        ctx.set_line_width(S * 0.045)
        ctx.stroke()


DRAW = {"wrist": _wrist, "eye": _eye, "sneeze": _sneeze, "ear": _ear, "cold_face": _cold_face,
        "brain": _brain, "stomach": _stomach, "calf": _calf}
SLICES = ("blister", "bruise", "scab", "splinter", "skin")


def draw(ctx, subject, cx, cy, S, t, p, w=None, rate="normal", label=""):
    if subject == "heart":
        _heart(ctx, cx, cy, S, t, p, rate)
    elif subject == "blindspot_test":
        _blindspot_test(ctx, cx, cy, S, t, p, w)
    elif subject in SLICES:
        _skin_slice(ctx, cx, cy, S, t, p, subject)
    elif subject == "toenail":
        _toenail(ctx, cx, cy, S, t, p, black="black" in label.lower())
    elif subject in ("mouth", "tonsils"):
        _open_mouth(ctx, cx, cy, S, t, p, throat=subject == "tonsils")
    else:
        DRAW.get(subject, _brain)(ctx, cx, cy, S, t, p)
