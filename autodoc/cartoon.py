"""Outlined stick-figure cartoon style: round white heads, thick black lines, flat colours.

Characters (`figure`), props (`prop`) and thought bubbles. All drawing is in pixels; a figure of height
`H` stands with its feet at (0, 0) and faces +x (flip with facing=-1).
"""
from __future__ import annotations

import math

import cairo

from .gfx import clamp, ease_in_out

INK = (0.19, 0.12, 0.09)   # warm dark-brown outlines (matches the narrator)
WHITE = (1, 1, 1)
HEAD = (0.96, 0.85, 0.75)
SICK = (0.80, 0.92, 0.72)

OUTFITS = {   # shirt, pants, extras
    "casual":   {"shirt": (0.20, 0.70, 0.66), "pants": (0.22, 0.30, 0.48), "hair": "short"},
    "you":      {"shirt": (0.24, 0.42, 0.75), "pants": (0.22, 0.25, 0.35), "hair": "short"},
    "friend":   {"shirt": (0.95, 0.55, 0.25), "pants": (0.25, 0.25, 0.30), "hair": "short", "hair_color": (0.15, 0.1, 0.08)},
    "woman":    {"shirt": (0.85, 0.35, 0.50), "pants": (0.30, 0.30, 0.45), "hair": "long"},
    "doctor":   {"shirt": (0.97, 0.97, 0.97), "pants": (0.30, 0.45, 0.70), "coat": True},
    "nurse":    {"shirt": (0.45, 0.75, 0.85), "pants": (0.45, 0.75, 0.85)},
    "police":   {"shirt": (0.12, 0.16, 0.30), "pants": (0.12, 0.16, 0.30), "cap": "police", "badge": True},
    "chef":     {"shirt": (0.97, 0.97, 0.97), "pants": (0.20, 0.20, 0.22), "cap": "chef"},
    "athlete":  {"shirt": (0.90, 0.25, 0.25), "pants": (0.15, 0.15, 0.20), "shorts": True, "hair": "short"},
    "pajamas":  {"shirt": (0.55, 0.62, 0.90), "pants": (0.55, 0.62, 0.90), "stripes": True, "hair": "short"},
    "patient":  {"shirt": (0.70, 0.85, 0.95), "pants": (0.70, 0.85, 0.95), "hair": "short"},
    "office":   {"shirt": (0.92, 0.92, 0.95), "pants": (0.18, 0.18, 0.24), "tie": True, "hair": "short"},
    "kid":      {"shirt": (0.98, 0.80, 0.25), "pants": (0.30, 0.50, 0.85), "scale": 0.72, "hair": "short"},
    "old":      {"shirt": (0.60, 0.55, 0.50), "pants": (0.35, 0.33, 0.32), "hair": "bald"},
    "scientist": {"shirt": (0.97, 0.97, 0.97), "pants": (0.25, 0.25, 0.35), "coat": True, "glasses": True},
    # The channel's narrator ("Dr. Bean"): the same look in every video.
    "host":     {"shirt": (0.98, 0.98, 0.98), "pants": (0.16, 0.22, 0.38), "coat": True, "inner": (0.16, 0.68, 0.64),
                 "glasses": "big", "hair": "tuft", "bowtie": True, "stetho": True},
}
HOST_HAIR = (0.30, 0.18, 0.12)
EXPRESSIONS = ("neutral", "happy", "angry", "sad", "shocked", "tired", "sick", "worried", "smug")
ACTIONS = ("idle", "talk", "point", "walk", "wave", "drink", "eat", "run", "sleep", "lie", "phone", "think",
           "shocked", "stressed", "yawn", "exercise", "stomachache", "headache", "happy", "facepalm", "shrug",
           "sneeze", "scratch", "sit", "slump", "stuffed", "cheers")
DEFAULT_EXPR = {"sleep": "tired", "lie": "tired", "yawn": "tired", "shocked": "shocked", "stressed": "worried",
                "stomachache": "sick", "headache": "worried", "happy": "happy", "facepalm": "sad",
                "point": "angry", "sneeze": "sick", "wave": "happy", "exercise": "happy", "run": "happy",
                "slump": "tired", "stuffed": "sick", "cheers": "happy", "sit": "neutral"}
HATS = ("santa", "party")


# ── drawing helpers ─────────────────────────────────────────────
def col(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)


def ink_fill(ctx, c, lw, a=1.0):
    """Fill the current path with c and outline it in ink."""
    col(ctx, c, a)
    ctx.fill_preserve()
    col(ctx, INK, a)
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def oval(ctx, x, y, rx, ry):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(max(rx, 1e-3), max(ry, 1e-3))
    ctx.new_sub_path()
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


def line(ctx, pts, c, w):
    col(ctx, c)
    ctx.set_line_width(w)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.stroke()


def ik(root, target, l1, l2, bend=1):
    rx, ry = root
    dx, dy = target[0] - rx, target[1] - ry
    d = clamp(math.hypot(dx, dy), abs(l1 - l2) + 1e-3, l1 + l2 - 1e-3)
    th = math.atan2(dy, dx)
    phi = math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    a = th + phi * bend
    elbow = (rx + l1 * math.cos(a), ry + l1 * math.sin(a))
    end = (rx + d * math.cos(th), ry + d * math.sin(th))
    return elbow, end


def outlined_limb(ctx, pts, c, w, lw):
    line(ctx, pts, INK, w + 2 * lw)
    line(ctx, pts, c, w)


