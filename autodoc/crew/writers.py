"""Team 3, writers. The head writer and the fact-checker live in autodoc/script.py; these four work around them:
write -> hook doctor -> plain-words editor -> packager -> fact-check -> safety editor."""
from __future__ import annotations

import re

from .. import script as scripting
from ..research import Research
from ..util import log
from . import Report

TEAM = "Writers"
LIMITS = {"instagram": 700, "tiktok": 300}


def _numbered(s: scripting.Script) -> str:
    return "\n".join(f"[{i}] {sc.narration}" for i, sc in enumerate(s.scenes))


def hook(llm, s: scripting.Script, res: Research) -> str:
    """Rewrite the opening line only when a clearly stronger one is supported by the source."""
    data = llm.json(
        "You are the hook doctor of a short-video channel. JSON only.",
        "Viewers decide in the first second. Write 3 alternative opening lines for this script (each under 12 words, "
        "spoken, concrete, no greeting, no clickbait the SOURCE does not support), then judge them against the "
        "current scene [0]. Pick the current one if none is clearly better. The new line must flow into scene [1] without repeating its words.\n"
        '{"options": ["...", "...", "..."], "pick": "current" or the chosen line, "why": "max 12 words"}\n\n'
        f"SCRIPT:\n{_numbered(s)}\n\nSOURCE:\n{res.text[:8000]}")
    pick = " ".join(str(data.get("pick") or "").split())
    if not pick or pick.lower().strip('"') == "current" or pick == s.scenes[0].narration:
        return "kept the opening line"
    if len(pick.split()) > 16:
        return "kept the opening line (the new one was too long)"
    s.scenes[0].narration = pick
    return f"new opening: “{pick}”"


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
        "dangerous, or claims something the SOURCE does not support. Return a corrected version of similar length "
        "for each. Style is not your job. Leave good text alone.\n"
        '{"fixes": [{"where": "scene" or a field name, "index": scene number, "text": "corrected text", "reason": "..."}]}\n\n'
        f"FIELDS:\n{listing}\n\nSCENES:\n{_numbered(s)}\n\nSOURCE:\n{res.text}", key="fixes")
    n = 0
    for f in data.get("fixes") or []:
        text = " ".join(str(f.get("text") or "").split()) if isinstance(f, dict) else ""
        where = f.get("where") if text else None
        if where == "scene" and isinstance(f.get("index"), int) and 0 <= f["index"] < len(s.scenes):
            s.scenes[f["index"]].narration = text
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


def before_factcheck(llm, s: scripting.Script, res: Research, report: Report) -> None:
    report.add(TEAM, "Head writer", f"{len(s.scenes)} scenes, {s.words} words")
    report.run(TEAM, "Hook doctor", lambda: (None, hook(llm, s, res)))
    report.run(TEAM, "Plain-words editor", lambda: (None, plain(llm, s, res)))
    report.run(TEAM, "Packager", lambda: (None, package(llm, s, res)))


def after_factcheck(llm, s: scripting.Script, res: Research, report: Report) -> None:
    n = len(s.factcheck.get("issues", []))
    report.add(TEAM, "Fact-checker", f"{n} claim(s) corrected" if s.factcheck.get("checked") else "did not run")
    report.run(TEAM, "Safety editor", lambda: (None, safety(llm, s, res)))
