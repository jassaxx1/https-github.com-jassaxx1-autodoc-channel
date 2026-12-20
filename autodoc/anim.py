"""2D motion-graphics scenes drawn with cairo (free, anti-aliased vector drawing).

Each scene type takes simple JSON parameters chosen by the script writer, works in 16:9 and 9:16,
and keeps clear of the Shorts caption zone. Frames are piped straight into FFmpeg.

Types: title, big_number, timeline, flow, chart, body, particles, compare, list
"""
from __future__ import annotations

import math
import random
import re
import subprocess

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

TYPES = ("title", "big_number", "timeline", "flow", "chart", "body", "particles", "compare", "list")
ORGANS = ("brain", "eyes", "mouth", "lungs", "heart", "liver", "stomach", "pancreas", "kidneys",
          "intestines", "bladder", "muscles", "fat", "skin", "blood")
ORGAN_ALIASES = {"gut": "intestines", "colon": "intestines", "small intestine": "intestines",
                 "large intestine": "intestines", "bowel": "intestines", "kidney": "kidneys",
                 "lung": "lungs", "muscle": "muscles", "adipose tissue": "fat", "belly": "fat",
                 "blood vessels": "blood", "arteries": "blood", "veins": "blood", "bloodstream": "blood",
                 "tongue": "mouth", "throat": "mouth", "eye": "eyes", "nerves": "brain",
                 "nervous system": "brain", "gallbladder": "liver", "arm": "muscles"}
CHART_SHAPES = ("rise_then_fall", "rise", "fall", "spike_then_crash", "steady", "wave")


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


# ── validation ──────────────────────────────────────────────────
def validate(spec) -> dict | None:
    """Normalise an LLM-provided visual spec; None means 'use an image instead'."""
    if not isinstance(spec, dict):
        return None
    t = str(spec.get("type", "")).strip().lower()
    if t not in TYPES:
        return None
    out = {"type": t, "title": short_text(spec.get("title", ""), 70)}
    if t == "title":
        out["text"] = short_text(spec.get("text") or spec.get("title"), 60)
        out["subtitle"] = short_text(spec.get("subtitle", ""), 70)
        return out if out["text"] else None
    if t == "big_number":
        m = re.search(r"-?\d+(?:[.,]\d+)?", str(spec.get("value", "")))
        if not m:
            return None
        out["value"] = float(m.group(0).replace(",", "."))
        out["decimals"] = len(m.group(0).split(".")[1]) if "." in m.group(0) else 0
        out["prefix"] = short_text(spec.get("prefix", ""), 6)
        out["suffix"] = short_text(spec.get("suffix", ""), 14)
        out["label"] = short_text(spec.get("label", ""), 70)
        return out
    if t == "timeline":
        steps = [{"time": short_text(s.get("time", ""), 14), "label": short_text(s.get("label", ""), 40)}
                 for s in spec.get("steps", []) if isinstance(s, dict) and s.get("label")][:5]
        if len(steps) < 2:
            return None
        out["steps"] = steps
        return out
    if t in ("flow", "list"):
        key = "nodes" if t == "flow" else "items"
        items = [short_text(x, 26 if t == "flow" else 60) for x in spec.get(key, []) if str(x).strip()][:5 if t == "flow" else 4]
        if len(items) < 2:
            return None
        out[key] = items
        return out
    if t == "chart":
        shape = str(spec.get("shape", "rise_then_fall")).lower()
        out["shape"] = shape if shape in CHART_SHAPES else "rise_then_fall"
        out["x_label"] = short_text(spec.get("x_label", "time"), 24)
        out["y_label"] = short_text(spec.get("y_label", ""), 24)
        out["annotation"] = short_text(spec.get("annotation", ""), 40)
        return out
    if t == "body":
        organ = str(spec.get("organ", "")).strip().lower()
        organ = ORGAN_ALIASES.get(organ, organ)
        out["organ"] = organ if organ in ORGANS else "blood"
        out["label"] = short_text(spec.get("label", ""), 60)
        return out
    if t == "particles":
        out["label"] = short_text(spec.get("label", ""), 60)
        out["source"] = short_text(spec.get("from", "") or spec.get("source", ""), 22)
        out["target"] = short_text(spec.get("to", "") or spec.get("target", ""), 22)
        out["particle"] = short_text(spec.get("particle", ""), 18)
        mode = str(spec.get("mode", "enter")).lower()
        out["mode"] = mode if mode in ("enter", "flow") else "enter"
        return out
    if t == "compare":
        left, right = spec.get("left") or {}, spec.get("right") or {}
        if not isinstance(left, dict) or not isinstance(right, dict) or not left.get("text") or not right.get("text"):
            return None
        out["left"] = {"title": short_text(left.get("title", "Myth"), 16), "text": short_text(left["text"], 90)}
        out["right"] = {"title": short_text(right.get("title", "Fact"), 16), "text": short_text(right["text"], 90)}
        return out
    return None


