"""Team 1, topic scouts: five free sources of what people care about right now."""
from __future__ import annotations

import datetime as dt
import xml.etree.ElementTree as ET

import requests

from .. import research, upload
from ..util import user_agent
from . import Report

TEAM = "Scouts"


def _rss(url: str, limit: int) -> list[ET.Element]:
    r = requests.get(url, headers={"User-Agent": user_agent()}, timeout=30)
    r.raise_for_status()
    return ET.fromstring(r.content).findall(".//item")[:limit]


def _signal(source: str, text: str, heat: str = "") -> dict:
    return {"source": source, "text": " ".join(text.split())[:140], "heat": heat}


def google_trends(regions=("US", "GB", "IN")) -> list[dict]:
    """Searches that are rising today."""
    out, seen = [], set()
    for geo in regions:
        for it in _rss(f"https://trends.google.com/trending/rss?geo={geo}", 20):
            title = (it.findtext("title") or "").strip()
            traffic = next((c.text or "" for c in it if c.tag.endswith("approx_traffic")), "")
            if title and title.lower() not in seen:
                seen.add(title.lower())
                out.append(_signal(f"Google Trends {geo}", title, f"{traffic} searches" if traffic else ""))
    return out


def youtube_shorts(queries: str = "what happens to your body|body hack|health myth") -> list[dict]:
    """Health Shorts uploaded this week, fastest-growing first (101 quota units of the free 10,000)."""
    if not upload.configured():
        raise RuntimeError("YouTube is not connected")
    yt = upload._client()
    now = dt.datetime.now(dt.timezone.utc)
    found = yt.search().list(part="id", q=queries, type="video", videoDuration="short", order="viewCount",
                             relevanceLanguage="en", maxResults=30,
                             publishedAfter=(now - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")).execute()
    ids = [i["id"]["videoId"] for i in found.get("items", []) if i.get("id", {}).get("videoId")]
    if not ids:
        return []
    rows = []
    for it in yt.videos().list(part="snippet,statistics", id=",".join(ids)).execute().get("items", []):
        views = int(it.get("statistics", {}).get("viewCount", 0))
        born = dt.datetime.fromisoformat(it["snippet"]["publishedAt"].replace("Z", "+00:00"))
        rows.append((views / max(1.0, (now - born).total_seconds() / 3600), views, it["snippet"]["title"]))
    rows.sort(reverse=True)
    return [_signal("YouTube Shorts", t, f"{int(vph):,} views an hour, {v:,} in total") for vph, v, t in rows[:20]]


def wikipedia_most_read(limit: int = 40) -> list[dict]:
    """Yesterday's most-read Wikipedia articles (the day before if yesterday is not counted yet)."""
    today = dt.datetime.now(dt.timezone.utc).date()
    error = None
    for back in (1, 2):
        day = today - dt.timedelta(days=back)
        try:
            data = research.polite_get("https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/"
                                       f"all-access/{day:%Y/%m/%d}").json()
        except requests.HTTPError as e:
            error = e
            continue
        arts = [a for a in data["items"][0]["articles"] if ":" not in a["article"] and a["article"] != "Main_Page"]
        return [_signal("Wikipedia", a["article"].replace("_", " "), f"{a['views']:,} readers") for a in arts[:limit]]
    raise error


def health_news(limit: int = 20) -> list[dict]:
    """Today's health headlines."""
    items = _rss("https://news.google.com/rss/headlines/section/topic/HEALTH?hl=en-US&gl=US&ceid=US:en", limit)
    return [_signal("Health news", it.findtext("title") or "") for it in items if it.findtext("title")]


SEEDS = ("what happens to your body when", "what happens if you", "why does your body", "does it really help to")


def youtube_questions() -> list[dict]:
    """What people type into YouTube's search box (its autocomplete list)."""
    out, seen = [], set()
    for seed in SEEDS:
        r = requests.get("https://suggestqueries.google.com/complete/search",
                         params={"client": "firefox", "ds": "yt", "hl": "en", "q": seed},
                         headers={"User-Agent": user_agent()}, timeout=30)
        r.raise_for_status()
        for s in r.json()[1]:
            if s not in seen and s != seed:
                seen.add(s)
                out.append(_signal("YouTube search box", s))
    return out


AGENTS = (("Search trends", google_trends), ("Viral Shorts", youtube_shorts), ("Curiosity", wikipedia_most_read),
          ("Health news", health_news), ("Viewer questions", youtube_questions))


def scan(report: Report) -> list[dict]:
    out = []
    for name, fn in AGENTS:
        def work(fn=fn):
            found = fn()
            return found, f"{len(found)} signals" + (f", e.g. “{found[0]['text'][:60]}”" if found else "")
        out += report.run(TEAM, name, work, default=[])
    return out