# ── face ────────────────────────────────────────────────────────
def face(ctx, R, t, expr="neutral", talking=False, seed=0, look=0.18):
    lw = R * 0.09
    blink = ((t + seed * 0.7) % 3.7) < 0.12
    ex0 = R * look   # eyes shift towards facing direction
    ey = -R * 0.05
    big = 1.35 if expr == "shocked" else 1.0
    for sx in (-1, 1):
        x = ex0 + sx * R * 0.30
        if blink or expr in ("tired",):
            # half-closed lids: a semicircle eye with a heavy lid line
            if blink:
                line(ctx, [(x - R * 0.11, ey), (x + R * 0.11, ey)], INK, lw)
            else:
                oval(ctx, x, ey + R * 0.03, R * 0.12, R * 0.10)
                col(ctx, WHITE)
                ctx.fill_preserve()
                col(ctx, INK)
                ctx.set_line_width(lw * 0.6)
                ctx.stroke()
                oval(ctx, x + R * 0.03, ey + R * 0.07, R * 0.055, R * 0.05)
                col(ctx, INK)
                ctx.fill()
                ctx.rectangle(x - R * 0.14, ey - R * 0.1, R * 0.28, R * 0.12)
                col(ctx, HEAD if expr != "sick" else SICK)
                ctx.fill()
                line(ctx, [(x - R * 0.13, ey + R * 0.02), (x + R * 0.13, ey + R * 0.02)], INK, lw * 0.9)
                ctx.arc(x, ey + R * 0.1, R * 0.12, 0.3, math.pi - 0.3)   # eye bag
                col(ctx, (0.6, 0.5, 0.7))
                ctx.set_line_width(lw * 0.4)
                ctx.stroke()
        else:
            oval(ctx, x, ey, R * 0.075 * big, R * 0.095 * big)
            col(ctx, INK)
            ctx.fill()
    # brows
    by = ey - R * 0.24
    brow = {"angry": (0.12, -1), "worried": (-0.1, 1), "sad": (-0.1, 1), "shocked": (0, 0), "sick": (-0.05, 1),
            "smug": (0.05, -1)}.get(expr)
    if brow:
        tilt, _ = brow
        lift = -R * 0.1 if expr == "shocked" else 0
        for sx in (-1, 1):
            x = ex0 + sx * R * 0.30
            inner, outer = x - sx * R * 0.13, x + sx * R * 0.13
            line(ctx, [(inner, by + lift + R * tilt), (outer, by + lift - R * tilt)], INK, lw * 1.1)
    # mouth
    mx, my = ex0 * 0.9, R * 0.42
    open_m = talking and (math.sin(t * 17) + math.sin(t * 11)) > 0
    if expr == "angry" or (talking and expr not in ("happy", "sad", "tired")):
        if open_m or expr == "angry":
            h = R * (0.2 if open_m else 0.12)
            ctx.move_to(mx - R * 0.2, my - h * 0.4)
            ctx.line_to(mx + R * 0.2, my - h * 0.6)
            ctx.curve_to(mx + R * 0.18, my + h, mx - R * 0.18, my + h, mx - R * 0.2, my - h * 0.4)
            ctx.close_path()
            ink_fill(ctx, (0.35, 0.05, 0.08), lw * 0.6)
        else:
            line(ctx, [(mx - R * 0.14, my), (mx + R * 0.14, my - R * 0.02)], INK, lw)
    elif expr == "shocked" or (talking and open_m):
        oval(ctx, mx, my, R * 0.11, R * (0.16 if expr == "shocked" else 0.1))
        ink_fill(ctx, (0.35, 0.05, 0.08), lw * 0.6)
    elif expr == "happy":
        ctx.arc(mx, my - R * 0.12, R * 0.22, 0.35, math.pi - 0.35)
        col(ctx, INK)
        ctx.set_line_width(lw)
        ctx.stroke()
    elif expr in ("sad", "worried"):
        ctx.arc(mx, my + R * 0.18, R * 0.18, math.pi + 0.5, 2 * math.pi - 0.5)
        col(ctx, INK)
        ctx.set_line_width(lw)
        ctx.stroke()
    elif expr == "sick":
        pts = [(mx - R * 0.18 + i * R * 0.06, my + (R * 0.03 if i % 2 else -R * 0.03)) for i in range(7)]
        line(ctx, pts, INK, lw * 0.8)
    elif expr == "smug":
        line(ctx, [(mx - R * 0.12, my + R * 0.02), (mx + R * 0.14, my - R * 0.06)], INK, lw)
    else:   # neutral: small, slightly crooked line
        line(ctx, [(mx - R * 0.1, my), (mx + R * 0.1, my - R * 0.02)], INK, lw)


