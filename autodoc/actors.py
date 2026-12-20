"""Animated 2D characters and objects, drawn with cairo in a flat explainer style.

Every actor is drawn centred on (0, 0) inside a box of height `s`, at time `t` (seconds), and keeps
moving on its own (blinking, beating, breathing, steaming...). Call `draw(ctx, name, s, t, action, opts)`.
"""
from __future__ import annotations

import math

import cairo

from .gfx import CORAL, TEAL, TEXT, YELLOW, clamp, ellipse, glow, rgba, rounded_rect

SKIN_TONES = [(0.98, 0.80, 0.66), (0.87, 0.65, 0.49), (0.68, 0.47, 0.33), (0.47, 0.32, 0.22)]
SHIRTS = [TEAL, (0.36, 0.60, 1.00), CORAL, (0.72, 0.52, 1.0), YELLOW]
DARK = (0.10, 0.10, 0.16)
WHITE = (1, 1, 1)
PINK = (1.0, 0.62, 0.72)
RED = (0.93, 0.27, 0.33)
GREEN = (0.45, 0.85, 0.45)
BROWN = (0.45, 0.28, 0.18)
WATER = (0.40, 0.72, 1.00)

ACTIONS = {
    "person": ("idle", "wave", "drink", "eat", "run", "sleep", "think", "stressed", "yawn", "happy", "tired", "exercise", "talk"),
    "brain": ("pulse", "spark", "sleepy"),
    "cell": ("idle", "happy", "sad", "eat"),
}


# ── small shared bits ───────────────────────────────────────────
def _sparkles(ctx, s, t, n=5, color=YELLOW, radius=0.45):
    for i in range(n):
        a = i * 2 * math.pi / n + t * 0.6
        tw = 0.5 + 0.5 * math.sin(t * 4 + i * 1.7)
        x, y = math.cos(a) * s * radius, math.sin(a) * s * radius
        r = s * 0.035 * (0.5 + tw)
        rgba(ctx, color, 0.4 + 0.6 * tw)
        ctx.move_to(x, y - r)
        for k in range(1, 8):
            ang = -math.pi / 2 + k * math.pi / 4
            rr = r if k % 2 == 0 else r * 0.35
            ctx.line_to(x + math.cos(ang) * rr, y + math.sin(ang) * rr)
        ctx.close_path()
        ctx.fill()


def _zzz(ctx, s, t, x0, y0):
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    for i in range(3):
        f = (t * 0.45 + i / 3) % 1
        ctx.set_font_size(s * (0.07 + 0.06 * f))
        rgba(ctx, TEXT, math.sin(f * math.pi))
        ctx.move_to(x0 + f * s * 0.25, y0 - f * s * 0.2)
        ctx.show_text("Z")


def _sweat(ctx, s, t, x0, y0):
    for i in range(2):
        f = (t * 0.8 + i * 0.5) % 1
        x, y = x0 + i * s * 0.05, y0 + f * s * 0.2
        rgba(ctx, WATER, 1 - f)
        ctx.move_to(x, y - s * 0.03)
        ctx.curve_to(x + s * 0.025, y, x + s * 0.02, y + s * 0.025, x, y + s * 0.025)
        ctx.curve_to(x - s * 0.02, y + s * 0.025, x - s * 0.025, y, x, y - s * 0.03)
        ctx.fill()


def _limb(ctx, root, target, l1, l2, color, width, outward=1):
    """Two-segment limb from root reaching for target (simple IK)."""
    rx, ry = root
    dx, dy = target[0] - rx, target[1] - ry
    d = clamp(math.hypot(dx, dy), abs(l1 - l2) + 1e-3, l1 + l2 - 1e-3)
    th = math.atan2(dy, dx)
    phi = math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    ang = th - phi * outward
    ex, ey = rx + l1 * math.cos(ang), ry + l1 * math.sin(ang)
    hx, hy = rx + d * math.cos(th), ry + d * math.sin(th)
    rgba(ctx, color)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(rx, ry)
    ctx.line_to(ex, ey)
    ctx.line_to(hx, hy)
    ctx.stroke()
    return hx, hy


def _face(ctx, s, t, cx, cy, r, mood="smile", eye_color=DARK, sleepy=False):
    blink = (t % 3.3) < 0.13
    ey = cy - r * 0.12
    for sx in (-1, 1):
        ex = cx + sx * r * 0.36
        if sleepy or blink:
            rgba(ctx, eye_color)
            ctx.set_line_width(r * 0.07)
            ctx.move_to(ex - r * 0.12, ey)
            ctx.line_to(ex + r * 0.12, ey)
            ctx.stroke()
        else:
            ellipse(ctx, ex, ey, r * 0.10, r * 0.13)
            rgba(ctx, eye_color)
            ctx.fill()
            ellipse(ctx, ex + r * 0.03, ey - r * 0.04, r * 0.035, r * 0.035)
            rgba(ctx, WHITE)
            ctx.fill()
    my = cy + r * 0.28
    rgba(ctx, eye_color)
    ctx.set_line_width(r * 0.07)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if mood == "open":
        ellipse(ctx, cx, my + r * 0.05, r * 0.16, r * 0.2)
        ctx.fill()
    elif mood == "sad":
        ctx.arc_negative(cx, my + r * 0.25, r * 0.22, -0.4, -math.pi + 0.4)
        ctx.stroke()
    elif mood == "flat":
        ctx.move_to(cx - r * 0.15, my + r * 0.05)
        ctx.line_to(cx + r * 0.15, my + r * 0.05)
        ctx.stroke()
    else:
        ctx.arc(cx, my - r * 0.08, r * 0.22, 0.45, math.pi - 0.45)
        ctx.stroke()


