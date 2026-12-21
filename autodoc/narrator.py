"""Dr. Bean, the channel's narrator: a shaded, outlined 2D character for close-up "talking" shots.

Big round head with soft lighting, brown side-swept hair with a tuft, round glasses, expressive brows,
a capsule-shaped white coat with a red bow tie, thin limbs. The mouth follows the real voice
(an amplitude envelope per frame) when one is given.
"""
from __future__ import annotations

import math

import cairo

OUT = (0.19, 0.12, 0.09)          # warm dark-brown outline
SKIN_HI, SKIN, SKIN_LO = (1.0, 0.93, 0.85), (0.96, 0.85, 0.75), (0.80, 0.64, 0.55)
HAIR_HI, HAIR, HAIR_LO = (0.62, 0.40, 0.25), (0.47, 0.29, 0.17), (0.33, 0.19, 0.11)
COAT_HI, COAT_LO = (0.97, 0.97, 0.96), (0.72, 0.75, 0.80)
EYE = (0.17, 0.11, 0.09)
EXPRESSIONS = ("smug", "happy", "shocked", "serious", "worried", "talk")
ACTIONS = ("talk", "point", "shrug", "think", "wave", "idle")


def _c(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)


def _outline(ctx, w):
    _c(ctx, OUT)
    ctx.set_line_width(w)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def _radial(x, y, r, hi, mid, lo, fx=-0.35, fy=-0.45):
    g = cairo.RadialGradient(x + fx * r, y + fy * r, r * 0.05, x, y, r * 1.15)
    g.add_color_stop_rgb(0, *hi)
    g.add_color_stop_rgb(0.55, *mid)
    g.add_color_stop_rgb(1, *lo)
    return g


def mouth_open(env, t, fps=30.0):
    """Mouth openness 0..1 at time t from a voice envelope (list of 0..1 per frame), or a talk cycle."""
    if env is None:
        v = 0.5 + 0.5 * math.sin(t * 13.0) * math.sin(t * 4.1 + 1.0)
        return max(0.0, min(1.0, v))
    i = int(t * fps)
    if i >= len(env) or i < 0:
        return 0.0
    return max(0.0, min(1.0, env[i]))


