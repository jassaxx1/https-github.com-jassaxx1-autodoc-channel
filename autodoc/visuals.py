"""Find free, properly licensed images (Wikimedia Commons, Openverse) and prepare them for video."""
from __future__ import annotations

import hashlib
import io
import re
from dataclasses import dataclass
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from .util import find_font, log, strip_html, user_agent

Image.MAX_IMAGE_PIXELS = 200_000_000


@dataclass
class Visual:
    path: Path
    title: str
    author: str
    license: str
    source_url: str

    def credit(self) -> str:
        if self.license == "generated":
            return ""
        return f"{self.title} by {self.author or 'unknown'} ({self.license}) {self.source_url}"


def license_class(name: str) -> str:
    s = (name or "").lower().replace("_", " ").strip()
    if "cc0" in s:
        return "cc0"
    if "public domain" in s or s.startswith("pd"):
        return "pd"
    if re.search(r"\b(nc|nd)\b", s.replace("-", " ")):
        return "other"
    if re.search(r"\bby[- ]sa\b", s):
        return "cc-by-sa"
    if re.search(r"(^|\bcc[- ])by\b", s):
        return "cc-by"
    return "other"


class ImageFinder:
    def __init__(self, cfg: dict, workdir: Path):
        self.cfg = cfg["visuals"]
        self.allowed = set(self.cfg["allowed_licenses"])
        self.dir = workdir / "images"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.used: set[str] = set()
        self.session = requests.Session()
        self.session.headers["User-Agent"] = user_agent()

    # ── sources ──────────────────────────────────────────────
    def _wikimedia(self, query: str) -> list[dict]:
        r = self.session.get("https://commons.wikimedia.org/w/api.php", timeout=30, params={
            "action": "query", "format": "json", "formatversion": 2, "generator": "search",
            "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6, "gsrlimit": 20,
            "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 2400})
        r.raise_for_status()
        out = []
        for p in sorted(r.json().get("query", {}).get("pages", []), key=lambda p: p.get("index", 99)):
            ii = (p.get("imageinfo") or [{}])[0]
            if ii.get("mime") not in ("image/jpeg", "image/png"):
                continue
            meta = ii.get("extmetadata", {})
            out.append({"url": ii.get("thumburl") or ii.get("url"), "width": ii.get("width", 0),
                        "height": ii.get("height", 0),
                        "license": license_class(meta.get("LicenseShortName", {}).get("value", "")),
                        "author": strip_html(meta.get("Artist", {}).get("value", ""))[:80],
                        "title": p["title"].removeprefix("File:").rsplit(".", 1)[0][:80],
                        "page": ii.get("descriptionurl", "")})
        return out

    def _openverse(self, query: str) -> list[dict]:
        r = self.session.get("https://api.openverse.org/v1/images/", timeout=30, params={
            "q": query, "license": "cc0,pdm,by", "page_size": 20, "mature": "false"})
        r.raise_for_status()
        return [{"url": x["url"], "width": x.get("width") or 0, "height": x.get("height") or 0,
                 "license": license_class(f"{x.get('license', '')}"), "author": (x.get("creator") or "")[:80],
                 "title": (x.get("title") or "Untitled")[:80], "page": x.get("foreign_landing_url") or x["url"]}
                for x in r.json().get("results", []) if x.get("url")]

    # ── selection ────────────────────────────────────────────
    def find(self, queries: list[str]) -> Visual | None:
        for q in [q for q in queries if q]:
            for source in self.cfg["sources"]:
                try:
                    candidates = getattr(self, f"_{source}")(q)
                except Exception as e:  # noqa: BLE001
                    log.warning("%s search failed for %r: %s", source, q, e)
                    continue
                for c in candidates:
                    if c["license"] not in self.allowed or c["url"] in self.used:
                        continue
                    if c["width"] and c["width"] < self.cfg["min_width"]:
                        continue
                    v = self._download(c)
                    if v:
                        return v
        return None

    def _download(self, c: dict) -> Visual | None:
        try:
            r = self.session.get(c["url"], timeout=60)
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content))
            img = ImageOps.exif_transpose(img).convert("RGB")
            if img.width < self.cfg["min_width"] * 0.8:
                return None
        except Exception as e:  # noqa: BLE001
            log.debug("download failed %s: %s", c["url"], e)
            return None
        path = self.dir / (hashlib.sha1(c["url"].encode()).hexdigest()[:16] + ".jpg")
        img.save(path, quality=92)
        self.used.add(c["url"])
        return Visual(path=path, title=c["title"], author=c["author"], license=c["license"], source_url=c["page"])


# ── generated fallback & framing ────────────────────────────────
def title_card(text: str, path: Path, size: tuple[int, int], seed: str = "") -> Visual:
    """Dark gradient card with text, used when no licensed image is found."""
    w, h = size
    hue = int(hashlib.md5(seed.encode()).hexdigest()[:2], 16)
    base = Image.new("RGB", (w, h))
    px = ImageDraw.Draw(base)
    for y in range(h):
        k = y / h
        px.line([(0, y), (w, y)], fill=(int(18 + 20 * k + hue % 20), int(20 + 14 * k), int(28 + 30 * (1 - k))))
    base = base.filter(ImageFilter.GaussianBlur(2))
    if not text.strip():
        base.save(path, quality=92)
        return Visual(path=path, title="", author="", license="generated", source_url="")
    d = ImageDraw.Draw(base)
    font_size = int(min(w, h) * 0.075)
    font = ImageFont.truetype(find_font(), font_size)
    lines, line = [], ""
    for word in text.upper().split():
        test = f"{line} {word}".strip()
        if d.textlength(test, font=font) > w * 0.8 and line:
            lines.append(line)
            line = word
        else:
            line = test
    lines.append(line)
    total = len(lines) * font_size * 1.25
    for i, ln in enumerate(lines[:5]):
        tw = d.textlength(ln, font=font)
        d.text(((w - tw) / 2, (h - total) / 2 + i * font_size * 1.25), ln, font=font, fill=(235, 228, 210))
    base.save(path, quality=92)
    return Visual(path=path, title=text, author="", license="generated", source_url="")


def frame_image(src: Path, dst: Path, size: tuple[int, int], margin: float = 1.2) -> None:
    """Make a canvas `margin` times the output size for camera moves.
    If the aspect ratio is very different (portrait photo in a landscape video, or the reverse),
    show the whole image over a blurred, darkened copy of itself instead of cropping it hard."""
    w, h = int(size[0] * margin), int(size[1] * margin)
    img = Image.open(src).convert("RGB")
    ratio = (img.width / img.height) / (w / h)
    if 0.62 < ratio < 1.6:
        ImageOps.fit(img, (w, h), Image.LANCZOS).save(dst, quality=94)
        return
    bg = ImageOps.fit(img, (w // 4, h // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(12)).resize((w, h))
    bg = Image.blend(bg, Image.new("RGB", (w, h)), 0.45)
    fg = ImageOps.contain(img, (int(w * 0.92), int(h * 0.92)), Image.LANCZOS)
    bg.paste(fg, ((w - fg.width) // 2, (h - fg.height) // 2))
    bg.save(dst, quality=94)
