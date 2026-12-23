"""Post Shorts through Postiz (postiz.com), used for TikTok and for Instagram when IG_ACCESS_TOKEN is not set.

TikTok only makes API posts public for apps that passed its audit, and it does not audit personal upload tools,
so an approved posting service is needed. Needs one secret, POSTIZ_API_KEY (Postiz > Settings > Public API), and
the accounts connected inside Postiz. `python -m autodoc.postiz --check` lists the connected accounts.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

import requests

NAMES = {"tiktok": ("tiktok",), "instagram": ("instagram-standalone", "instagram")}


def configured() -> bool:
    return bool(os.environ.get("POSTIZ_API_KEY", "").strip())


def _call(method: str, path: str, **kw):
    base = os.environ.get("POSTIZ_URL", "").strip().rstrip("/") or "https://api.postiz.com/public/v1"
    r = requests.request(method, base + path, headers={"Authorization": os.environ["POSTIZ_API_KEY"].strip()},
                         timeout=600, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"Postiz {r.status_code}: {r.text[:300]}")
    return r.json()


def accounts() -> list[dict]:
    return [a for a in _call("GET", "/integrations") if not a.get("disabled")]


def find(platform: str, accts: list[dict]) -> dict | None:
    return next((a for name in NAMES[platform] for a in accts if a.get("identifier") == name), None)


def settings(account: dict, meta: dict, cfg: dict) -> dict:
    if account["identifier"] != "tiktok":
        return {"__type": account["identifier"], "post_type": "post"}
    tk = (cfg.get("postiz") or {}).get("tiktok") or {}
    return {"__type": "tiktok", "title": meta["title"].replace("#Shorts", "").strip()[:90],
            "privacy_level": tk.get("privacy", "PUBLIC_TO_EVERYONE"), "duet": True, "stitch": True, "comment": True,
            "autoAddMusic": "no", "brand_content_toggle": False, "brand_organic_toggle": False,
            "video_made_with_ai": bool(cfg["upload"].get("synthetic_media", False)),
            "content_posting_method": tk.get("method", "DIRECT_POST")}


def upload(video: Path) -> dict:
    with video.open("rb") as f:
        media = _call("POST", "/upload", files={"file": (video.name, f, "video/mp4")})
    return {"id": media["id"], "path": media["path"]}


def post(account: dict, media: dict, text: str, meta: dict, cfg: dict) -> str:
    """Publish now. Returns the Postiz post id (Postiz sends it to the platform in the background)."""
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    r = _call("POST", "/posts", json={"type": "now", "date": now, "shortLink": False, "tags": [], "posts": [
        {"integration": {"id": account["id"]}, "value": [{"content": text, "image": [media]}],
         "settings": settings(account, meta, cfg)}]})
    return r[0]["postId"]


def check() -> int:
    if not configured():
        print("POSTIZ_API_KEY is not set, so TikTok posting is off.")
        return 2
    try:
        accts = accounts()
    except Exception as e:  # noqa: BLE001
        print(f"Postiz does not work: {e}")
        return 1
    for a in accts:
        print(f"Connected in Postiz: {a.get('identifier')} ({a.get('name')})")
    missing = [p for p in NAMES if not find(p, accts)]
    if missing:
        print("Not connected yet: " + ", ".join(missing))
    return 0


if __name__ == "__main__":
    sys.exit(check())
