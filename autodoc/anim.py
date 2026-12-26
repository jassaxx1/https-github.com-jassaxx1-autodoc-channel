"""2D motion-graphics scenes drawn with cairo (free, anti-aliased vector drawing).

Each scene type takes simple JSON parameters chosen by the script writer, works in 16:9 and 9:16,
and keeps clear of the Shorts caption zone. Frames are piped straight into FFmpeg.

Types: title, big_number, timeline, flow, chart, body, particles, compare, list,
       scene (animated cartoon actors), person (a character doing something), dock (lock-and-key receptors)
"""
from __future__ import annotations

import math
import random
import re
import subprocess

import cairo

from . import actors as A
from . import cartoon as C
from . import body3d as B3
from . import closeups as CU
from . import cozy as Z
from . import narrator as N
from . import sets as SETS
from .gfx import *  # noqa: F401,F403 - theme + drawing helpers
from .gfx import BG_TOP, BG_BOTTOM, BLUE, CORAL, MUTED, PALETTE, TEAL, TEXT, YELLOW, FONT  # noqa: F401
from .gfx import (arrow, back_out, checkmark, clamp, cross, ease_in_out, ease_out, ellipse, glow, rgba,  # noqa: F401
                  rounded_rect, seg, short_text, text, wrap)

TYPES = ("title", "big_number", "timeline", "flow", "chart", "body", "particles", "compare", "list",
         "scene", "person", "dock", "story", "host", "talk", "closeup", "pov", "3d")
NARRATOR_EXPR = {"sad": "worried", "angry": "serious", "neutral": "talk", "tired": "serious", "sick": "worried",
                 "smile": "happy", "surprised": "shocked"}
NARRATOR_ACT = {"happy": "talk", "shocked": "shrug", "explain": "talk", "idle": "idle"}


# Cartoon / narrator actions -> poses of the cozy character.
COZY_POSE = {"sleep": "bed", "lie": "bed", "yawn": "yawn", "phone": "phone", "drink": "drink", "eat": "drink",
             "shocked": "shocked", "stressed": "hold_head", "headache": "hold_head", "stomachache": "hold_belly",
             "stuffed": "hold_belly", "think": "think", "point": "point", "shrug": "shrug", "wave": "wave",
             "sit": "sit", "slump": "sit", "sneeze": "shocked", "happy": "wave", "cheers": "drink", "scratch": "think",
             "facepalm": "hold_head", "talk": "talk", "idle": "stand", "walk": "stand", "run": "stand",
             "exercise": "stand"}
COZY_EXPR = {"angry": "annoyed", "surprised": "shocked", "smile": "happy", "neutral": "neutral", "serious": "neutral"}


def _cozy_pose(v, default="stand"):
    v = str(v or "").strip().lower()
    return v if v in Z.POSES else COZY_POSE.get(v, default)


def _cozy_expr(v, default="neutral"):
    v = str(v or "").strip().lower()
    return v if v in Z.EXPRS else COZY_EXPR.get(v, default)


# Vivid backgrounds for the bright style (top-left, bottom-right), one per scene in turn.
BRIGHT_BG = [((0.98, 0.36, 0.33), (0.55, 0.08, 0.40)), ((0.20, 0.45, 0.98), (0.28, 0.10, 0.60)),
             ((0.05, 0.66, 0.60), (0.04, 0.26, 0.50)), ((1.00, 0.56, 0.12), (0.80, 0.16, 0.24)),
             ((0.62, 0.30, 0.98), (0.22, 0.08, 0.50))]


# Fresh, light backdrops for the daylight style: the subject stays the most colourful thing on screen.
DAY_BG = [((0.36, 0.80, 0.98), (0.72, 0.94, 1.00)), ((1.00, 0.78, 0.26), (1.00, 0.92, 0.62)),
          ((0.42, 0.88, 0.70), (0.80, 0.98, 0.86)), ((0.72, 0.62, 1.00), (0.90, 0.86, 1.00)),
          ((0.30, 0.86, 0.86), (0.76, 0.98, 0.94))]


def without_host(spec):
    """A narrator who is only heard: his on-camera scenes become the viewer's own moment."""
    if not isinstance(spec, dict):
        return spec
    if spec.get("type") in ("talk", "host"):
        pose = _cozy_pose(spec.get("action"))
        return validate({"type": "pov", "setting": "kitchen", "pose": "think" if pose in ("talk", "wave", "stand") else pose,
                         "expression": {"serious": "worried", "talk": "neutral"}.get(spec.get("expression"), spec.get("expression")),
                         "text": spec.get("sign") or spec.get("text") or ""})
    return dict(spec, who="you") if spec.get("who") == "doctor" else spec


def flat(spec: dict) -> dict:
    """A 3D scene as a drawn cartoon one (the backup when 3D is not available)."""
    if spec.get("type") != "3d":
        return spec
    sub, sign, organ = spec["subject"], spec.get("sign", ""), ORGAN_ALIASES.get(spec["subject"], spec["subject"])
    exact = CU.subject_name(sub)
    out = (validate({"type": "closeup", "subject": sub, "sign": sign, "rate": spec.get("rate")}) if exact
           else validate({"type": "body", "organ": organ, "label": sign}) if organ in ORGANS
           else validate({"type": "pov", "setting": "kitchen", "pose": "think", "expression": "worried", "text": sign}))
    return {**out, **{k: v for k, v in spec.items() if k.startswith("_")}}


def _n_expr(v, default="talk"):
    v = str(v or "").strip().lower()
    v = NARRATOR_EXPR.get(v, v)
    return v if v in N.EXPRESSIONS else default


def _n_act(v, default="talk"):
    v = str(v or "").strip().lower()
    v = NARRATOR_ACT.get(v, v)
    return v if v in N.ACTIONS else default
MOTIONS = ("arrow", "travel", "none")
ORGANS = ("brain", "eyes", "mouth", "lungs", "heart", "liver", "stomach", "pancreas", "kidneys",
          "intestines", "bladder", "muscles", "fat", "skin", "blood")
ORGAN_ALIASES = {"gut": "intestines", "colon": "intestines", "small intestine": "intestines",
                 "large intestine": "intestines", "bowel": "intestines", "kidney": "kidneys",
                 "lung": "lungs", "muscle": "muscles", "adipose tissue": "fat", "belly": "fat",
                 "blood vessels": "blood", "arteries": "blood", "veins": "blood", "bloodstream": "blood",
                 "tongue": "mouth", "throat": "mouth", "eye": "eyes", "nerves": "brain",
                 "nervous system": "brain", "gallbladder": "liver", "arm": "muscles"}
