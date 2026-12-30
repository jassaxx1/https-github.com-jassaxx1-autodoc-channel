"""Team 3, writers. The head writer and the fact-checker live in autodoc/script.py; these five work around them:
write -> hook doctor -> plain-words editor -> joke writer -> packager -> fact-check -> safety editor."""
from __future__ import annotations

import re

from .. import script as scripting
from ..research import Research
from ..tts import SOUNDS
from ..util import log
from . import Report

TEAM = "Writers"
LIMITS = {"instagram": 700, "tiktok": 300}


def _numbered(s: scripting.Script) -> str:
    return "\n".join(f"[{i}] {sc.narration}" for i, sc in enumerate(s.scenes))


def hook(llm, s: scripting.Script, res: Research) -> str:
    """The opening asks one strong question and the last scene answers exactly that question."""
    data = llm.json(
        "You are the hook doctor of a short-video channel. JSON only.",
        "Every video opens with a QUESTION and its last scene gives the ANSWER. Viewers decide in the first second.\n"
        "1. Write 3 alternative opening questions for this script: each ONE spoken question ending in '?', under 14 words, "
        "concrete, no greeting, nothing the SOURCE cannot answer. Judge them against the current scene [0]. Pick the current one "
        "only if it is already a question and none is clearly better. It must flow into scene [1] without repeating its words.\n"
        "2. Check the LAST scene: does it answer the picked question directly, in plain words? If not, rewrite it as the answer: "
        "one or two statements, under 24 words. A 'which' or 'what' question gets the names (the foods, the organ, the effect) first; "
        "how sure science is comes after them, never instead of them. Only facts from the SOURCE, no question, no teaser, no unfinished sentence.\n"
        "3. answer_sign: that answer in 2-5 words for the screen.\n"
        '{"options": ["...", "...", "..."], "pick": "current" or the chosen question, "answer": "current" or the new last scene, '
        '"answer_sign": "2-5 words", "why": "max 12 words"}\n\n'
        f"SCRIPT:\n{_numbered(s)}\n\nSOURCE:\n{res.text[:8000]}")
    clean = lambda k: " ".join(str(data.get(k) or "").split()).strip('"')  # noqa: E731
    notes, pick, answer, sign = [], clean("pick"), clean("answer"), clean("answer_sign")
    if pick.endswith("?") and pick != s.scenes[0].narration and len(pick.split()) <= 18:
        s.scenes[0].narration = pick
        notes.append(f"new opening question: “{pick}”")
    if answer and answer.lower() != "current" and not answer.endswith("?") and 3 <= len(answer.split()) <= 32 and len(s.scenes) > 2:
        s.scenes[-1].narration = answer
        notes.append(f"new answer: “{answer}”")
    last = s.scenes[-1].visual
    if sign and len(sign.split()) <= 6 and last and last.get("type") == "3d":
        s.scenes[-1].visual = dict(last, sign=sign[:44])
    return "; ".join(notes) or "kept the question and the answer"


def plain(llm, s: scripting.Script, res: Research) -> str:
    """Swap textbook wording for everyday words. Runs before the fact-check, so every new line is checked."""
    data = llm.json(
        "You are the plain-words editor of a health channel for the general public. JSON only.",
        "Find scenes with words a 12-year-old would not know (e.g. vasoconstriction, tachypnea, baroreceptors) or "
        "sentences over 20 words. Rewrite only those, for listening: short sentences, everyday words, similar length. "
        "Keep the meaning, every number and every hedge (may, can, about) exactly; add no new facts. A term the video "
        "is about may stay if the same scene explains it. Keep words that are already plain (gasp stays gasp), never "
        "turn faster into slower or a cause into an effect, and skip a scene if you are not sure what it means. "
        "Leave clear scenes alone.\n"
        '{"rewrites": [{"index": scene number, "text": "the whole scene in plain words"}]}\n\n'
        f"SCRIPT:\n{_numbered(s)}", key="rewrites")
    done = set()
    for r in data.get("rewrites") or []:
        text = " ".join(str(r.get("text") or "").split()) if isinstance(r, dict) else ""
        i = r.get("index") if text else None
        if not isinstance(i, int) or not 0 <= i < len(s.scenes):
            continue
        old = s.scenes[i].narration
        if text == old or not 0.5 <= len(text.split()) / max(1, len(old.split())) <= 1.6:
            continue
        if sorted(re.findall(r"\d+", text)) != sorted(re.findall(r"\d+", old)):   # a number went missing or changed
            continue
        log.info("Plain words, scene %d: %r -> %r", i + 1, old, text)
        s.scenes[i].narration = text
        done.add(i)
    return f"{len(done)} scene(s) put in simpler words" if done else "already plain"