def head(ctx, R, t, expr="smug", m=0.0, look=0.0, seed=0, tilt=0.0):
    """Head centred at (0, 0) with radius R. m = mouth openness (0 closed)."""
    lw = R * 0.065
    ctx.save()
    ctx.rotate(tilt)
    # ears
    for sx in (-1, 1):
        ctx.arc(sx * R * 0.96, R * 0.08, R * 0.16, 0, 2 * math.pi)
        ctx.set_source(_radial(sx * R * 0.96, R * 0.08, R * 0.16, SKIN_HI, SKIN, SKIN_LO))
        ctx.fill_preserve()
        _outline(ctx, lw * 0.8)
    # face
    ctx.arc(0, 0, R, 0, 2 * math.pi)
    ctx.set_source(_radial(0, 0, R, SKIN_HI, SKIN, SKIN_LO))
    ctx.fill_preserve()
    ctx.save()
    ctx.clip()
    # soft shadow under the hairline and on the jaw
    g = cairo.LinearGradient(0, -R, 0, R)
    g.add_color_stop_rgba(0, 0.35, 0.2, 0.12, 0.25)
    g.add_color_stop_rgba(0.42, 0.35, 0.2, 0.12, 0.0)
    g.add_color_stop_rgba(0.8, 0.35, 0.2, 0.12, 0.0)
    g.add_color_stop_rgba(1, 0.35, 0.2, 0.12, 0.18)
    ctx.set_source(g)
    ctx.paint()
    for sx in (-1, 1):   # cheeks
        cg = cairo.RadialGradient(sx * R * 0.55, R * 0.3, 0, sx * R * 0.55, R * 0.3, R * 0.22)
        cg.add_color_stop_rgba(0, 1.0, 0.55, 0.5, 0.35)
        cg.add_color_stop_rgba(1, 1.0, 0.55, 0.5, 0.0)
        ctx.set_source(cg)
        ctx.paint()
    ctx.restore()
    ctx.arc(0, 0, R, 0, 2 * math.pi)
    _outline(ctx, lw)
    # hair: a cap with a side-swept fringe and a tuft
    bounce = math.sin(t * 2.3 + seed) * R * 0.02
    ctx.new_path()
    ctx.arc(0, 0, R * 1.07, math.pi - 0.08, 2 * math.pi + 0.08)
    ctx.curve_to(R * 1.0, -R * 0.1, R * 0.92, -R * 0.3, R * 0.75, -R * 0.4)
    ctx.curve_to(R * 0.5, -R * 0.52, R * 0.2, -R * 0.5, R * 0.0, -R * 0.57)
    ctx.curve_to(-R * 0.3, -R * 0.64, -R * 0.62, -R * 0.47, -R * 0.82, -R * 0.28)
    ctx.curve_to(-R * 0.95, -R * 0.15, -R * 1.0, -R * 0.05, -R * 1.07, R * 0.085)
    ctx.close_path()
    hg = cairo.LinearGradient(-R * 0.4, -R * 1.05, R * 0.3, -R * 0.2)
    hg.add_color_stop_rgb(0, *HAIR_HI)
    hg.add_color_stop_rgb(0.5, *HAIR)
    hg.add_color_stop_rgb(1, *HAIR_LO)
    ctx.set_source(hg)
    ctx.fill_preserve()
    _outline(ctx, lw)
    # tuft on top
    ctx.move_to(-R * 0.1, -R * 0.98)
    ctx.curve_to(-R * 0.05, -R * 1.28 + bounce, R * 0.3, -R * 1.32 + bounce, R * 0.42, -R * 1.12 + bounce)
    ctx.curve_to(R * 0.3, -R * 1.16 + bounce, R * 0.2, -R * 1.08, R * 0.18, -R * 0.97)
    ctx.close_path()
    ctx.set_source(hg)
    ctx.fill_preserve()
    _outline(ctx, lw * 0.85)
    # strands
    for (x0, y0, x1, y1, x2, y2) in ((R * 0.2, -R * 0.98, R * 0.32, -R * 0.78, R * 0.42, -R * 0.55),
                                     (-R * 0.35, -R * 0.92, -R * 0.2, -R * 0.8, -R * 0.05, -R * 0.66),
                                     (R * 0.6, -R * 0.82, R * 0.7, -R * 0.62, R * 0.75, -R * 0.45)):
        ctx.move_to(x0, y0)
        ctx.curve_to(x1, y1, x1, y1, x2, y2)
        _c(ctx, HAIR_LO, 0.9)
        ctx.set_line_width(lw * 0.45)
        ctx.stroke()
    # hair highlight
    ctx.arc(-R * 0.25, -R * 0.82, R * 0.32, math.pi * 1.15, math.pi * 1.55)
    _c(ctx, (1, 0.9, 0.75), 0.35)
    ctx.set_line_width(lw * 0.6)
    ctx.stroke()

    # brows
    raise_l, raise_r, tilt_l, tilt_r = {
        "smug": (0.10, -0.02, 0.12, -0.05), "happy": (0.06, 0.06, 0.0, 0.0), "shocked": (0.16, 0.16, -0.05, 0.05),
        "serious": (-0.03, -0.03, -0.18, 0.18), "worried": (0.06, 0.06, -0.2, 0.2), "talk": (0.03, 0.0, 0.05, -0.03),
    }.get(expr, (0.03, 0.0, 0.05, -0.03))
    wig = math.sin(t * 3.1 + seed) * R * 0.012 * m
    for sx, rz, tl in ((-1, raise_l, tilt_l), (1, raise_r, tilt_r)):
        bx, by = sx * R * 0.33, -R * (0.41 + rz) - wig
        ctx.save()
        ctx.translate(bx, by)
        ctx.rotate(tl * sx * -1 if sx > 0 else tl)
        ctx.move_to(-R * 0.17, R * 0.03)
        ctx.curve_to(-R * 0.08, -R * 0.05, R * 0.08, -R * 0.05, R * 0.17, R * 0.02)
        _c(ctx, HAIR_LO)
        ctx.set_line_width(R * 0.085)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
        ctx.restore()
    # eyes (blink every few seconds)
    ph = (t + seed * 0.7) % 3.7
    closed = ph < 0.12
    lid = {"smug": 0.42, "serious": 0.25, "talk": 0.12}.get(expr, 0.0)
    ey = -R * 0.08
    for sx in (-1, 1):
        ex = sx * R * 0.33 + look * R * 0.05
        if closed:
            ctx.move_to(ex - R * 0.08, ey)
            ctx.curve_to(ex - R * 0.03, ey + R * 0.04, ex + R * 0.03, ey + R * 0.04, ex + R * 0.08, ey)
            _c(ctx, EYE)
            ctx.set_line_width(R * 0.03)
            ctx.stroke()
            continue
        ry = R * (0.135 if expr == "shocked" else 0.115)
        ctx.save()
        ctx.translate(ex, ey)
        ctx.scale(R * 0.08, ry)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        _c(ctx, EYE)
        ctx.fill()
        ctx.arc(ex + R * 0.025, ey - ry * 0.4, R * 0.028, 0, 2 * math.pi)
        _c(ctx, (1, 1, 1))
        ctx.fill()
        if lid:   # heavy upper lid (smug / serious look)
            top = ey - ry
            ctx.rectangle(ex - R * 0.12, top - R * 0.02, R * 0.24, ry * 2 * lid + R * 0.02)
            ctx.set_source(_radial(0, 0, R, SKIN_HI, SKIN, SKIN_LO))
            ctx.fill()
            ctx.move_to(ex - R * 0.12, top + ry * 2 * lid)
            ctx.line_to(ex + R * 0.12, top + ry * 2 * lid - R * 0.01)
            _c(ctx, EYE)
            ctx.set_line_width(R * 0.035)
            ctx.stroke()
    # glasses
    for sx in (-1, 1):
        gx = sx * R * 0.33
        ctx.arc(gx, ey, R * 0.235, 0, 2 * math.pi)
        _c(ctx, (0.85, 0.95, 1.0), 0.10)
        ctx.fill_preserve()
        _c(ctx, OUT)
        ctx.set_line_width(R * 0.04)
        ctx.stroke()
        ctx.arc(gx, ey, R * 0.18, math.pi * 1.1, math.pi * 1.4)
        _c(ctx, (1, 1, 1), 0.55)
        ctx.set_line_width(R * 0.025)
        ctx.stroke()
    ctx.move_to(-R * 0.1, ey - R * 0.03)
    ctx.curve_to(-R * 0.04, ey - R * 0.08, R * 0.04, ey - R * 0.08, R * 0.1, ey - R * 0.03)
    _c(ctx, OUT)
    ctx.set_line_width(R * 0.035)
    ctx.stroke()
    # nose
    ctx.move_to(-R * 0.02, R * 0.12)
    ctx.curve_to(R * 0.05, R * 0.16, R * 0.06, R * 0.2, -R * 0.03, R * 0.21)
    _c(ctx, (0.55, 0.35, 0.28), 0.8)
    ctx.set_line_width(R * 0.03)
    ctx.stroke()
    # mouth
    mx, my = R * 0.02, R * 0.42
    if expr == "shocked" and m < 0.2:
        m = 0.6
    if m > 0.12:
        w = R * (0.17 if expr == "shocked" else 0.24 + 0.04 * m)
        hgt = R * (0.06 + 0.2 * m) * (1.2 if expr == "shocked" else 1.0)
        ctx.save()
        ctx.translate(mx, my)
        ctx.move_to(-w, 0)
        ctx.curve_to(-w * 0.9, -hgt * 0.5, w * 0.9, -hgt * 0.5, w, 0)
        ctx.curve_to(w * 0.85, hgt * 1.1, -w * 0.85, hgt * 1.1, -w, 0)
        ctx.close_path()
        _c(ctx, (0.30, 0.08, 0.09))
        ctx.fill_preserve()
        ctx.save()
        ctx.clip()
        ctx.rectangle(-w, -hgt, 2 * w, hgt * 0.55)   # teeth
        _c(ctx, (0.98, 0.97, 0.94))
        ctx.fill()
        ctx.arc(0, hgt * 0.95, w * 0.55, 0, 2 * math.pi)   # tongue
        _c(ctx, (0.88, 0.42, 0.42))
        ctx.fill()
        ctx.restore()
        ctx.move_to(-w, 0)
        ctx.curve_to(-w * 0.9, -hgt * 0.5, w * 0.9, -hgt * 0.5, w, 0)
        ctx.curve_to(w * 0.85, hgt * 1.1, -w * 0.85, hgt * 1.1, -w, 0)
        ctx.close_path()
        _outline(ctx, R * 0.04)
        ctx.restore()
    else:
        ctx.save()
        ctx.translate(mx, my)
        if expr in ("happy",):
            ctx.move_to(-R * 0.22, -R * 0.03)
            ctx.curve_to(-R * 0.1, R * 0.14, R * 0.1, R * 0.14, R * 0.22, -R * 0.03)
        elif expr == "worried":
            ctx.move_to(-R * 0.18, R * 0.03)
            ctx.curve_to(-R * 0.06, -R * 0.04, R * 0.06, R * 0.06, R * 0.18, -R * 0.01)
        elif expr == "serious":
            ctx.move_to(-R * 0.16, R * 0.01)
            ctx.line_to(R * 0.16, R * 0.0)
        else:   # smug half-smile
            ctx.move_to(-R * 0.2, R * 0.02)
            ctx.curve_to(-R * 0.05, R * 0.1, R * 0.12, R * 0.06, R * 0.24, -R * 0.07)
        _c(ctx, OUT)
        ctx.set_line_width(R * 0.05)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
        ctx.restore()
    ctx.restore()


