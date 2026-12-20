"""Topic selection: your backlog first, then Wikipedia's 'On this day', never repeating."""
from __future__ import annotations

import datetime as dt
import json

from . import research
from .llm import LLM
from .util import ROOT, log, write_json

STATE = ROOT / "state" / "published.json"
BACKLOG = ROOT / "topics.txt"


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"videos": []}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(exist_ok=True)
    write_json(STATE, state)


def used_topics(state: dict) -> set[str]:
    return {v["topic"].lower() for v in state["videos"]} | {v.get("article", "").lower() for v in state["videos"]}


def backlog() -> list[str]:
    if not BACKLOG.exists():
        return []
    return [ln.strip() for ln in BACKLOG.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]


def pick(llm: LLM, cfg: dict, state: dict, min_chars: int = 3500) -> research.Research:
    """Return research for the first suitable unused topic."""
    used = used_topics(state)
    candidates = [t for t in backlog() if t.lower() not in used]
    if not candidates:
        log.info("Backlog empty; using Wikipedia 'On this day'")
        otd = [t for t in research.on_this_day() if t.lower() not in used]
        if otd and not llm.offline:
            ranked = llm.json(
                "You pick topics for a documentary YouTube channel. JSON only.",
                f"Channel niche: {cfg['channel']['niche']}.\nFrom these Wikipedia articles, rank the 5 that would make "
                f"the most gripping, story-driven 7-minute documentary (a person, event or mystery with a clear arc; "
                f"avoid lists, generic places, sports seasons and anything graphic or politically divisive).\n"
                f'Return {{"topics": ["exact title", ...]}}\n\n' + "\n".join(otd[:40]))
            candidates = [t for t in ranked.get("topics", []) if t in otd] + otd
        else:
            candidates = otd
    for topic in candidates[:12]:
        try:
            r = research.fetch(topic, cfg["llm"]["max_source_chars"])
        except Exception as e:  # noqa: BLE001
            log.warning("Skipping %r: %s", topic, e)
            continue
        if r.title.lower() in used:
            continue
        if len(r.text) < min_chars:
            log.info("Skipping %r: article too short for a documentary (%d chars)", topic, len(r.text))
            continue
        return r
    raise RuntimeError("No usable topic found. Add topics to topics.txt.")


def record(state: dict, r: research.Research, kind: str, title: str, video_id: str | None, outdir: str) -> None:
    state["videos"].append({"date": dt.date.today().isoformat(), "topic": r.topic, "article": r.title,
                            "kind": kind, "title": title, "youtube_id": video_id, "output": outdir})