CHART_SHAPES = ("rise_then_fall", "rise", "fall", "spike_then_crash", "steady", "wave")


# ── validation ──────────────────────────────────────────────────
def validate(spec) -> dict | None:
    """Normalise an LLM-provided visual spec; None means 'use an image instead'."""
    if not isinstance(spec, dict):
        return None
    t = str(spec.get("type", "")).strip().lower()
    if t not in TYPES:
        return None
    if t == "3d":   # a real 3D scene (autodoc/body3d.py)
        return B3.spec(spec)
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
        if isinstance(spec.get("value"), (int, float)) and isinstance(spec.get("decimals"), int):
            out["decimals"] = spec["decimals"]   # already validated once: keep "20", not "20.0"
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
    if t == "scene":
        acts = []
        for a in spec.get("actors", []) or []:
            if isinstance(a, str):
                a = {"actor": a}
            if not isinstance(a, dict):
                continue
            name = _actor_name(a.get("actor") or a.get("name"))
            if name:
                acts.append({"actor": name, "action": _action(name, a.get("action")),
                             "label": short_text(a.get("label", ""), 22), "item": _actor_name(a.get("item"))})
        if not acts:
            return None
        out["actors"] = acts[:3]
        motion = str(spec.get("motion", "arrow")).lower()
        out["motion"] = motion if motion in MOTIONS else "arrow"
        out["caption"] = short_text(spec.get("caption", ""), 70)
        return out
    if t == "person":
        out["action"] = _action("person", spec.get("action"))
        out["item"] = _actor_name(spec.get("item"))
        out["thought"] = _actor_name(spec.get("thought"))
        out["label"] = short_text(spec.get("label", ""), 70)
        return out
    if t == "story":
        chars = []
        for c in (spec.get("characters") or spec.get("cast") or [])[:3]:
            if isinstance(c, str):
                c = {"who": c}
            if not isinstance(c, dict):
                continue
            who = str(c.get("who") or c.get("outfit") or "you").strip().lower()
            act = str(c.get("action", "idle")).strip().lower()
            expr = str(c.get("expression", "") or "").strip().lower()
            item = str(c.get("item", "") or "").strip().lower()
            chars.append({"who": who if who in C.OUTFITS else "you",
                          "action": act if act in C.ACTIONS else "idle",
                          "expression": expr if expr in C.EXPRESSIONS else "",
                          "item": item if item in C.PROPS or item in A.ACTORS else "",
                          "talking": bool(c.get("talking", False)),
                          "hat": str(c.get("hat", "") or "").lower() if str(c.get("hat", "") or "").lower() in C.HATS else ""})
        if not chars:
            chars = [{"who": "you", "action": "idle", "expression": "", "item": "", "talking": False}]
        setting = SETS.normalise(spec.get("setting"))
        if not setting:
            setting = "bedroom" if any(c["action"] in ("sleep", "lie") for c in chars) else "living_room"
        if any(c["action"] in ("sleep", "lie") for c in chars) and not setting.startswith("bedroom"):
            for c in chars:
                if c["action"] in ("sleep", "lie"):
                    c["action"] = "yawn"
        out["setting"] = setting
        out["characters"] = chars
        th = str(spec.get("thought", "") or "").strip().lower()
        out["thought"] = th if th in C.PROPS or th in A.ACTORS else ""
        out["sign"] = short_text(spec.get("sign", ""), 32)
        return out
    if t == "pov":   # a relatable moment in a cozy room, with one line of text at the top
        out["setting"] = Z.setting_name(spec.get("setting"))
        out["pose"] = _cozy_pose(spec.get("pose") or spec.get("action"))
        out["expression"] = _cozy_expr(spec.get("expression"), "tired")
        out["text"] = short_text(spec.get("text") or spec.get("caption") or spec.get("sign", ""), 80)
        clock = str(spec.get("clock", "") or "").strip()
        out["clock"] = clock if re.fullmatch(r"\d{1,2}:\d{2}", clock) else ""
        item = str(spec.get("item", "") or "").strip().lower()
        out["item"] = item if item in ("phone", "coffee", "mug") else ""
        out["who"] = "doctor" if str(spec.get("who", "")).lower() in ("doctor", "dr. bean", "host", "narrator") else "you"
        return out
    if t == "closeup":   # a big animated close-up of exactly the thing being described
        out["subject"] = CU.subject_name(spec.get("subject") or spec.get("organ") or spec.get("title"))
        if not out["subject"]:
            return None
        out["label"] = short_text(spec.get("label", ""), 40)
        out["sign"] = short_text(spec.get("sign", ""), 32)
        rate = str(spec.get("rate", "") or "").strip().lower()
        out["rate"] = rate if rate in ("slow", "normal", "fast") else "normal"
        return out
    if t in ("host", "talk"):   # the narrator: "talk" = close-up talking to camera, "host" = next to a board
        out["text"] = short_text(spec.get("text") or (spec.get("title") if t == "host" else ""), 40)
        out["subtitle"] = short_text(spec.get("subtitle", ""), 60)
        out["action"] = _n_act(spec.get("action"), "wave" if t == "host" else "talk")
        out["expression"] = _n_expr(spec.get("expression"), "happy" if t == "host" else "talk")
        item = str(spec.get("item", "") or "").strip().lower()
        out["item"] = item if item in C.PROPS or item in A.ACTORS else ""
        out["sign"] = short_text(spec.get("sign", ""), 32)
        shot = str(spec.get("shot", "") or "").strip().lower()
        out["shot"] = shot if shot in ("close", "medium") else ("medium" if out["action"] in ("shrug", "wave") else "close")
        return out
    if t == "dock":
        out["key"] = short_text(spec.get("key", "") or "Signal", 22)
        out["blocker"] = short_text(spec.get("blocker", ""), 22)
        out["receptor"] = short_text(spec.get("receptor", "") or "Receptor", 26)
        out["label"] = short_text(spec.get("label", ""), 70)
        return out
    return None


def _actor_name(v) -> str:
    v = str(v or "").strip().lower()
    if not v:
        return ""
    if v in A.ACTORS:
        return v
    if v.endswith("s") and v[:-1] in A.ACTORS:
        return v[:-1]
    return A.guess_actor(v) or ""