def _limb(ctx, pts, w):
    ctx.move_to(*pts[0])
    if len(pts) == 3:
        ctx.curve_to(pts[1][0], pts[1][1], pts[1][0], pts[1][1], pts[2][0], pts[2][1])
    else:
        ctx.line_to(*pts[1])
    _c(ctx, OUT)
    ctx.set_line_width(w)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()


def _hand(ctx, x, y, r):
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source(_radial(x, y, r, SKIN_HI, SKIN, SKIN_LO))
    ctx.fill_preserve()
    _outline(ctx, r * 0.35)


def figure(ctx, R, t, expr="smug", action="talk", m=0.0, seed=0, look=0.0):
    """Whole narrator with the head centred at (0, 0), radius R. Body and legs go below."""
    lw = R * 0.065
    bob = math.sin(t * 2.0 + seed) * R * 0.015 + m * R * 0.02
    breathe = 1 + 0.01 * math.sin(t * 1.6)
    top, bw, bh = R * 0.78, R * 0.66, R * 2.2
    bottom = top + bh
    # legs
    for sx in (-1, 1):
        _limb(ctx, [(sx * R * 0.3, bottom - R * 0.2), (sx * R * 0.42, bottom + R * 0.6), (sx * R * 0.62, bottom + R * 1.15)], lw * 1.05)
        ctx.save()
        ctx.translate(sx * R * 0.72, bottom + R * 1.18)
        ctx.scale(R * 0.2, R * 0.09)
        ctx.arc(0, 0, 1, 0, 2 * math.pi)
        ctx.restore()
        _c(ctx, (0.15, 0.10, 0.08))
        ctx.fill()
    # arm targets per action (relative to shoulders)
    sh = [(-bw * 0.92, top + R * 0.45), (bw * 0.92, top + R * 0.45)]
    sw = math.sin(t * 2.6 + seed) * R * 0.06
    hands = {
        "talk": [(-bw * 1.45, top + R * 1.35 + sw), (bw * 1.5, top + R * 1.05 - sw * 1.5)],
        "point": [(-bw * 1.35, top + R * 1.55), (bw * 2.6, top - R * 0.2 + sw * 0.3)],
        "shrug": [(-bw * 1.9, top + R * 0.55 + sw * 0.3), (bw * 1.9, top + R * 0.55 - sw * 0.3)],
        "think": [(-bw * 1.4, top + R * 1.5), (R * 0.25, R * 0.82)],
        "wave": [(-bw * 1.35, top + R * 1.5), (bw * 1.95 + sw, -R * 0.35)],
        "idle": [(-bw * 1.3, top + R * 1.6), (bw * 1.3, top + R * 1.6)],
    }.get(action, [(-bw * 1.3, top + R * 1.6), (bw * 1.3, top + R * 1.6)])
    # back arm first
    for (sx0, sy0), (hx, hy) in zip(sh, hands):
        ex = (sx0 + hx) / 2 + (R * 0.25 if hx > 0 else -R * 0.25)
        ey = (sy0 + hy) / 2 + R * 0.15
        _limb(ctx, [(sx0, sy0), (ex, ey), (hx, hy)], lw * 1.05)
    # body: capsule coat
    ctx.save()
    ctx.scale(breathe, 1)
    x0, y0 = -bw, top
    r = bw * 0.95
    ctx.new_path()
    ctx.move_to(x0, y0 + r)
    ctx.arc(0, y0 + r, bw, math.pi, 2 * math.pi)
    ctx.line_to(bw, bottom - r * 0.6)
    ctx.curve_to(bw, bottom + r * 0.05, -bw, bottom + r * 0.05, -bw, bottom - r * 0.6)
    ctx.close_path()
    g = cairo.LinearGradient(-bw, top, bw, bottom)
    g.add_color_stop_rgb(0, *COAT_HI)
    g.add_color_stop_rgb(1, *COAT_LO)
    ctx.set_source(g)
    ctx.fill_preserve()
    path = ctx.copy_path()
    _outline(ctx, lw)
    ctx.append_path(path)
    ctx.clip()
    # shirt V, lapels, buttons, stethoscope
    ctx.move_to(-R * 0.26, top)
    ctx.line_to(0, top + R * 0.75)
    ctx.line_to(R * 0.26, top)
    ctx.close_path()
    _c(ctx, (0.12, 0.62, 0.60))
    ctx.fill()
    for sx in (-1, 1):
        ctx.move_to(sx * R * 0.26, top - R * 0.02)
        ctx.line_to(0, top + R * 0.78)
        ctx.line_to(sx * R * 0.42, top + R * 0.5)
        _outline(ctx, lw * 0.5)
    for k in range(2):
        ctx.arc(R * 0.03, top + R * (1.15 + k * 0.45), R * 0.045, 0, 2 * math.pi)
        _c(ctx, (0.6, 0.62, 0.68))
        ctx.fill()
    ctx.arc(0, top + R * 0.1, R * 0.5, 0.25, math.pi - 0.25)
    _c(ctx, (0.30, 0.32, 0.38))
    ctx.set_line_width(lw * 0.55)
    ctx.stroke()
    ctx.arc(R * 0.42, top + R * 0.62, R * 0.08, 0, 2 * math.pi)
    _c(ctx, (0.75, 0.77, 0.82))
    ctx.fill_preserve()
    _outline(ctx, lw * 0.4)
    ctx.restore()
    # bow tie
    for sx in (-1, 1):
        ctx.move_to(0, top + R * 0.05)
        ctx.line_to(sx * R * 0.2, top - R * 0.05)
        ctx.line_to(sx * R * 0.2, top + R * 0.16)
        ctx.close_path()
        ctx.set_source(_radial(sx * R * 0.1, top + R * 0.05, R * 0.2, (1.0, 0.45, 0.45), (0.85, 0.15, 0.2), (0.6, 0.08, 0.12)))
        ctx.fill_preserve()
        _outline(ctx, lw * 0.5)
    ctx.arc(0, top + R * 0.05, R * 0.055, 0, 2 * math.pi)
    _c(ctx, (0.7, 0.1, 0.15))
    ctx.fill_preserve()
    _outline(ctx, lw * 0.4)
    # hands
    for hx, hy in hands:
        _hand(ctx, hx, hy, R * 0.11)
    # head on top
    ctx.save()
    ctx.translate(0, bob)
    tilt = math.sin(t * 1.3 + seed) * 0.035 + (0.06 if action == "think" else 0) + (-0.05 if expr == "smug" else 0)
    head(ctx, R, t, expr, m, look, seed, tilt)
    ctx.restore()
    if action == "think":   # front hand on the chin again, over the head outline
        _hand(ctx, hands[1][0], hands[1][1], R * 0.11)


