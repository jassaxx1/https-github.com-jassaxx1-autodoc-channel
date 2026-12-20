"""Caption timing (proportional within each narrated scene) and ASS/SRT writers."""
from __future__ import annotations

import re
from pathlib import Path

from PIL import ImageFont

from .util import find_font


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


def write_ass(cues, path: Path, size: tuple[int, int], vertical: bool) -> str:
    """Returns the font family name, which libass needs to find the font."""
    w, h = size
    family = ImageFont.truetype(find_font()).getname()[0]
    if vertical:   # big, punchy, above the Shorts UI
        fs, outline, margin_v, upper = int(h * 0.056), 9, int(h * 0.30), True
    else:          # classic subtitle
        fs, outline, margin_v, upper = int(h * 0.046), 3, int(h * 0.06), False
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{family},{fs},&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},2,2,{int(w * 0.08)},{int(w * 0.08)},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    for a, b, text in cues:
        t = text.replace("{", "(").replace("}", ")")
        if upper:   # Shorts: shouty caps that pop in
            t = r"{\fscx70\fscy70\t(0,110,\fscx106\fscy106)\t(110,180,\fscx100\fscy100)}" + t.upper()
        events.append(f"Dialogue: 0,{_ts_ass(a)},{_ts_ass(b)},Default,,0,0,0,,{t}")
    path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return family