# ── figure ──────────────────────────────────────────────────────
def figure(ctx, H, t, outfit="casual", action="idle", expr=None, item=None, talking=False, seed=0, walk_phase=None,
           hat=None):
    """Draw a standing/acting figure, feet at (0,0), facing +x."""
    of = OUTFITS.get(outfit, OUTFITS["casual"])
    H = H * of.get("scale", 1.0)
    expr = expr or DEFAULT_EXPR.get(action, "neutral")
    lw = H * 0.011
    R = H * 0.19
    shirt, pants = of["shirt"], of["pants"]
    breathe = math.sin(t * 2.2 + seed) * H * 0.004
    shake = math.sin(t * 45) * H * 0.004 if action in ("stressed", "shocked") and t % 1.6 < 0.8 else 0
    hop = abs(math.sin(t * 5)) * H * 0.05 if action == "happy" else 0
    lean = {"stomachache": 0.10, "tired": 0.06, "facepalm": 0.05, "sneeze": 0.0, "slump": -0.16,
            "stuffed": -0.05}.get(action, 0.0)
    seated = action in ("sit", "slump")
    drop = H * 0.15 if seated else 0.0
    if action == "sneeze":
        ph = t % 2.4
        lean = -0.10 * ease_in_out(clamp(ph / 0.8)) if ph < 1.0 else 0.18 * max(0, 1 - (ph - 1.0) / 0.4)
    ctx.save()
    # ground shadow
    oval(ctx, 0, 0, H * 0.2, H * 0.025)
    col(ctx, INK, 0.18)
    ctx.fill()
    ctx.translate(shake, -hop)
    hip = (0.0, -H * 0.40)
    # legs
    walking = action in ("walk", "run") or walk_phase is not None
    if walking:
        speed = 9.0 if action == "run" else 6.0
        ph = (walk_phase if walk_phase is not None else t) * speed
        amp = 0.17 if action == "run" else 0.11
        feet = [(math.sin(ph) * H * amp, -max(0, math.cos(ph)) * H * 0.06),
                (-math.sin(ph) * H * amp, -max(0, -math.cos(ph)) * H * 0.06)]
        hip = (0.0, -H * 0.40 - abs(math.cos(ph)) * H * 0.01)
    else:
        feet = [(-H * 0.06, 0.0), (H * 0.06, 0.0)]
    leg_w = H * (0.035 if of.get("shorts") else 0.075)
    if seated:   # thighs forward on the seat, shins down to the floor
        for i in (0, 1):
            root = (-H * 0.02 + i * H * 0.03, -H * 0.25)
            knee = (H * 0.2 + i * H * 0.03, -H * 0.26 + (math.sin(t * 2 + i) * H * 0.004))
            foot = (H * 0.22 + i * H * 0.04, -H * 0.02)
            outlined_limb(ctx, [root, knee, foot], pants, leg_w, lw)
            oval(ctx, foot[0] + H * 0.03, foot[1] + H * 0.01, H * 0.055, H * 0.026)
            col(ctx, INK)
            ctx.fill()
        feet = []
        ctx.translate(0, drop)
    for i, (fx, fy) in enumerate(feet):
        knee, foot = ik((hip[0] + (i * 2 - 1) * H * 0.04, hip[1]), (fx, fy - H * 0.02), H * 0.2, H * 0.2, bend=-1)
        root = (hip[0] + (i * 2 - 1) * H * 0.04, hip[1])
        if of.get("shorts"):
            mid = ((root[0] + knee[0]) / 2, (root[1] + knee[1]) / 2)
            outlined_limb(ctx, [root, mid], pants, H * 0.08, lw)
            line(ctx, [mid, knee, foot], INK, leg_w)
        else:
            outlined_limb(ctx, [root, knee, foot], pants, leg_w, lw)
        oval(ctx, foot[0] + H * 0.03, foot[1] + H * 0.01, H * 0.055, H * 0.026)   # shoe
        col(ctx, INK)
        ctx.fill()
    # torso (rotated by lean around the hip)
    ctx.save()
    ctx.translate(*hip)
    ctx.rotate(lean)
    ctx.translate(-hip[0], -hip[1])
    top = -H * 0.66 + breathe
    tw = H * 0.24
    def draw_torso():
        rrect(ctx, -tw / 2, top, tw, hip[1] - top + H * 0.03, H * 0.05)
        ink_fill(ctx, shirt, lw)
        if action in ("stuffed", "slump"):   # a big full belly that heaves as they breathe
            g = 1 + 0.05 * math.sin(t * 2.4)
            oval(ctx, tw * 0.28, hip[1] - H * 0.1, H * 0.13 * g, H * 0.12 * g)
            ink_fill(ctx, shirt, lw)
            ctx.arc(tw * 0.28, hip[1] - H * 0.1, H * 0.06, 0.4, 1.4)
            col(ctx, INK, 0.35)
            ctx.set_line_width(lw * 0.6)
            ctx.stroke()
        if of.get("stripes"):
            for k in range(1, 4):
                yy = top + k * (hip[1] - top) / 4
                line(ctx, [(-tw / 2 + lw, yy), (tw / 2 - lw, yy)], (1, 1, 1), lw * 0.8)
        if of.get("inner"):   # coloured shirt showing in the coat's V-neck
            ctx.move_to(-H * 0.055, top + H * 0.002)
            ctx.line_to(0, top + H * 0.1)
            ctx.line_to(H * 0.055, top + H * 0.002)
            ctx.close_path()
            ink_fill(ctx, of["inner"], lw * 0.6)
        if of.get("coat"):
            line(ctx, [(0, top + H * 0.02), (0, hip[1] + H * 0.02)], INK, lw * 0.7)
            line(ctx, [(-H * 0.05, top), (0, top + H * 0.08), (H * 0.05, top)], INK, lw * 0.7)
            if outfit == "doctor" or of.get("stetho"):   # stethoscope
                ctx.arc(0, top + H * 0.06, H * 0.06, 0.2, math.pi - 0.2)
                col(ctx, (0.3, 0.3, 0.35))
                ctx.set_line_width(lw)
                ctx.stroke()
                ctx.arc(H * 0.02, top + H * 0.16, H * 0.018, 0, 2 * math.pi)
                ink_fill(ctx, (0.7, 0.7, 0.75), lw * 0.5)
        if of.get("badge"):
            oval(ctx, -H * 0.06, top + H * 0.07, H * 0.022, H * 0.026)
            ink_fill(ctx, (0.95, 0.75, 0.2), lw * 0.5)
            rrect(ctx, -tw / 2, hip[1] - H * 0.03, tw, H * 0.03, 2)
            ink_fill(ctx, INK, lw * 0.3)
            rrect(ctx, -H * 0.015, hip[1] - H * 0.03, H * 0.03, H * 0.03, 2)
            ink_fill(ctx, (0.8, 0.8, 0.8), lw * 0.4)
        if of.get("bowtie"):   # red bow tie that wiggles a little while talking
            wig = math.sin(t * 3.0 + seed) * 0.08
            ctx.save()
            ctx.translate(0, top + H * 0.04)
            ctx.rotate(wig)
            for sx in (-1, 1):
                ctx.move_to(0, 0)
                ctx.line_to(sx * H * 0.065, -H * 0.034)
                ctx.line_to(sx * H * 0.065, H * 0.034)
                ctx.close_path()
                ink_fill(ctx, (0.88, 0.22, 0.28), lw * 0.55)
            oval(ctx, 0, 0, H * 0.018, H * 0.02)
            ink_fill(ctx, (0.75, 0.15, 0.2), lw * 0.5)
            ctx.restore()
        if of.get("tie"):
            ctx.move_to(0, top + H * 0.01)
            ctx.line_to(H * 0.02, top + H * 0.04)
            ctx.line_to(0, top + H * 0.16)
            ctx.line_to(-H * 0.02, top + H * 0.04)
            ctx.close_path()
            ink_fill(ctx, (0.85, 0.2, 0.25), lw * 0.5)

    # arms: hand targets per action (local coords, forward = +x)
    sh = [(-tw / 2 + H * 0.02, top + H * 0.04), (tw / 2 - H * 0.02, top + H * 0.04)]
    head_c = (H * 0.01, top - R * 0.92)
    mouth = (head_c[0] + R * 0.25, head_c[1] + R * 0.45)
    rest = [(-H * 0.15, -H * 0.30 + breathe), (H * 0.15, -H * 0.30 + breathe)]
    hands = list(rest)
    cyc = (t % 2.8) / 2.8
    to_mouth = clamp(math.sin(cyc * math.pi) * 1.7)
    if action == "talk":
        hands[1] = (H * 0.2 + math.sin(t * 3) * H * 0.03, -H * 0.5 + math.sin(t * 4.3) * H * 0.04)
    elif action == "point":
        jab = math.sin(t * 6) * H * 0.015 if t % 2 < 1 else 0
        hands[1] = (H * 0.36 + jab, top + H * 0.08)
        hands[0] = (-H * 0.10, -H * 0.42)
    elif action == "wave":
        hands[1] = (H * 0.24 + math.sin(t * 8) * H * 0.06, top - H * 0.16)
    elif action in ("drink", "eat"):
        hands[1] = (rest[1][0] + (mouth[0] + R * 0.25 - rest[1][0]) * to_mouth,
                    rest[1][1] + (mouth[1] - rest[1][1]) * to_mouth)
    elif action == "phone":
        hands[1] = (H * 0.16, top + H * 0.02)
        hands[0] = (H * 0.06, top + H * 0.09)
    elif action in ("walk", "run"):
        ph = t * (9.0 if action == "run" else 6.0)
        sw = H * (0.13 if action == "run" else 0.08)
        hands = [(-math.sin(ph) * sw, -H * 0.42 + (H * 0.06 if action == "run" else 0)),
                 (math.sin(ph) * sw, -H * 0.42 + (H * 0.06 if action == "run" else 0))]
    elif action == "think":
        hands[1] = (head_c[0] + R * 0.4, head_c[1] + R * 1.05)
        hands[0] = (H * 0.03, -H * 0.47)
    elif action in ("shocked", "stressed", "headache"):
        if action == "shocked":
            hands = [(-H * 0.24, top - H * 0.06), (H * 0.24, top - H * 0.06)]
        else:
            hands = [(head_c[0] - R * 0.95, head_c[1] - R * 0.2), (head_c[0] + R * 0.95, head_c[1] - R * 0.2)]
    elif action == "yawn":
        up = 0.5 + 0.5 * math.sin(t * 1.8)
        hands = [(-H * 0.22, top - H * 0.1 - up * H * 0.1), (H * 0.22, top - H * 0.1 - up * H * 0.1)]
        expr = "shocked" if up > 0.6 else "tired"
    elif action == "exercise":
        lift = 0.5 + 0.5 * math.sin(t * 3)
        hands = [(-H * 0.2, top + H * 0.1 - lift * H * 0.28), (H * 0.2, top + H * 0.1 - lift * H * 0.28)]
    elif action == "stomachache":
        hands = [(-H * 0.02, -H * 0.47), (H * 0.06, -H * 0.43)]
    elif action == "happy":
        hands = [(-H * 0.22, top - H * 0.12), (H * 0.22, top - H * 0.12)]
    elif action == "facepalm":
        hands[1] = (head_c[0] + R * 0.3, head_c[1] + R * 0.05)
    elif action == "shrug":
        hands = [(-H * 0.22, top - H * 0.02), (H * 0.22, top - H * 0.02)]
    elif action == "sneeze":
        hands[1] = (mouth[0] + R * 0.2, mouth[1])
    elif action in ("stuffed", "slump"):
        hands = [(H * 0.14, -H * 0.40 + breathe), (H * 0.26, -H * 0.46 + breathe)]
    elif action == "cheers":
        hands[1] = (H * 0.24, top - H * 0.12 + math.sin(t * 3) * H * 0.02)
    elif action == "scratch":
        hands[1] = (head_c[0] + R * 0.6, head_c[1] - R * 0.55 + math.sin(t * 14) * R * 0.08)
    # back arm behind torso, front arm after head
    arm_w = H * 0.026
    ends = []
    for i in (0, 1):
        a = ik(sh[i], hands[i], H * 0.17, H * 0.17, bend=1)
        b = ik(sh[i], hands[i], H * 0.17, H * 0.17, bend=-1)
        out = -1 if i == 0 else 1   # prefer elbows that hang down and outwards
        score = lambda e: e[0][1] + out * e[0][0] * 0.8  # noqa: E731
        ends.append(max((a, b), key=score))
    elbow, hand = ends[0]
    line(ctx, [sh[0], elbow, hand], INK, arm_w)   # back arm, behind the body
    oval(ctx, hand[0], hand[1], H * 0.028, H * 0.028)
    col(ctx, INK)
    ctx.fill()
    draw_torso()
    # sleeves
    for s in sh:
        oval(ctx, s[0], s[1] + H * 0.01, H * 0.035, H * 0.04)
        ink_fill(ctx, shirt, lw * 0.8)
    # head
    hx, hy = head_c
    tilt = {"tired": 0.10, "sad": 0.08, "stomachache": 0.1}.get(expr if action != "think" else "", 0.0)
    if action == "think":
        tilt = -0.08
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(tilt + math.sin(t * 1.3 + seed) * 0.02)
    hair = of.get("hair")
    if hair == "long":
        rrect(ctx, -R * 1.08, -R * 0.9, R * 2.16, R * 2.0, R * 0.9)
        ink_fill(ctx, (0.35, 0.22, 0.15), lw)
    ctx.arc(0, 0, R, 0, 2 * math.pi)
    if expr == "sick":
        ink_fill(ctx, SICK, lw * 1.1)
    else:   # shaded skin, lit from the top left
        g = cairo.RadialGradient(-R * 0.35, -R * 0.45, R * 0.05, 0, 0, R * 1.15)
        g.add_color_stop_rgb(0, 1.0, 0.93, 0.85)
        g.add_color_stop_rgb(0.55, *HEAD)
        g.add_color_stop_rgb(1, 0.80, 0.64, 0.55)
        ctx.set_source(g)
        ctx.fill_preserve()
        col(ctx, INK)
        ctx.set_line_width(lw * 1.1)
        ctx.stroke()
    if hair == "short":   # side-swept short hair
        ctx.arc(0, 0, R * 1.05, math.pi - 0.1, 2 * math.pi + 0.1)
        ctx.curve_to(R * 0.95, -R * 0.2, R * 0.75, -R * 0.42, R * 0.4, -R * 0.5)
        ctx.curve_to(R * 0.1, -R * 0.58, -R * 0.5, -R * 0.5, -R * 0.85, -R * 0.2)
        ctx.close_path()
        ink_fill(ctx, of.get("hair_color", (0.35, 0.22, 0.14)), lw)
    if hair == "long":
        ctx.arc(0, -R * 0.05, R * 1.02, math.pi * 1.05, math.pi * 1.95)
        ctx.close_path()
        ink_fill(ctx, (0.35, 0.22, 0.15), lw)
    if hair == "tuft":   # the host's swoopy quiff (bounces a little)
        b = math.sin(t * 2.2 + seed) * R * 0.05
        ctx.move_to(-R * 0.72, -R * 0.68)
        ctx.curve_to(-R * 0.75, -R * 1.25, -R * 0.1, -R * 1.45 + b, R * 0.25, -R * 1.18 + b)
        ctx.curve_to(R * 0.55, -R * 1.55 + b, R * 1.05, -R * 1.15 + b, R * 0.62, -R * 0.82)
        ctx.curve_to(R * 0.4, -R * 0.98, R * 0.1, -R * 0.95, -R * 0.05, -R * 0.82)
        ctx.curve_to(-R * 0.3, -R * 0.92, -R * 0.55, -R * 0.88, -R * 0.72, -R * 0.68)
        ctx.close_path()
        ink_fill(ctx, HOST_HAIR, lw)
    face(ctx, R, t, expr, talking, seed)
    if of.get("glasses") == "big":   # round, thick-rimmed specs: the host's trademark
        for sx in (-1, 1):
            ctx.arc(R * 0.18 + sx * R * 0.31, -R * 0.06, R * 0.23, 0, 2 * math.pi)
            col(ctx, (0.55, 0.85, 1.0), 0.18)
            ctx.fill_preserve()
            col(ctx, INK)
            ctx.set_line_width(lw * 0.95)
            ctx.stroke()
        line(ctx, [(R * 0.18 - R * 0.08, -R * 0.1), (R * 0.18 + R * 0.08, -R * 0.1)], INK, lw * 0.8)
    elif of.get("glasses"):
        for sx in (-1, 1):
            ctx.arc(R * 0.18 + sx * R * 0.3, -R * 0.05, R * 0.17, 0, 2 * math.pi)
            col(ctx, INK)
            ctx.set_line_width(lw * 0.6)
            ctx.stroke()
    cap = of.get("cap")
    if cap == "police":
        ctx.move_to(-R * 1.0, -R * 0.55)
        ctx.curve_to(-R * 0.9, -R * 1.35, R * 0.9, -R * 1.35, R * 1.0, -R * 0.55)
        ctx.close_path()
        ink_fill(ctx, of["shirt"], lw)
        oval(ctx, R * 0.25, -R * 0.5, R * 0.95, R * 0.12)
        ink_fill(ctx, INK, lw * 0.5)
        oval(ctx, 0, -R * 0.92, R * 0.13, R * 0.15)
        ink_fill(ctx, (0.95, 0.75, 0.2), lw * 0.5)
    elif cap == "chef":
        for x0 in (-0.45, 0, 0.45):
            ctx.arc(R * x0, -R * 1.35, R * 0.42, 0, 2 * math.pi)
            ink_fill(ctx, WHITE, lw)
        rrect(ctx, -R * 0.75, -R * 1.25, R * 1.5, R * 0.55, R * 0.1)
        ink_fill(ctx, WHITE, lw)
    if hat == "santa":
        flop = math.sin(t * 2.5 + seed) * R * 0.12
        ctx.move_to(-R * 0.95, -R * 0.6)
        ctx.curve_to(-R * 0.6, -R * 1.9, R * 0.5, -R * 1.9, R * 1.25 + flop, -R * 1.25)
        ctx.curve_to(R * 0.6, -R * 1.3, R * 0.9, -R * 0.8, R * 0.95, -R * 0.6)
        ctx.close_path()
        ink_fill(ctx, (0.88, 0.15, 0.2), lw)
        rrect(ctx, -R * 1.05, -R * 0.78, R * 2.1, R * 0.32, R * 0.16)
        ink_fill(ctx, WHITE, lw)
        ctx.arc(R * 1.3 + flop, -R * 1.2, R * 0.18, 0, 2 * math.pi)
        ink_fill(ctx, WHITE, lw)
    elif hat == "party":
        ctx.move_to(-R * 0.45, -R * 0.82)
        ctx.line_to(0, -R * 1.9)
        ctx.line_to(R * 0.45, -R * 0.82)
        ctx.close_path()
        ink_fill(ctx, (0.4, 0.6, 1.0), lw)
    ctx.restore()
    # front arm and held item
    elbow, hand = ends[1]
    line(ctx, [sh[1], elbow, hand], INK, arm_w)
    held = item
    if action == "cheers" and not held:
        held = "wine"
    if action == "drink" and not held:
        held = "coffee"
    if action == "eat" and not held:
        held = "donut"
    if action == "phone":
        held = "phone"
    if action == "exercise":
        for e in ends:
            ctx.save()
            ctx.translate(*e[1])
            prop(ctx, "dumbbell", H * 0.2, t)
            ctx.restore()
    elif held:
        ctx.save()
        ctx.translate(hand[0] + H * 0.02, hand[1] - H * 0.035)
        prop(ctx, held, H * 0.15, t)
        ctx.restore()
    oval(ctx, hand[0], hand[1], H * 0.028, H * 0.028)
    col(ctx, INK)
    ctx.fill()
    ctx.restore()   # lean
    # effects around the head
    ex, ey = head_c[0], head_c[1] - R
    if action in ("stressed", "headache"):
        sweat(ctx, ex + R * 0.9, ey + R * 0.4, R, t)
    if action == "headache":
        for k in range(3):
            a = -1.2 + k * 0.6
            p = 0.5 + 0.5 * math.sin(t * 8 + k)
            line(ctx, [(ex + math.cos(a) * R * 1.3, ey + R + math.sin(a) * R * 1.3),
                       (ex + math.cos(a) * R * (1.5 + 0.2 * p), ey + R + math.sin(a) * R * (1.5 + 0.2 * p))],
                 (0.9, 0.2, 0.2), lw * 1.2)
    if action in ("tired", "yawn") or (expr == "tired" and action == "idle"):
        zzz(ctx, ex + R * 0.6, ey, R, t)
    if action == "stomachache":
        for k in range(3):   # wobbly pain lines at the belly
            yy = -H * 0.47 + (k - 1) * H * 0.04
            xx = H * 0.17 + math.sin(t * 10 + k) * H * 0.01
            line(ctx, [(xx, yy), (xx + H * 0.05, yy - H * 0.01)], (0.9, 0.2, 0.2), lw)
    if action == "sneeze" and (t % 2.4) > 1.0 and (t % 2.4) < 1.8:
        f = ((t % 2.4) - 1.0) / 0.8
        for k in range(8):
            a = -0.5 + k * 0.14
            r = R * (1.2 + f * 2.2 + (k % 3) * 0.2)
            ctx.arc(mouth[0] + math.cos(a) * r, mouth[1] + math.sin(a) * r, H * 0.008 * (1 + k % 2), 0, 2 * math.pi)
            col(ctx, (0.55, 0.8, 0.95), 1 - f)
            ctx.fill()
    if action == "shocked":
        for k in range(3):
            a = -math.pi / 2 + (k - 1) * 0.5
            line(ctx, [(ex + math.cos(a) * R * 1.25, ey + R + math.sin(a) * R * 1.25),
                       (ex + math.cos(a) * R * 1.6, ey + R + math.sin(a) * R * 1.6)], INK, lw)
    if action == "happy":
        for k in range(4):
            a = t * 1.5 + k * math.pi / 2
            star(ctx, ex + math.cos(a) * R * 1.8, ey + R + math.sin(a) * R * 1.4, R * 0.15 * (1 + 0.3 * math.sin(t * 6 + k)))
    ctx.restore()
    return (head_c[0], head_c[1] + drop)