# ── the narrator's room ─────────────────────────────────────────
# Bright rooms for Shorts: (wall top, wall bottom, rail, floor top, floor bottom, rug A, rug B)
BRIGHT_ROOMS = [
    ((1.00, 0.80, 0.36), (0.98, 0.62, 0.30), (0.93, 0.48, 0.22), (0.62, 0.36, 0.22), (0.45, 0.24, 0.14), (0.16, 0.68, 0.70), (0.98, 0.93, 0.75)),
    ((0.36, 0.78, 0.96), (0.22, 0.56, 0.90), (0.16, 0.42, 0.78), (0.70, 0.45, 0.28), (0.50, 0.30, 0.18), (1.00, 0.72, 0.25), (1.00, 0.95, 0.80)),
    ((0.98, 0.55, 0.62), (0.86, 0.36, 0.52), (0.72, 0.24, 0.42), (0.62, 0.38, 0.26), (0.44, 0.25, 0.16), (0.30, 0.80, 0.72), (1.00, 0.92, 0.80)),
    ((0.52, 0.88, 0.62), (0.26, 0.70, 0.52), (0.16, 0.55, 0.42), (0.68, 0.42, 0.26), (0.48, 0.28, 0.17), (0.98, 0.50, 0.40), (1.00, 0.95, 0.82)),
]