# ── person ──────────────────────────────────────────────────────
def person(ctx, s, t, action="idle", opts=None):
    opts = opts or {}
    seed = int(opts.get("seed", 0))
    skin = SKIN_TONES[seed % len(SKIN_TONES)]
    shirt = SHIRTS[seed % len(SHIRTS)]
    pants = (0.20, 0.24, 0.36)
    u = s
    bob = math.sin(t * 2.2) * u * 0.006
    x_jit = math.sin(t * 40) * u * 0.006 if action == "stressed" else 0
    jump = abs(math.sin(t * 4)) * u * 0.06 if action == "happy" else 0
    if action == "run":
        bob = abs(math.sin(t * 9)) * u * -0.025
    lean = 0.0
    if action == "tired":
        lean = u * 0.02
    ctx.save()
    ctx.translate(x_jit, bob - jump)
    # ground shadow
    ctx.save()
    ctx.translate(-x_jit, -(bob - jump))
    ellipse(ctx, 0, u * 0.47, u * 0.2, u * 0.03)
    rgba(ctx, (0, 0, 0), 0.25)
    ctx.fill()
    ctx.restore()
    if action == "sleep":   # lying in bed instead
        ctx.restore()
        bed(ctx, s, t, "sleep", {"skin": skin, "shirt": shirt})
        return
    hip = (0, u * 0.12)
    shoulder_y = -u * 0.09
    head_c = (lean, -u * 0.27)
    # legs
    leg_w = u * 0.07
    if action == "run":
        ph = t * 9
        feet = [(-u * 0.02 + math.sin(ph) * u * 0.16, u * 0.44 - max(0, math.cos(ph)) * u * 0.08),
                (u * 0.02 - math.sin(ph) * u * 0.16, u * 0.44 - max(0, -math.cos(ph)) * u * 0.08)]
    else:
        feet = [(-u * 0.07, u * 0.45), (u * 0.07, u * 0.45)]
    for side, foot in zip((-1, 1), feet):
        _limb(ctx, (hip[0] + side * u * 0.05, hip[1]), foot, u * 0.17, u * 0.17, pants, leg_w, outward=-side)
        ellipse(ctx, foot[0] + side * u * 0.015, foot[1] + u * 0.01, u * 0.045, u * 0.022)
        rgba(ctx, DARK)
        ctx.fill()
    # torso
    rgba(ctx, shirt)
    rounded_rect(ctx, -u * 0.13 + lean * 0.5, -u * 0.13, u * 0.26, u * 0.29, u * 0.08)
    ctx.fill()
    # arms: hand targets per action
    cyc = (t % 2.6) / 2.6
    to_mouth = clamp(math.sin(cyc * math.pi) * 1.6)
    down = [(-u * 0.17, u * 0.11 + math.sin(t * 2) * u * 0.005), (u * 0.17, u * 0.11 + math.sin(t * 2 + 1) * u * 0.005)]
    hands = list(down)
    if action == "wave":
        hands[1] = (u * 0.30 + math.sin(t * 7) * u * 0.05, -u * 0.36)
    elif action in ("drink", "eat"):
        hands[1] = (down[1][0] + (u * 0.07 - down[1][0]) * to_mouth, down[1][1] + (-u * 0.20 - down[1][1]) * to_mouth)
    elif action == "run":
        ph = t * 9
        hands = [(-u * 0.15 - math.sin(ph) * u * 0.09, u * 0.02), (u * 0.15 + math.sin(ph) * u * 0.09, u * 0.02)]
    elif action == "think":
        hands[1] = (u * 0.05, -u * 0.17)
    elif action in ("yawn", "happy"):
        up = 0.5 + 0.5 * math.sin(t * (2 if action == "yawn" else 4))
        hands = [(-u * 0.27, -u * 0.30 - up * u * 0.12), (u * 0.27, -u * 0.30 - up * u * 0.12)]
    elif action == "exercise":
        lift = 0.5 + 0.5 * math.sin(t * 3)
        hands = [(-u * 0.24, -u * 0.05 - lift * u * 0.33), (u * 0.24, -u * 0.05 - lift * u * 0.33)]
    elif action == "stressed":
        hands = [(-u * 0.13, -u * 0.37), (u * 0.13, -u * 0.37)]
    elif action == "talk":
        hands[1] = (u * 0.22 + math.sin(t * 3) * u * 0.03, -u * 0.02 + math.sin(t * 4) * u * 0.03)
    elif action == "tired":
        hands = [(-u * 0.15, u * 0.15), (u * 0.15, u * 0.15)]
    hand_pts = []
    for side, target in zip((-1, 1), hands):
        hand_pts.append(_limb(ctx, (side * u * 0.12, shoulder_y), target, u * 0.15, u * 0.15, shirt, u * 0.065,
                              outward=side))
    for hx, hy in hand_pts:
        ctx.arc(hx, hy, u * 0.035, 0, 2 * math.pi)
        rgba(ctx, skin)
        ctx.fill()
    # held items
    hx, hy = hand_pts[1]
    item = opts.get("item")
    if action in ("drink", "eat") and not item:
        item = "coffee" if action == "drink" else "apple"
    if action == "exercise":
        for hx2, hy2 in hand_pts:
            ctx.save()
            ctx.translate(hx2, hy2)
            dumbbell(ctx, u * 0.22, t, "", {})
            ctx.restore()
    elif item and item in ACTORS and item != "person":
        ctx.save()
        ctx.translate(hx + u * 0.03, hy - u * 0.03)
        ACTORS[item](ctx, u * 0.2, t, "", {})
        ctx.restore()
    # neck + head
    rgba(ctx, skin)
    rounded_rect(ctx, -u * 0.03 + lean, -u * 0.17, u * 0.06, u * 0.06, u * 0.02)
    ctx.fill()
    hx0, hy0 = head_c
    tilt = 0.12 if action == "tired" else (math.sin(t * 1.5) * 0.04)
    ctx.save()
    ctx.translate(hx0, hy0)
    ctx.rotate(tilt)
    ctx.arc(0, 0, u * 0.12, 0, 2 * math.pi)
    rgba(ctx, skin)
    ctx.fill()
    # hair
    rgba(ctx, DARK if seed % 2 == 0 else BROWN)
    ctx.arc(0, -u * 0.01, u * 0.125, math.pi * 1.02, math.pi * 1.98)
    ctx.close_path()
    ctx.fill()
    mood = {"yawn": "open", "talk": "open" if (t * 6) % 1 < 0.5 else "smile", "stressed": "flat",
            "tired": "flat", "sad": "sad"}.get(action, "smile")
    if action == "yawn" and math.sin(t * 2) < 0:
        mood = "flat"
    if action in ("drink", "eat") and to_mouth > 0.8:
        mood = "open"
    _face(ctx, s, t, 0, u * 0.01, u * 0.12, mood, sleepy=action == "tired")
    if action == "stressed":   # worried brows
        rgba(ctx, DARK)
        ctx.set_line_width(u * 0.012)
        for sx in (-1, 1):
            ctx.move_to(sx * u * 0.07, -u * 0.045)
            ctx.line_to(sx * u * 0.02, -u * 0.03)
            ctx.stroke()
    ctx.restore()
    if action == "stressed":
        _sweat(ctx, s, t, u * 0.13, -u * 0.36)
    if action == "tired":
        _zzz(ctx, s, t, u * 0.12, -u * 0.38)
    if action == "happy":
        _sparkles(ctx, s, t, 6, YELLOW, 0.42)
    if action == "run":   # speed lines
        for i in range(4):
            f = (t * 3 + i / 4) % 1
            rgba(ctx, TEXT, 0.35 * (1 - f))
            ctx.set_line_width(u * 0.01)
            y = -u * 0.2 + i * u * 0.13
            ctx.move_to(-u * 0.25 - f * u * 0.3, y)
            ctx.line_to(-u * 0.4 - f * u * 0.3, y)
            ctx.stroke()
    ctx.restore()


