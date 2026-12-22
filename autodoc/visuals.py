"""Find free, properly licensed images (Wikimedia Commons, Openverse) and prepare them for video."""
from __future__ import annotations

import hashlib
import io
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from .util import find_font, log, strip_html, user_agent

Image.MAX_IMAGE_PIXELS = 200_000_000
_BLOCKED: set[str] = set()   # sources that kept rate-limiting downloads; skipped for the rest of the run
_FOUND: dict[str, "Visual"] = {}   # query -> image already downloaded this run (lets the Short reuse the long video's images)


@dataclass
class Visual:
    path: Path
    title: str
    author: str
    license: str
    source_url: str
    clip: Path | None = None     # real video footage (an mp4 already cut to the video's size); path is a still of it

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
        self.used_paths: set[Path] = set()
        self.session = requests.Session()
        self.session.headers["User-Agent"] = user_agent()
        self.disabled: set[str] = _BLOCKED
        self.fail_streak = 0
        self.cache: dict[tuple[str, str], list[dict]] = {}
        self.deadline = time.time() + self.cfg.get("time_budget_s", 600)   # whole video

    def _get(self, url: str, tries: int = 3, **kw) -> requests.Response:
        """GET that honours 429 Retry-After (Wikimedia/Openverse rate limits) with a couple of polite retries."""
        for attempt in range(tries):
            r = self.session.get(url, timeout=60, **kw)
            if r.status_code != 429 or attempt == tries - 1:
                r.raise_for_status()
                return r
            wait = min(int(r.headers.get("retry-after") or 0) or 5 * (attempt + 1), 30)
            if time.time() + wait > self.deadline:
                r.raise_for_status()
            log.info("Rate limited by %s; waiting %ss", url.split("/")[2], wait)
            time.sleep(wait)
        raise RuntimeError("unreachable")

    # ── sources ──────────────────────────────────────────────
    def _wikimedia(self, query: str) -> list[dict]:
        r = self._get("https://commons.wikimedia.org/w/api.php", params={
            "action": "query", "format": "json", "formatversion": 2, "generator": "search",
            "gsrsearch": f"{query} filetype:bitmap|drawing", "gsrnamespace": 6, "gsrlimit": 20,
            "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 1920})
        out = []
        for p in sorted(r.json().get("query", {}).get("pages", []), key=lambda p: p.get("index", 99)):
            ii = (p.get("imageinfo") or [{}])[0]
            mime = ii.get("mime")
            # SVG diagrams (anatomy, molecules) come back as PNG renders via thumburl.
            if mime not in ("image/jpeg", "image/png") and not (mime == "image/svg+xml" and ii.get("thumburl")):
                continue
            meta = ii.get("extmetadata", {})
            w, h = ii.get("width", 0), ii.get("height", 0)
            if mime == "image/svg+xml":   # vector: renders at any size
                w, h = ii.get("thumbwidth", 1920), ii.get("thumbheight", 1080)
            out.append({"url": ii.get("thumburl") or ii.get("url"), "width": w, "height": h,
                        "license": license_class(meta.get("LicenseShortName", {}).get("value", "")),
                        "author": strip_html(meta.get("Artist", {}).get("value", ""))[:80],
                        "title": p["title"].removeprefix("File:").rsplit(".", 1)[0][:80],
                        "page": ii.get("descriptionurl", ""), "source": "wikimedia"})
        return out

    def _openverse(self, query: str) -> list[dict]:
        r = self._get("https://api.openverse.org/v1/images/", params={
            "q": query, "license": "cc0,pdm,by", "page_size": 20, "mature": "false"})
        return [{"url": x["url"], "width": x.get("width") or 0, "height": x.get("height") or 0,
                 "license": license_class(f"{x.get('license', '')}"), "author": (x.get("creator") or "")[:80],
                 "title": (x.get("title") or "Untitled")[:80], "page": x.get("foreign_landing_url") or x["url"],
                 "source": "openverse"}
                for x in r.json().get("results", []) if x.get("url")]

    # ── selection ────────────────────────────────────────────
    def find(self, queries: list[str], max_downloads: int = 3) -> Visual | None:
        """Best licensed image for the first query that has one. Bounded by a per-video time budget."""
        for q in [q for q in dict.fromkeys(queries) if q]:
            hit = _FOUND.get(q.lower())
            if hit and hit.path.exists() and hit.path not in self.used_paths:
                self.used_paths.add(hit.path)
                return hit
            for source in self.cfg["sources"]:
                if source in self.disabled or time.time() > self.deadline:
                    continue
                key = (source, q.lower())
                if key not in self.cache:
                    try:
                        self.cache[key] = getattr(self, f"_{source}")(q)
                    except Exception as e:  # noqa: BLE001
                        log.warning("%s search failed for %r: %s", source, q, e)
                        if "429" in str(e):
                            log.warning("%s is rate limiting us; skipping it for the rest of this video", source)
                            self.disabled.add(source)
                        continue
                tries = 0
                for c in self.cache[key]:
                    if c["license"] not in self.allowed or c["url"] in self.used:
                        continue
                    if c["width"] and c["width"] < self.cfg["min_width"]:
                        continue
                    if tries >= max_downloads or time.time() > self.deadline:
                        break
                    tries += 1
                    v = self._download(c)
                    if v:
                        _FOUND.setdefault(q.lower(), v)
                        self.used_paths.add(v.path)
                        return v
                    if source in self.disabled:
                        break
        if time.time() > self.deadline:
            log.warning("Image time budget used up; reusing images / text cards for the rest")
        return None

    def _download(self, c: dict) -> Visual | None:
        urls = [c["url"]]
        if "/1920px-" in c["url"]:
            urls.append(c["url"].replace("/1920px-", "/1280px-"))   # smaller standard size, often already cached
        for url in urls:
            try:
                time.sleep(0.3)  # be polite
                r = self._get(url, tries=2)
                img = ImageOps.exif_transpose(Image.open(io.BytesIO(r.content))).convert("RGB")
            except Exception as e:  # noqa: BLE001
                log.debug("download failed %s: %s", url, e)
                if "429" in str(e):
                    self.fail_streak += 1
                    if self.fail_streak >= 6:
                        log.warning("%s image downloads keep getting rate limited; skipping it for this run", c["source"])
                        self.disabled.add(c["source"])
                        return None
                continue
            self.fail_streak = 0
            if img.width < self.cfg["min_width"] * 0.8 and img.height < self.cfg["min_width"] * 0.8:
                return None
            path = self.dir / (hashlib.sha1(c["url"].encode()).hexdigest()[:16] + ".jpg")
            img.save(path, quality=92)
            self.used.add(c["url"])
            return Visual(path=path, title=c["title"], author=c["author"], license=c["license"], source_url=c["page"])
        return None


# ── generated fallback & framing ────────────────────────────────
class ClipFinder(ImageFinder):
    """Real video footage from Wikimedia Commons (public domain / CC0 / CC BY only): microscopy, scans, NASA, nature."""

    MAX_BYTES = 120 << 20

    def __init__(self, cfg: dict, workdir: Path, size: tuple[int, int], fps: int):
        super().__init__(cfg, workdir)
        self.size, self.fps = size, fps
        self.clip_cache: dict[str, list[dict]] = {}

    def _wikimedia_video(self, query: str) -> list[dict]:
        r = self._get("https://commons.wikimedia.org/w/api.php", params={
            "action": "query", "format": "json", "formatversion": 2, "generator": "search",
            "gsrsearch": f"{query} filetype:video", "gsrnamespace": 6, "gsrlimit": 15,
            "prop": "videoinfo", "viprop": "url|size|mime|extmetadata|derivatives"})
        out = []
        pages = r.json().get("query", {}).get("pages", [])
        for p in sorted(pages, key=lambda p: p.get("index", 99)):
            vi = (p.get("videoinfo") or [{}])[0]
            dur = float(vi.get("duration") or 0)
            if dur < 2 or (vi.get("width") or 0) < 400:
                continue
            ders = vi.get("derivatives") or []
            pick = None   # a mid-size transcode downloads fast and is plenty sharp behind captions
            for want in ("720p", "480p", "1080p"):
                pick = next((d["src"] for d in ders if want in str(d.get("transcodekey", ""))), None)
                if pick:
                    break
            if not pick and (vi.get("size") or 0) < self.MAX_BYTES:
                pick = vi.get("url")
            if not pick:
                continue
            meta = vi.get("extmetadata", {})
            out.append({"url": pick, "duration": dur, "width": vi.get("width", 0), "height": vi.get("height", 0),
                        "license": license_class(meta.get("LicenseShortName", {}).get("value", "")),
                        "author": strip_html(meta.get("Artist", {}).get("value", ""))[:80],
                        "title": p["title"].removeprefix("File:").rsplit(".", 1)[0][:80],
                        "page": vi.get("descriptionurl", ""), "source": "wikimedia"})
        log.info("Footage search %r: %d videos, %d usable", query, len(pages), len(out))
        return out

    def find_clip(self, queries: list[str], max_downloads: int = 2) -> Visual | None:
        # Commons needs every word to match: also try shorter versions ("white blood cell microscope" -> "white blood cell").
        tries_q = []
        for q in [q for q in queries if q]:
            words = q.split()
            tries_q += [" ".join(words[:n]) for n in range(len(words), max(1, len(words) - 2), -1)]
        for q in [q for q in dict.fromkeys(tries_q) if len(q) > 3]:
            if "wikimedia" in self.disabled or time.time() > self.deadline:
                return None
            if q.lower() not in self.clip_cache:
                try:
                    self.clip_cache[q.lower()] = self._wikimedia_video(q)
                except Exception as e:  # noqa: BLE001
                    log.warning("video search failed for %r: %s", q, e)
                    self.clip_cache[q.lower()] = []
                    continue
            tries = 0
            for c in self.clip_cache[q.lower()]:
                if c["license"] not in self.allowed or c["url"] in self.used:
                    continue
                if tries >= max_downloads or time.time() > self.deadline:
                    break
                tries += 1
                v = self._download_clip(c)
                if v:
                    return v
        return None

    def _download_clip(self, c: dict) -> Visual | None:
        key = hashlib.sha1(c["url"].encode()).hexdigest()[:16]
        raw, clip, still = self.dir / f"{key}.src", self.dir / f"{key}.mp4", self.dir / f"{key}.jpg"
        try:
            with self.session.get(c["url"], timeout=120, stream=True) as r:
                r.raise_for_status()
                got = 0
                with open(raw, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        got += len(chunk)
                        if got > self.MAX_BYTES:
                            raise RuntimeError("clip too large")
                        f.write(chunk)
            prepare_clip(raw, clip, self.size, self.fps, c["duration"])
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "0.5", "-i", str(clip), "-frames:v", "1", str(still)],
                           check=True, capture_output=True)
        except Exception as e:  # noqa: BLE001
            log.info("clip skipped (%s): %s", c["title"], str(e)[:200])
            return None
        finally:
            raw.unlink(missing_ok=True)
        self.used.add(c["url"])
        log.info("Footage: %s (%s)", c["title"], c["license"])
        return Visual(path=still, title=c["title"], author=c["author"], license=c["license"],
                      source_url=c["page"], clip=clip)


def prepare_clip(src: Path, dst: Path, size: tuple[int, int], fps: int, duration: float, max_len: float = 12.0) -> None:
    """Cut the most interesting middle part of a clip and fill the frame (crop, no black bars), silent, constant fps."""
    w, h = size
    start = 0.0 if duration <= max_len + 2 else min(duration * 0.2, duration - max_len - 1)
    vf = (f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={fps},"
          "eq=contrast=1.06:saturation=1.12,format=yuv420p")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.2f}", "-i", str(src), "-t", f"{max_len:.2f}",
                    "-an", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", str(dst)],
                   check=True, capture_output=True, timeout=600)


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