def room(ctx, w, h, floor_y, seed=0, bright=False):
    """A room: dark panelled wall (or a bright coloured one), wooden floor with a round rug, a hanging bulb."""
    pal = BRIGHT_ROOMS[seed % len(BRIGHT_ROOMS)] if bright else None
    g = cairo.LinearGradient(0, 0, 0, floor_y)
    g.add_color_stop_rgb(0, *(pal[0] if pal else (0.10, 0.13, 0.12)))
    g.add_color_stop_rgb(1, *(pal[1] if pal else (0.20, 0.25, 0.22)))
    ctx.set_source(g)
    ctx.rectangle(0, 0, w, floor_y)
    ctx.fill()
    step = w / 7
    for i in range(1, 7):   # wall panels
        ctx.rectangle(i * step - step * 0.42, floor_y * 0.55, step * 0.84, floor_y * 0.38)
        _c(ctx, (0, 0, 0), 0.12)
        ctx.set_line_width(max(2, w * 0.004))
        ctx.stroke()
    ctx.rectangle(0, floor_y * 0.5, w, h * 0.012)   # dado rail
    _c(ctx, pal[2] if pal else (0.30, 0.34, 0.31))
    ctx.fill()
    # framed poster: a simple heart diagram
    px, py, pw = w * 0.8, floor_y * 0.28, w * 0.16
    ctx.rectangle(px - pw / 2, py - pw * 0.65, pw, pw * 1.3)
    _c(ctx, (0.36, 0.24, 0.15))
    ctx.fill()
    ctx.rectangle(px - pw * 0.4, py - pw * 0.55, pw * 0.8, pw * 1.1)
    _c(ctx, (0.85, 0.80, 0.70))
    ctx.fill()
    ctx.save()
    ctx.translate(px, py - pw * 0.05)
    s = pw * 0.2
    ctx.move_to(0, s * 1.2)
    ctx.curve_to(-s * 2.2, -s * 0.2, -s * 1.0, -s * 1.6, 0, -s * 0.6)
    ctx.curve_to(s * 1.0, -s * 1.6, s * 2.2, -s * 0.2, 0, s * 1.2)
    _c(ctx, (0.75, 0.25, 0.25))
    ctx.fill()
    ctx.restore()
    # floor
    g = cairo.LinearGradient(0, floor_y, 0, h)
    g.add_color_stop_rgb(0, *(pal[3] if pal else (0.30, 0.20, 0.13)))
    g.add_color_stop_rgb(1, *(pal[4] if pal else (0.20, 0.13, 0.08)))
    ctx.set_source(g)
    ctx.rectangle(0, floor_y, w, h - floor_y)
    ctx.fill()
    for i in range(14):   # planks
        y = floor_y + (h - floor_y) * (i / 14) ** 1.6
        ctx.move_to(0, y)
        ctx.line_to(w, y)
        _c(ctx, (0, 0, 0), 0.12)
        ctx.set_line_width(max(1.5, w * 0.002))
        ctx.stroke()
    # round rug with rings
    cx, cy = w * 0.5, floor_y + (h - floor_y) * 0.45
    ra, rb = (pal[5], pal[6]) if pal else ((0.55, 0.38, 0.22), (0.86, 0.72, 0.52))
    for k, col in enumerate((ra, rb, ra, rb, ra)):
        rr = min(w, h * 0.75) * (0.62 - k * 0.11)
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(1, 0.26)
        ctx.arc(0, 0, rr, 0, 2 * math.pi)
        ctx.restore()
        _c(ctx, col)
        ctx.fill()
    # bulb cord
    ctx.move_to(w * 0.5, 0)
    ctx.line_to(w * 0.5, h * 0.045)
    _c(ctx, (0.05, 0.05, 0.05))
    ctx.set_line_width(max(2, w * 0.004))
    ctx.stroke()