# ── body parts ──────────────────────────────────────────────────
def brain(ctx, s, t, action="pulse", opts=None):
    k = 1 + 0.03 * math.sin(t * 2.5)
    ctx.save()
    ctx.scale(k, k)
    if action == "spark":
        glow(ctx, 0, 0, s * 0.55, YELLOW, 0.25 + 0.15 * math.sin(t * 8))
    lobes = [(-0.17, -0.05, 0.17), (-0.05, -0.15, 0.17), (0.1, -0.13, 0.17), (0.2, 0.0, 0.15),
             (0.08, 0.08, 0.16), (-0.12, 0.08, 0.16)]
    for x, y, r in lobes:
        ctx.arc(x * s, y * s, r * s, 0, 2 * math.pi)
        ctx.new_sub_path()
    rgba(ctx, PINK)
    ctx.fill()
    rgba(ctx, (0.85, 0.42, 0.55))
    ctx.set_line_width(s * 0.02)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for x, y, r, a0, a1 in [(-0.12, -0.05, 0.08, 3.6, 5.6), (0.05, -0.08, 0.09, 3.3, 5.5), (0.12, 0.05, 0.08, 0.3, 2.4),
                            (-0.08, 0.08, 0.07, 0.2, 2.6), (0.0, 0.0, 0.05, 1.0, 4.0)]:
        ctx.arc(x * s, y * s, r * s, a0, a1)
        ctx.stroke()
    # stem
    rgba(ctx, (0.95, 0.55, 0.65))
    rounded_rect(ctx, s * 0.02, s * 0.16, s * 0.08, s * 0.16, s * 0.04)
    ctx.fill()
    ctx.restore()
    if action == "spark":
        for i in range(4):
            a = i * math.pi / 2 + 0.5 + t * 0.4
            if math.sin(t * 9 + i * 2) > -0.2:
                x, y = math.cos(a) * s * 0.42, math.sin(a) * s * 0.36
                rgba(ctx, YELLOW)
                ctx.move_to(x, y - s * 0.07)
                ctx.line_to(x - s * 0.03, y)
                ctx.line_to(x + s * 0.01, y)
                ctx.line_to(x - s * 0.02, y + s * 0.07)
                ctx.line_to(x + s * 0.04, y - s * 0.01)
                ctx.line_to(x, y - s * 0.01)
                ctx.close_path()
                ctx.fill()
    if action == "sleepy":
        _zzz(ctx, s, t, s * 0.25, -s * 0.25)