def lying(ctx, W, t, outfit="pajamas", expr="tired", action="sleep", seed=0):
    """A figure lying in bed (head on the left), drawn over a bed of width W; origin at the pillow centre."""
    R = W * 0.15
    lw = W * 0.008
    ctx.save()
    ctx.translate(0, -R * 0.4)
    ctx.rotate(-0.12)
    ctx.arc(0, 0, R, 0, 2 * math.pi)
    ink_fill(ctx, HEAD, lw * 1.1)
    face(ctx, R, t, "tired" if action != "phone" else expr, False, seed, look=0.25)
    ctx.restore()
    br = math.sin(t * 1.5) * W * 0.008
    # blanket
    ctx.move_to(R * 0.6, R * 0.25 - br)
    ctx.curve_to(W * 0.35, -R * 0.4 - br, W * 0.7, -R * 0.3 - br, W * 0.9, R * 0.3)
    ctx.line_to(W * 0.92, R * 1.2)
    ctx.line_to(R * 0.4, R * 1.2)
    ctx.close_path()
    ink_fill(ctx, (0.35, 0.36, 0.42), lw)
    if action == "phone":   # glowing phone held near the face
        g = cairo.RadialGradient(R * 1.5, R * 0.3, 0, R * 1.5, R * 0.3, R * 1.8)
        g.add_color_stop_rgba(0, 0.7, 0.85, 1, 0.45 + 0.1 * math.sin(t * 5))
        g.add_color_stop_rgba(1, 0.7, 0.85, 1, 0)
        ctx.set_source(g)
        ctx.arc(R * 1.5, R * 0.3, R * 1.8, 0, 2 * math.pi)
        ctx.fill()
        ctx.save()
        ctx.translate(R * 1.5, R * 0.25)
        ctx.rotate(-0.4)
        prop(ctx, "phone", R * 1.1, t)
        ctx.restore()
        oval(ctx, R * 1.45, R * 0.55, R * 0.18, R * 0.18)
        col(ctx, INK)
        ctx.fill()
    else:
        zzz(ctx, R * 0.4, -R * 1.4, R * 1.2, t)