def visible_text(spec: dict) -> str:
    """All on-screen words of a spec (for fact-checking)."""
    parts = []

    def walk(v):
        if isinstance(v, str):
            parts.append(v)
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            parts.append(str(v))
        elif isinstance(v, dict):
            for k, x in v.items():
                if k not in ("type", "shape", "mode", "decimals", "organ"):
                    walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(spec)
    return " · ".join(p for p in parts if p)


# ── scene renderer ──────────────────────────────────────────────
class Scene:
    def __init__(self, spec: dict, w: int, h: int, seconds: float, seed: int = 0):
        self.spec, self.w, self.h, self.dur = spec, w, h, max(0.5, seconds)
        self.vertical = h > w
        self.u = min(w, h) / 1080.0 * (1.22 if h > w else 1.12)   # size unit (bigger on phones)
        # Content area (Shorts keep clear of captions in the lower third and UI on the right).
        if self.vertical:
            self.area = (0.07 * w, 0.07 * h, 0.86 * w, 0.56 * h)
        else:
            self.area = (0.07 * w, 0.09 * h, 0.86 * w, 0.82 * h)
        self.rng = random.Random(seed)
        self.blobs = [(self.rng.random(), self.rng.random(), 0.25 + self.rng.random() * 0.35,
                       PALETTE[i % len(PALETTE)], self.rng.random() * 6.28) for i in range(4)]
        self.particles = [(self.rng.random(), self.rng.random(), self.rng.random()) for _ in range(46)]
        self.bg = self._background()

    def _background(self):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, self.w, self.h)
        ctx = cairo.Context(surf)
        g = cairo.LinearGradient(0, 0, 0, self.h)
        g.add_color_stop_rgb(0, *BG_TOP)
        g.add_color_stop_rgb(1, *BG_BOTTOM)
        ctx.set_source(g)
        ctx.paint()
        # faint dot grid for a "lab" feel
        step = 54 * self.u
        rgba(ctx, TEXT, 0.035)
        y = step / 2
        while y < self.h:
            x = step / 2
            while x < self.w:
                ctx.arc(x, y, 1.6 * self.u, 0, 6.283)
                ctx.fill()
                x += step
            y += step
        return surf

    # Intro animation runs over the first ~3 s (or 60% of a short scene); the rest holds with gentle motion.
    def intro(self, t):
        return clamp(t / min(3.2, self.dur * 0.6))

    def frame(self, ctx, t):
        ctx.set_source_surface(self.bg, 0, 0)
        ctx.paint()
        for x, y, r, col, ph in self.blobs:   # slow drifting colour glows
            cx = (x + 0.04 * math.sin(t * 0.25 + ph)) * self.w
            cy = (y + 0.04 * math.cos(t * 0.2 + ph)) * self.h
            glow(ctx, cx, cy, r * max(self.w, self.h) * 0.6, col, 0.06)
        fade = ease_out(seg(t, 0, 0.35))
        ctx.push_group()
        getattr(self, "_" + self.spec["type"])(ctx, t, self.intro(t))
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(fade)

    def _heading(self, ctx, title, p, y=None):
        if not title:
            return 0
        x0, y0, aw, _ = self.area
        size = (58 if self.vertical else 52) * self.u
        hgt = text(ctx, title, x0 + aw / 2, (y if y is not None else y0) - (1 - ease_out(p)) * 20 * self.u,
                   size, TEXT, ease_out(p), max_w=aw * 0.95, max_lines=2)
        bar = aw * 0.12 * ease_out(seg(p, 0.2, 0.8))
        rgba(ctx, TEAL)
        rounded_rect(ctx, x0 + aw / 2 - bar / 2, (y if y is not None else y0) + hgt + 10 * self.u, bar, 6 * self.u, 3 * self.u)
        ctx.fill()
        return hgt + 40 * self.u

    # ── types ───────────────────────────────────────────────────
    def _title(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        cx, cy = x0 + aw / 2, y0 + ah * (0.38 if self.vertical else 0.36)
        size = (96 if self.vertical else 88) * self.u
        lines = wrap(ctx, self.spec["text"], size, aw * 0.9)
        total = len(lines) * size * 1.15
        for i, ln in enumerate(lines):
            lp = ease_out(seg(p, 0.1 * i, 0.5 + 0.1 * i))
            text(ctx, ln, cx, cy - total / 2 + i * size * 1.15 + (1 - lp) * 40 * self.u, size, TEXT, lp, max_w=aw)
        bar = aw * 0.3 * ease_out(seg(p, 0.35, 0.85))
        rgba(ctx, TEAL)
        rounded_rect(ctx, cx - bar / 2, cy + total / 2 + 18 * self.u, bar, 9 * self.u, 4 * self.u)
        ctx.fill()
        text(ctx, self.spec.get("subtitle"), cx, cy + total / 2 + 52 * self.u, 40 * self.u, MUTED,
             ease_out(seg(p, 0.5, 1)), max_w=aw * 0.85, bold=False)

    def _big_number(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("title"), p)
        cx = x0 + aw / 2
        r = min(aw, ah - (top - y0)) * (0.30 if self.vertical else 0.31)
        cy = top + r + 20 * self.u
        k = ease_out(seg(p, 0.1, 0.9))
        rgba(ctx, TEXT, 0.08)
        ctx.set_line_width(16 * self.u)
        ctx.arc(cx, cy, r, 0, 2 * math.pi)
        ctx.stroke()
        rgba(ctx, TEAL)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(cx, cy, r, -math.pi / 2, -math.pi / 2 + 2 * math.pi * k * 0.999)
        ctx.stroke()
        glow(ctx, cx, cy, r * 1.4, TEAL, 0.10 + 0.05 * math.sin(t * 2))
        v = self.spec["value"] * k
        num = f"{v:,.{self.spec['decimals']}f}"
        s = f"{self.spec.get('prefix', '')}{num}"
        size = r * 0.62
        text(ctx, s, cx, cy - size * 0.62, size, TEXT, 1, max_w=r * 1.8, max_lines=1)
        text(ctx, self.spec.get("suffix"), cx, cy + size * 0.42, size * 0.38, YELLOW, ease_out(seg(p, 0.4, 0.8)),
             max_w=r * 1.6, max_lines=1)
        text(ctx, self.spec.get("label"), cx, cy + r + 34 * self.u, 42 * self.u, MUTED, ease_out(seg(p, 0.5, 1)),
             max_w=aw * 0.9, bold=False, max_lines=2)

    def _timeline(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("title"), p)
        steps = self.spec["steps"]
        n = len(steps)
        head = ease_in_out(seg(t, 0.4, max(0.5, self.dur * 0.75)))
        dot = 18 * self.u
        if not self.vertical:
            ly = top + (ah - (top - y0)) * 0.45
            xs = [x0 + aw * (0.08 + 0.84 * i / (n - 1)) for i in range(n)]
            rgba(ctx, TEXT, 0.15)
            ctx.set_line_width(8 * self.u)
            ctx.move_to(xs[0], ly)
            ctx.line_to(xs[-1], ly)
            ctx.stroke()
            hx = xs[0] + (xs[-1] - xs[0]) * head
            rgba(ctx, TEAL)
            ctx.move_to(xs[0], ly)
            ctx.line_to(hx, ly)
            ctx.stroke()
            glow(ctx, hx, ly, 40 * self.u, TEAL, 0.5)
            slot = aw * 0.84 / max(1, n - 1)
            for i, (x, st) in enumerate(zip(xs, steps)):
                appear = seg(head, i / max(1, n - 1) - 0.12, i / max(1, n - 1) + 0.001) if n > 1 else 1
                sc = back_out(appear)
                col = PALETTE[i % len(PALETTE)]
                rgba(ctx, col, clamp(appear * 1.5))
                ctx.arc(x, ly, dot * sc, 0, 2 * math.pi)
                ctx.fill()
                a = ease_out(appear)
                text(ctx, st["time"], x, ly - 100 * self.u + (1 - a) * 15 * self.u, 46 * self.u, col, a,
                     max_w=slot * 0.95, max_lines=1)
                text(ctx, st["label"], x, ly + 44 * self.u + (1 - a) * 15 * self.u, 40 * self.u, TEXT, a,
                     max_w=slot * 0.92, bold=False, max_lines=3)
        else:
            lx = x0 + aw * 0.12
            ys = [top + 20 * self.u + (ah - (top - y0) - 60 * self.u) * i / (n - 1) for i in range(n)]
            rgba(ctx, TEXT, 0.15)
            ctx.set_line_width(8 * self.u)
            ctx.move_to(lx, ys[0])
            ctx.line_to(lx, ys[-1])
            ctx.stroke()
            hy = ys[0] + (ys[-1] - ys[0]) * head
            rgba(ctx, TEAL)
            ctx.move_to(lx, ys[0])
            ctx.line_to(lx, hy)
            ctx.stroke()
            glow(ctx, lx, hy, 40 * self.u, TEAL, 0.5)
            for i, (y, st) in enumerate(zip(ys, steps)):
                appear = seg(head, i / (n - 1) - 0.12, i / (n - 1) + 0.001)
                col = PALETTE[i % len(PALETTE)]
                rgba(ctx, col, clamp(appear * 1.5))
                ctx.arc(lx, y, dot * back_out(appear), 0, 2 * math.pi)
                ctx.fill()
                a = ease_out(appear)
                tx = lx + 50 * self.u + (1 - a) * 20 * self.u
                text(ctx, st["time"], tx, y - 44 * self.u, 40 * self.u, col, a, align="left", max_lines=1)
                text(ctx, st["label"], tx, y + 2 * self.u, 36 * self.u, TEXT, a, max_w=aw * 0.78, align="left",
                     bold=False, max_lines=2)

    def _flow(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("title"), p)
        nodes = self.spec["nodes"]
        n = len(nodes)
        if not self.vertical:
            bw = min(aw / n * 0.72, 340 * self.u)
            bh = 150 * self.u
            cy = top + (ah - (top - y0)) * 0.42
            centers = [(x0 + aw * (i + 0.5) / n, cy) for i in range(n)]
        else:
            bw, bh = aw * 0.62, min(120 * self.u, (ah - (top - y0)) / n * 0.62)
            centers = [(x0 + aw / 2, top + (ah - (top - y0)) * (i + 0.5) / n) for i in range(n)]
        # particles travelling along the finished chain
        per = 0.85 / n
        if p >= 1 and n > 1:
            for k in range(10):
                f = ((t * 0.18 + k / 10) % 1) * (n - 1)
                i = int(f)
                local = f - i
                (ax, ay), (bx, by) = centers[i], centers[min(i + 1, n - 1)]
                x, y = ax + (bx - ax) * local, ay + (by - ay) * local
                glow(ctx, x, y, 22 * self.u, YELLOW, 0.8)

        for i, (cx, cy) in enumerate(centers):
            ap = seg(p, i * per, i * per + per * 1.2)
            if ap <= 0:
                continue
            sc = back_out(ap)
            col = PALETTE[i % len(PALETTE)]
            ctx.save()
            ctx.translate(cx, cy)
            ctx.scale(sc, sc)
            glow(ctx, 0, 0, bw * 0.8, col, 0.10)
            rgba(ctx, BG_TOP)
            rounded_rect(ctx, -bw / 2, -bh / 2, bw, bh, 26 * self.u)
            ctx.fill()
            rgba(ctx, col, 0.16)
            rounded_rect(ctx, -bw / 2, -bh / 2, bw, bh, 26 * self.u)
            ctx.fill_preserve()
            rgba(ctx, col, 0.95)
            ctx.set_line_width(4 * self.u)
            ctx.stroke()
            size = 40 * self.u
            lines = wrap(ctx, nodes[i], size, bw * 0.86)
            text(ctx, nodes[i], 0, -len(lines) * size * 1.22 / 2, size, TEXT, 1, max_w=bw * 0.86, max_lines=2)
            ctx.restore()
            if i < n - 1:
                nx, ny = centers[i + 1]
                if not self.vertical:
                    ax0, ay0, ax1, ay1 = cx + bw / 2 + 10 * self.u, cy, nx - bw / 2 - 10 * self.u, ny
                else:
                    ax0, ay0, ax1, ay1 = cx, cy + bh / 2 + 8 * self.u, nx, ny - bh / 2 - 8 * self.u
                arrow(ctx, ax0, ay0, ax1, ay1, ease_out(seg(p, (i + 0.7) * per, (i + 1.2) * per)), MUTED, 5 * self.u)

    def _chart(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("title"), p)
        pad = 70 * self.u
        gx, gy = x0 + pad, top + 20 * self.u
        gw, gh = aw - pad * 1.6, (ah - (top - y0)) - pad * 1.5
        rgba(ctx, TEXT, 0.35)
        ctx.set_line_width(4 * self.u)
        ctx.move_to(gx, gy)
        ctx.line_to(gx, gy + gh)
        ctx.line_to(gx + gw, gy + gh)
        ctx.stroke()
        text(ctx, self.spec["x_label"], gx + gw / 2, gy + gh + 14 * self.u, 32 * self.u, MUTED, 1, max_w=gw, bold=False)
        if self.spec.get("y_label"):
            ctx.save()
            ctx.translate(gx - 52 * self.u, gy + gh / 2)
            ctx.rotate(-math.pi / 2)
            text(ctx, self.spec["y_label"], 0, -16 * self.u, 32 * self.u, MUTED, 1, max_w=gh, bold=False)
            ctx.restore()
        shape = self.spec["shape"]

        def f(x):
            if shape == "rise":
                return 0.15 + 0.7 * (1 - math.exp(-3 * x))
            if shape == "fall":
                return 0.85 - 0.7 * (1 - math.exp(-3 * x))
            if shape == "spike_then_crash":
                return 0.25 + 0.65 * math.exp(-((x - 0.3) / 0.12) ** 2) - 0.12 * (x > 0.45) * min(1, (x - 0.45) * 5) * math.exp(-(x - 0.6) * 3)
            if shape == "steady":
                return 0.5 + 0.03 * math.sin(x * 12)
            if shape == "wave":
                return 0.5 + 0.3 * math.sin(x * 2 * math.pi * 1.5)
            return 0.2 + 0.65 * math.exp(-((x - 0.35) / 0.2) ** 2)   # rise_then_fall
        k = ease_in_out(seg(p, 0.1, 1.0))
        pts = [(gx + gw * i / 120, gy + gh * (1 - f(i / 120))) for i in range(int(120 * k) + 1)]
        if len(pts) > 1:
            ctx.move_to(pts[0][0], gy + gh)
            for x, y in pts:
                ctx.line_to(x, y)
            ctx.line_to(pts[-1][0], gy + gh)
            ctx.close_path()
            g = cairo.LinearGradient(0, gy, 0, gy + gh)
            g.add_color_stop_rgba(0, *TEAL, 0.35)
            g.add_color_stop_rgba(1, *TEAL, 0.0)
            ctx.set_source(g)
            ctx.fill()
            rgba(ctx, TEAL)
            ctx.set_line_width(7 * self.u)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.move_to(*pts[0])
            for x, y in pts[1:]:
                ctx.line_to(x, y)
            ctx.stroke()
            hx, hy = pts[-1]
            glow(ctx, hx, hy, 36 * self.u, YELLOW, 0.9)
        if self.spec.get("annotation") and k >= 1:
            xs = [i / 120 for i in range(121)]
            px = max(xs, key=f) if shape != "fall" else 0.0
            ax, ay = gx + gw * px, gy + gh * (1 - f(px))
            a = ease_out(seg(t, self.dur * 0.6, self.dur * 0.6 + 0.6))
            text(ctx, self.spec["annotation"], min(max(ax, gx + gw * 0.25), gx + gw * 0.75), max(gy, ay - 70 * self.u),
                 34 * self.u, YELLOW, a, max_w=gw * 0.5, max_lines=2)

    # Body in normalised units: origin at top-centre, 1.0 = body height.
    ORGAN_SHAPES = {
        "brain": [(0, 0.072, 0.052, 0.038)], "eyes": [(-0.022, 0.098, 0.01, 0.008), (0.022, 0.098, 0.01, 0.008)],
        "mouth": [(0, 0.132, 0.02, 0.008)], "lungs": [(-0.062, 0.285, 0.048, 0.075), (0.062, 0.285, 0.048, 0.075)],
        "heart": [(0.022, 0.305, 0.032, 0.032)], "liver": [(-0.058, 0.385, 0.072, 0.036)],
        "stomach": [(0.058, 0.395, 0.046, 0.036)], "pancreas": [(0.012, 0.435, 0.062, 0.014)],
        "kidneys": [(-0.078, 0.445, 0.02, 0.032), (0.078, 0.445, 0.02, 0.032)],
        "intestines": [(0, 0.495, 0.095, 0.058)], "bladder": [(0, 0.565, 0.028, 0.02)],
        "muscles": [(-0.235, 0.33, 0.036, 0.09), (0.235, 0.33, 0.036, 0.09), (-0.09, 0.72, 0.042, 0.1), (0.09, 0.72, 0.042, 0.1)],
        "fat": [(0, 0.47, 0.15, 0.075)],
    }

    def _body_outline(self, ctx, bx, by, s):
        def R(x, y, w, h, r):
            rounded_rect(ctx, bx + x * s, by + y * s, w * s, h * s, r * s)
        ctx.arc(bx, by + 0.085 * s, 0.075 * s, 0, 2 * math.pi)       # head
        R(-0.03, 0.15, 0.06, 0.05, 0.02)                              # neck
        R(-0.175, 0.19, 0.35, 0.40, 0.07)                             # torso
        R(-0.265, 0.2, 0.075, 0.38, 0.035)                            # arms
        R(0.19, 0.2, 0.075, 0.38, 0.035)
        R(-0.15, 0.56, 0.12, 0.43, 0.05)                              # legs
        R(0.03, 0.56, 0.12, 0.43, 0.05)

    def _body(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        organ = self.spec["organ"]
        if self.vertical:
            s = ah * 0.80
            bx, by = x0 + aw / 2, y0
            label_box = (x0 + aw * 0.05, y0 + ah * 0.82, aw * 0.9)
        else:
            s = ah * 0.98
            bx, by = x0 + aw * 0.28, y0
            label_box = (x0 + aw * 0.52, y0 + ah * 0.30, aw * 0.46)
        a = ease_out(seg(p, 0, 0.5))
        # silhouette
        self._body_outline(ctx, bx, by + (1 - a) * 30 * self.u, s)
        rgba(ctx, BLUE, 0.10 * a)
        ctx.fill_preserve()
        rgba(ctx, BLUE, 0.55 * a)
        ctx.set_line_width(4 * self.u)
        ctx.stroke()
        # all organs faintly, target organ glowing
        pulse = 0.5 + 0.5 * math.sin(t * 3.2)
        hp = ease_out(seg(p, 0.35, 0.8))
        for name, shapes in self.ORGAN_SHAPES.items():
            if name in ("fat", "muscles") and name != organ:
                continue
            hot = name == organ
            for ox, oy, rx, ry in shapes:
                cx, cy = bx + ox * s, by + oy * s
                if hot:
                    glow(ctx, cx, cy, max(rx, ry) * s * (2.6 + 0.5 * pulse), CORAL, 0.45 * hp)
                ellipse(ctx, cx, cy, rx * s, ry * s)
                rgba(ctx, CORAL if hot else TEXT, (0.95 if hot else 0.16) * (hp if hot else a))
                ctx.fill()
        if organ == "skin":
            self._body_outline(ctx, bx, by, s)
            rgba(ctx, CORAL, (0.5 + 0.4 * pulse) * hp)
            ctx.set_line_width(10 * self.u)
            ctx.stroke()
        if organ == "blood":
            rgba(ctx, CORAL, 0.85 * hp)
            ctx.set_line_width(5 * self.u)
            hx, hy = bx + 0.022 * s, by + 0.305 * s
            for ex, ey in [(-0.23, 0.55), (0.23, 0.55), (-0.09, 0.95), (0.09, 0.95), (0, 0.08)]:
                ctx.move_to(hx, hy)
                ctx.curve_to(hx + (ex * 0.5) * s, hy, bx + ex * s, by + (ey * 0.6 + 0.12) * s, bx + ex * s, by + ey * s)
                ctx.stroke()
            for k in range(8):   # blood cells flowing out from the heart
                f = (t * 0.35 + k / 8) % 1
                ex, ey = [(-0.23, 0.55), (0.23, 0.55), (-0.09, 0.95), (0.09, 0.95)][k % 4]
                glow(ctx, hx + (bx + ex * s - hx) * f, hy + (by + ey * s - hy) * f, 16 * self.u, CORAL, 0.9 * hp)
        # callout
        lx, ly, lw = label_box
        if self.spec.get("label") or self.spec.get("title"):
            la = ease_out(seg(p, 0.55, 1))
            shapes = self.ORGAN_SHAPES.get(organ) or [(0, 0.35, 0.1, 0.1)]
            ox, oy, rx, _ = shapes[0]
            ax, ay = bx + ox * s, by + oy * s
            tx = lx if not self.vertical else lx + lw / 2
            ty = ly + 30 * self.u if not self.vertical else ly
            rgba(ctx, TEXT, 0.6 * la)
            ctx.set_line_width(3 * self.u)
            ctx.move_to(ax + (rx * s if not self.vertical else 0), ay)
            ctx.line_to(ax + (rx * s if not self.vertical else 0) + (tx - ax) * la * 0.97, ay + (ty - ay) * la * 0.97)
            ctx.stroke()
            ctx.arc(ax, ay, 6 * self.u, 0, 2 * math.pi)
            ctx.fill()
            name = organ.title() if organ != "blood" else "Bloodstream"
            if self.vertical:
                text(ctx, name.upper(), lx + lw / 2, ly - 10 * self.u, 46 * self.u, CORAL, la, max_w=lw)
                text(ctx, self.spec.get("label") or self.spec.get("title"), lx + lw / 2, ly + 48 * self.u, 40 * self.u,
                     TEXT, la, max_w=lw, max_lines=3)
            else:
                text(ctx, name.upper(), lx + 20 * self.u, ly, 46 * self.u, CORAL, la, align="left", max_w=lw)
                text(ctx, self.spec.get("label") or self.spec.get("title"), lx + 20 * self.u, ly + 70 * self.u, 46 * self.u,
                     TEXT, la, max_w=lw * 0.95, align="left", max_lines=4)

    def _particles(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("label") or self.spec.get("title"), p)
        avail = ah - (top - y0)
        tube_y = top + avail * (0.28 if self.vertical else 0.30)
        tube_h = avail * (0.20 if self.vertical else 0.24)
        a = ease_out(seg(p, 0, 0.5))
        # vessel
        g = cairo.LinearGradient(0, tube_y - tube_h / 2, 0, tube_y + tube_h / 2)
        g.add_color_stop_rgba(0, *CORAL, 0.05 * a)
        g.add_color_stop_rgba(0.5, *CORAL, 0.18 * a)
        g.add_color_stop_rgba(1, *CORAL, 0.05 * a)
        ctx.set_source(g)
        ctx.rectangle(0, tube_y - tube_h / 2, self.w, tube_h)
        ctx.fill()
        rgba(ctx, CORAL, 0.55 * a)
        ctx.set_line_width(4 * self.u)
        for yy in (tube_y - tube_h / 2, tube_y + tube_h / 2):
            ctx.move_to(0, yy)
            ctx.line_to(self.w, yy)
            ctx.stroke()
        # target cell
        cell_r = min(aw, avail) * (0.22 if self.vertical else 0.20)
        ccx, ccy = x0 + aw * (0.70 if not self.vertical else 0.5), tube_y + tube_h / 2 + cell_r * 1.25
        cp = back_out(seg(p, 0.25, 0.7))
        glow(ctx, ccx, ccy, cell_r * 1.6 * cp, TEAL, 0.18)
        ellipse(ctx, ccx, ccy, cell_r * cp, cell_r * 0.85 * cp)
        rgba(ctx, TEAL, 0.14)
        ctx.fill_preserve()
        rgba(ctx, TEAL, 0.9)
        ctx.set_line_width(5 * self.u)
        ctx.set_dash([14 * self.u, 9 * self.u], (t * 20) % 23)
        ctx.stroke()
        ctx.set_dash([])
        ellipse(ctx, ccx - cell_r * 0.2, ccy + cell_r * 0.05, cell_r * 0.28 * cp, cell_r * 0.22 * cp)   # nucleus
        rgba(ctx, TEAL, 0.45)
        ctx.fill()
        # particles
        enter = self.spec["mode"] == "enter"
        door_x = ccx
        for i, (px, py, sp) in enumerate(self.particles):
            speed = 0.10 + sp * 0.08
            x = ((px + t * speed) % 1.15 - 0.075) * self.w
            y = tube_y + (py - 0.5) * tube_h * 0.75 + math.sin(t * 2 + i) * 4 * self.u
            col = YELLOW if i % 3 else CORAL
            if enter and i % 3 and x > door_x - 40 * self.u:
                # dive down into the cell
                d = clamp((x - (door_x - 40 * self.u)) / (cell_r * 1.2))
                x = door_x - 40 * self.u + (x - (door_x - 40 * self.u)) * (1 - d * 0.7)
                y = y + (ccy - y + (py - 0.5) * cell_r) * ease_in_out(d)
            if i % 3 == 0:   # red blood cells: discs
                ellipse(ctx, x, y, 16 * self.u, 11 * self.u)
                rgba(ctx, CORAL, 0.8 * a)
                ctx.fill()
            else:
                glow(ctx, x, y, 15 * self.u, col, 0.95 * a)
        la = ease_out(seg(p, 0.5, 1))
        if self.spec.get("source"):
            text(ctx, self.spec["source"], x0 + aw * 0.02, tube_y - tube_h / 2 - 54 * self.u, 36 * self.u, CORAL, la,
                 align="left", max_w=aw * 0.5, max_lines=1)
        if self.spec.get("particle"):
            glow(ctx, x0 + aw * 0.98 - 14 * self.u, tube_y - tube_h / 2 - 32 * self.u, 13 * self.u, YELLOW, la)
            text(ctx, self.spec["particle"], x0 + aw * 0.98 - 36 * self.u, tube_y - tube_h / 2 - 54 * self.u, 36 * self.u,
                 YELLOW, la, align="right", max_w=aw * 0.45, max_lines=1)
        if self.spec.get("target"):
            text(ctx, self.spec["target"], ccx, ccy + cell_r * 0.95 * cp + 12 * self.u, 38 * self.u, TEAL, la,
                 max_w=aw * 0.6, max_lines=1)

    def _compare(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("title"), p)
        avail = ah - (top - y0)
        gap = 30 * self.u
        if self.vertical:
            boxes = [(x0, top, aw, avail / 2 - gap / 2), (x0, top + avail / 2 + gap / 2, aw, avail / 2 - gap / 2)]
        else:
            boxes = [(x0, top + avail * 0.08, aw / 2 - gap / 2, avail * 0.62),
                     (x0 + aw / 2 + gap / 2, top + avail * 0.08, aw / 2 - gap / 2, avail * 0.62)]
        for i, (side, col, mark) in enumerate([("left", CORAL, cross), ("right", TEAL, checkmark)]):
            bx, by, bw, bh = boxes[i]
            ap = ease_out(seg(p, 0.15 + i * 0.3, 0.55 + i * 0.3))
            off = (1 - ap) * (60 * self.u) * (-1 if i == 0 else 1)
            ctx.save()
            ctx.translate(off if not self.vertical else 0, off if self.vertical else 0)
            rgba(ctx, col, 0.12 * ap)
            rounded_rect(ctx, bx, by, bw, bh, 30 * self.u)
            ctx.fill_preserve()
            rgba(ctx, col, 0.8 * ap)
            ctx.set_line_width(4 * self.u)
            ctx.stroke()
            icon = 70 * self.u
            mark(ctx, bx + 40 * self.u + icon / 2, by + 40 * self.u + icon / 2, icon, seg(p, 0.35 + i * 0.3, 0.7 + i * 0.3),
                 col, 11 * self.u)
            text(ctx, self.spec[side]["title"].upper(), bx + 60 * self.u + icon, by + 48 * self.u, 50 * self.u, col, ap,
                 align="left", max_w=bw - icon - 90 * self.u, max_lines=1)
            text(ctx, self.spec[side]["text"], bx + bw / 2, by + 70 * self.u + icon, 46 * self.u, TEXT, ap,
                 max_w=bw * 0.86, bold=False, max_lines=4 if not self.vertical else 3)
            ctx.restore()

    def _list(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("title"), p)
        items = self.spec["items"]
        n = len(items)
        row = min(170 * self.u, (ah - (top - y0)) / n)
        for i, item in enumerate(items):
            ap = seg(p, 0.15 + i * 0.18, 0.45 + i * 0.18)
            if ap <= 0:
                continue
            y = top + i * row + row / 2
            x = x0 + aw * 0.06 + (1 - ease_out(ap)) * 40 * self.u
            col = PALETTE[i % len(PALETTE)]
            rgba(ctx, col, 0.18 * ease_out(ap))
            ctx.arc(x + 32 * self.u, y, 34 * self.u, 0, 2 * math.pi)
            ctx.fill()
            checkmark(ctx, x + 32 * self.u, y, 34 * self.u, seg(ap, 0.3, 1), col, 7 * self.u)
            text(ctx, item, x + 92 * self.u, y - 30 * self.u, 48 * self.u, TEXT, ease_out(ap), max_w=aw * 0.8,
                 align="left", bold=False, max_lines=2)


def render_segment(args) -> str:
    """Process-pool entry point: (spec, out_path, seconds, (w, h), fps, seed)."""
    spec, out, seconds, size, fps, seed = args
    w, h = size
    scene = Scene(spec, w, h, seconds, seed)
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    ctx = cairo.Context(surf)
    frames = max(1, round(seconds * fps))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{w}x{h}", "-r", str(fps),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
           "-threads", "2", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for i in range(frames):
            scene.frame(ctx, i / fps)
            surf.flush()
            proc.stdin.write(bytes(surf.get_data()))
        proc.stdin.close()
    except BrokenPipeError:
        pass
    if proc.wait() != 0:
        raise RuntimeError(f"animation encode failed: {proc.stderr.read().decode()[-2000:]}")
    return str(out)


def still(spec: dict, size: tuple[int, int], t: float, path: str, seconds: float = 6.0) -> None:
    """Render one frame to PNG (thumbnails, previews)."""
    w, h = size
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    Scene(spec, w, h, seconds).frame(cairo.Context(surf), t)
    surf.write_to_png(path)