def heart(ctx, s, t, action="", opts=None):
    ph = t % 1.0
    beat = 1 + 0.13 * math.exp(-((ph - 0.08) ** 2) / 0.002) + 0.07 * math.exp(-((ph - 0.3) ** 2) / 0.002)
    glow(ctx, 0, 0, s * 0.6 * beat, RED, 0.25)
    ctx.save()
    ctx.scale(beat, beat)
    r = s * 0.38
    ctx.move_to(0, r * 0.95)
    ctx.curve_to(-r * 1.3, r * 0.1, -r * 0.75, -r * 0.95, 0, -r * 0.45)
    ctx.curve_to(r * 0.75, -r * 0.95, r * 1.3, r * 0.1, 0, r * 0.95)
    rgba(ctx, RED)
    ctx.fill()
    ellipse(ctx, -r * 0.42, -r * 0.35, r * 0.16, r * 0.1)
    rgba(ctx, WHITE, 0.4)
    ctx.fill()
    ctx.restore()


def lungs(ctx, s, t, action="", opts=None):
    br = 1 + 0.09 * math.sin(t * 1.8)
    rgba(ctx, (0.85, 0.85, 0.92))
    ctx.set_line_width(s * 0.05)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, -s * 0.42)
    ctx.line_to(0, -s * 0.12)
    ctx.move_to(0, -s * 0.12)
    ctx.line_to(-s * 0.1, -s * 0.02)
    ctx.move_to(0, -s * 0.12)
    ctx.line_to(s * 0.1, -s * 0.02)
    ctx.stroke()
    for sx in (-1, 1):
        ctx.save()
        ctx.translate(sx * s * 0.2, s * 0.08)
        ctx.scale(br, br)
        ellipse(ctx, 0, 0, s * 0.17, s * 0.3)
        rgba(ctx, (1.0, 0.55, 0.6))
        ctx.fill()
        ctx.restore()


def stomach(ctx, s, t, action="", opts=None):
    w = 1 + 0.04 * math.sin(t * 3)
    ctx.save()
    ctx.scale(w, 2 - w)
    ctx.move_to(-s * 0.05, -s * 0.4)
    ctx.curve_to(-s * 0.1, -s * 0.1, -s * 0.4, -s * 0.05, -s * 0.3, s * 0.25)
    ctx.curve_to(-s * 0.2, s * 0.45, s * 0.35, s * 0.4, s * 0.35, s * 0.05)
    ctx.curve_to(s * 0.35, -s * 0.25, s * 0.1, -s * 0.2, s * 0.08, -s * 0.4)
    ctx.close_path()
    rgba(ctx, (1.0, 0.6, 0.55))
    ctx.fill()
    ctx.restore()
    for i in range(3):   # gurgle bubbles
        f = (t * 0.7 + i / 3) % 1
        ctx.arc(-s * 0.05 + i * s * 0.08, s * 0.15 - f * s * 0.3, s * 0.025 * (1 - f) + s * 0.005, 0, 2 * math.pi)
        rgba(ctx, WHITE, 0.6 * (1 - f))
        ctx.fill()


def cell(ctx, s, t, action="idle", opts=None):
    color = opts.get("color") if opts and opts.get("color") else TEAL
    r = s * 0.38
    bounce = abs(math.sin(t * 3.5)) * s * 0.06 if action == "happy" else 0
    ctx.save()
    ctx.translate(0, -bounce)
    ctx.move_to(r, 0)
    for i in range(1, 61):
        a = i * 2 * math.pi / 60
        rr = r * (1 + 0.035 * math.sin(a * 3 + t * 2.2) + 0.02 * math.sin(a * 5 - t * 1.7))
        ctx.line_to(math.cos(a) * rr, math.sin(a) * rr)
    ctx.close_path()
    rgba(ctx, color, 0.85)
    ctx.fill_preserve()
    rgba(ctx, WHITE, 0.6)
    ctx.set_line_width(s * 0.02)
    ctx.stroke()
    mood = {"sad": "sad", "eat": "open" if (t % 1.2) < 0.6 else "smile"}.get(action, "smile")
    _face(ctx, s, t, 0, -r * 0.05, r * 0.8, mood)
    ctx.restore()
    if action == "happy":
        _sparkles(ctx, s, t, 4, YELLOW, 0.5)


def molecule(ctx, s, t, action="", opts=None):
    color = (opts or {}).get("color") or YELLOW
    rot = t * 0.6
    atoms = [(0, 0, 0.13, color), (0.25, 0.08, 0.09, WHITE), (-0.2, 0.18, 0.09, WHITE), (-0.05, -0.27, 0.1, CORAL),
             (0.2, -0.2, 0.08, (0.36, 0.60, 1.0))]
    pts = []
    for x, y, r, c in atoms:
        xr = (x * math.cos(rot) - y * math.sin(rot)) * s
        yr = (x * math.sin(rot) + y * math.cos(rot)) * s + math.sin(t * 2) * s * 0.02
        pts.append((xr, yr, r * s, c))
    rgba(ctx, (0.8, 0.8, 0.88))
    ctx.set_line_width(s * 0.035)
    for x, y, _, _ in pts[1:]:
        ctx.move_to(pts[0][0], pts[0][1])
        ctx.line_to(x, y)
        ctx.stroke()
    for x, y, r, c in pts:
        ctx.arc(x, y, r, 0, 2 * math.pi)
        rgba(ctx, c)
        ctx.fill()
        ctx.arc(x - r * 0.3, y - r * 0.3, r * 0.3, 0, 2 * math.pi)
        rgba(ctx, WHITE, 0.5)
        ctx.fill()


