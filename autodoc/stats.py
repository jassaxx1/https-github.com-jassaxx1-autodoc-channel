"""How our uploads are doing (derived score = our own metric, not a YouTube number): view/like/comment counts from the YouTube Data API (1 quota unit per 50 videos).

The numbers are saved on each video in state/published.json, so topic picking can lean towards what works.
"""
from __future__ import annotations

import datetime as dt

from . import upload
from .util import log


def refresh(state: dict) -> int:
    """Update the counts of every uploaded video. Returns how many were updated; never raises."""
    vids = [v for v in state.get("videos", []) if v.get("youtube_id")]
    if not vids or not upload.configured():
        return 0
    try:
        yt = upload._client()
        found = {}
        ids = sorted({v["youtube_id"] for v in vids})
        for i in range(0, len(ids), 50):
            resp = yt.videos().list(part="snippet,statistics,status", id=",".join(ids[i:i + 50])).execute()
            for it in resp.get("items", []):
                s = it.get("statistics", {})
                found[it["id"]] = {"views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                                   "comments": int(s.get("commentCount", 0)),
                                   "privacy": it.get("status", {}).get("privacyStatus", ""),
                                   "title": it.get("snippet", {}).get("title", "")}
    except Exception as e:  # noqa: BLE001
        log.warning("Could not read video stats: %s", str(e)[:200])
        return 0
    today = dt.date.today().isoformat()
    for v in vids:   # titles are refreshed too (YouTube API policy: stored API data refreshed within 30 days)
        if v["youtube_id"] in found:
            v.update({k: x for k, x in found[v["youtube_id"]].items() if x != ""}, stats_at=today)
        elif v.get("stats_at"):   # deleted on YouTube: drop the stored API data
            for k in ("views", "likes", "comments", "privacy", "stats_at"):
                v.pop(k, None)
    log.info("Stats updated for %d videos", len(found))
    return len(found)


def score(v: dict) -> float:
    """Views per day since upload, with a bonus for likes and comments (people who cared)."""
    try:
        days = max(1, (dt.date.today() - dt.date.fromisoformat(v["date"])).days)
    except Exception:  # noqa: BLE001
        days = 1
    return (v.get("views", 0) + 20 * v.get("likes", 0) + 50 * v.get("comments", 0)) / days


def summary(state: dict, n: int = 5) -> tuple[list[str], list[str]]:
    """Titles of the best and worst public videos (only once enough of them have real numbers)."""
    pub = list({v["youtube_id"]: v for v in state.get("videos", [])
                if v.get("privacy") == "public" and "views" in v and v.get("youtube_id")}.values())
    if len(pub) < 4:
        return [], []
    ranked = sorted(pub, key=score, reverse=True)
    fmt = lambda v: f"{v['title']} ({v['views']} views, {v.get('likes', 0)} likes)"
    return [fmt(v) for v in ranked[:n]], [fmt(v) for v in ranked[-n:][::-1] if v not in ranked[:n]]


def lessons(cfg: dict) -> str:
    """What the coaches (crew/coaches.py) concluded from our own numbers, as a line for a prompt."""
    items = ((cfg.get("_lessons") or {}).get("items") or [])[:3]
    if not items:
        return ""
    return ("TRY THIS (from this channel's own numbers; style and topic choice only, it never overrides the facts, "
            "the safety rules or the SOURCE): " + " / ".join(items) + "\n")


def report(state: dict) -> str:
    """Markdown table for the run page."""
    uniq = {v["youtube_id"]: v for v in state.get("videos", []) if "views" in v and v.get("youtube_id")}
    rows = sorted(uniq.values(), key=score, reverse=True)
    if not rows:
        return ""
    out = ["## Channel stats (best first)", "", "| Video | Status | Views | Likes | Comments |", "|---|---|---|---|---|"]
    for v in rows[:30]:
        out.append(f"| [{v['title'][:60]}](https://youtu.be/{v['youtube_id']}) | {v.get('privacy', '')} | "
                   f"{v['views']} | {v.get('likes', 0)} | {v.get('comments', 0)} |")
    return "\n".join(out) + "\n"