# ── little effects ──────────────────────────────────────────────
def zzz(ctx, x, y, R, t):
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    for i in range(3):
        f = (t * 0.45 + i / 3) % 1
        ctx.set_font_size(R * (0.4 + 0.4 * f))
        ctx.move_to(x + f * R * 1.2, y - f * R * 1.2)
        ctx.text_path("Z")
        ink_fill(ctx, WHITE, R * 0.05, math.sin(f * math.pi))


def sweat(ctx, x, y, R, t):
    for i in range(2):
        f = (t * 0.9 + i * 0.5) % 1
        px, py = x + i * R * 0.25, y + f * R * 0.8
        ctx.move_to(px, py - R * 0.16)
        ctx.curve_to(px + R * 0.12, py, px + R * 0.1, py + R * 0.12, px, py + R * 0.12)
        ctx.curve_to(px - R * 0.1, py + R * 0.12, px - R * 0.12, py, px, py - R * 0.16)
        ink_fill(ctx, (0.55, 0.8, 1.0), R * 0.03, 1 - f)


def star(ctx, x, y, r, c=(1.0, 0.85, 0.2)):
    ctx.move_to(x, y - r)
    for k in range(1, 10):
        a = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        ctx.line_to(x + math.cos(a) * rr, y + math.sin(a) * rr)
    ctx.close_path()
    ink_fill(ctx, c, r * 0.12)