def virus(ctx, s, t, action="", opts=None):
    ctx.save()
    ctx.rotate(t * 0.5)
    r = s * 0.25
    rgba(ctx, (0.6, 0.85, 0.35))
    ctx.set_line_width(s * 0.03)
    for i in range(12):
        a = i * math.pi / 6
        L = r * (1.45 + 0.08 * math.sin(t * 4 + i))
        ctx.move_to(math.cos(a) * r, math.sin(a) * r)
        ctx.line_to(math.cos(a) * L, math.sin(a) * L)
        ctx.stroke()
        ctx.arc(math.cos(a) * L, math.sin(a) * L, s * 0.035, 0, 2 * math.pi)
        ctx.fill()
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    rgba(ctx, (0.45, 0.75, 0.3))
    ctx.fill()
    ctx.restore()
    _face(ctx, s, t, 0, 0, r * 0.8, "flat")


def bacteria(ctx, s, t, action="", opts=None):
    ctx.save()
    ctx.rotate(math.sin(t * 1.3) * 0.2)
    rgba(ctx, GREEN)
    ctx.set_line_width(s * 0.015)
    for i in range(3):
        ctx.move_to(s * 0.28, -s * 0.05 + i * s * 0.05)
        for k in range(1, 8):
            ctx.line_to(s * 0.28 + k * s * 0.025, -s * 0.05 + i * s * 0.05 + math.sin(t * 8 + k + i) * s * 0.025)
        ctx.stroke()
    rounded_rect(ctx, -s * 0.3, -s * 0.13, s * 0.6, s * 0.26, s * 0.13)
    rgba(ctx, (0.35, 0.72, 0.4))
    ctx.fill()
    ctx.restore()
    _face(ctx, s, t, 0, 0, s * 0.11, "smile")


def antibody(ctx, s, t, action="", opts=None):
    ctx.save()
    ctx.rotate(math.sin(t * 1.5) * 0.15)
    rgba(ctx, (0.36, 0.60, 1.0))
    ctx.set_line_width(s * 0.07)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, s * 0.35)
    ctx.line_to(0, 0)
    ctx.line_to(-s * 0.22, -s * 0.3)
    ctx.move_to(0, 0)
    ctx.line_to(s * 0.22, -s * 0.3)
    ctx.stroke()
    ctx.restore()


def drop(ctx, s, t, action="", opts=None):
    color = RED if (opts or {}).get("color") != "water" and action != "water" else WATER
    y = math.sin(t * 2) * s * 0.03
    ctx.move_to(0, -s * 0.38 + y)
    ctx.curve_to(s * 0.3, -s * 0.02 + y, s * 0.26, s * 0.32 + y, 0, s * 0.32 + y)
    ctx.curve_to(-s * 0.26, s * 0.32 + y, -s * 0.3, -s * 0.02 + y, 0, -s * 0.38 + y)
    rgba(ctx, color)
    ctx.fill()
    ellipse(ctx, -s * 0.08, s * 0.08 + y, s * 0.05, s * 0.08)
    rgba(ctx, WHITE, 0.45)
    ctx.fill()


# ── everyday objects ────────────────────────────────────────────
def coffee(ctx, s, t, action="", opts=None):
    for i in range(3):   # steam
        f = (t * 0.5 + i / 3) % 1
        x0 = (-0.1 + i * 0.1) * s
        rgba(ctx, WHITE, 0.6 * math.sin(f * math.pi))
        ctx.set_line_width(s * 0.03)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(x0, -s * 0.15 - f * s * 0.25)
        ctx.curve_to(x0 + s * 0.05, -s * 0.22 - f * s * 0.25, x0 - s * 0.05, -s * 0.28 - f * s * 0.25,
                     x0, -s * 0.36 - f * s * 0.25)
        ctx.stroke()
    rgba(ctx, WHITE)
    ctx.set_line_width(s * 0.05)
    ctx.arc(s * 0.22, s * 0.08, s * 0.09, -math.pi / 2, math.pi / 2)
    ctx.stroke()
    rounded_rect(ctx, -s * 0.22, -s * 0.12, s * 0.44, s * 0.42, s * 0.06)
    rgba(ctx, WHITE)
    ctx.fill()
    ellipse(ctx, 0, -s * 0.11, s * 0.2, s * 0.04)
    rgba(ctx, BROWN)
    ctx.fill()
    rgba(ctx, CORAL)
    rounded_rect(ctx, -s * 0.22, s * 0.02, s * 0.44, s * 0.07, s * 0.02)
    ctx.fill()


