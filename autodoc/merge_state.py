"""Merge the video list of a finished run into the one on main: python -m autodoc.merge_state <mine.json> <main.json>

Two runs can finish together, so entries are merged instead of overwritten. The YouTube id says which video an entry
is about, because titles are often edited on YouTube later. Standard library only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

STATS = ("views", "likes", "comments", "privacy", "stats_at", "title")


def _key(v: dict) -> tuple:
    return ("yt", v["youtube_id"]) if v.get("youtube_id") else (v.get("date"), v.get("title"), v.get("kind"))


def merge(mine: dict, main: dict) -> dict:
    """main plus everything new in mine: one entry per video, with the newest view counts and title."""
    videos: dict[tuple, dict] = {}
    for v in main.get("videos", []) + mine.get("videos", []):
        old = videos.setdefault(_key(v), dict(v))
        if v.get("stats_at", "") > old.get("stats_at", ""):
            old.update({k: v[k] for k in STATS if k in v})
        for k, x in v.items():
            old.setdefault(k, x)
    out = {**mine, **main, "videos": list(videos.values())}
    if (mine.get("lessons") or {}).get("date", "") > (main.get("lessons") or {}).get("date", ""):
        out["lessons"] = mine["lessons"]   # the coaches' newest advice
    return out


if __name__ == "__main__":
    a, b = (json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:3])
    Path(sys.argv[2]).write_text(json.dumps(merge(a, b), indent=2, ensure_ascii=False), encoding="utf-8")