def light(ctx, w, h, t, strength=1.0):
    """Animated lighting over the room: the bulb, its warm cone, and a vignette."""
    bx, by = w * 0.5, h * 0.06
    flick = 1 + 0.03 * math.sin(t * 23) * math.sin(t * 7.3)
    # cone of light
    ctx.move_to(bx - w * 0.04, by)
    ctx.line_to(bx + w * 0.04, by)
    ctx.line_to(bx + w * 0.62, h * 0.95)
    ctx.line_to(bx - w * 0.62, h * 0.95)
    ctx.close_path()
    g = cairo.LinearGradient(0, by, 0, h * 0.95)
    g.add_color_stop_rgba(0, 1.0, 0.92, 0.70, 0.30 * strength * flick)
    g.add_color_stop_rgba(1, 1.0, 0.92, 0.70, 0.0)
    ctx.set_source(g)
    ctx.fill()
    # bulb glow
    g = cairo.RadialGradient(bx, by + h * 0.012, 0, bx, by + h * 0.012, w * 0.22)
    g.add_color_stop_rgba(0, 1.0, 0.95, 0.80, 0.95 * flick)
    g.add_color_stop_rgba(0.15, 1.0, 0.85, 0.55, 0.45 * flick)
    g.add_color_stop_rgba(1, 1.0, 0.8, 0.5, 0.0)
    ctx.set_source(g)
    ctx.arc(bx, by + h * 0.012, w * 0.22, 0, 2 * math.pi)
    ctx.fill()
    ctx.save()
    ctx.translate(bx, by + h * 0.012)
    ctx.scale(w * 0.03, w * 0.038)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    _c(ctx, (1.0, 0.97, 0.88))
    ctx.fill()


def key_light(ctx, w, h, cx, cy, r, t, shade=0.35):
    """Warm light from the bulb falling on the character (add over him), plus a darker lower frame."""
    flick = 1 + 0.03 * math.sin(t * 23) * math.sin(t * 7.3)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_SOFT_LIGHT)
    g = cairo.RadialGradient(cx, cy - r * 0.6, 0, cx, cy - r * 0.6, r * 2.2)
    g.add_color_stop_rgba(0, 1.0, 0.9, 0.65, 0.55 * flick)
    g.add_color_stop_rgba(1, 1.0, 0.9, 0.65, 0.0)
    ctx.set_source(g)
    ctx.paint()
    ctx.restore()
    g = cairo.LinearGradient(0, h * 0.55, 0, h)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, shade)
    ctx.set_source(g)
    ctx.paint()


def vignette(ctx, w, h, amount=0.55):
    g = cairo.RadialGradient(w / 2, h * 0.45, min(w, h) * 0.35, w / 2, h * 0.45, max(w, h) * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, amount)
    ctx.set_source(g)
    ctx.paint()