def sugar(ctx, s, t, action="", opts=None):
    for x, y, a in [(-0.17, 0.1, -0.1), (0.13, 0.12, 0.08), (-0.02, -0.15, 0.05)]:
        ctx.save()
        ctx.translate(x * s, y * s + math.sin(t * 2 + x * 10) * s * 0.015)
        ctx.rotate(a)
        rounded_rect(ctx, -s * 0.13, -s * 0.13, s * 0.26, s * 0.26, s * 0.03)
        rgba(ctx, WHITE)
        ctx.fill()
        rgba(ctx, (0.85, 0.88, 0.95))
        rounded_rect(ctx, -s * 0.13, s * 0.04, s * 0.26, s * 0.09, s * 0.03)
        ctx.fill()
        ctx.restore()
    _sparkles(ctx, s, t, 4, YELLOW, 0.4)


def apple(ctx, s, t, action="", opts=None):
    ctx.save()
    ctx.rotate(math.sin(t * 1.4) * 0.06)
    for sx in (-1, 1):
        ellipse(ctx, sx * s * 0.11, s * 0.04, s * 0.2, s * 0.24)
        rgba(ctx, RED)
        ctx.fill()
    rgba(ctx, BROWN)
    ctx.set_line_width(s * 0.03)
    ctx.move_to(0, -s * 0.17)
    ctx.line_to(s * 0.02, -s * 0.3)
    ctx.stroke()
    ellipse(ctx, s * 0.09, -s * 0.26, s * 0.08, s * 0.035)
    rgba(ctx, GREEN)
    ctx.fill()
    ellipse(ctx, -s * 0.12, -s * 0.03, s * 0.04, s * 0.07)
    rgba(ctx, WHITE, 0.4)
    ctx.fill()
    ctx.restore()


def water(ctx, s, t, action="", opts=None):
    top, bot = -s * 0.32, s * 0.35
    ctx.move_to(-s * 0.2, top)
    ctx.line_to(s * 0.2, top)
    ctx.line_to(s * 0.16, bot)
    ctx.line_to(-s * 0.16, bot)
    ctx.close_path()
    rgba(ctx, WHITE, 0.25)
    ctx.fill()
    lvl = -s * 0.08
    ctx.move_to(-s * 0.185, lvl)
    for k in range(21):
        x = -s * 0.185 + k * s * 0.37 / 20
        ctx.line_to(x, lvl + math.sin(t * 3 + k * 0.6) * s * 0.012)
    ctx.line_to(s * 0.16, bot)
    ctx.line_to(-s * 0.16, bot)
    ctx.close_path()
    rgba(ctx, WATER, 0.85)
    ctx.fill()


def clock(ctx, s, t, action="", opts=None):
    r = s * 0.36
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    rgba(ctx, WHITE)
    ctx.fill()
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    rgba(ctx, TEAL)
    ctx.set_line_width(s * 0.04)
    ctx.stroke()
    rgba(ctx, DARK)
    for i in range(12):
        a = i * math.pi / 6
        ctx.arc(math.cos(a) * r * 0.8, math.sin(a) * r * 0.8, s * 0.012, 0, 2 * math.pi)
        ctx.fill()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for ang, ln, w in [(t * 3.0, 0.7, 0.025), (t * 0.25, 0.45, 0.04)]:
        ctx.set_line_width(s * w)
        ctx.move_to(0, 0)
        ctx.line_to(math.sin(ang) * r * ln, -math.cos(ang) * r * ln)
        ctx.stroke()


def sun(ctx, s, t, action="", opts=None):
    glow(ctx, 0, 0, s * 0.55, YELLOW, 0.35)
    ctx.save()
    ctx.rotate(t * 0.4)
    rgba(ctx, YELLOW)
    ctx.set_line_width(s * 0.035)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(12):
        a = i * math.pi / 6
        ctx.move_to(math.cos(a) * s * 0.28, math.sin(a) * s * 0.28)
        ctx.line_to(math.cos(a) * s * 0.4, math.sin(a) * s * 0.4)
        ctx.stroke()
    ctx.restore()
    ctx.arc(0, 0, s * 0.22, 0, 2 * math.pi)
    rgba(ctx, YELLOW)
    ctx.fill()


def moon(ctx, s, t, action="", opts=None):
    glow(ctx, 0, 0, s * 0.5, (0.8, 0.85, 1.0), 0.2)
    ctx.arc(0, 0, s * 0.28, 0, 2 * math.pi)
    rgba(ctx, (0.95, 0.93, 0.8))
    ctx.fill()
    ctx.arc(s * 0.13, -s * 0.08, s * 0.25, 0, 2 * math.pi)
    rgba(ctx, (0.06, 0.08, 0.17))
    ctx.fill()
    _sparkles(ctx, s, t, 4, WHITE, 0.42)


def phone(ctx, s, t, action="", opts=None):
    glow(ctx, 0, 0, s * 0.5, (0.36, 0.6, 1.0), 0.3 + 0.1 * math.sin(t * 3))
    rounded_rect(ctx, -s * 0.16, -s * 0.32, s * 0.32, s * 0.64, s * 0.05)
    rgba(ctx, DARK)
    ctx.fill()
    rounded_rect(ctx, -s * 0.14, -s * 0.28, s * 0.28, s * 0.54, s * 0.03)
    rgba(ctx, (0.45, 0.7, 1.0))
    ctx.fill()
    for i in range(3):
        y = -s * 0.2 + i * s * 0.12 - (t * s * 0.05) % (s * 0.12)
        rounded_rect(ctx, -s * 0.1, y, s * 0.2, s * 0.06, s * 0.02)
        rgba(ctx, WHITE, 0.6)
        ctx.fill()


