"""Shared cairo drawing helpers and the colour theme."""
from __future__ import annotations

import math
import re

import cairo

# ── theme ───────────────────────────────────────────────────────
BG_TOP = (0.04, 0.07, 0.15)
BG_BOTTOM = (0.07, 0.04, 0.14)
TEXT = (0.96, 0.96, 0.98)
MUTED = (0.66, 0.71, 0.80)
TEAL = (0.16, 0.84, 0.76)
CORAL = (1.00, 0.42, 0.42)
YELLOW = (1.00, 0.80, 0.24)
BLUE = (0.36, 0.60, 1.00)
PALETTE = [TEAL, YELLOW, CORAL, BLUE, (0.72, 0.52, 1.0)]
FONT = "DejaVu Sans"

# ── helpers ─────────────────────────────────────────────────────
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def seg(t, a, b):
    """Local 0..1 progress of t inside [a, b]."""
    return clamp((t - a) / (b - a)) if b > a else float(t >= a)


def ease_out(x):
    return 1 - (1 - clamp(x)) ** 3


def ease_in_out(x):
    x = clamp(x)
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def back_out(x):
    x = clamp(x)
    c = 1.6
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def rgba(ctx, color, alpha=1.0):
    ctx.set_source_rgba(*color, alpha)


def rounded_rect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def ellipse(ctx, cx, cy, rx, ry):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(max(rx, 0.01), max(ry, 0.01))
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()


def glow(ctx, cx, cy, r, color, alpha):
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
    g.add_color_stop_rgba(0, *color, alpha)
    g.add_color_stop_rgba(1, *color, 0)
    ctx.set_source(g)
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.fill()


def wrap(ctx, text, size, max_w, bold=True):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    lines, line = [], ""
    for word in str(text).split():
        test = f"{line} {word}".strip()
        if ctx.text_extents(test).x_advance > max_w and line:
            lines.append(line)
            line = word
        else:
            line = test
    if line:
        lines.append(line)
    return lines


def text(ctx, s, x, y, size, color=TEXT, alpha=1.0, max_w=None, align="center", bold=True, line_h=1.22,
         max_lines=4):
    """Draw (wrapped) text with its top at y. Returns the height used."""
    if not s:
        return 0
    lines = wrap(ctx, s, size, max_w or 10 ** 6, bold)
    while len(lines) > max_lines and size > 12:   # shrink to fit
        size *= 0.9
        lines = wrap(ctx, s, size, max_w or 10 ** 6, bold)
    rgba(ctx, color, alpha)
    for i, ln in enumerate(lines):
        ext = ctx.text_extents(ln)
        lx = x - ext.x_advance / 2 if align == "center" else (x - ext.x_advance if align == "right" else x)
        ctx.move_to(lx, y + size * 0.95 + i * size * line_h)
        ctx.show_text(ln)
    return len(lines) * size * line_h


def arrow(ctx, x0, y0, x1, y1, p, color, width, alpha=1.0):
    if p <= 0:
        return
    xe, ye = x0 + (x1 - x0) * p, y0 + (y1 - y0) * p
    rgba(ctx, color, alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x0, y0)
    ctx.line_to(xe, ye)
    ctx.stroke()
    if p > 0.3:
        ang = math.atan2(y1 - y0, x1 - x0)
        hl = width * 3.2
        ctx.move_to(xe, ye)
        ctx.line_to(xe - hl * math.cos(ang - 0.5), ye - hl * math.sin(ang - 0.5))
        ctx.line_to(xe - hl * math.cos(ang + 0.5), ye - hl * math.sin(ang + 0.5))
        ctx.close_path()
        ctx.fill()


def checkmark(ctx, cx, cy, size, p, color, width):
    pts = [(-0.5, 0.0), (-0.15, 0.35), (0.55, -0.4)]
    pts = [(cx + a * size, cy + b * size) for a, b in pts]
    total = 2
    rgba(ctx, color)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(*pts[0])
    for i in range(1, 3):
        local = clamp(p * total - (i - 1))
        if local <= 0:
            break
        x = pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * local
        y = pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * local
        ctx.line_to(x, y)
    ctx.stroke()


def cross(ctx, cx, cy, size, p, color, width):
    rgba(ctx, color)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, (a, b) in enumerate([((-1, -1), (1, 1)), ((1, -1), (-1, 1))]):
        local = clamp(p * 2 - i)
        if local <= 0:
            continue
        ctx.move_to(cx + a[0] * size / 2, cy + a[1] * size / 2)
        ctx.line_to(cx + (a[0] + (b[0] - a[0]) * local) * size / 2, cy + (a[1] + (b[1] - a[1]) * local) * size / 2)
        ctx.stroke()


def short_text(s, n=60):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"