# No joke, laugh or giggle ever goes on a line like this.
SERIOUS = re.compile(r"\b(dea(?:d|th|ths|dly)|die[sd]?|dying|fatal|kill\w*|cancer\w*|tumou?r\w*|seizures?|strokes?|heart attacks?|cardiac arrest|"
                     r"suicid\w*|self-harm|overdos\w*|miscarr\w*|dement\w*|alzheimer\w*|emergency|hospital\w*|coma|dangerous|"
                     r"life-threatening|doctor|warning)\b", re.I)


def jokes(llm, s: scripting.Script, res: Research, budget: int = 0) -> str:
    """Owner, 29 Dec 2026: "Not just flat make some jokes in voice". Runs before the fact-check, so every joke is checked."""
    data = llm.json(
        "You are the comedy writer of a health-science channel: warm, cheeky, quick. JSON only.",
        "Make this voice-over funny without changing one fact. Rewrite 3 to 5 middle scenes so each keeps its fact and gets a "
        "joke that could only be about THIS topic. A joke needs a surprise: first the fact, then a twist the listener did not see "
        "coming. Three ways that work, use at least two of them:\n"
        "- the body part as a character with a job, a mood or a complaint (kidneys asking for a raise);\n"
        "- a picture from daily life that fits the fact exactly (a bus with no brakes, a neighbour who never leaves);\n"
        "- the narrator teasing the viewer, kindly, about something everyone does.\n"
        "For each scene think of three jokes and keep the one a friend would really laugh at. These examples show the kind only: "
        "never reuse them. Empty tags are not jokes: no lone \"Rude.\", \"Thanks a lot.\", \"Awkward.\" or \"Yikes.\"\n"
        "Rules:\n"
        "- Keep every number, every hedge (may, can, about) and the meaning exactly. Add no new facts.\n"
        "- Never joke about death, danger, warnings, serious illness, pain someone lives with, body size or looks, or any group "
        "of people. If the whole topic is grave, return no rewrites.\n"
        "- Never touch the first or the last scene. Under 22 words per scene, at most 8 words longer than before. No puns that "
        "need reading, no emojis, no brackets.\n"
        '- sound: what the voice does with that line, "laugh" or "chuckle" (after it), "sigh" or "gasp" (before it), or "". '
        "At most 3 in the whole video.\n"
        '{"rewrites": [{"index": scene number, "text": "the whole new line", "sound": "laugh|chuckle|sigh|gasp|"}]}\n\n'
        f"SCRIPT:\n{_numbered(s)}")
    if isinstance(data, list):   # models sometimes send the bare list
        data = {"rewrites": data}
    done, sounds = set(), 0
    for r in data.get("rewrites") or []:
        text = re.sub(r"\[[^\]]*\]", "", " ".join(str(r.get("text") or "").split())).strip() if isinstance(r, dict) else ""
        i = r.get("index") if text else None
        if not isinstance(i, int) or not 0 < i < len(s.scenes) - 1 or i in done:
            continue
        old = s.scenes[i].narration
        if SERIOUS.search(old) or SERIOUS.search(text) or not 3 <= len(text.split()) <= min(30, len(old.split()) + 12):
            continue
        if sorted(re.findall(r"\d+", text)) != sorted(re.findall(r"\d+", old)):   # a number went missing or changed
            continue
        if budget and s.words + len(text.split()) - len(old.split()) > budget:   # too long: a scene would be cut
            continue
        log.info("Joke, scene %d: %r -> %r", i + 1, old, text)
        s.scenes[i].narration = text
        done.add(i)
        sound = str(r.get("sound") or "").strip().lower()
        if sound in SOUNDS and sounds < 3:
            s.scenes[i].sound = sound
            sounds += 1
    return f"{len(done)} joke(s), {sounds} laugh(s) or sigh(s)" if done else "no jokes fit this one"