def pill(ctx, s, t, action="", opts=None):
    ctx.save()
    ctx.rotate(-0.6 + math.sin(t * 1.6) * 0.1)
    rounded_rect(ctx, -s * 0.3, -s * 0.11, s * 0.3, s * 0.22, s * 0.11)
    rgba(ctx, CORAL)
    ctx.fill()
    rounded_rect(ctx, 0, -s * 0.11, s * 0.3, s * 0.22, s * 0.11)
    rgba(ctx, WHITE)
    ctx.fill()
    ctx.restore()


def thermometer(ctx, s, t, action="", opts=None):
    level = 0.5 + 0.4 * (0.5 + 0.5 * math.sin(t * 0.8))
    rounded_rect(ctx, -s * 0.06, -s * 0.4, s * 0.12, s * 0.62, s * 0.06)
    rgba(ctx, WHITE)
    ctx.fill()
    ctx.arc(0, s * 0.27, s * 0.12, 0, 2 * math.pi)
    rgba(ctx, RED)
    ctx.fill()
    h = s * 0.55 * level
    rounded_rect(ctx, -s * 0.03, s * 0.2 - h, s * 0.06, h, s * 0.03)
    ctx.fill()


def dumbbell(ctx, s, t, action="", opts=None):
    rgba(ctx, (0.75, 0.78, 0.85))
    rounded_rect(ctx, -s * 0.3, -s * 0.03, s * 0.6, s * 0.06, s * 0.03)
    ctx.fill()
    rgba(ctx, DARK)
    for sx in (-1, 1):
        rounded_rect(ctx, sx * s * 0.3 - s * 0.06, -s * 0.15, s * 0.12, s * 0.3, s * 0.03)
        ctx.fill()


def bed(ctx, s, t, action="", opts=None):
    opts = opts or {}
    rgba(ctx, (0.55, 0.4, 0.3))
    rounded_rect(ctx, -s * 0.45, s * 0.05, s * 0.9, s * 0.12, s * 0.03)
    ctx.fill()
    rounded_rect(ctx, -s * 0.45, -s * 0.12, s * 0.06, s * 0.4, s * 0.03)
    ctx.fill()
    rounded_rect(ctx, -s * 0.38, -s * 0.06, s * 0.2, s * 0.11, s * 0.05)   # pillow
    rgba(ctx, WHITE)
    ctx.fill()
    ctx.arc(-s * 0.26, -s * 0.1, s * 0.09, 0, 2 * math.pi)                # sleeper's head
    rgba(ctx, opts.get("skin", SKIN_TONES[0]))
    ctx.fill()
    _face(ctx, s, t, -s * 0.26, -s * 0.1, s * 0.09, "flat", sleepy=True)
    br = math.sin(t * 1.6) * s * 0.012
    rounded_rect(ctx, -s * 0.18, -s * 0.07 - br, s * 0.6, s * 0.14 + br, s * 0.05)   # blanket
    rgba(ctx, opts.get("shirt", TEAL))
    ctx.fill()
    _zzz(ctx, s, t, -s * 0.15, -s * 0.2)


def bolt(ctx, s, t, action="", opts=None):
    a = 0.75 + 0.25 * math.sin(t * 10)
    glow(ctx, 0, 0, s * 0.5, YELLOW, 0.3 * a)
    rgba(ctx, YELLOW, a)
    pts = [(0.05, -0.42), (-0.18, 0.05), (0.0, 0.05), (-0.08, 0.42), (0.2, -0.08), (0.02, -0.08), (0.1, -0.42)]
    ctx.move_to(pts[0][0] * s, pts[0][1] * s)
    for x, y in pts[1:]:
        ctx.line_to(x * s, y * s)
    ctx.close_path()
    ctx.fill()


def fire(ctx, s, t, action="", opts=None):
    glow(ctx, 0, s * 0.1, s * 0.5, (1.0, 0.5, 0.1), 0.35)
    for scale, col in [(1.0, (1.0, 0.45, 0.15)), (0.65, YELLOW)]:
        ctx.save()
        ctx.translate(0, s * 0.3)
        ctx.scale(scale * (1 + 0.05 * math.sin(t * 9)), scale * (1 + 0.08 * math.sin(t * 7 + 1)))
        ctx.move_to(0, -s * 0.62)
        ctx.curve_to(s * 0.28, -s * 0.3, s * 0.3, -s * 0.05, 0, 0)
        ctx.curve_to(-s * 0.3, -s * 0.05, -s * 0.28, -s * 0.3, 0, -s * 0.62)
        rgba(ctx, col)
        ctx.fill()
        ctx.restore()


def shield(ctx, s, t, action="", opts=None):
    glow(ctx, 0, 0, s * 0.5, TEAL, 0.2 + 0.1 * math.sin(t * 2))
    ctx.move_to(0, -s * 0.38)
    ctx.line_to(s * 0.3, -s * 0.26)
    ctx.curve_to(s * 0.3, s * 0.1, s * 0.15, s * 0.3, 0, s * 0.4)
    ctx.curve_to(-s * 0.15, s * 0.3, -s * 0.3, s * 0.1, -s * 0.3, -s * 0.26)
    ctx.close_path()
    rgba(ctx, TEAL)
    ctx.fill()
    rgba(ctx, WHITE)
    ctx.set_line_width(s * 0.05)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(-s * 0.12, 0)
    ctx.line_to(-s * 0.02, s * 0.1)
    ctx.line_to(s * 0.14, -s * 0.1)
    ctx.stroke()


