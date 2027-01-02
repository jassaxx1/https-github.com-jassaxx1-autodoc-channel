"""Held videos: show what would be posted, and post it once the owner said yes to that exact version.

python -m autodoc.approval <folder>                      shows each held video, its texts and its approval code
python -m autodoc.approval <folder> --post <code>        posts the one video that code stands for

The code is made from the video file, the thumbnail and every word that gets published, so any change needs a new yes.
Light on purpose (no rendering libraries).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
from datetime import date
from pathlib import Path

from . import instagram, upload
from .util import ROOT, load_config

log = logging.getLogger("autodoc")
STATE = ROOT / "state" / "published.json"


def _file(folder: Path, meta: dict, key: str) -> Path | None:
    """The saved path belongs to the machine that made the video; the file lies next to its meta file."""
    p = folder / Path(meta.get(key) or "").name
    return p if meta.get(key) and p.is_file() else None


def code(folder: Path, meta: dict, cfg: dict) -> str:
    h = hashlib.sha256()
    for key in ("video", "thumbnail", "srt"):
        p = _file(folder, meta, key)
        h.update(hashlib.sha256(p.read_bytes()).digest() if p else b"-")
    up = cfg["upload"]
    h.update(json.dumps([meta["kind"], meta["title"], meta["description"], meta["tags"], instagram.caption(meta, cfg),
                         up["privacy"], bool(up.get("synthetic_media"))], ensure_ascii=False).encode())
    return h.hexdigest()[:16]


def held(folder: str) -> list[tuple[Path, dict]]:
    return [(p.parent, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(Path(folder).rglob("*_meta.json"))]


def show(folder: str, cfg: dict) -> int:
    for d, meta in held(folder):
        print(f"## {meta['kind']}: {meta['title']}\n\nApproval code: {code(d, meta, cfg)}\nVideo: {_file(d, meta, 'video')}\n"
              f"Quality check: {(meta.get('quality') or {}).get('verdict', 'not run')}\n\n"
              f"YouTube ({cfg['upload']['privacy']}, AI label {'on' if cfg['upload'].get('synthetic_media') else 'off'}, not made for kids):\n"
              f"{meta['title']}\n\n{meta['description']}\n\nTags: {', '.join(meta['tags'])}\n")
        if meta["kind"] == "short":
            print(f"Instagram (public):\n{instagram.caption(meta, cfg)}\n")
    return 0


def _entry(state: dict, meta: dict) -> dict:
    """This video's line in the published list (the run that made it wrote one, without links)."""
    for v in reversed(state["videos"]):
        if v.get("kind") == meta["kind"] and v.get("title") == meta["title"]:
            return v
    state["videos"].append({"date": date.today().isoformat(), "topic": meta["title"], "kind": meta["kind"], "title": meta["title"]})
    return state["videos"][-1]


def post(folder: str, approved: str, platforms: list[str], cfg: dict) -> int:
    match = [(d, m) for d, m in held(folder) if code(d, m, cfg) == approved]
    if len(match) != 1:
        log.error("No video here matches that approval code: the video, a text or a setting changed after the yes. Nothing was posted.")
        return 1
    d, meta = match[0]
    video = _file(d, meta, "video")
    if not video or (meta.get("quality") or {}).get("verdict") == "block":
        log.error("The video is missing or failed the quality check. Nothing was posted.")
        return 1
    from .missed_reel import find_posted
    state = json.loads(STATE.read_text(encoding="utf-8"))
    entry, failed = _entry(state, meta), False

    def youtube() -> str:
        entry["youtube_id"] = upload.upload(video, meta, cfg, _file(d, meta, "thumbnail"),
                                            _file(d, meta, "srt") if meta["kind"] == "long" else None)
        return f"https://youtu.be/{entry['youtube_id']} ({cfg['upload']['privacy']})"

    def reel() -> str:
        link = find_posted(meta["title"], cfg)
        if not link:
            r = instagram.post_reel(video, meta, cfg)
            link = r["permalink"] or r["id"]
        entry["instagram_url"] = link
        return link

    jobs = {"youtube": ("youtube_id", youtube)}
    if meta["kind"] == "short":
        jobs["instagram"] = ("instagram_url", reel)
    for name, (key, fn) in jobs.items():
        if name not in platforms:
            continue
        if entry.get(key):
            print(f"{name}: already posted ({entry[key]})")
            continue
        try:
            print(f"{name}: {fn()}")
        except Exception as e:  # noqa: BLE001 - one platform must not stop the other
            log.error("%s failed: %s", name, str(e)[:300])
            failed = True
        STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")   # never post twice
    return 1 if failed else 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder")
    ap.add_argument("--post", metavar="CODE")
    ap.add_argument("--platforms", default="youtube,instagram")
    a = ap.parse_args()
    cfg = load_config()
    return post(a.folder, a.post, a.platforms.split(","), cfg) if a.post else show(a.folder, cfg)


if __name__ == "__main__":
    sys.exit(main())