def package(llm, s: scripting.Script, res: Research) -> str:
    """Title and thumbnail words, plus a caption written for each platform."""
    data = llm.json(
        "You package health-science videos so the right people click. Truthful, never clickbait. JSON only.",
        "From this script write:\n"
        "- title: max 60 characters, curiosity plus a concrete subject, no hashtags, no emojis, only what the script says\n"
        "- thumbnail_text: 2-4 punchy words\n"
        "- instagram: 2-3 short sentences ending with a question people want to answer; no hashtags\n"
        "- tiktok: 1 punchy sentence plus a question, max 150 characters; no hashtags\n"
        '{"title": "...", "thumbnail_text": "...", "instagram": "...", "tiktok": "..."}\n\n'
        f"CURRENT TITLE: {s.title}\nTOPIC: {res.title}\nSCRIPT:\n{_numbered(s)}")
    title = " ".join(str(data.get("title") or "").replace("#", "").split())
    if 10 <= len(title) <= 70:
        s.title = scripting.finish_title(title, res, s.kind)
    thumb = " ".join(str(data.get("thumbnail_text") or "").split())
    if thumb and len(thumb.split()) <= 5:
        s.thumbnail_text = thumb
    for k, limit in LIMITS.items():
        text = " ".join(str(data.get(k) or "").split())
        if text:
            s.captions[k] = text[:limit]
    return f"title “{s.title}”, captions for {', '.join(s.captions) or 'no platform'}"


def safety(llm, s: scripting.Script, res: Research) -> str:
    """Last reader: medical safety of every word that gets published, checked against the source."""
    fields = {"title": s.title, "thumbnail_text": s.thumbnail_text, "description": s.description,
              **{f"caption_{k}": v for k, v in s.captions.items()}}
    listing = "\n".join(f"{k}: {v}" for k, v in fields.items())
    data = llm.json(
        "You are the medical safety editor of a health channel. JSON only.",
        "Find text that gives personal medical advice, a dose, a diagnosis or a cure promise, encourages something "
        "dangerous, or claims something the SOURCE does not support. Jokes and body parts that talk are fine unless a joke "
        "misleads or plays down a danger. Return a corrected version of similar length "
        "for each. Style is not your job. Leave good text alone.\n"
        '{"fixes": [{"where": "scene" or a field name, "index": scene number, "text": "corrected text", "reason": "..."}]}\n\n'
        f"FIELDS:\n{listing}\n\nSCENES:\n{_numbered(s)}\n\nSOURCE:\n{res.text}", key="fixes")
    n = 0
    for f in data.get("fixes") or []:
        text = " ".join(str(f.get("text") or "").split()) if isinstance(f, dict) else ""
        where = f.get("where") if text else None
        if where == "scene" and isinstance(f.get("index"), int) and 0 <= f["index"] < len(s.scenes):
            s.scenes[f["index"]].narration, s.scenes[f["index"]].sound = text, ""
        elif where == "title":
            s.title = scripting.finish_title(text.replace("#", "")[:70], res, s.kind)
        elif where in ("thumbnail_text", "description"):
            setattr(s, where, text)
        elif where in [f"caption_{k}" for k in s.captions]:
            s.captions[where[8:]] = text[:LIMITS[where[8:]]]
        else:
            continue
        n += 1
    return f"{n} line(s) made safer" if n else "nothing to fix"


def before_factcheck(llm, s: scripting.Script, res: Research, report: Report, joke_words: int = 0, head=None) -> None:
    """joke_words: the most words the script may have with its jokes in; 0 = no joke writer (long films). head: the stronger model, for the jokes."""
    report.add(TEAM, "Head writer", f"{len(s.scenes)} scenes, {s.words} words")
    report.run(TEAM, "Hook doctor", lambda: (None, hook(llm, s, res)))
    report.run(TEAM, "Plain-words editor", lambda: (None, plain(llm, s, res)))
    if joke_words:
        report.run(TEAM, "Joke writer", lambda: (None, jokes(head or llm, s, res, joke_words)))
    report.run(TEAM, "Packager", lambda: (None, package(llm, s, res)))


def after_factcheck(llm, s: scripting.Script, res: Research, report: Report) -> None:
    n = len(s.factcheck.get("issues", []))
    report.add(TEAM, "Fact-checker", f"{n} claim(s) corrected" if s.factcheck.get("checked") else "did not run")
    from . import optimizer
    report.run(optimizer.TEAM, "Title, details", lambda: (None, optimizer.words(llm, s, res)))
    report.run(TEAM, "Safety editor", lambda: (None, safety(llm, s, res)))
    fixed = scripting.question_first_answer_last(s, res)
    report.add(TEAM, "Question first, answer last", "; ".join(fixed) or "ok")