def salt(ctx, s, t, action="", opts=None):
    rounded_rect(ctx, -s * 0.15, -s * 0.15, s * 0.3, s * 0.45, s * 0.06)
    rgba(ctx, WHITE)
    ctx.fill()
    rounded_rect(ctx, -s * 0.15, -s * 0.28, s * 0.3, s * 0.15, s * 0.06)
    rgba(ctx, (0.75, 0.78, 0.85))
    ctx.fill()
    for i in range(6):
        f = (t * 0.9 + i / 6) % 1
        ctx.arc(-s * 0.06 + (i % 3) * s * 0.06, s * 0.32 + f * s * 0.15, s * 0.012, 0, 2 * math.pi)
        rgba(ctx, WHITE, 1 - f)
        ctx.fill()


def wine(ctx, s, t, action="", opts=None):
    ctx.move_to(-s * 0.18, -s * 0.35)
    ctx.curve_to(-s * 0.2, -s * 0.05, -s * 0.1, s * 0.02, 0, s * 0.02)
    ctx.curve_to(s * 0.1, s * 0.02, s * 0.2, -s * 0.05, s * 0.18, -s * 0.35)
    ctx.close_path()
    rgba(ctx, WHITE, 0.25)
    ctx.fill()
    lvl = -s * 0.15 + math.sin(t * 2.5) * s * 0.01
    ctx.move_to(-s * 0.185, lvl)
    ctx.line_to(s * 0.185, lvl)
    ctx.curve_to(s * 0.19, -s * 0.03, s * 0.1, s * 0.02, 0, s * 0.02)
    ctx.curve_to(-s * 0.1, s * 0.02, -s * 0.19, -s * 0.03, -s * 0.185, lvl)
    rgba(ctx, (0.6, 0.1, 0.2))
    ctx.fill()
    rgba(ctx, WHITE, 0.5)
    ctx.set_line_width(s * 0.03)
    ctx.move_to(0, s * 0.02)
    ctx.line_to(0, s * 0.33)
    ctx.move_to(-s * 0.1, s * 0.34)
    ctx.line_to(s * 0.1, s * 0.34)
    ctx.stroke()


ACTORS = {
    "person": person, "brain": brain, "heart": heart, "lungs": lungs, "stomach": stomach, "cell": cell,
    "molecule": molecule, "virus": virus, "bacteria": bacteria, "antibody": antibody, "blood": drop, "drop": drop,
    "coffee": coffee, "sugar": sugar, "apple": apple, "food": apple, "water": water, "clock": clock, "sun": sun,
    "moon": moon, "phone": phone, "pill": pill, "thermometer": thermometer, "dumbbell": dumbbell, "bed": bed,
    "energy": bolt, "bolt": bolt, "fire": fire, "shield": shield, "salt": salt, "alcohol": wine, "wine": wine,
}
ACTOR_NAMES = sorted(k for k in ACTORS if k not in ("food", "drop", "bolt", "wine"))

# words in narration -> actor, used when a scene has no usable animation
KEYWORDS = [
    (("caffeine", "coffee", "espresso", "tea"), "coffee"), (("sugar", "glucose", "sweet", "fructose"), "sugar"),
    (("brain", "neuron", "memory", "mind", "think"), "brain"), (("heart", "pulse", "heartbeat"), "heart"),
    (("lung", "breath", "oxygen", "breathe"), "lungs"), (("stomach", "digest", "gut", "intestine"), "stomach"),
    (("sleep", "night", "melatonin", "tired", "rest"), "moon"), (("insulin", "hormone", "receptor", "molecule"), "molecule"),
    (("virus", "infection", "cold", "flu"), "virus"), (("bacteria", "microbe", "microbiota"), "bacteria"),
    (("immune", "antibod", "defend"), "shield"), (("blood", "vessel", "artery"), "blood"),
    (("water", "dehydrat", "thirst", "drink"), "water"), (("exercise", "muscle", "workout", "run"), "dumbbell"),
    (("fat", "burn", "calorie", "energy"), "fire"), (("fever", "temperature", "heat"), "thermometer"),
    (("alcohol", "wine", "beer"), "alcohol"), (("salt", "sodium"), "salt"), (("sun", "light", "vitamin d"), "sun"),
    (("phone", "screen", "blue light"), "phone"), (("pill", "drug", "medicine", "painkiller", "antibiotic"), "pill"),
    (("minute", "hour", "time", "clock"), "clock"), (("cell",), "cell"), (("food", "eat", "meal", "fruit"), "apple"),
]


def guess_actor(narration: str) -> str | None:
    low = narration.lower()
    best, pos = None, 10 ** 9
    for words, actor in KEYWORDS:
        for w in words:
            i = low.find(w)
            if 0 <= i < pos:
                best, pos = actor, i
    return best


def draw(ctx, name, s, t, action="", opts=None):
    fn = ACTORS.get(name)
    if fn:
        fn(ctx, s, t, action or "", opts or {})