def bubble(ctx, x, y, w, h, tail_to, t, lw):
    """Thought bubble centred at (x, y) with little circles trailing to tail_to."""
    tx, ty = tail_to
    for k, f in enumerate((0.25, 0.5)):
        ctx.arc(tx + (x - tx) * f * 0.8, ty + (y - ty) * f * 0.8, w * (0.035 + 0.03 * k), 0, 2 * math.pi)
        ink_fill(ctx, WHITE, lw)
    ctx.move_to(x + w / 2, y)
    n = 9
    for i in range(1, n + 1):
        a0 = (i - 1) * 2 * math.pi / n
        a1 = i * 2 * math.pi / n
        am = (a0 + a1) / 2
        ctx.curve_to(x + math.cos(am) * w * 0.62, y + math.sin(am) * h * 0.62 + math.sin(t * 2 + i) * 1.5,
                     x + math.cos(am) * w * 0.62, y + math.sin(am) * h * 0.62,
                     x + math.cos(a1) * w / 2, y + math.sin(a1) * h / 2)
    ctx.close_path()
    ink_fill(ctx, WHITE, lw)


# ── props ───────────────────────────────────────────────────────
def prop(ctx, name, s, t=0.0):
    """Draw a prop of size s centred at (0, 0)."""
    lw = max(1.5, s * 0.05)
    if name in ("coffee", "tea"):
        for i in range(2):
            f = (t * 0.6 + i / 2) % 1
            line(ctx, [(-s * 0.08 + i * s * 0.16, -s * 0.45 - f * s * 0.3),
                       (-s * 0.04 + i * s * 0.16, -s * 0.55 - f * s * 0.3),
                       (-s * 0.08 + i * s * 0.16, -s * 0.65 - f * s * 0.3)], (1, 1, 1), lw * 0.8)
        ctx.move_to(-s * 0.25, -s * 0.38)
        ctx.line_to(s * 0.25, -s * 0.38)
        ctx.line_to(s * 0.18, s * 0.4)
        ctx.line_to(-s * 0.18, s * 0.4)
        ctx.close_path()
        ink_fill(ctx, (0.97, 0.95, 0.9), lw)
        rrect(ctx, -s * 0.28, -s * 0.48, s * 0.56, s * 0.12, s * 0.04)
        ink_fill(ctx, (0.3, 0.2, 0.15), lw)
        rrect(ctx, -s * 0.22, -s * 0.08, s * 0.44, s * 0.2, s * 0.03)
        ink_fill(ctx, (0.55, 0.35, 0.2), lw * 0.7)
    elif name == "donut":
        ctx.arc(0, 0, s * 0.4, 0, 2 * math.pi)
        ink_fill(ctx, (0.85, 0.6, 0.35), lw)
        ctx.arc(0, -s * 0.02, s * 0.33, 0, 2 * math.pi)
        ink_fill(ctx, (0.98, 0.55, 0.75), lw * 0.6)
        ctx.arc(0, 0, s * 0.12, 0, 2 * math.pi)
        ink_fill(ctx, (0.85, 0.6, 0.35), lw)
        for k in range(7):
            a = k * 0.9
            r = s * 0.23
            line(ctx, [(math.cos(a) * r, math.sin(a) * r), (math.cos(a) * r + s * 0.05, math.sin(a) * r + s * 0.02)],
                 [(0.3, 0.6, 1), (1, 0.9, 0.2), (0.4, 0.85, 0.4)][k % 3], lw * 0.9)
    elif name == "burger":
        ctx.arc(0, -s * 0.05, s * 0.4, math.pi, 2 * math.pi)
        ctx.close_path()
        ink_fill(ctx, (0.9, 0.6, 0.25), lw)
        rrect(ctx, -s * 0.42, -s * 0.06, s * 0.84, s * 0.08, s * 0.04)
        ink_fill(ctx, (0.45, 0.85, 0.35), lw * 0.7)
        rrect(ctx, -s * 0.4, s * 0.02, s * 0.8, s * 0.14, s * 0.06)
        ink_fill(ctx, (0.45, 0.25, 0.15), lw)
        rrect(ctx, -s * 0.4, s * 0.16, s * 0.8, s * 0.14, s * 0.07)
        ink_fill(ctx, (0.9, 0.6, 0.25), lw)
    elif name in ("soda", "energy_drink"):
        rrect(ctx, -s * 0.2, -s * 0.42, s * 0.4, s * 0.84, s * 0.08)
        ink_fill(ctx, (0.85, 0.15, 0.2) if name == "soda" else (0.2, 0.75, 0.35), lw)
        rrect(ctx, -s * 0.2, -s * 0.1, s * 0.4, s * 0.16, 1)
        ink_fill(ctx, WHITE, lw * 0.6)
    elif name == "apple":
        for sx in (-1, 1):
            oval(ctx, sx * s * 0.13, s * 0.05, s * 0.24, s * 0.3)
            ink_fill(ctx, (0.9, 0.2, 0.2), lw)
        line(ctx, [(0, -s * 0.2), (s * 0.04, -s * 0.38)], (0.4, 0.25, 0.1), lw * 1.2)
        oval(ctx, s * 0.13, -s * 0.32, s * 0.1, s * 0.05)
        ink_fill(ctx, (0.4, 0.8, 0.35), lw * 0.6)
    elif name == "water":
        rrect(ctx, -s * 0.16, -s * 0.3, s * 0.32, s * 0.75, s * 0.08)
        ink_fill(ctx, (0.75, 0.9, 1.0), lw)
        rrect(ctx, -s * 0.1, -s * 0.45, s * 0.2, s * 0.15, s * 0.03)
        ink_fill(ctx, (0.25, 0.5, 0.9), lw)
        rrect(ctx, -s * 0.16, -s * 0.02, s * 0.32, s * 0.16, 1)
        ink_fill(ctx, (0.25, 0.5, 0.9), lw * 0.6)
    elif name == "phone":
        rrect(ctx, -s * 0.2, -s * 0.38, s * 0.4, s * 0.76, s * 0.07)
        ink_fill(ctx, (0.15, 0.15, 0.18), lw)
        rrect(ctx, -s * 0.15, -s * 0.31, s * 0.3, s * 0.6, s * 0.03)
        col(ctx, (0.55, 0.8, 1.0))
        ctx.fill()
    elif name in ("pill", "medicine"):
        ctx.save()
        ctx.rotate(-0.6)
        rrect(ctx, -s * 0.35, -s * 0.14, s * 0.35, s * 0.28, s * 0.14)
        ink_fill(ctx, (0.95, 0.35, 0.35), lw)
        rrect(ctx, 0, -s * 0.14, s * 0.35, s * 0.28, s * 0.14)
        ink_fill(ctx, WHITE, lw)
        ctx.restore()
    elif name == "pizza":
        ctx.move_to(-s * 0.3, -s * 0.35)
        ctx.line_to(s * 0.3, -s * 0.35)
        ctx.line_to(0, s * 0.42)
        ctx.close_path()
        ink_fill(ctx, (1.0, 0.8, 0.3), lw)
        rrect(ctx, -s * 0.34, -s * 0.45, s * 0.68, s * 0.12, s * 0.06)
        ink_fill(ctx, (0.85, 0.55, 0.25), lw)
        for x, y in ((-0.1, -0.18), (0.1, -0.12), (0, 0.08)):
            ctx.arc(x * s, y * s, s * 0.06, 0, 2 * math.pi)
            ink_fill(ctx, (0.85, 0.2, 0.2), lw * 0.5)
    elif name in ("icecream", "candy", "sugar", "cake"):
        if name == "icecream":
            ctx.move_to(-s * 0.18, -s * 0.05)
            ctx.line_to(s * 0.18, -s * 0.05)
            ctx.line_to(0, s * 0.45)
            ctx.close_path()
            ink_fill(ctx, (0.9, 0.7, 0.4), lw)
            ctx.arc(0, -s * 0.15, s * 0.2, 0, 2 * math.pi)
            ink_fill(ctx, (1.0, 0.7, 0.8), lw)
        elif name == "candy":
            oval(ctx, 0, 0, s * 0.22, s * 0.16)
            ink_fill(ctx, (0.95, 0.3, 0.5), lw)
            for sx in (-1, 1):
                ctx.move_to(sx * s * 0.2, 0)
                ctx.line_to(sx * s * 0.42, -s * 0.13)
                ctx.line_to(sx * s * 0.42, s * 0.13)
                ctx.close_path()
                ink_fill(ctx, (0.95, 0.3, 0.5), lw)
        elif name == "sugar":
            for x, y in ((-0.15, 0.1), (0.15, 0.1), (0, -0.16)):
                rrect(ctx, x * s - s * 0.14, y * s - s * 0.14, s * 0.28, s * 0.28, s * 0.03)
                ink_fill(ctx, WHITE, lw)
        else:
            rrect(ctx, -s * 0.35, -s * 0.1, s * 0.7, s * 0.4, s * 0.04)
            ink_fill(ctx, (0.95, 0.85, 0.7), lw)
            rrect(ctx, -s * 0.35, -s * 0.18, s * 0.7, s * 0.14, s * 0.06)
            ink_fill(ctx, (1.0, 0.6, 0.75), lw)
            line(ctx, [(0, -s * 0.18), (0, -s * 0.38)], (0.5, 0.7, 1.0), lw * 1.5)
            oval(ctx, 0, -s * 0.44, s * 0.04, s * 0.07)
            col(ctx, (1, 0.7, 0.1))
            ctx.fill()
    elif name in ("salad", "vegetables"):
        ctx.arc(0, -s * 0.02, s * 0.38, 0, math.pi)
        ctx.close_path()
        ink_fill(ctx, (0.95, 0.95, 0.95), lw)
        for k, c in enumerate([(0.35, 0.8, 0.3), (0.95, 0.3, 0.25), (0.45, 0.85, 0.35), (1, 0.6, 0.2)]):
            ctx.arc(-s * 0.22 + k * s * 0.15, -s * 0.06, s * 0.1, 0, 2 * math.pi)
            ink_fill(ctx, c, lw * 0.6)
    elif name in ("wine", "alcohol", "beer"):
        rrect(ctx, -s * 0.18, -s * 0.38, s * 0.36, s * 0.7, s * 0.05)
        ink_fill(ctx, (0.95, 0.75, 0.2), lw)
        rrect(ctx, -s * 0.18, -s * 0.46, s * 0.36, s * 0.14, s * 0.07)
        ink_fill(ctx, WHITE, lw)
        ctx.arc(s * 0.24, -s * 0.05, s * 0.12, -math.pi / 2, math.pi / 2)
        col(ctx, INK)
        ctx.set_line_width(lw * 1.5)
        ctx.stroke()
    elif name == "dumbbell":
        rrect(ctx, -s * 0.3, -s * 0.04, s * 0.6, s * 0.08, s * 0.03)
        ink_fill(ctx, (0.8, 0.82, 0.86), lw * 0.8)
        for sx in (-1, 1):
            rrect(ctx, sx * s * 0.3 - s * 0.07, -s * 0.16, s * 0.14, s * 0.32, s * 0.03)
            ink_fill(ctx, (0.95, 0.45, 0.35), lw)
    elif name in ("clock", "alarm"):
        ctx.arc(0, 0, s * 0.38, 0, 2 * math.pi)
        ink_fill(ctx, WHITE, lw)
        line(ctx, [(0, 0), (0, -s * 0.25)], INK, lw)
        line(ctx, [(0, 0), (math.sin(t) * s * 0.3, -math.cos(t) * s * 0.3)], (0.9, 0.2, 0.2), lw * 0.7)
    elif name == "turkey":
        for i in range(3):   # steam
            f = (t * 0.5 + i / 3) % 1
            line(ctx, [(-s * 0.2 + i * s * 0.2, -s * 0.3 - f * s * 0.3), (-s * 0.15 + i * s * 0.2, -s * 0.42 - f * s * 0.3),
                       (-s * 0.2 + i * s * 0.2, -s * 0.54 - f * s * 0.3)], (1, 1, 1), lw * 0.7)
        oval(ctx, 0, s * 0.28, s * 0.55, s * 0.1)
        ink_fill(ctx, WHITE, lw)
        for sx in (-1, 1):   # drumsticks
            ctx.save()
            ctx.translate(sx * s * 0.33, s * 0.05)
            ctx.rotate(sx * 0.7)
            rrect(ctx, -s * 0.03, -s * 0.3, s * 0.06, s * 0.2, s * 0.03)
            ink_fill(ctx, (0.97, 0.95, 0.9), lw * 0.6)
            oval(ctx, 0, -s * 0.05, s * 0.1, s * 0.13)
            ink_fill(ctx, (0.78, 0.45, 0.18), lw)
            ctx.restore()
        oval(ctx, 0, s * 0.08, s * 0.38, s * 0.24)
        ink_fill(ctx, (0.82, 0.5, 0.2), lw)
        oval(ctx, -s * 0.1, -s * 0.02, s * 0.12, s * 0.06)
        col(ctx, WHITE, 0.4)
        ctx.fill()
    elif name == "pie":
        ctx.move_to(-s * 0.4, 0)
        ctx.line_to(s * 0.4, 0)
        ctx.line_to(s * 0.32, s * 0.18)
        ctx.line_to(-s * 0.32, s * 0.18)
        ctx.close_path()
        ink_fill(ctx, (0.85, 0.6, 0.3), lw)
        oval(ctx, 0, 0, s * 0.4, s * 0.1)
        ink_fill(ctx, (0.85, 0.45, 0.2), lw)
    elif name == "plate":
        oval(ctx, 0, 0, s * 0.42, s * 0.12)
        ink_fill(ctx, WHITE, lw)
        oval(ctx, -s * 0.1, -s * 0.03, s * 0.12, s * 0.05)
        ink_fill(ctx, (0.82, 0.5, 0.2), lw * 0.6)
        oval(ctx, s * 0.12, -s * 0.02, s * 0.1, s * 0.05)
        ink_fill(ctx, (0.45, 0.8, 0.35), lw * 0.6)
    elif name == "gift":
        rrect(ctx, -s * 0.3, -s * 0.2, s * 0.6, s * 0.45, s * 0.03)
        ink_fill(ctx, (0.9, 0.2, 0.25), lw)
        rrect(ctx, -s * 0.05, -s * 0.2, s * 0.1, s * 0.45, 1)
        ink_fill(ctx, (1.0, 0.85, 0.25), lw * 0.6)
        for sx in (-1, 1):
            oval(ctx, sx * s * 0.1, -s * 0.26, s * 0.1, s * 0.06)
            ink_fill(ctx, (1.0, 0.85, 0.25), lw * 0.6)
    elif name == "cigarette":
        rrect(ctx, -s * 0.4, -s * 0.05, s * 0.8, s * 0.1, s * 0.03)
        ink_fill(ctx, WHITE, lw * 0.6)
    elif name in ("toothbrush",):
        rrect(ctx, -s * 0.4, -s * 0.04, s * 0.7, s * 0.08, s * 0.04)
        ink_fill(ctx, (0.3, 0.6, 1.0), lw * 0.6)
    else:
        try:   # anything else: the colourful actor library
            from . import actors
            if name in actors.ACTORS:
                actors.draw(ctx, name, s, t, "", {})
        except Exception:  # noqa: BLE001
            pass


PROPS = ("turkey", "pie", "plate", "gift", "coffee", "donut", "burger", "soda", "energy_drink", "apple", "water", "phone", "pill", "pizza", "icecream",
         "candy", "sugar", "cake", "salad", "alcohol", "dumbbell", "clock")
