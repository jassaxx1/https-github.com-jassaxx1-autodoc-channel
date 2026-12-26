"""Small shared helpers."""
from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import unicodedata
from pathlib import Path

import yaml

log = logging.getLogger("autodoc")

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("AUTODOC_CACHE", Path.home() / ".cache" / "autodoc"))


def user_agent() -> str:
    """Wikimedia's robot policy requires a descriptive UA with a contact URL or email."""
    import requests

    contact = os.environ.get("AUTODOC_CONTACT") or (
        f"https://github.com/{os.environ['GITHUB_REPOSITORY']}" if os.environ.get("GITHUB_REPOSITORY")
        else "https://github.com/topics/autodoc-pipeline")
    return f"autodoc-pipeline/1.0 ({contact}) python-requests/{requests.__version__}"


def load_config(path: str | Path | None = None) -> dict:
    with open(path or ROOT / "config.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    log.debug("$ %s", " ".join(map(str, cmd)))
    res = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if res.returncode != 0:
        raise RuntimeError(f"command failed ({res.returncode}): {' '.join(map(str, cmd))}\n{res.stderr[-3000:]}")
    return res


def duration(path: str | Path) -> float:
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).stdout
    return float(out.strip())


def slugify(text: str, max_len: int = 60) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:max_len].strip("-") or "video"


def strip_html(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", text or "")).strip()


def write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def has_font(family: str) -> bool:
    """Is a font family installed system-wide (fontconfig)?"""
    try:
        out = subprocess.run(["fc-list", family, "family"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.TimeoutExpired):
        return False
    return bool(out.strip())


def font_file(pattern: str) -> str:
    """Path of an installed font, or "" when fontconfig would only offer something else."""
    if not has_font(pattern.split(":")[0]):
        return ""
    return subprocess.run(["fc-match", "-f", "%{file}", pattern], capture_output=True, text=True, timeout=20).stdout.strip()


def find_font(bold: bool = True) -> str:
    """Return a TTF path: assets/fonts first (drop any OFL font there), then system fonts."""
    custom = sorted((ROOT / "assets" / "fonts").glob("*.ttf"))
    if custom:
        return str(custom[0])
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    raise FileNotFoundError("No TTF font found; put one in assets/fonts/")
