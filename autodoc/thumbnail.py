"""1280x720 thumbnail: strongest image, dark gradient, big readable text."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

from .util import find_font, font_file

ACCENT = (255, 204, 0)


def make(image: Path, text: str, out: Path, size=(1280, 720), clean: bool = False) -> None:
    """clean: the bright 3D look, with a light shade and a modern font."""
    w, h = size
    img = ImageOps.fit(Image.open(image).convert("RGB"), size, Image.LANCZOS)
    img = ImageEnhance.Contrast(img).enhance(1.15)
    img = ImageEnhance.Color(img).enhance(1.1)
    # Left-to-right dark gradient so the text always reads.
    shade = Image.new("L", size)
    d = ImageDraw.Draw(shade)
    for x in range(w):
        d.line([(x, 0), (x, h)], fill=int((95 if clean else 215) * max(0.0, 1 - x / (w * 0.75)) ** 1.3))
    img = Image.composite(Image.new("RGB", size, (8, 20, 50) if clean else 0), img, shade)

    words = text.upper().split()[:5] or ["UNTOLD"]
    draw = ImageDraw.Draw(img)
    font_path = (clean and font_file("Inter Display:style=Black")) or find_font()
    # Two lines max; shrink the font until the longest line fits 58% of the width.
    mid = (len(words) + 1) // 2
    lines = [" ".join(words[:mid]), " ".join(words[mid:])] if len(words) > 2 else [" ".join(words)]
    lines = [ln for ln in lines if ln]
    fs = 150
    while fs > 40:
        font = ImageFont.truetype(font_path, fs)
        if max(draw.textlength(ln, font=font) for ln in lines) <= w * 0.58 and fs * 1.1 * len(lines) <= h * 0.7:
            break
        fs -= 6
    y = (h - fs * 1.1 * len(lines)) / 2
    for i, ln in enumerate(lines):
        color = ACCENT if i == len(lines) - 1 else (255, 255, 255)
        draw.text((60, y), ln, font=font, fill=color, stroke_width=max(3, fs // 22), stroke_fill=(0, 0, 0))
        y += fs * 1.1
    img.save(out, quality=92)
