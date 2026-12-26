"""Topic selection: your backlog first, then Wikipedia's 'On this day', never repeating."""
from __future__ import annotations

import datetime as dt
import json

from . import research
from .llm import LLM
from .util import ROOT, log, write_json

STATE = ROOT / "state" / "published.json"
BACKLOG = ROOT / "topics.txt"
LONG_BACKLOG = ROOT / "long_topics.txt"   # ~5 min story films


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"videos": []}


def save_state(state: dict) -> None:
    STATE.parent.mkdir(exist_ok=True)
    write_json(STATE, state)


def used_topics(state: dict) -> set[str]:
    out = set()
    for v in state["videos"]:
        out |= {v["topic"].lower(), v.get("article", "").lower(), research.parse_topic(v["topic"])[0].lower()}
    return out


def backlog(path: Path | None = None) -> list[str]:
    path = path or BACKLOG
    if not path.exists():
        return []
    return [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]


def series_topics(cfg: dict) -> list[str]:
    se = cfg.get("series") or {}
    f = ROOT / se.get("file", "")
    if not se.get("enabled") or not f.is_file():
        return []
    return [ln.strip() for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]


def series_next(cfg: dict, state: dict) -> tuple[int, str, str] | None:
    """(day, topic line, next day's title) of the next unmade episode, or None when the series is done."""
    eps = series_topics(cfg)
    from . import upload
    posting = upload.configured()   # when uploads are on, a test that never reached YouTube doesn't count
    done = {v.get("day") for v in state["videos"] if v.get("day") and (v.get("youtube_id") or not posting)}
    for i, line in enumerate(eps, 1):
        if i not in done:
            nxt = research.parse_topic(eps[i])[0] if i < len(eps) else ""
            return i, line, nxt
    return None


def series_episode(cfg: dict, day: int) -> tuple[str, str]:
    """(topic line, next title) for a given day number."""
    eps = series_topics(cfg)
    if not 1 <= day <= len(eps):
        raise ValueError(f"The series has {len(eps)} days; there is no day {day}")
    return eps[day - 1], (research.parse_topic(eps[day])[0] if day < len(eps) else "")


def brainstorm(llm: LLM, cfg: dict, state: dict, n: int = 10, story: bool = False) -> list[str]:
    """Ask the LLM for fresh topic lines ('Question | Article; Article') in the channel's niche."""
    done = [v.get("title") or v["topic"] for v in state["videos"]][-80:]
    from . import stats
    best, worst = stats.summary(state)
    learn = ""
    if best:
        learn = ("\n" + stats.lessons(cfg) + "What works on THIS channel (most viewed first): " + "; ".join(best)
                 + ("\nWhat flopped: " + "; ".join(worst) if worst else "")
                 + "\nLean towards the kind of hook, subject and time frame that worked; avoid what flopped.\n")
    today = dt.date.today()
    data = llm.json(
        "You plan videos for a YouTube channel. JSON only.",
        f"Channel niche: {cfg['channel']['niche']}.\n"
        + (f"Suggest {n} NEW ~5-minute story videos: a gripping real-world situation that one person lives "
           f"through, told like a short film while we see what happens inside their body (e.g. 'Lost in a "
           f"Snowstorm: What 24 Hours of Cold Does to Your Body', 'Six Months in Space: What Happens to an "
           f"Astronaut's Body'). "
           if story else
           f"Suggest {n} NEW Shorts, each titled as a question. " + PATTERNS + " ")
        + f"Must have well-established science. Avoid political, fringe or gory topics, and anything that needs "
        f"personal medical advice, doses, or would encourage a dangerous challenge.\n"
        f"Today is {today:%B %d}: favour what people are thinking about in the next 2-3 weeks (season, holidays, "
        f"New Year resolutions, weather), but every topic must still work if watched months later.\n{learn}"
        f"For each, list 2-4 English Wikipedia article titles that together explain it.\n"
        f'Return {{"topics": [{{"title": "...", "articles": ["...", "..."]}}]}}\n\n'
        f"Already covered (do not repeat or closely paraphrase):\n" + "\n".join(done))
    out = []
    for t in data.get("topics", []):
        title, arts = (t.get("title") or "").strip(), [a.strip() for a in t.get("articles", []) if a.strip()]
        if title and arts:
            out.append(f"{title} | {'; '.join(arts[:4])}")
    log.info("Brainstormed %d new topics", len(out))
    return out


