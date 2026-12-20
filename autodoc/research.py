"""Research from Wikipedia (free, no key). Every script is grounded in this text."""
from __future__ import annotations

import datetime as dt
import re
import time
from dataclasses import dataclass, field

import requests

from .util import ROOT, log, user_agent

API = "https://en.wikipedia.org/w/api.php"
DROP_SECTIONS = ("See also", "References", "Notes", "External links", "Further reading",
                 "Bibliography", "Sources", "Citations", "Footnotes", "In popular culture")


@dataclass
class Research:
    topic: str
    title: str
    url: str
    text: str
    sources: list[str] = field(default_factory=list)


def polite_get(url: str, params: dict | None = None, tries: int = 4) -> requests.Response:
    """GET that honours Wikimedia's 429 Retry-After."""
    for attempt in range(tries):
        r = requests.get(url, params=params, headers={"User-Agent": user_agent()}, timeout=30)
        if r.status_code != 429 or attempt == tries - 1:
            r.raise_for_status()
            return r
        wait = min(int(r.headers.get("retry-after") or 0) or 10 * (attempt + 1), 90)
        log.info("Wikipedia rate limit; waiting %ss", wait)
        time.sleep(wait)
    raise RuntimeError("unreachable")


def _get(params: dict) -> dict:
    return polite_get(API, {"format": "json", "formatversion": 2, **params}).json()


def clean_extract(text: str) -> str:
    """Drop reference-style sections and tidy whitespace."""
    out, skipping = [], False
    for line in text.splitlines():
        m = re.match(r"^(=+)\s*(.+?)\s*=+$", line.strip())
        if m:
            skipping = m.group(2) in DROP_SECTIONS
            if not skipping:
                out.append(f"\n## {m.group(2)}")
            continue
        if not skipping and line.strip():
            out.append(line.strip())
    return "\n".join(out).strip()


def resolve_title(topic: str) -> str | None:
    data = _get({"action": "query", "list": "search", "srsearch": topic, "srlimit": 1})
    hits = data.get("query", {}).get("search", [])
    return hits[0]["title"] if hits else None


def fetch(topic: str, max_chars: int = 14000) -> Research:
    title = resolve_title(topic)
    if not title:
        raise ValueError(f"No Wikipedia article found for {topic!r}")
    data = _get({"action": "query", "prop": "extracts|info", "explaintext": 1, "redirects": 1,
                 "inprop": "url", "titles": title})
    page = data["query"]["pages"][0]
    text = clean_extract(page.get("extract", ""))
    if len(text) > max_chars:
        text = text[:max_chars].rsplit("\n", 1)[0]
    log.info("Research: %s (%d chars)", page["title"], len(text))
    return Research(topic=topic, title=page["title"], url=page["fullurl"], text=text, sources=[page["fullurl"]])


def offline_fixture(topic: str = "Tunguska event") -> Research:
    text = (ROOT / "tests" / "fixtures" / "tunguska.txt").read_text(encoding="utf-8")
    url = "https://en.wikipedia.org/wiki/Tunguska_event"
    return Research(topic=topic, title="Tunguska event", url=url, text=text, sources=[url])


def on_this_day(date: dt.date | None = None) -> list[str]:
    """Candidate topics: articles linked from Wikipedia's 'On this day' selection."""
    date = date or dt.date.today()
    url = f"https://en.wikipedia.org/api/rest_v1/feed/onthisday/selected/{date.month:02d}/{date.day:02d}"
    r = polite_get(url)
    titles = []
    for ev in r.json().get("selected", []):
        for p in ev.get("pages", [])[:2]:
            t = p.get("titles", {}).get("normalized") or p.get("title", "").replace("_", " ")
            if t and t not in titles:
                titles.append(t)
    return titles
