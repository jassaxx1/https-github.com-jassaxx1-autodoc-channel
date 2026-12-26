"""The optimizer: Title, Thumbnail and Details, each scored 0-100 with plain rules and then improved.

New videos: runs by itself on every video before it is posted.
Published videos: python -m autodoc.channel optimize          (a report; changes nothing)
                  python -m autodoc.channel optimize --post --topic "VIDEOID=New title"   (saves the titles you approved)

The scores are our own checklist, not YouTube's or vidIQ's, and they promise no views. They only catch weak packaging.
"""
from __future__ import annotations

import re

from . import Report

TEAM = "Optimizer"
WEAK = re.compile(r"\b(the science of|introduction|explained|overview|things to know|all about|facts about|guide to)\b", re.I)
STAKES = re.compile(r"\b(never|stop|stuck|inside|secret\w*|hid\w+|really|actually|worst|danger\w*|alive|dead|deadly|trapped|swallow\w*|"
                    r"explod\w*|burst\w*|break\w*|rips?|tears?|burn\w*|freez\w*|pop\w*|bleed\w*|eat(?:s|ing)?|attack\w*|panic\w*|"
                    r"kill\w*|gross|weird|suddenly|without|forever|too (?:long|much))\b", re.I)
ASK = re.compile(r"^(what|why|how|can|could|do|does|is|are|will|would|should|where|when|who)\b", re.I)


def core(title: str) -> str:
    """The title without hashtags and the series tag."""
    return " ".join(re.sub(r"#\w+|\(Day[^)]*\)", " ", title).split())


COMMON = set("what your when does happens happen really that with from this have body shorts will would could should after before "
             "into over they them than then every much many makes make goes doing right wrong inside".split())


def subject(text: str) -> set[str]:
    """The stems of the words that say what a video is about."""
    return {w[:5] for w in re.findall(r"[a-z]{3,}", core(text).lower()) if len(w) > 3 and w not in COMMON}


def organs(text: str) -> set[str]:
    return set(re.findall(r"\b(heart|brain|liver|kidney|eye|gut|stomach|lung|bone|skin|bladder|throat|ear|muscle|blood)s?\b", text.lower()))


def _score(checks: list[tuple[int, bool, str]]) -> tuple[int, list[str]]:
    """checks: (points, passed, what to do about it)"""
    total = sum(p for p, _, _ in checks)
    return round(100 * sum(p for p, ok, _ in checks if ok) / total), [tip for _, ok, tip in checks if not ok]


def title_score(title: str) -> tuple[int, list[str]]:
    t = core(title)
    words = t.split()
    return _score([
        (20, 20 <= len(t) <= 60, "keep it between 20 and 60 characters"),
        (15, bool(ASK.match(t)) or t.endswith("?"), "open a question the video answers"),
        (20, bool(re.search(r"\b(you|your|you're)\b", t, re.I)), "speak to the viewer: you, your"),
        (20, bool(STAKES.search(t)) or bool(re.search(r"\d", t)), "add the stakes or a number"),
        (10, not WEAK.search(t), "drop the textbook words"),
        (5, sum(w.isupper() and len(w) > 2 for w in words) <= 1, "no shouting in capitals"),
        (10, len(re.findall(r"#\w+", title)) <= 1, "at most one hashtag in the title"),
    ])


def thumbnail_score(path, text: str = "") -> tuple[int, list[str]]:
    """Clarity, contrast and colour, measured at the size a phone shows it."""
    from PIL import Image, ImageFilter, ImageStat
    img = Image.open(path).convert("RGB")
    img.thumbnail((320, 320))
    grey, sat = img.convert("L"), img.convert("HSV").split()[1]
    st = ImageStat.Stat(grey)
    edges = ImageStat.Stat(grey.filter(ImageFilter.FIND_EDGES)).mean[0]
    checks = [
        (25, 70 <= st.mean[0] <= 205, "too dark" if st.mean[0] < 70 else "washed out"),
        (25, st.stddev[0] >= 42, "low contrast"),
        (25, ImageStat.Stat(sat).mean[0] >= 60, "dull colours"),
        (15, 5 <= edges <= 45, "no clear subject" if edges < 5 else "too busy"),
    ]
    if text:
        checks.append((10, len(text.split()) <= 4 and len(text) <= 24, "use at most 4 short words"))
    return _score(checks)