# What broke out on small body-science channels (rivals tool, 26 Dec 2026; numbers in docs/RESEARCH-2026-12-26.md).
PATTERNS = (
    "Spread the ideas over these patterns, which break out on small channels: a small injury everyone has had and secretly "
    "worries about (blister, nail, scab, tooth); something stuck, swallowed or left inside the body; why only YOU (mosquitoes, "
    "carsickness); one simple thing done every day for a month; an embarrassing body thing nobody asks aloud; the first hour "
    "after something common; which food really helps one organ, or harms it (heart, brain, liver, eyes, gut, kidneys, bones); "
    "what one everyday bad habit slowly does to the body (nail biting, loud headphones, soda, no sunscreen). At least a third are "
    "about food or habits. One concrete body part, a real worry, no textbook wording. At most one in five is a home remedy, "
    "and only when its science is well documented.")


def plan(llm: LLM, question: str) -> str:
    """Turn a free-form question ('what happens if I drink 5 coffees') into a topic line
    'Catchy Title | Article; Article', keeping only articles that exist on Wikipedia."""
    if "|" in question or llm.offline:
        return question
    try:
        data = llm.json(
            "You plan health explainer videos. JSON only.",
            f"Video idea: {question}\n"
            "Write a catchy YouTube title in the 'What Happens to Your Body...' style (keep the idea's meaning), "
            "and list 2-4 English Wikipedia article titles that together explain the science.\n"
            '{"title": "...", "articles": ["...", "..."]}')
    except Exception as e:  # noqa: BLE001
        log.warning("Could not plan %r (%s); searching Wikipedia directly", question, e)
        return question
    arts = []
    for a in data.get("articles", [])[:4]:
        try:
            t = research.resolve_title(str(a).strip())
        except Exception:  # noqa: BLE001
            t = None
        if t and t not in arts:
            arts.append(t)
    title = (data.get("title") or question).strip()
    if not arts:
        return question
    line = f"{title} | {'; '.join(arts)}"
    log.info("Planned topic: %s", line)
    return line


def pick(llm: LLM, cfg: dict, state: dict, min_chars: int = 3500, story: bool = False) -> research.Research:
    """Return research for the first suitable unused topic: backlog first, then automatic discovery.
    story=True picks a ~5 min story film from long_topics.txt."""
    used = used_topics(state)
    candidates = [t for t in backlog(LONG_BACKLOG if story else None) if research.parse_topic(t)[0].lower() not in used and t.lower() not in used]
    if not candidates and not llm.offline:
        if cfg["channel"].get("topic_discovery", "llm") == "llm":
            log.info("Backlog empty; asking the AI for new topics")
            candidates = [t for t in brainstorm(llm, cfg, state, story=story) if research.parse_topic(t)[0].lower() not in used]
        else:
            log.info("Backlog empty; using Wikipedia 'On this day'")
            otd = [t for t in research.on_this_day() if t.lower() not in used]
            ranked = llm.json(
                "You pick topics for a documentary YouTube channel. JSON only.",
                f"Channel niche: {cfg['channel']['niche']}.\nFrom these Wikipedia articles, rank the 5 that would make "
                f"the most gripping, story-driven documentary.\n"
                f'Return {{"topics": ["exact title", ...]}}\n\n' + "\n".join(otd[:40])) if otd else {}
            candidates = [t for t in ranked.get("topics", []) if t in otd] + otd
    for topic in candidates[:12]:
        try:
            r = research.fetch(topic, cfg["llm"]["max_source_chars"])
        except Exception as e:  # noqa: BLE001
            log.warning("Skipping %r: %s", topic, e)
            continue
        if r.title.lower() in used:
            continue
        if len(r.text) < min_chars:
            log.info("Skipping %r: not enough source material (%d chars)", topic, len(r.text))
            continue
        return r
    raise RuntimeError("No usable topic found. Add topics to topics.txt.")


def record(state: dict, r: research.Research, kind: str, title: str, video_id: str | None, outdir: str) -> None:
    entry = {"date": dt.date.today().isoformat(), "topic": r.topic, "article": r.title,
             "kind": kind, "title": title, "youtube_id": video_id, "output": outdir}
    if r.day:
        entry["day"] = r.day
    if r.origin:
        entry["origin"] = r.origin
    state["videos"].append(entry)