def _action(actor: str, v) -> str:
    v = str(v or "").strip().lower()
    allowed = A.ACTIONS.get(actor)
    if not allowed:
        return ""
    return v if v in allowed else allowed[0]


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
                if k.startswith("_"):
                    continue
                if k not in ("type", "shape", "mode", "decimals", "organ", "actor", "action", "motion", "item",
                             "thought", "setting", "who", "expression", "talking", "subject", "rate"):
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
        # The narrator ("host") is in every scene when the channel has one: spec["_host"] = {name, day, total}.
        self.host = spec.get("_host") or None
        self.host_side = self.host and not self.host.get("hidden") and spec.get("type") not in ("story", "host", "talk", "closeup")
        if self.host_side:   # make room for the presenter
            self.area = (0.07 * w, 0.20 * h, 0.86 * w, 0.43 * h) if self.vertical else (0.27 * w, 0.09 * h, 0.68 * w, 0.82 * h)
        self.bright = spec.get("_style") == "bright"
        self.day = spec.get("_style") == "daylight"   # the cozy drawings with the sun up, and bigger
        self.cozy = spec.get("_style") == "cozy" or self.day
        self.rng = random.Random(seed)
        self.seed = seed
        self.blobs = [(self.rng.random(), self.rng.random(), 0.25 + self.rng.random() * 0.35,
                       PALETTE[i % len(PALETTE)], self.rng.random() * 6.28) for i in range(4)]
        self.particles = [(self.rng.random(), self.rng.random(), self.rng.random()) for _ in range(46)]
        self.cam = self.rng.random() * 6.28
        self.bg = self._background()
        self.story_bg, self.anchors = None, {}
        self.env = spec.get("_env")   # voice loudness per frame: the narrator's lip-sync
        self.env_fps = spec.get("_fps", 30)
        if spec.get("type") in ("host", "talk"):   # the narrator's room (static part drawn once)
            self.floor_y = h * (0.66 if self.vertical else 0.74)
            self.story_bg = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
            N.room(cairo.Context(self.story_bg), w, h, self.floor_y, seed, bright=self.bright)
        self.cz = self._cozy_plan(spec, seed) if (self.cozy and self.vertical) or spec.get("type") == "pov" else None
        if self.cz:
            self.story_bg = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
            self.cz_lights = Z.room(cairo.Context(self.story_bg), w, h, self.cz["setting"], seed, self.cz["clock"], day=self.day)
        elif spec.get("type") == "story":
            self.floor_y = h * (0.66 if self.vertical else 0.80)
            self.story_bg = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
            self.anchors = SETS.draw(cairo.Context(self.story_bg), spec["setting"], w, h, self.floor_y,
                                     min(w, h) / 1080.0, seed)

    def _background(self):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, self.w, self.h)
        ctx = cairo.Context(surf)
        g = cairo.LinearGradient(0, 0, self.w * 0.3, self.h)
        top, bottom = (DAY_BG[self.seed % len(DAY_BG)] if self.day else BRIGHT_BG[self.seed % len(BRIGHT_BG)] if self.bright else
                       ((0.16, 0.20, 0.32), (0.07, 0.08, 0.14)) if self.cozy else (BG_TOP, BG_BOTTOM))
        g.add_color_stop_rgb(0, *top)
        g.add_color_stop_rgb(1, *bottom)
        ctx.set_source(g)
        ctx.paint()
        if self.bright or self.cozy:
            return surf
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

    def _cozy_plan(self, sp, seed):
        """How a pov/story/talk/host scene looks in the cozy style: setting, pose, face, top text."""
        t = sp.get("type")
        if t == "pov":
            return {"setting": sp["setting"], "pose": sp["pose"], "expr": sp["expression"], "text": sp.get("text", ""),
                    "clock": sp.get("clock", ""), "item": sp.get("item", ""), "doctor": sp.get("who") == "doctor",
                    "close": False}
        if t == "story":
            ch = (sp.get("characters") or [{}])[0]
            setting = Z.setting_name(sp.get("setting", "").replace("_night", "").replace("bedroom", "bedroom_night"))
            pose = _cozy_pose(ch.get("action"))
            if pose == "phone" and setting == "bedroom_night":
                pose = "bed_phone"
            return {"setting": setting, "pose": pose, "expr": _cozy_expr(ch.get("expression"), "tired"),
                    "text": (sp.get("sign") or "").capitalize(), "clock": "", "item": "", "doctor": False, "close": False}
        if t in ("talk", "host"):
            pose = _cozy_pose(sp.get("action"), "talk")
            return {"setting": ("office", "living_night", "bedroom_night")[seed % 3] if t == "talk" else "office",
                    "pose": "talk" if pose in ("stand", "idle") else pose,
                    "expr": _cozy_expr({"talk": "talk", "smug": "smug", "happy": "happy", "shocked": "shocked",
                                        "serious": "neutral", "worried": "worried"}.get(sp.get("expression"), "talk")),
                    "text": (sp.get("sign") or sp.get("text") or "").capitalize(), "clock": "", "item": "",
                    "doctor": True, "close": t == "talk" and sp.get("shot") != "medium"}
        return None

    def _cozy_frame(self, ctx, t):
        cz, w, h = self.cz, self.w, self.h
        ctx.set_source_surface(self.story_bg, 0, 0)
        ctx.paint()
        x, y, R = Z.anchor(cz["setting"], cz["pose"], w, h, day=self.day)
        if cz["close"]:   # close-up: big head, body out of frame at the bottom
            x, y, R = w * 0.5, h * 0.44, w * 0.27
        # gentle camera: a slow push-in plus one soft cut to a closer framing halfway
        k = 1.0 + 0.04 * clamp(t / self.dur) + (0.08 if t > self.dur * 0.55 and self.dur > 2.5 else 0.0)
        ctx.save()
        ctx.translate(x, y)
        ctx.scale(k, k)
        ctx.translate(-x, -y)
        pop = back_out(seg(t, 0.0, 0.3))
        m = N.mouth_open(self.env, t, self.env_fps) if cz["doctor"] else 0.0
        ctx.save()
        ctx.translate(x, y + R * 3.5)
        ctx.scale(1, 0.9 + 0.1 * pop)
        ctx.translate(-x, -(y + R * 3.5))
        Z.character(ctx, x, y, R, cz["pose"], cz["expr"], t, m, doctor=cz["doctor"], item=cz["item"])
        ctx.restore()
        Z.foreground(ctx, w, h, cz["setting"], cz["pose"], t)
        ctx.restore()
        Z.lighting(ctx, w, h, self.cz_lights, t, face=(x, y, R), phone=cz["pose"] in ("phone", "bed_phone"))
        Z.grain(ctx, w, h, t)
        Z.top_text(ctx, w, h, cz["text"], ease_out(seg(t, 0.0, 0.25)), 1.25 if self.day else 1.0)
        if self.host and self.host.get("day"):
            u = min(w, h) / 1080.0
            self._pill(ctx, f"DAY {self.host['day']}/{self.host.get('total', 30)}", 26 * u, 0.04 * h, 34 * u,
                       (0.98, 0.98, 0.98))

    def _rays(self, ctx, t):
        """Slowly turning sunburst behind the content: energy without distraction."""
        cx, cy = self.w / 2, self.h * (0.38 if self.vertical else 0.5)
        R = max(self.w, self.h) * 1.2
        n = 18
        for i in range(n):
            a0 = t * 0.18 + i * 2 * math.pi / n
            ctx.move_to(cx, cy)
            ctx.arc(cx, cy, R, a0, a0 + math.pi / n)
            ctx.close_path()
            ctx.set_source_rgba(1, 1, 1, 0.07)
            ctx.fill()
        glow(ctx, cx, cy, min(self.w, self.h) * 0.55, (1, 1, 1), 0.10)

    def _card(self, ctx):
        """Dark glass card behind infographics, so every colour stays readable on a vivid background."""
        x, y, w, h = self.area
        pad = 26 * self.u
        rounded_rect(ctx, x - pad, y - pad, w + 2 * pad, h + 2 * pad, 40 * self.u)
        ctx.set_source_rgba(0.05, 0.04, 0.12, 0.62)
        ctx.fill_preserve()
        ctx.set_source_rgba(1, 1, 1, 0.22)
        ctx.set_line_width(3 * self.u)
        ctx.stroke()

    def _camera(self, t):
        """Zoom and offset: jump cuts every ~1.5 s with a little punch (bright style), or a slow push-in."""
        if self.bright and self.spec["type"] != "title" and self.spec.get("subject") != "blindspot_test":
            beat = 1.5
            shot = int(t / beat)
            kv, dx, dy = ((1.0, 0, 0), (1.12, -0.025, 0.02), (1.06, 0.03, -0.012))[(shot + self.seed) % 3]
            punch = 0.05 * math.exp(-(t - shot * beat) * 9) if shot > 0 else 0.0
            return kv * (1 + punch + 0.02 * clamp(t / self.dur)), dx * self.w, dy * self.h
        k = 1.0 + 0.045 * ease_in_out(clamp(t / self.dur))
        if self.spec["type"] == "talk" and self.dur > 2.6 and t > self.dur * 0.5:
            k *= 1.14   # punch-in cut halfway through a close-up: a pattern interrupt that keeps attention
        return k, 0.0, 0.0

    def frame(self, ctx, t):
        if self.cz:
            return self._cozy_frame(ctx, t)
        ctx.set_source_surface(self.bg, 0, 0)
        ctx.paint()
        if self.bright:
            self._rays(ctx, t)
        for x, y, r, col, ph in self.blobs:   # slow drifting colour glows
            cx = (x + 0.04 * math.sin(t * 0.25 + ph)) * self.w
            cy = (y + 0.04 * math.cos(t * 0.2 + ph)) * self.h
            glow(ctx, cx, cy, r * max(self.w, self.h) * 0.6, col, 0.06)
        for i, (px, py, sp) in enumerate(self.particles[:30]):   # floating dust, always moving
            x = (px * self.w + math.sin(t * 0.7 + i) * 18 * self.u) % self.w
            y = (py - t * (0.012 + sp * 0.02)) % 1.0 * self.h
            ctx.arc(x, y, (1.5 + sp * 2.5) * self.u, 0, 2 * math.pi)
            rgba(ctx, TEXT, 0.08 + 0.1 * sp)
            ctx.fill()
        fade = 1.0   # scene changes are handled by the video transitions
        ctx.push_group()
        ctx.save()
        # slow camera push-in with a slight drift, so nothing is ever a still frame
        k, dx, dy = self._camera(t)
        cx, cy = self.w / 2 + math.sin(t * 0.3 + self.cam) * 10 * self.u, self.h * (0.35 if self.vertical else 0.5)
        if self.spec["type"] == "talk" and k > 1.1:
            cy = self.h * (0.42 if self.vertical else 0.45)
        ctx.translate(cx + dx, cy + dy)
        ctx.scale(k, k)
        ctx.translate(-cx, -cy)
        if (self.bright or self.day) and self.spec["type"] not in ("story", "host", "talk", "closeup", "title"):
            self._card(ctx)
        getattr(self, "_" + self.spec["type"])(ctx, t, self.intro(t))
        ctx.restore()
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(fade)
        N.vignette(ctx, self.w, self.h, (0.18 if self.bright else 0.5) if self.spec["type"] in ("talk", "host")
                   else (0.08 if self.day else 0.12 if self.bright else 0.32))
        if self.cozy:
            Z.grain(ctx, self.w, self.h, t)
        if self.host:
            self._host_overlay(ctx, t)

    # ── the narrator ────────────────────────────────────────────
    def _pill(self, ctx, label, x, y, size, fill, ink=None, anchor="left"):
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size)
        ext = ctx.text_extents(label)
        bw, bh = ext.width + size * 1.1, size * 1.55
        x0 = x - bw / 2 if anchor == "center" else x
        C.rrect(ctx, x0, y - bh / 2, bw, bh, bh / 2)
        C.ink_fill(ctx, fill, max(2.0, size * 0.09))
        ctx.move_to(x0 + bw / 2 - ext.width / 2 - ext.x_bearing, y - ext.height / 2 - ext.y_bearing)
        C.col(ctx, ink or C.INK)
        ctx.show_text(label)
        return bw

    def _host_action(self, t):
        if self.spec.get("type") == "host":
            return self.spec["action"]
        # point at the content for a moment, then keep explaining
        return "point" if (t % 7.0) < 2.6 else "talk"

    def _narrator_at(self, ctx, t, cx, head_y, R, sp):
        m = N.mouth_open(self.env, t, self.env_fps)
        enter = ease_out(clamp(t / min(0.5, self.dur * 0.3)))
        ctx.save()
        ctx.translate(cx, head_y + (1 - enter) * R * 0.3)
        N.figure(ctx, R, t, sp.get("expression") or "talk", sp.get("action") or "talk", m, 5,
                 look=0.6 if sp.get("item") else 0.0)
        ctx.restore()
        N.key_light(ctx, self.w, self.h, cx, head_y, R, t, shade=0.12 if self.bright else 0.35)

    def _item_bubble(self, ctx, t, p, x, y, r):
        bp = back_out(seg(p, 0.1, 0.45))
        if bp <= 0:
            return
        bob = math.sin(t * 2.0) * r * 0.05
        ctx.save()
        ctx.translate(x, y + bob)
        ctx.scale(bp, bp)
        g = cairo.RadialGradient(0, -r * 0.3, r * 0.1, 0, 0, r)
        g.add_color_stop_rgb(0, 0.98, 0.95, 0.86)
        g.add_color_stop_rgb(1, 0.82, 0.76, 0.62)
        ctx.arc(0, 0, r, 0, 2 * math.pi)
        ctx.set_source(g)
        ctx.fill_preserve()
        N._outline(ctx, r * 0.06)
        C.prop(ctx, self.spec["item"], r * 1.15, t)
        ctx.restore()

    def _talk(self, ctx, t, p):
        """Dr. Bean talking straight to camera in his room (close-up or medium shot)."""
        w, h, u = self.w, self.h, min(self.w, self.h) / 1080.0
        sp = self.spec
        ctx.set_source_surface(self.story_bg, 0, 0)
        ctx.paint()
        N.light(ctx, w, h, t, 0.55 if self.bright else 1.0)
        item = sp.get("item")
        if self.vertical:
            if sp.get("shot") == "medium":
                R, cx, hy = w * 0.24, w * (0.40 if item else 0.5), h * 0.36
            else:
                R, cx, hy = w * 0.33, w * (0.44 if item else 0.5), h * 0.45
            ix, iy, ir = w * 0.76, h * 0.17, w * 0.15
        else:
            R, cx, hy = (h * 0.30, w * (0.36 if item else 0.5), h * 0.46) if sp.get("shot") != "medium" else \
                (h * 0.2, w * (0.36 if item else 0.5), h * 0.32)
            ix, iy, ir = w * 0.72, h * 0.36, h * 0.2
        self._narrator_at(ctx, t, cx, hy, R, sp)
        if item:
            self._item_bubble(ctx, t, p, ix, iy, ir)
        self._sign(ctx, p, sp.get("sign"))

    def _closeup(self, ctx, t, p):
        sp = self.spec
        x0, y0, aw, ah = self.area
        top = y0 + (90 if self.vertical else 40) * self.u   # room for the sign
        cx, cy = x0 + aw / 2, (top + y0 + ah) / 2
        S = min(aw / 2, (y0 + ah - top) / 2) * 0.92
        if self.cozy and self.vertical:   # fill the frame: the cozy look has no tag bar
            cx, cy, S = self.w / 2, self.h * (0.45 if self.day else 0.43), self.w * (0.44 if self.day else 0.40)
            if self.day and sp["subject"] == "calf":
                S *= 0.88
            if self.day and sp["subject"] in ("heart", "brain"):
                S *= 1.3
        CU.set_style("daylight" if self.day else "cozy" if self.cozy else "")
        pop = back_out(seg(t, 0.0, 0.35))
        ctx.save()
        ctx.translate(cx, cy)
        ctx.scale(0.6 + 0.4 * pop, 0.6 + 0.4 * pop)
        ctx.translate(-cx, -cy)
        CU.draw(ctx, sp["subject"], cx, cy, S, t, p, w=aw, rate=sp.get("rate", "normal"),
                label=sp.get("label", "") + " " + sp.get("sign", ""))
        ctx.restore()
        if sp.get("label"):
            k = back_out(seg(t, 0.4, 0.75))
            if k > 0:
                ctx.save()
                ctx.translate(cx, (self.h * 0.68) if self.cozy else (y0 + ah + 10 * self.u))
                ctx.scale(k, k)
                self._pill(ctx, sp["label"], 0, 0, 46 * self.u, (1.0, 0.86, 0.25), C.INK, anchor="center")
                ctx.restore()
        self._sign(ctx, p, sp.get("sign"))

    def _sign(self, ctx, p, label):
        if not label:
            return
        if self.cozy:   # the cozy look puts its words at the top, like a phone caption
            Z.top_text(ctx, self.w, self.h, label, ease_out(seg(p, 0.0, 0.3)), 1.25 if self.day else 1.0)
            return
        w, h, u = self.w, self.h, min(self.w, self.h) / 1080.0
        sp_ = back_out(seg(p, 0.05, 0.4))
        if sp_ <= 0:
            return
        fs = (66 if self.bright else 52) * u
        ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(fs)
        ext = ctx.text_extents(label)
        bw_, bh_ = ext.width + 60 * u, fs * 1.6
        ctx.save()
        ctx.translate(w / 2, h * (0.09 if self.vertical else 0.1))
        ctx.scale(sp_, sp_)
        C.rrect(ctx, -bw_ / 2, -bh_ / 2, bw_, bh_, 16 * u)
        C.ink_fill(ctx, (1.0, 0.86, 0.25), 5 * u)
        ctx.move_to(-ext.width / 2 - ext.x_bearing, -ext.height / 2 - ext.y_bearing)
        C.col(ctx, C.INK)
        ctx.show_text(label)
        ctx.restore()

    def _host_overlay(self, ctx, t):
        w, h, u = self.w, self.h, min(self.w, self.h) / 1080.0
        hs = self.host
        day = f"DAY {hs['day']}/{hs.get('total', 30)}" if hs.get("day") else ""
        name = (hs.get("name") or "").upper()
        if self.host_side and self.vertical:   # round presenter badge at the top
            r = h * 0.068
            cx, cy = w * 0.075 + r, h * 0.105
            g = cairo.RadialGradient(cx, cy - r * 0.3, r * 0.1, cx, cy, r)
            g.add_color_stop_rgb(0, 0.62, 0.92, 0.88)
            g.add_color_stop_rgb(1, 0.20, 0.62, 0.66)
            g = cairo.RadialGradient(cx, cy - r * 0.5, r * 0.1, cx, cy, r)
            g.add_color_stop_rgb(0, 0.42, 0.46, 0.36)
            g.add_color_stop_rgb(1, 0.12, 0.15, 0.13)
            ctx.save()
            ctx.arc(cx, cy, r, 0, 2 * math.pi)
            ctx.set_source(g)
            ctx.fill_preserve()
            ctx.clip()
            ctx.translate(cx, cy + r * 0.12)
            if self.cozy:
                Z.head(ctx, 0, r * 0.05, r * 0.7, "talk", t, N.mouth_open(self.env, t, self.env_fps), doctor=True)
            else:
                N.head(ctx, r * 0.66, t, "talk", N.mouth_open(self.env, t, self.env_fps), 0.0, 5)
            ctx.restore()
            ctx.arc(cx, cy, r, 0, 2 * math.pi)
            C.col(ctx, (1.0, 0.86, 0.25))
            ctx.set_line_width(7 * u)
            ctx.stroke()
            tx = cx + r + 22 * u
            if name:
                self._pill(ctx, name, tx, cy - r * 0.32, 40 * u, (1.0, 0.86, 0.25))
            if day:
                self._pill(ctx, day, tx, cy + r * 0.42, 36 * u, (0.98, 0.98, 0.98))
            return
        if self.host_side:   # presenter standing at the left of the board
            R = h * 0.165
            ctx.save()
            ctx.translate(w * 0.13, h * 0.30)
            N.figure(ctx, R, t, "talk", self._host_action(t), N.mouth_open(self.env, t, self.env_fps), 5)
            ctx.restore()
        if day and self.spec.get("type") != "host":   # series tag in the corner (the host's board says it already)
            self._pill(ctx, day, 26 * u, (0.04 if self.vertical else 0.06) * h, 34 * u, (0.98, 0.98, 0.98))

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

    # ── cartoon scenes ──────────────────────────────────────────
    def _actor_at(self, ctx, a, x, y, size, t, appear, idx=0):
        if appear <= 0:
            return
        k = back_out(appear)
        float_y = math.sin(t * 1.6 + idx * 1.3) * 6 * self.u if a["actor"] != "person" else 0
        ctx.save()
        ctx.translate(x, y + float_y)
        ctx.scale(k, k)
        glow(ctx, 0, 0, size * 0.62, PALETTE[idx % len(PALETTE)], 0.10)
        A.draw(ctx, a["actor"], size, t, a.get("action", ""), {"seed": idx, "item": a.get("item")})
        ctx.restore()
        if a.get("label"):
            text(ctx, a["label"], x, y + size * 0.52, 40 * self.u, TEXT, ease_out(appear), max_w=size * 1.4, max_lines=1)

    def _scene(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("title"), p)
        bottom = y0 + ah - (60 * self.u if self.spec.get("caption") else 0)
        avail = bottom - top
        acts = self.spec["actors"]
        n = len(acts)
        if self.vertical and n == 3:
            size = min(aw * 0.40, avail * 0.38)
            pos = [(x0 + aw * 0.25, top + avail * 0.25), (x0 + aw * 0.75, top + avail * 0.25),
                   (x0 + aw * 0.5, top + avail * 0.68)]
        else:
            size = min(aw / n * 0.72, avail * 0.78, 470 * self.u)
            pos = [(x0 + aw * (i + 0.5) / n, top + avail * 0.48) for i in range(n)]
        appears = [seg(p, 0.05 + i * 0.25, 0.4 + i * 0.25) for i in range(n)]
        # connections underneath the actors
        for i in range(n - 1):
            (ax, ay), (bx, by) = pos[i], pos[i + 1]
            d = math.hypot(bx - ax, by - ay) or 1
            ux, uy = (bx - ax) / d, (by - ay) / d
            sx, sy = ax + ux * size * 0.48, ay + uy * size * 0.48
            ex, ey = bx - ux * size * 0.48, by - uy * size * 0.48
            cp = seg(p, 0.3 + i * 0.25, 0.6 + i * 0.25)
            if self.spec["motion"] == "arrow" and cp > 0:
                arrow(ctx, sx, sy, ex, ey, ease_out(cp), TEAL, 7 * self.u)
            if self.spec["motion"] in ("arrow", "travel") and cp >= 1:
                for j in range(4):   # little packets travelling along the link
                    f = (t * 0.45 + j / 4) % 1
                    glow(ctx, sx + (ex - sx) * f, sy + (ey - sy) * f + math.sin(f * math.pi) * -20 * self.u,
                         13 * self.u, YELLOW, math.sin(f * math.pi))
        for i, a in enumerate(acts):
            self._actor_at(ctx, a, pos[i][0], pos[i][1], size, t, appears[i], i)
        if self.spec.get("caption"):
            text(ctx, self.spec["caption"], x0 + aw / 2, bottom + 4 * self.u, 44 * self.u, YELLOW,
                 ease_out(seg(p, 0.6, 1)), max_w=aw * 0.95, max_lines=1)

    def _person(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("title"), p)
        if self.vertical and self.spec.get("label"):   # Shorts: label up top, clear of the burned captions
            top += text(ctx, self.spec["label"], x0 + aw / 2, top, 46 * self.u, YELLOW, ease_out(seg(p, 0.3, 0.8)),
                        max_w=aw, max_lines=2) + 20 * self.u
        avail = y0 + ah - top
        a = {"actor": "person", "action": self.spec["action"], "item": self.spec.get("item")}
        if self.vertical:
            size = min(avail * 0.95, aw * 0.75)
            px, py = x0 + aw * (0.38 if self.spec.get("thought") else 0.5), top + avail * 0.5
        else:
            size = min(avail * 0.92, aw * 0.42)
            px, py = x0 + aw * 0.30, top + avail * 0.52
        self._actor_at(ctx, a, px, py, size, t, seg(p, 0, 0.4), 1 + len(self.spec.get("title", "")) % 3)
        if self.spec.get("thought"):
            bp = back_out(seg(p, 0.35, 0.75))
            if bp > 0:
                bx = px + size * (0.45 if self.vertical else 0.68)
                by = py - size * (0.26 if self.vertical else 0.18)
                br = size * (0.22 if self.vertical else 0.26) * bp
                for j, (fx, fr) in enumerate([(0.25, 0.05), (0.45, 0.08)]):
                    ctx.arc(px + (bx - px) * fx + size * 0.08, py - size * 0.3 + (by - py + size * 0.3) * fx,
                            size * fr * bp, 0, 2 * math.pi)
                    rgba(ctx, TEXT, 0.9)
                    ctx.fill()
                ctx.save()
                ctx.translate(bx, by)
                ctx.move_to(br, 0)
                for k in range(1, 61):
                    ang = k * 2 * math.pi / 60
                    rr = br * (1 + 0.06 * math.sin(ang * 7))
                    ctx.line_to(math.cos(ang) * rr * 1.15, math.sin(ang) * rr)
                ctx.close_path()
                rgba(ctx, TEXT, 0.92)
                ctx.fill()
                ctx.scale(bp, bp)
                A.draw(ctx, self.spec["thought"], br * 1.35 / max(bp, 1e-3), t, A.ACTIONS.get(self.spec["thought"], ("",))[0],
                       {})
                ctx.restore()
        if self.spec.get("label"):
            la = ease_out(seg(p, 0.5, 1))
            if not self.vertical:
                lx = x0 + aw * (0.62 if not self.spec.get("thought") else 0.6)
                ly = top + avail * (0.68 if self.spec.get("thought") else 0.4)
                text(ctx, self.spec["label"], lx, ly, 52 * self.u, TEXT, la, align="left", max_w=aw * 0.38, max_lines=4)

    def _dock(self, ctx, t, p):
        x0, y0, aw, ah = self.area
        top = y0 + self._heading(ctx, self.spec.get("label") or self.spec.get("title"), p)
        avail = y0 + ah - top
        mem_y = top + avail * 0.72
        a = ease_out(seg(p, 0, 0.4))
        # cell membrane: a wavy band of lipid heads
        rgba(ctx, TEAL, 0.15 * a)
        ctx.rectangle(0, mem_y, self.w, avail * 0.2)
        ctx.fill()
        step = 26 * self.u
        x = -step
        while x < self.w + step:
            for row in (0, 1):
                yy = mem_y + 10 * self.u + row * avail * 0.12 + math.sin(x * 0.02 + t * 1.5) * 4 * self.u
                ctx.arc(x + row * step / 2, yy, 10 * self.u, 0, 2 * math.pi)
                rgba(ctx, TEAL, 0.55 * a)
                ctx.fill()
            x += step
        slots = 3
        slot_x = [x0 + aw * (i + 0.5) / slots for i in range(slots)]
        sw = min(150 * self.u, aw / slots * 0.55)
        blocked = bool(self.spec.get("blocker"))
        for i, sx in enumerate(slot_x):   # receptors: U-shaped cups
            rp = back_out(seg(p, 0.1 + i * 0.08, 0.45 + i * 0.08))
            if rp <= 0:
                continue
            ctx.save()
            ctx.translate(sx, mem_y)
            ctx.scale(rp, rp)
            rgba(ctx, BLUE)
            ctx.move_to(-sw / 2, -sw * 0.55)
            ctx.line_to(-sw / 2, sw * 0.25)
            ctx.line_to(sw / 2, sw * 0.25)
            ctx.line_to(sw / 2, -sw * 0.55)
            ctx.line_to(sw * 0.3, -sw * 0.55)
            ctx.line_to(sw * 0.3, -sw * 0.1)
            ctx.line_to(-sw * 0.3, -sw * 0.1)
            ctx.line_to(-sw * 0.3, -sw * 0.55)
            ctx.close_path()
            ctx.fill()
            ctx.restore()
        text(ctx, self.spec["receptor"], x0 + aw / 2, mem_y + avail * 0.2 + 6 * self.u, 38 * self.u, BLUE,
             ease_out(seg(p, 0.4, 0.8)), max_w=aw, max_lines=1)

        def key_shape(cx, cy, col, alpha, square=False):
            ctx.save()
            ctx.translate(cx, cy)
            rgba(ctx, col, alpha)
            if square:
                rounded_rect(ctx, -sw * 0.26, -sw * 0.32, sw * 0.52, sw * 0.5, 8 * self.u)
            else:
                ctx.arc(0, -sw * 0.32, sw * 0.24, 0, 2 * math.pi)
                ctx.fill()
                rounded_rect(ctx, -sw * 0.27, -sw * 0.32, sw * 0.54, sw * 0.5, 8 * self.u)
            ctx.fill()
            ctx.restore()
            glow(ctx, cx, cy - sw * 0.2, sw * 0.5, col, 0.25 * alpha)

        cyc = 4.0
        for i, sx in enumerate(slot_x):
            ph = ((t - 1.0 - i * 0.6) % cyc) / cyc if t > 1.0 + i * 0.6 else -1
            # blockers sit in the slots first
            if blocked:
                bp = ease_out(seg(t, 0.8 + i * 0.4, 2.0 + i * 0.4))
                if bp > 0:
                    key_shape(sx + (1 - bp) * (i - 1) * 80 * self.u, mem_y - sw * 0.25 - (1 - bp) * avail * 0.55,
                              CORAL, 1, square=True)
            if ph < 0:
                continue
            start_y = top + avail * 0.05
            dock_y = mem_y - sw * (0.25 if not blocked else 0.9)
            if ph < 0.45:     # fall towards the slot
                f = ease_in_out(ph / 0.45)
                ky = start_y + (dock_y - start_y) * f
                kx = sx + math.sin(ph * 12 + i) * 20 * self.u * (1 - f)
            elif ph < 0.75:   # locked in / bounced away
                f = (ph - 0.45) / 0.3
                kx = sx + (f * 140 * self.u * (1 if i % 2 else -1) if blocked else 0)
                ky = dock_y - (math.sin(f * math.pi) * 70 * self.u if blocked else 0)
                if not blocked:   # signal ripple
                    for r in range(2):
                        rr = ((f + r * 0.5) % 1)
                        ctx.arc(sx, mem_y, sw * (0.5 + rr), 0, 2 * math.pi)
                        rgba(ctx, YELLOW, 0.5 * (1 - rr))
                        ctx.set_line_width(4 * self.u)
                        ctx.stroke()
            else:
                f = (ph - 0.75) / 0.25
                kx = sx + (140 * self.u * (1 if i % 2 else -1) if blocked else 0)
                ky = dock_y - (70 * self.u if blocked else 0) - f * avail * 0.2
            alpha = 1 - clamp((ph - 0.8) / 0.2)
            key_shape(kx, ky, YELLOW, alpha)
        la = ease_out(seg(p, 0.5, 1))
        lx = x0 + aw * 0.02
        ly = top + 4 * self.u
        glow(ctx, lx + 14 * self.u, ly + 22 * self.u, 14 * self.u, YELLOW, la)
        text(ctx, self.spec["key"], lx + 40 * self.u, ly, 38 * self.u, YELLOW, la, align="left", max_w=aw * 0.45, max_lines=1)
        if blocked:
            rgba(ctx, CORAL, la)
            rounded_rect(ctx, x0 + aw * 0.98 - 28 * self.u, ly + 8 * self.u, 28 * self.u, 28 * self.u, 5 * self.u)
            ctx.fill()
            text(ctx, self.spec["blocker"], x0 + aw * 0.98 - 40 * self.u, ly, 38 * self.u, CORAL, la, align="right",
                 max_w=aw * 0.45, max_lines=1)

    # ── stick-figure story scenes ───────────────────────────────
    def _story(self, ctx, t, p):
        w, h, u = self.w, self.h, min(self.w, self.h) / 1080.0
        ctx.set_source_surface(self.story_bg, 0, 0)
        ctx.paint()
        SETS.overlay(ctx, self.anchors, t, u)
        chars = self.spec["characters"]
        n = len(chars)
        H = h * (0.40 if self.vertical else 0.56)
        if self.vertical and n > 1:   # phone frames are narrow: smaller cast so nobody overlaps
            H *= 0.86 if n == 2 else 0.72
        if n == 1:
            xs = [w * (0.42 if self.spec.get("thought") else 0.5)]
        elif n == 2:
            xs = [w * 0.28, w * 0.72]
        else:
            xs = [w * 0.18, w * 0.5, w * 0.82]
        seated = [i for i, c in enumerate(chars) if c["action"] in ("sit", "slump")]
        if seated and "sofa" in self.anchors:   # line the sitters up along the sofa
            sx, _, sw = self.anchors["sofa"]
            for k, i in enumerate(seated):
                spread = 0.8
                xs[i] = sx - sw * spread / 2 + sw * spread * (k + 0.5) / len(seated)
        heads = []
        for i, c in enumerate(chars):
            act = c["action"]
            seed = i * 3 + len(c["who"])
            if act in ("sleep", "lie") and "bed" in self.anchors:
                bx, by, bw = self.anchors["bed"]
                ctx.save()
                ctx.translate(bx, by)
                C.lying(ctx, bw * 0.85, t, "pajamas", c["expression"] or "tired",
                        "phone" if c.get("item") == "phone" else "sleep", seed)
                ctx.restore()
                heads.append((bx, by - bw * 0.1, bw * 0.1))
                continue
            facing = 1 if xs[i] <= w / 2 else -1
            if n == 1:
                facing = 1 if self.spec.get("thought") else (1 if (int(self.cam * 10) % 2) else -1)
            if act in ("sit", "slump") and len(seated) > 1 and "sofa" in self.anchors:
                facing = -1 if xs[i] < self.anchors["sofa"][0] else 1   # side by side, knees pointing apart
            x = xs[i]
            walk_phase = None
            if act == "walk":   # walk in from the side, then stop and talk
                enter = clamp(t / min(2.0, self.dur * 0.5))
                start = -0.25 * w if facing > 0 else 1.25 * w
                x = start + (xs[i] - start) * ease_out(enter)
                if enter < 1:
                    walk_phase = t
                else:
                    act = "talk" if c.get("talking") else "idle"
            talking = c.get("talking") or act in ("talk", "point")
            ctx.save()
            ctx.translate(x, self.floor_y + (self.h - self.floor_y) * 0.12 * (i % 2 if n == 3 else 0))
            ctx.scale(facing, 1)
            hc = C.figure(ctx, H, t + i * 0.37, c["who"], act, c["expression"] or None, c.get("item") or None,
                          talking, seed, walk_phase, c.get("hat") or None)
            ctx.restore()
            heads.append((x + hc[0] * facing, self.floor_y + hc[1], H * 0.17))
        SETS.foreground(ctx, self.spec["setting"], self.anchors, w, h, self.floor_y, u, t)
        if self.spec.get("thought") and heads:
            hx, hy, R = heads[0]
            bp = back_out(seg(p, 0.15, 0.55))
            if bp > 0:
                bw_ = (w * 0.34 if self.vertical else h * 0.36) * bp
                bx = min(w - bw_ * 0.6, hx + R * 1.2 + bw_ * 0.45)
                by = max(bw_ * 0.5 + 20 * u, hy - R * 1.6 - bw_ * 0.3)
                C.bubble(ctx, bx, by, bw_, bw_ * 0.78, (hx + R * 0.6, hy - R * 0.9), t, max(2, 4 * u))
                ctx.save()
                ctx.translate(bx, by)
                C.prop(ctx, self.spec["thought"], bw_ * 0.45, t)
                ctx.restore()
        if self.spec.get("sign"):
            sp = back_out(seg(p, 0.05, 0.4))
            if sp > 0:
                fs = 52 * u
                ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                ctx.set_font_size(fs)
                ext = ctx.text_extents(self.spec["sign"])
                bw_, bh_ = ext.width + 60 * u, fs * 1.6
                cx, cy = w / 2, h * (0.08 if self.vertical else 0.09)
                ctx.save()
                ctx.translate(cx, cy)
                ctx.scale(sp, sp)
                C.rrect(ctx, -bw_ / 2, -bh_ / 2, bw_, bh_, 16 * u)
                C.ink_fill(ctx, (1.0, 0.86, 0.25), 5 * u)
                ctx.move_to(-ext.width / 2 - ext.x_bearing, -ext.height / 2 - ext.y_bearing)
                C.col(ctx, C.INK)
                ctx.show_text(self.spec["sign"])
                ctx.restore()


    def _host(self, ctx, t, p):
        """The narrator, big, in his clinic, next to a board with a short line (intros and outros)."""
        w, h, u = self.w, self.h, min(self.w, self.h) / 1080.0
        ctx.set_source_surface(self.story_bg, 0, 0)
        ctx.paint()
        N.light(ctx, w, h, t, 0.55 if self.bright else 1.0)
        sp = self.spec
        if self.vertical:
            bx, by, bw, bh = w * 0.07, h * 0.075, w * 0.86, h * 0.2
            hx, hy, R = w * 0.5, h * 0.42, w * 0.25
        else:
            bx, by, bw, bh = w * 0.47, h * 0.12, w * 0.47, h * 0.50
            hx, hy, R = w * 0.25, h * 0.33, h * 0.21
            if not (sp.get("text") or sp.get("subtitle")):   # no board (thumbnails): big, on the right
                hx, hy, R = w * 0.70, h * 0.42, h * 0.33
        bp = back_out(seg(p, 0.05, 0.45))
        if bp > 0 and (sp.get("text") or sp.get("subtitle")):
            ctx.save()
            ctx.translate(bx + bw / 2, by + bh / 2)
            ctx.scale(bp, bp)
            C.rrect(ctx, -bw / 2, -bh / 2, bw, bh, 24 * u)
            C.ink_fill(ctx, (0.13, 0.36, 0.40), 7 * u)
            C.rrect(ctx, -bw / 2 + 16 * u, -bh / 2 + 16 * u, bw - 32 * u, bh - 32 * u, 16 * u)
            C.col(ctx, (1, 1, 1), 0.18)
            ctx.set_line_width(3 * u)
            ctx.stroke()
            big = (96 if self.vertical else 84) * u
            th = text(ctx, sp.get("text", ""), 0, -bh * 0.36, big, (1.0, 0.86, 0.25), 1.0, max_w=bw * 0.86, max_lines=2)
            text(ctx, sp.get("subtitle", ""), 0, -bh * 0.36 + th + 18 * u, 46 * u, (1, 1, 1), 1.0,
                 max_w=bw * 0.84, max_lines=2)
            ctx.restore()
        self._narrator_at(ctx, t, hx, hy, R, dict(sp, item=""))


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


def still(spec: dict, size: tuple[int, int], t: float, path: str, seconds: float = 6.0, seed: int = 0) -> None:
    """Render one frame to PNG (thumbnails, previews)."""
    w, h = size
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    Scene(spec, w, h, seconds, seed).frame(cairo.Context(surf), t)
    surf.write_to_png(path)
