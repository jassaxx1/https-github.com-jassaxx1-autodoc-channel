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
    articles: list[str] = field(default_factory=list)   # Wikipedia titles used (good image-search fallbacks)
    day: int = 0                   # series episode number (0 = not part of the series)
    total: int = 0                 # episodes in the series
    next_title: str = ""           # tomorrow's episode, for the teaser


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
    """Exact title (following redirects) first, then full-text search."""
    data = _get({"action": "query", "titles": topic, "redirects": 1})
    pages = data.get("query", {}).get("pages", [])
    if pages and not pages[0].get("missing") and not pages[0].get("invalid"):
        return pages[0]["title"]
    data = _get({"action": "query", "list": "search", "srsearch": topic, "srlimit": 1})
    hits = data.get("query", {}).get("search", [])
    return hits[0]["title"] if hits else None


def _article(name: str, max_chars: int) -> tuple[str, str, str]:
    title = resolve_title(name)
    if not title:
        raise ValueError(f"No Wikipedia article found for {name!r}")
    data = _get({"action": "query", "prop": "extracts|info", "explaintext": 1, "redirects": 1,
                 "inprop": "url", "titles": title})
    page = data["query"]["pages"][0]
    text = clean_extract(page.get("extract", ""))
    if len(text) > max_chars:
        text = text[:max_chars].rsplit("\n", 1)[0]
    return page["title"], page["fullurl"], text


def parse_topic(line: str) -> tuple[str, list[str]]:
    """'Question title | Article 1; Article 2' -> (title, articles). A bare line is its own article."""
    if "|" in line:
        title, arts = line.split("|", 1)
        articles = [a.strip() for a in arts.split(";") if a.strip()]
        return title.strip(), articles or [title.strip()]
    return line.strip(), [line.strip()]


def fetch(topic: str, max_chars: int = 14000) -> Research:
    """Research a topic line. Several articles share the character budget (the first gets the most)."""
    title, names = parse_topic(topic)
    if len(names) == 1:
        budgets = [max_chars]
    else:
        first = int(max_chars * 0.4)
        budgets = [first] + [int((max_chars - first) / (len(names) - 1))] * (len(names) - 1)
    parts, urls, found = [], [], []
    for name, budget in zip(names, budgets):
        try:
            t, url, text = _article(name, budget)
        except Exception as e:  # noqa: BLE001 - one missing article should not sink the topic
            log.warning("Research: skipping %r: %s", name, e)
            continue
        if t in found:
            continue
        found.append(t)
        urls.append(url)
        parts.append(f"# {t}\n{text}" if len(names) > 1 else text)
    if not parts:
        raise ValueError(f"No Wikipedia articles found for {topic!r}")
    text = "\n\n".join(parts)
    if len(names) == 1:
        title = found[0]
    log.info("Research: %s (%d chars from %d article(s))", title, len(text), len(found))
    return Research(topic=topic, title=title, url=urls[0], text=text, sources=urls, articles=found)


def offline_fixture(topic: str = "Sleep") -> Research:
    text = (ROOT / "tests" / "fixtures" / "sleep.txt").read_text(encoding="utf-8")
    url = "https://en.wikipedia.org/wiki/Sleep"
    return Research(topic=topic, title="Sleep", url=url, text=text, sources=[url], articles=["Sleep"])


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
