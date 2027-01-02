"""Caption timing (proportional within each narrated scene) and ASS/SRT writers."""
from __future__ import annotations

import re
from pathlib import Path

from PIL import ImageFont

from .util import find_font, has_font


def chunk_words(text: str, max_words: int) -> list[str]:
    """Split into chunks of at most max_words, preferring to break after punctuation."""
    words, chunks, cur = text.split(), [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (re.search(r"[.,;:!?]$", w) and len(cur) >= max(2, max_words // 2)):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        if chunks and len(cur) == 1 and len(chunks[-1].split()) < max_words + 1:
            chunks[-1] += " " + cur[0]
        else:
            chunks.append(" ".join(cur))
    return chunks


def timeline(scenes: list[tuple[float, float, str]], max_words: int) -> list[tuple[float, float, str]]:
    """scenes: (start, speech_duration, text) -> cues (start, end, text)."""
    cues = []
    for start, dur, text in scenes:
        chunks = chunk_words(text, max_words)
        weights = [len(c) + 3 for c in chunks]
        total, t = sum(weights), start
        for c, wgt in zip(chunks, weights):
            d = dur * wgt / total
            cues.append((t, t + d, c))
            t += d
    return cues


def _ts_srt(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _ts_ass(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def write_srt(cues, path: Path) -> None:
    lines = []
    for i, (a, b, text) in enumerate(cues, 1):
        lines += [str(i), f"{_ts_srt(a)} --> {_ts_srt(b)}", text, ""]
    path.write_text("\n".join(lines), encoding="utf-8")


_STOP = {"THE", "AND", "YOUR", "YOU", "THAT", "THIS", "WITH", "FROM", "INTO", "WHAT", "WHEN", "THEY", "THEIR",
         "HAVE", "JUST", "THEN", "THERE", "WHICH", "ABOUT", "EVEN", "SOME", "IT'S", "DON'T"}


def _key_word(words: list[str]) -> int | None:
    """Index of the word to highlight: a number first, else the longest meaningful word (5+ letters)."""
    for i, w in enumerate(words):
        if any(ch.isdigit() for ch in w):
            return i
    best = [(len(re.sub(r"[^A-Z]", "", w)), i) for i, w in enumerate(words) if re.sub(r"[^A-Z']", "", w) not in _STOP]
    best = [b for b in best if b[0] >= 5]
    return max(best)[1] if best else None


def write_ass(cues, path: Path, size: tuple[int, int], vertical: bool, style: str = "") -> str:
    """Returns the font family name, which libass needs to find the font."""
    w, h = size
    family = ImageFont.truetype(find_font()).getname()[0]
    if vertical:   # big, punchy, above the Shorts UI
        fs, outline, margin_v, upper = int(h * 0.066), 11, int(h * 0.29), True
        if style in ("cozy", "daylight"):   # keep the scene clear: smaller, low, above the app buttons
            fs, outline, margin_v = int(h * 0.05), 9, int(h * 0.17)
        if style == "3d":   # clean and modern: heavier type, thinner outline, clear of the apps' buttons and text
            fs, outline, margin_v = int(h * 0.044), 7, int(h * 0.25)
            family = "Inter Display Black" if has_font("Inter Display") else family
        if style == "real":   # clean top captions, normal case, the key word in a blue box
            fs, outline, margin_v, upper = int(h * 0.046), 4, int(h * 0.075), False
    else:          # classic subtitle
        fs, outline, margin_v, upper = int(h * 0.046), 3, int(h * 0.06), False
    left, right = int(w * 0.08), int(w * 0.08)
    if vertical and style == "3d":   # keep wide captions off the like and comment buttons (right of x=895 on a 1080 screen)
        left, right = int(w * 0.07), int(w * 0.172)
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{family},{fs},&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},2,{8 if style == "real" else 2},{left},{right},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for n, (a, b, text) in enumerate(cues):
        t = text.replace("{", "(").replace("}", ")")
        if style == "real" and vertical:
            words = t.split()
            k = _key_word([x.upper() for x in words])
            if k is not None:
                words[k] = r"{\3c&HA0501E&\bord16}" + words[k] + r"{\3c&H000000&\bord%d}" % outline
            t = r"{\fad(60,0)}" + " ".join(words)
        elif upper:   # Shorts: shouty caps that pop in, the key word in yellow
            words = t.upper().split()
            k = _key_word(words)
            if k is not None:
                words[k] = r"{\c&H00D7FF&}" + words[k] + r"{\c&HFFFFFF&}"
            rot = 0 if style == "3d" else (-2, 0, 2, 0)[n % 4]
            t = (r"{\fscx60\fscy60\frz%d\t(0,100,\fscx112\fscy112)\t(100,170,\fscx100\fscy100)}" % rot
                 + " ".join(words))
        events.append(f"Dialogue: 0,{_ts_ass(a)},{_ts_ass(b)},Default,,0,0,0,,{t}")
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return family