def details_score(title: str, description: str, tags: list[str]) -> tuple[int, list[str]]:
    first = description.strip().split("\n")[0]
    keys, in_first = subject(title), subject(first[:160])
    hashtags = re.findall(r"#\w+", description)
    return _score([
        (30, not keys or bool(keys & in_first), "say what the video is about in the first line"),
        (15, 40 <= len(first) <= 320, "first line: one or two full sentences"),
        (25, 8 <= len(tags) <= 15, "use 8 to 15 tags"),
        (10, sum(len(t) + 1 for t in tags) <= 480, "tags are over YouTube's 500 characters"),
        (10, 1 <= len(hashtags) <= 5, "use 1 to 5 hashtags"),
        (10, "http" in description, "link the sources"),
    ])


def clean_tags(tags, extra=(), n: int = 15) -> list[str]:
    """Plain, unique, short search phrases inside YouTube's 500-character limit."""
    out, size = [], 0
    for t in [*(tags or []), *extra]:
        t = " ".join(re.sub(r"[#<>,\"]", " ", str(t)).lower().split())
        if 2 < len(t) <= 40 and t not in out and len(out) < n and size + len(t) + 1 <= 480:
            out.append(t)
            size += len(t) + 1
    return out


def _ask(llm, title: str, topic: str, text: str, description: str) -> dict:
    return llm.json(
        "You optimize the packaging of health-science Shorts so the right people click. Truthful, never clickbait. JSON only.",
        "Write:\n"
        "- titles: 6 different titles, 25-55 characters each, no hashtags or emojis. Speak to the viewer (you, your). Name the exact "
        "body part or thing and keep the current title's subject. Natural spoken English, Title Case. Most should be a question or 'What happens if/when...'. Real stakes, a number or a surprise, but "
        "ONLY what the TEXT really delivers.\n"
        "- first_line: the first description line, 80-200 characters, with the words people would search for\n"
        "- tags: 12 search phrases of 1-4 words that people type for this topic, most specific first\n"
        '{"titles": ["..."], "first_line": "...", "tags": ["..."]}\n\n'
        f"CURRENT TITLE: {title}\nTOPIC: {topic}\nCURRENT DESCRIPTION: {description[:600]}\nTEXT:\n{text[:5000]}")


def best_title(current: str, options) -> str:
    """The best-scoring option, only when it clearly beats the current one."""
    good = [core(str(o)).strip('"') for o in options or [] if isinstance(o, str)]
    about = subject(current)   # a better title still names the same thing
    if core(current).endswith("?"):   # already a real question: keep at least half of it, so "brain foods" never becomes "olive oil"
        good = [o for o in good if len(about & subject(o)) * 2 >= len(about)
                and not organs(o) - organs(current)]   # nor a video about every organ "your heart"
    good = [o[0].upper() + o[1:] for o in good if 15 <= len(o) <= 70 and (not about or len(about & subject(o)) * 2 >= min(2, len(about)))]
    top = max(good, key=lambda o: title_score(o)[0], default="")
    return top if top and title_score(top)[0] >= title_score(core(current))[0] + 5 else core(current)


def words(llm, s, res) -> str:
    """Title, first line and tags of a new video. Runs before the safety editor, who then checks the result."""
    from .. import script as scripting   # needs the drawing library, which the report on published videos does without
    before, d0 = title_score(s.title)[0], details_score(s.title, s.description, s.tags)[0]
    text = "\n".join(sc.narration for sc in s.scenes)
    data = _ask(llm, s.title, res.title, text, s.description)
    new = best_title(s.title, data.get("titles"))
    if new != core(s.title):
        s.title = scripting.finish_title(new, res, s.kind)
    line = " ".join(str(data.get("first_line") or "").split())
    if 40 <= len(line) <= 260 and "#" not in line:
        rest = s.description.strip()
        s.description = line if rest.lower().startswith(line.lower()[:30]) else f"{line}\n\n{rest}"
    if isinstance(data.get("tags"), list):
        s.tags = clean_tags(data["tags"], s.tags)
    return (f"title {before} → {title_score(s.title)[0]}/100 “{s.title}”; "
            f"details {d0} → {details_score(s.title, s.description, s.tags)[0]}/100, {len(s.tags)} tags")