REAL_STYLE = ("photorealistic 3D render, cinematic product-shot lighting, dark moody background, shallow depth "
              "of field, high detail, vertical composition, no text, no watermark")


class AIImageFinder(ImageFinder):
    """'real' look: a photoreal 3D-render image generated for each scene (free Pollinations FLUX endpoint),
    falling back to a licensed Wikimedia/Openverse photo if generation fails."""
    URL = "https://image.pollinations.ai/prompt/{prompt}"

    def __init__(self, cfg: dict, workdir: Path, size: tuple[int, int]):
        super().__init__(cfg, workdir)
        self.size = size
        self.n = 0
        self.gen_fail = 0

    def generate(self, desc: str, seed: int) -> Visual | None:
        if not desc or self.gen_fail >= 3:
            return None
        w, h = (768, 1344) if self.size[1] > self.size[0] else (1344, 768)
        prompt = f"{desc}. {REAL_STYLE}"
        for name in list(self.backends):
            try:
                data = getattr(self, "_gen_" + name)(prompt, w, h, seed)
            except Exception as e:  # noqa: BLE001
                data, err = None, str(e)[:160]
            else:
                err = "no image"
            if data and len(data) > 20000:
                self.n += 1
                dst = self.dir / f"gen_{self.n:03d}.jpg"
                img = Image.open(io.BytesIO(data)).convert("RGB")
                ImageOps.fit(img, (w, h), Image.LANCZOS).save(dst, quality=94)
                self.gen_fail = 0
                if self.backends[0] != name:   # remember what works
                    self.backends.remove(name)
                    self.backends.insert(0, name)
                return Visual(dst, desc[:60], "AI-generated", "generated", "")
            log.info("Image generation with %s failed: %s", name, err)
            if name != self.backends[-1]:
                continue
        self.gen_fail += 1
        return None

    @property
    def backends(self) -> list[str]:
        if not hasattr(self, "_backends"):
            import os
            b = []
            if os.environ.get("CF_ACCOUNT_ID") and os.environ.get("CF_API_TOKEN"):
                b.append("cloudflare")
            if os.environ.get("GEMINI_API_KEY"):
                b.append("gemini")
            b.append("pollinations")
            self._backends = b
        return self._backends

    def _gen_cloudflare(self, prompt, w, h, seed):   # free tier: ~10,000 "neurons" a day
        import base64
        import os
        r = self.session.post(f"https://api.cloudflare.com/client/v4/accounts/{os.environ['CF_ACCOUNT_ID']}"
                              "/ai/run/@cf/black-forest-labs/flux-1-schnell",
                              headers={"Authorization": f"Bearer {os.environ['CF_API_TOKEN']}"},
                              json={"prompt": prompt + ", vertical 9:16 portrait" if h > w else prompt, "steps": 6,
                                    "seed": seed}, timeout=120)
        r.raise_for_status()
        return base64.b64decode(r.json()["result"]["image"])

    def _gen_gemini(self, prompt, w, h, seed):
        import base64
        import os
        last = ""
        for model in getattr(self, "_gem_models", ["gemini-2.5-flash-image", "gemini-2.0-flash-preview-image-generation",
                                                    "gemini-2.0-flash-exp-image-generation"]):
            r = self.session.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                                  params={"key": os.environ["GEMINI_API_KEY"]}, timeout=120, json={
                                      "contents": [{"parts": [{"text": "Generate an image (" + ("vertical 9:16" if h > w else
                                                    "16:9") + "): " + prompt}]}],
                                      "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}})
            if r.ok:
                for part in r.json().get("candidates", [{}])[0].get("content", {}).get("parts", []):
                    if "inlineData" in part:
                        self._gem_models = [model]
                        return base64.b64decode(part["inlineData"]["data"])
            last = f"{model}: {r.status_code} {r.text[:120]}"
        raise RuntimeError(last)

    def _gen_pollinations(self, prompt, w, h, seed):
        from urllib.parse import quote
        r = self.session.get(self.URL.format(prompt=quote(prompt)), timeout=120,
                             params={"width": w, "height": h, "seed": seed, "nologo": "true"})
        if not (r.ok and r.headers.get("content-type", "").startswith("image")):
            raise RuntimeError(f"HTTP {r.status_code}")
        return r.content


def callout(path: Path, label: str, seed: int = 0, size: tuple[int, int] | None = None) -> None:
    """Draw a small anatomy-style label on an image: a dot on the subject, a thin line, the word.
    With size, path is created as a transparent PNG overlay (for video clips)."""
    if not label:
        return
    img = Image.new("RGBA", size, (0, 0, 0, 0)) if size else Image.open(path).convert("RGB")
    d = ImageDraw.Draw(img)
    w, h = img.size
    left = seed % 2 == 0
    dot = (int(w * (0.44 if left else 0.56)), int(h * (0.52 + 0.04 * (seed % 3))))
    font = ImageFont.truetype(find_font(), max(18, int(w * 0.032)))
    tw = d.textlength(label, font=font)
    ty = dot[1] - int(h * 0.09)
    tx = int(w * 0.10) if left else int(w * 0.90 - tw)
    end = (int(tx + tw + w * 0.015), ty + font.size // 2 + 2) if left else (int(tx - w * 0.015), ty + font.size // 2 + 2)
    lw = max(2, w // 500)
    d.line([dot, end], fill=(235, 235, 235), width=lw)
    d.line([end, (tx + (tw if left else 0), end[1])], fill=(235, 235, 235), width=lw)
    r = max(4, w // 180)
    d.ellipse([dot[0] - r, dot[1] - r, dot[0] + r, dot[1] + r], fill=(255, 255, 255))
    d.text((tx + 2, ty + 2), label, font=font, fill=(0, 0, 0))
    d.text((tx, ty), label, font=font, fill=(245, 245, 245))
    if size:
        img.save(path)
    else:
        img.save(path, quality=94)


def overlay_png(clip: Path, png: Path) -> None:
    """Burn a transparent PNG (e.g. a callout) onto a silent clip, in place."""
    tmp = clip.with_suffix(".lab.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(clip), "-i", str(png), "-filter_complex",
                    "overlay=0:0,format=yuv420p", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    str(tmp)], check=True)
    tmp.replace(clip)
