"""Post a Short on Instagram when its own run could not: python -m autodoc.missed_reel <folder of that run's videos>

Uses the video, caption and title that run made. Skips a Short that is already on Instagram, so it is never posted twice.
"""
from __future__ import annotations

import json
import logging
import re
import sys
from pathlib import Path

from . import instagram
from .util import ROOT, load_config

log = logging.getLogger("autodoc")
STATE = ROOT / "state" / "published.json"


def _plain(text: str) -> str:
    """Letters and digits only, without the #Shorts tag, to compare a title with a caption."""
    return re.sub(r"[^0-9a-z]", "", re.sub(r"#\w+", "", text).lower())


def find_posted(title: str, cfg: dict) -> str:
    """Link of a recent post whose caption starts with this title, else "". Raises if Instagram can't be read."""
    token = instagram._token()
    me = instagram.account(token, cfg)
    url = f"{instagram._graph(token)}/{instagram._version(cfg, token)}/{me.get('user_id') or me.get('id')}/media"
    posts = instagram._call("GET", url, {"fields": "caption,permalink", "limit": 50, "access_token": token})
    want = _plain(title)
    return next((p.get("permalink", "") or "?" for p in posts.get("data", [])
                 if want and _plain((p.get("caption") or "").split("\n")[0]) == want), "")


def main(folder: str) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")
    found = sorted(Path(folder).rglob("short_meta.json"))
    if len(found) != 1:
        log.error("Expected one Short in that run, found %d", len(found))
        return 1
    meta, cfg = json.loads(found[0].read_text(encoding="utf-8")), load_config()
    state = json.loads(STATE.read_text(encoding="utf-8"))
    entry = next((v for v in reversed(state["videos"]) if v.get("kind") == "short" and v.get("youtube_id")
                  and v["youtube_id"] == meta.get("youtube_id")), None)
    if entry is None:
        log.error("That Short is not in state/published.json, so it can't be recorded")
        return 1
    if entry.get("quality") != "pass":   # the same rule as the daily run: Reels are public right away
        log.error("That Short did not pass the quality check")
        return 1
    link = entry.get("instagram_url") or find_posted(meta["title"], cfg)
    if link:
        print(f"Already on Instagram: {link}")
    else:
        # the saved path belongs to the machine that made the video
        r = instagram.post_reel(found[0].parent / Path(meta["video"]).name, meta, cfg)
        link = r["permalink"] or r["id"]
        print(f"Posted on Instagram: {link}")
    entry["instagram_url"] = link
    STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