def add_scores(report: Report, meta: dict) -> None:
    """The final scorecard of a finished video, kept in its meta file."""
    rows = {"title": title_score(meta["title"]), "details": details_score(meta["title"], meta["description"], meta["tags"])}
    try:
        rows["thumbnail"] = thumbnail_score(meta["thumbnail"], meta.get("thumbnail_text", ""))
    except Exception:  # noqa: BLE001 - no thumbnail, no score
        pass
    meta["optimize"] = {k: v[0] for k, v in rows.items()}
    for k in ("title", "thumbnail", "details"):
        if k in rows:
            report.add(TEAM, k.title(), f"{rows[k][0]}/100" + (": " + "; ".join(rows[k][1]) if rows[k][1] else ""))


def published(yt, llm, n: int = 15) -> str:
    """Score the newest public videos and suggest better titles and tags. Changes nothing."""
    ch = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    pl = yt.playlistItems().list(part="contentDetails", maxResults=50,
                                 playlistId=ch["contentDetails"]["relatedPlaylists"]["uploads"]).execute()
    ids = [i["contentDetails"]["videoId"] for i in pl.get("items", [])]
    items = yt.videos().list(part="snippet,statistics,status", id=",".join(ids)).execute().get("items", []) if ids else []
    items = [it for it in items if it["status"]["privacyStatus"] == "public"][:n]
    out = ["# Optimizer: published videos", "", "Scores are our own checklist, 0-100. They do not predict views.", "",
           "| Views | Title now | Title | Details | Better title | Weak points |", "|---|---|---|---|---|---|"]
    notes = []
    for it in items:
        sn = it["snippet"]
        tags = sn.get("tags", [])
        (ts, tt), (ds, dt) = title_score(sn["title"]), details_score(sn["title"], sn["description"], tags)
        better, line = core(sn["title"]), ""
        if ts < 85 or ds < 85:
            try:
                data = _ask(llm, sn["title"], core(sn["title"]), sn["description"].split("Sources:")[0], sn["description"])
                better = best_title(sn["title"], data.get("titles"))
                line = "tags to add: " + ", ".join(clean_tags(data.get("tags"), n=8)) if len(tags) < 8 and isinstance(data.get("tags"), list) else ""
            except Exception as e:  # noqa: BLE001 - keep the scores
                line = f"no suggestion ({str(e)[:60]})"
        changed = better != core(sn["title"])
        day = re.search(r"\(Day[^)]*\)", sn["title"])
        full = " ".join(x for x in (better, day.group(0) if day else "", "#Shorts" if "#shorts" in sn["title"].lower() else "") if x)
        cell = lambda x: str(x).replace("|", "/")  # noqa: E731
        out.append(f"| {it['statistics'].get('viewCount', 0)} | [{cell(sn['title'])}](https://youtu.be/{it['id']}) | {ts} | {ds} | "
                   f"{cell(full) + f' ({title_score(full)[0]})' if changed else 'keep'} | {cell('; '.join(tt + dt + [line] * bool(line)) or 'none')} |")
        if changed:
            notes.append(f"{it['id']}={full[:100]}")
    if notes:
        out += ["", "To save titles you like, run it again with `post` ticked and these in the topic box, joined by ` ;; `:", "", *notes]
    return "\n".join(out) + "\n"


def save_titles(yt, pairs: str) -> str:
    """Write exactly the approved titles: "VIDEOID=New title ;; VIDEOID=New title". Nothing else on the video changes."""
    out = ["# Optimizer: saving titles", ""]
    for pair in filter(None, (x.strip() for x in pairs.split(";;"))):
        vid, _, title = (x.strip() for x in pair.partition("="))
        if not re.fullmatch(r"[\w-]{11}", vid) or not 10 <= len(title) <= 100:
            out.append(f"- skipped, not VIDEOID=title: {pair[:80]}")
            continue
        try:
            sn = yt.videos().list(part="snippet", id=vid).execute()["items"][0]["snippet"]
            body = {k: sn[k] for k in ("description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in sn}
            yt.videos().update(part="snippet", body={"id": vid, "snippet": {**body, "title": title}}).execute()
            out.append(f"- saved https://youtu.be/{vid}: “{sn['title']}” → “{title}”")
        except Exception as e:  # noqa: BLE001
            out.append(f"- NOT saved https://youtu.be/{vid}: {str(e)[:120]}")
    return "\n".join(out) + "\n"
