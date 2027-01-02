import wave
from pathlib import Path

import pytest

from autodoc import captions, research, script, visuals
from autodoc.audio import build_narration, RATE
from autodoc.llm import parse_json
from autodoc.util import load_config


def test_license_classes():
    c = visuals.license_class
    assert c("Public domain") == "pd"
    assert c("PD-US") == "pd"
    assert c("pdm") == "pd"
    assert c("CC0") == "cc0"
    assert c("CC BY 4.0") == "cc-by"
    assert c("by") == "cc-by"
    assert c("CC BY-SA 3.0") == "cc-by-sa"
    assert c("by-sa") == "cc-by-sa"
    assert c("by-nc") == "other"
    assert c("CC BY-NC-SA 2.0") == "other"
    assert c("by-nd") == "other"
    assert c("GFDL") == "other"


def test_caption_chunks_cover_all_words():
    text = "In 1908, a fireball flattened eighty million trees across the Siberian taiga."
    chunks = captions.chunk_words(text, 3)
    assert " ".join(chunks) == text
    assert all(len(c.split()) <= 4 for c in chunks)


def test_caption_timeline_is_contiguous():
    cues = captions.timeline([(0.0, 4.0, "one two three four five six"), (4.5, 2.0, "seven eight")], 3)
    assert cues[0][0] == 0.0
    assert abs(cues[-1][1] - 6.5) < 1e-6
    for (a1, b1, _), (a2, _, _) in zip(cues, cues[1:]):
        assert b1 <= a2 + 1e-9


def test_srt_format(tmp_path):
    p = tmp_path / "x.srt"
    captions.write_srt([(0, 1.5, "hello"), (61.25, 62, "world")], p)
    assert "00:01:01,250 --> 00:01:02,000" in p.read_text()


def test_parse_json_handles_fences():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('Sure! {"a": [1, 2]} hope that helps') == {"a": [1, 2]}


def test_clean_extract_drops_reference_sections():
    raw = "Intro line.\n== History ==\nFact.\n== References ==\nJunk.\n== See also ==\nMore junk."
    out = research.clean_extract(raw)
    assert "Fact." in out and "Junk" not in out and "## History" in out


def test_word_budgets_fit_caps():
    cfg = load_config()
    for kind in ("long", "short"):
        fmt = cfg["formats"][kind]
        seconds = script.word_budget(cfg, kind) / cfg["tts"]["words_per_minute"] * 60
        assert seconds <= fmt["max_seconds"]
    assert cfg["formats"]["long"]["max_seconds"] < 600
    assert cfg["formats"]["short"]["max_seconds"] < 60


def test_offline_script_respects_budget():
    cfg = load_config()
    s = script.offline_script(cfg, research.offline_fixture(), "short")
    assert s.words <= script.word_budget(cfg, "short") + 40
    assert s.title.endswith("#Shorts")


def test_build_narration_exact_length(tmp_path: Path):
    clip = tmp_path / "a.wav"
    with wave.open(str(clip), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(b"\x01\x00" * RATE)  # 1 s
    out = tmp_path / "n.wav"
    build_narration([clip, clip], [1.4, 1.2], out, tail=0.5)
    with wave.open(str(out)) as w:
        assert abs(w.getnframes() / RATE - 3.1) < 0.001


def test_script_roundtrip():
    cfg = load_config()
    s = script.offline_script(cfg, research.offline_fixture(), "long")
    again = script.from_dict(s.to_dict())
    assert again.kind == "long" and [x.narration for x in again.scenes] == [x.narration for x in s.scenes]


def test_parse_topic_lines():
    assert research.parse_topic("What Caffeine Does | Caffeine; Adenosine ") == ("What Caffeine Does", ["Caffeine", "Adenosine"])
    assert research.parse_topic("Sleep") == ("Sleep", ["Sleep"])


def test_health_backlog_is_well_formed():
    from autodoc import topics
    lines = topics.backlog()
    assert len(lines) >= 30
    for ln in lines:
        title, arts = research.parse_topic(ln)
        assert title and 1 <= len(arts) <= 5
    stories = topics.backlog(topics.LONG_BACKLOG)
    assert len(stories) >= 10
    for ln in stories:
        title, arts = research.parse_topic(ln)
        assert title and 1 <= len(arts) <= 5
        assert ln not in lines


def test_anim_validate_and_render(tmp_path):
    from autodoc import anim
    assert anim.validate({"type": "nope"}) is None
    assert anim.validate({"type": "flow", "nodes": ["one"]}) is None          # needs 2+
    assert anim.validate({"type": "body", "organ": "gut"})["organ"] == "intestines"
    assert anim.validate({"type": "big_number", "value": "about 70%"})["value"] == 70
    specs = [
        {"type": "title", "text": "Hello"},
        {"type": "big_number", "value": "70", "suffix": "g", "label": "x"},
        {"type": "timeline", "steps": [{"time": "0", "label": "a"}, {"time": "1", "label": "b"}]},
        {"type": "flow", "nodes": ["A", "B", "C"]},
        {"type": "chart", "shape": "wave"},
        {"type": "body", "organ": "blood", "label": "x"},
        {"type": "particles", "from": "A", "to": "B", "particle": "c"},
        {"type": "compare", "left": {"text": "a"}, "right": {"text": "b"}},
        {"type": "list", "items": ["a", "b"]},
        {"type": "scene", "actors": [{"actor": "coffee"}, "blood", {"actor": "brain", "action": "spark"}]},
        {"type": "person", "action": "drink", "item": "coffee", "thought": "sugar", "label": "x"},
        {"type": "dock", "key": "Adenosine", "blocker": "Caffeine"},
    ]
    for i, sp in enumerate(specs):
        v = anim.validate(sp)
        assert v, sp
        for size in ((320, 180), (180, 320)):
            anim.still(v, size, 2.0, str(tmp_path / f"{i}_{size[0]}.png"))


def test_cartoon_actors_and_auto_visual(tmp_path):
    import cairo
    from autodoc import actors, anim, pipeline
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 200, 200)
    ctx = cairo.Context(surf)
    for name in actors.ACTORS:   # every actor and action draws without error
        for action in actors.ACTIONS.get(name, ("",)):
            ctx.save()
            ctx.translate(100, 100)
            actors.draw(ctx, name, 150, 1.7, action, {})
            ctx.restore()
    assert anim.validate({"type": "scene", "actors": ["unicorn"]}) is None
    assert anim.validate({"type": "scene", "actors": ["Coffees"]})["actors"][0]["actor"] == "coffee"
    assert anim.validate({"type": "person", "action": "fly"})["action"] == "idle"
    assert actors.guess_actor("Caffeine blocks adenosine in the brain") == "coffee"
    v = pipeline.auto_visual("After a big meal you feel tired and sleepy.", 0, "T")
    assert v["type"] == "story" and v["characters"][0]["action"] == "yawn"
    v = pipeline.auto_visual("You drink a coffee.", 1, "T")
    assert v["setting"] == "kitchen" and v["characters"][0]["item"] == "coffee"
    assert pipeline.auto_visual("A doctor checks your blood sugar.", 2, "T")["setting"] == "clinic"
    assert pipeline.auto_visual("Nothing matches here.", 3, "T")["type"] == "story"


def test_stick_figure_story(tmp_path):
    import cairo
    from autodoc import anim, cartoon, sets
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 300, 300)
    ctx = cairo.Context(surf)
    for outfit in cartoon.OUTFITS:
        for action in cartoon.ACTIONS:
            ctx.save()
            ctx.translate(150, 280)
            cartoon.figure(ctx, 220, 1.3, outfit, action, None, "coffee", True)
            ctx.restore()
    for e in cartoon.EXPRESSIONS:
        cartoon.face(ctx, 40, 0.5, e, True)
    for p in cartoon.PROPS:
        cartoon.prop(ctx, p, 60, 0.5)
    for name in sets.SETS:
        sets.draw(ctx, name, 300, 300, 200, 0.3)
    v = anim.validate({"type": "story", "setting": "hospital",
                       "characters": [{"who": "doctor", "action": "talk"}, {"who": "alien", "action": "fly"}]})
    assert v["setting"] == "clinic" and v["characters"][1] == {"who": "you", "action": "idle", "expression": "",
                                                              "item": "", "talking": False, "hat": ""}
    xmas = anim.validate({"type": "story", "setting": "christmas dinner",
                          "characters": [{"action": "slump", "hat": "santa"}, {"action": "cheers", "hat": "crown"}]})
    assert xmas["setting"] == "christmas_dinner" and xmas["characters"][0]["hat"] == "santa"
    assert xmas["characters"][1]["hat"] == ""
    anim.still(xmas, (180, 320), 1.0, str(tmp_path / "xmas.png"))
    v = anim.validate({"type": "story", "setting": "kitchen", "characters": [{"action": "sleep"}]})
    assert v["characters"][0]["action"] == "yawn"   # can't sleep without a bed
    for i, sp in enumerate([v, anim.validate({"type": "story", "setting": "bedroom",
                                              "characters": [{"action": "lie", "item": "phone"}], "sign": "2 AM",
                                              "thought": "sugar"})]):
        for size in ((320, 180), (180, 320)):
            anim.still(sp, size, 1.0, str(tmp_path / f"s{i}_{size[0]}.png"))


def test_plan_free_form_question(monkeypatch):
    from autodoc import research, topics

    class FakeLLM:
        offline = False

        def json(self, system, user, max_tokens=3500):
            return {"title": "What Happens If You Skip Breakfast", "articles": ["Breakfast", "Nonexistent xyz", "Breakfast"]}

    monkeypatch.setattr(research, "resolve_title", lambda t: None if "xyz" in t else t)
    line = topics.plan(FakeLLM(), "skip breakfast?")
    assert line == "What Happens If You Skip Breakfast | Breakfast"
    assert topics.plan(FakeLLM(), "A | B") == "A | B"  # already a topic line


def test_host_scenes_and_overlay(tmp_path):
    from autodoc import anim
    host = {"name": "Dr. Bean", "day": 3, "total": 30}
    sp = anim.validate({"type": "host", "text": "DAY 3/30", "subtitle": "x", "action": "dance"})
    assert sp["action"] == "wave" and sp["expression"] == "happy"
    for spec in (sp, anim.validate({"type": "body", "organ": "heart", "label": "x"}),
                 anim.validate({"type": "story", "setting": "kitchen", "characters": [{"who": "you"}]})):
        for size in ((1080, 1920), (1920, 1080)):
            anim.still(dict(spec, _host=host), size, 2.0, str(tmp_path / "f.png"))
    talk = anim.validate({"type": "talk", "expression": "sad", "action": "happy", "item": "coffee"})
    assert talk["expression"] == "worried" and talk["action"] == "talk" and talk["shot"] == "close"
    for size in ((1080, 1920), (1920, 1080)):
        anim.still(dict(talk, _host=host, _env=[0.0, 0.5, 1.0] * 40), size, 1.0, str(tmp_path / "t.png"))
    assert "Dr. Bean" not in anim.visible_text(dict(sp, _host=host))


def test_series_order():
    from autodoc import topics
    cfg = {"series": {"enabled": True, "file": "series/30-days.txt"}}
    eps = topics.series_topics(cfg)
    assert len(eps) == 30
    day, line, nxt = topics.series_next(cfg, {"videos": [{"day": 1, "topic": eps[0], "kind": "short"}]})
    assert day == 2 and line == eps[1] and nxt.startswith("What Happens If You Hold Your Pee")
    assert topics.series_episode(cfg, 30)[1] == ""


def test_llm_waits_when_busy(monkeypatch):
    from autodoc import llm as L
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    client = L.LLM({"llm": {"providers": ["gemini"], "models": {"gemini": "m"}, "busy_retry_waits": [0, 0]}})
    calls = []

    def fake(system, user, max_tokens):
        calls.append(1)
        if len(calls) < 3:
            raise L.LLMError("All LLM providers failed:\ngemini: m: HTTP 503 (overloaded); trying the next model")
        return {"ok": True}
    monkeypatch.setattr(client, "_json_once", fake)
    assert client.json("s", "u") == {"ok": True} and len(calls) == 3


def test_factcheck_keeps_series_framing():
    from autodoc import anim, script as S
    from autodoc.research import Research

    class FakeLLM:
        offline = False

        def json(self, system, user, max_tokens=2500):
            return {"issues": [{"scene": 0, "fixed_narration": "Your spine discs squash during the day."},
                               {"scene": 1, "fixed_narration": "changed"}]}
    sc = S.Script("short", "t", "d", [], "", [
        S.Scene("Day 2 of 30 days of hidden health secrets. You shrink every day.", "",
                visual=anim.validate({"type": "host", "text": "DAY 2/30", "subtitle": "You shrink"})),
        S.Scene("Tomorrow, Day 3: why you can't tickle yourself.", "")])
    out = S.fact_check(FakeLLM(), sc, Research("t", "t", "u", "src"))
    assert out.scenes[0].narration == "Day 2 of 30 days of hidden health secrets. Your spine discs squash during the day."
    assert out.scenes[0].visual["type"] == "host" and out.scenes[0].visual["subtitle"] == ""
    assert out.scenes[1].narration.startswith("Tomorrow")


def test_focus_keeps_relevant_paragraph_from_long_article():
    from autodoc import research
    filler = "\n".join(f"Paragraph {i} about growth charts and nutrition statistics." * 6 for i in range(200))
    text = "Lead paragraph about height.\n" + filler + "\nPeople are taller in the morning than in the evening.\n" + filler
    out = research._focus(text, 3000, "You Are Taller in the Morning Than at Night")
    assert out.startswith("Lead paragraph") and "taller in the morning" in out and len(out) <= 3000


def test_instagram_caption_and_flow(monkeypatch, tmp_path):
    from autodoc import instagram as ig
    cfg = {"instagram": {"hashtags": ["reels", "health"], "call_to_action": "Follow!"}}
    meta = {"title": "What Happens If You Don't Sleep (Day 1/30) #Shorts",
            "description": "Story here. #Shorts\n\nSources:\n• https://x", "tags": ["sleep deprivation", "brain"]}
    cap = ig.caption(meta, cfg)
    assert cap.startswith("What Happens If You Don't Sleep (Day 1/30)\n")
    assert "#shorts" not in cap.lower().split("\n")[0] and "Sources" not in cap
    assert "#sleepdeprivation" in cap and "#reels" in cap and "Follow!" in cap

    calls = []

    def fake(method, url, params=None, data=None, headers=None, timeout=120):
        calls.append(url)
        if url.endswith("/me"):
            return {"user_id": "42", "username": "drbean"}
        if url.endswith("/42/media"):
            assert params["media_type"] == "REELS" and params["upload_type"] == "resumable"
            return {"id": "C1"}
        if "rupload" in url:
            assert headers["file_size"] == "5" and data == b"video"
            return {"success": True}
        if url.endswith("/C1"):
            return {"status_code": "FINISHED"}
        if url.endswith("media_publish"):
            return {"id": "M1"}
        return {"permalink": "https://instagram.com/reel/x"}

    monkeypatch.setenv("IG_ACCESS_TOKEN", "IGt")
    monkeypatch.setattr(ig, "_call", fake)
    v = tmp_path / "short.mp4"
    v.write_bytes(b"video")
    assert ig.post_reel(v, meta, cfg) == {"id": "M1", "permalink": "https://instagram.com/reel/x"}
    assert any("rupload" in c for c in calls)


def test_big_number_revalidation_keeps_integer():
    from autodoc import anim
    once = anim.validate({"type": "big_number", "value": "20", "suffix": "%"})
    assert anim.validate(once)["decimals"] == 0


def test_pov_and_closeup_scenes_render(tmp_path):
    from autodoc import anim
    pov = anim.validate({"type": "pov", "setting": "bedroom", "pose": "phone", "expression": "angry",
                         "text": "pov: it's 3am", "clock": "03:00"})
    assert pov["setting"] == "bedroom_night" and pov["expression"] == "annoyed" and pov["clock"] == "03:00"
    cu = anim.validate({"type": "closeup", "subject": "blind spot"})
    assert cu["subject"] == "eye"
    assert anim.validate({"type": "closeup", "subject": "spaceship"}) is None
    story = anim.validate({"type": "story", "setting": "bedroom_night", "characters": [{"who": "you", "action": "phone"}]})
    for i, sp in enumerate((pov, cu, story, anim.validate({"type": "talk"}))):
        for style in ("cozy", "bright", "daylight", ""):
            anim.still(dict(sp, _style=style, _host={"name": "Dr. Bean", "day": 2, "total": 30}), (216, 384), 1.5,
                       str(tmp_path / f"{i}{style}.png"), seed=i)


def test_footage_search_picks_licensed_transcode(tmp_path, monkeypatch):
    from autodoc.util import load_config
    from autodoc.visuals import ClipFinder

    pages = {"query": {"pages": [
        {"index": 1, "title": "File:Neutrophil chasing bacteria.webm", "videoinfo": [{
            "duration": 28.0, "width": 640, "height": 480, "size": 5_000_000, "url": "https://x/orig.webm",
            "descriptionurl": "https://commons/File:N", "extmetadata": {"LicenseShortName": {"value": "Public domain"}},
            "derivatives": [{"transcodekey": "240p.vp9.webm", "src": "https://x/240"},
                            {"transcodekey": "480p.vp9.webm", "src": "https://x/480"}]}]},
        {"index": 2, "title": "File:Too short.webm", "videoinfo": [{"duration": 1.0, "width": 640}]},
    ]}}

    class R:
        def json(self):
            return pages
    cfg = load_config()
    f = ClipFinder(cfg, tmp_path, (1080, 1920), 30)
    monkeypatch.setattr(f, "_get", lambda *a, **k: R())
    out = f._wikimedia_video("neutrophil")
    assert len(out) == 1 and out[0]["url"] == "https://x/480" and out[0]["license"] == "pd"


def test_footage_config_turns_off_cartoon():
    from autodoc.pipeline import footage_config
    from autodoc.util import load_config
    cfg = footage_config(load_config())
    assert cfg["visuals"]["animation_share"] == 0 and cfg["formats"]["short"]["style"] == "footage"
    assert load_config()["formats"]["short"]["style"] != "footage"   # original untouched


def test_stats_summary_ranks_public_videos():
    from autodoc import stats
    vids = [{"title": f"t{i}", "date": "2026-12-01", "youtube_id": f"id{i}", "privacy": "public",
             "views": i * 100, "likes": i} for i in range(6)]
    vids.append({"title": "private one", "date": "2026-12-01", "youtube_id": "p", "privacy": "private", "views": 9999})
    best, worst = stats.summary({"videos": vids}, n=2)
    assert best[0].startswith("t5") and worst[0].startswith("t0") and not any("private" in b for b in best)
    assert "t5" in stats.report({"videos": vids})


def test_chapters_follow_youtube_rules():
    from autodoc.script import Scene, chapters
    sc = lambda c="": Scene(narration="x", visual_query="", chapter=c)
    scenes = [sc("Start"), sc(), sc("Middle"), sc("Close call"), sc("End")]
    out = chapters(scenes, [0.4, 8, 30, 35, 70])
    assert out.splitlines() == ["0:00 Start", "0:30 Middle", "1:10 End"]   # 35 s is too close to 30 s
    assert chapters(scenes[:3], [0, 8, 30]) == ""                            # fewer than 3 chapters


def test_real_config_and_callout(tmp_path):
    from PIL import Image
    from autodoc.pipeline import real_config
    from autodoc.util import load_config
    from autodoc.visuals import callout
    cfg = real_config(load_config())
    assert cfg["formats"]["short"]["style"] == "real" and cfg["visuals"]["animation_share"] == 0.0
    assert cfg["upload"]["synthetic_media"] is True
    p = tmp_path / "x.jpg"
    Image.new("RGB", (1296, 2304), (20, 20, 20)).save(p)
    callout(p, "eugenol", 1)
    assert Image.open(p).getbbox() is not None
    png = tmp_path / "l.png"
    callout(png, "honey", 2, size=(1080, 1920))
    im = Image.open(png)
    assert im.mode == "RGBA" and im.getchannel("A").getbbox() is not None


# ── the crew (autodoc/crew) ──────────────────────────────────────────────────
class FakeLLM:
    """Answers each prompt by the first key found in it."""
    offline = False

    def __init__(self, **answers):
        self.answers = answers

    def json(self, system, user, max_tokens=0, key=""):
        for key, a in self.answers.items():
            if key.replace("_", " ") in system + user:
                if isinstance(a, Exception):
                    raise a
                return a
        raise RuntimeError("no answer")


def _crew_script():
    return script.from_dict({"kind": "short", "title": "Old title #Shorts", "description": "d", "scenes": [
        {"narration": "Ginger calms your stomach.", "visual_query": "ginger"},
        {"narration": "Here is why it works.", "visual_query": "stomach"}]})


def _crew_research(**kw):
    return research.Research(topic="Ginger | Ginger", title="Ginger", url="https://w/Ginger", text="Ginger text " * 400,
                             sources=["https://w/Ginger"], articles=["Ginger"], **kw)


def test_scouts_survive_a_dead_source(monkeypatch):
    from autodoc import crew
    from autodoc.crew import scouts

    def dead():
        raise RuntimeError("HTTP 503")
    monkeypatch.setattr(scouts, "AGENTS", (("A", dead), ("B", lambda: [scouts._signal("x", "cold  plunge", "9")])))
    rep = crew.Report()
    assert scouts.scan(rep) == [{"source": "x", "text": "cold plunge", "heat": "9"}]
    assert "off duty (HTTP 503)" in rep.markdown()


def test_google_trends_feed(monkeypatch):
    from autodoc.crew import scouts
    xml = (b'<rss xmlns:ht="https://trends.google.com/trending/rss"><channel><item><title>norovirus</title>'
           b"<ht:approx_traffic>50K+</ht:approx_traffic></item></channel></rss>")

    class R:
        content = xml

        def raise_for_status(self):
            pass
    monkeypatch.setattr(scouts.requests, "get", lambda *a, **k: R())
    assert scouts.google_trends(("US", "GB")) == [{"source": "Google Trends US", "text": "norovirus", "heat": "50K+ searches"}]


def test_analysts_pick_the_best_safe_new_idea(monkeypatch):
    from autodoc import crew
    from autodoc.crew import analysts
    cfg = load_config()
    state = {"videos": [{"topic": "Why Ginger Settles an Upset Stomach | Ginger", "date": "2026-01-01"}]}
    names = ["Why Ginger Settles Your Stomach", "Extreme Fasting Challenge", "Why Norovirus Spreads So Fast", "Why Yawns Are Contagious"]
    llm = FakeLLM(idea_strategist={"ideas": [{"title": t, "articles": ["X"], "signal": "s"} for t in names]},
                  watched_to_the_end={"scores": [{"index": i, "score": s} for i, s in enumerate((10, 10, 9, 6))]},
                  medical_editor={"scores": [{"index": 0, "score": 9}, {"index": 1, "score": 2, "veto": "dangerous"},
                                             {"index": 2, "score": 9}, {"index": 3, "score": 9}]})
    monkeypatch.setattr(analysts.scouts, "scan", lambda rep: [{"source": "s", "text": "t", "heat": ""}])
    monkeypatch.setattr(analysts.research, "fetch", lambda t, n: research.Research(t, t.split(" |")[0], "u", "x" * 5000))
    res, text = analysts.trending_topic(cfg, state, crew.Report(), llm)
    assert res.title == names[2] and res.origin == "trend"
    assert "too close to" in text and "dangerous" in text
    # nobody could check safety: no trend video
    llm.answers["medical_editor"] = RuntimeError("busy")
    assert analysts.trending_topic(cfg, state, crew.Report(), llm)[0] is None


def test_similar_topics():
    from autodoc.crew.analysts import similar
    assert similar("Why Ginger Settles Your Stomach", "Why Ginger Settles an Upset Stomach in Minutes | Ginger")
    assert similar("What Food Poisoning Does to Your Gut", "Food Poisoning: The 48-Hour War Inside Your Gut")
    assert not similar("What Happens to Your Heart During the Holidays?", "Heartburn")
    assert not similar("What Happens Inside Your Body When You Get the Flu?", "Inside the Moment, Ep 1: Through the Ice")


def test_helper_llm_accepts_a_bare_list(monkeypatch):
    from autodoc import crew
    from autodoc.llm import LLM
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    h = crew.HelperLLM(load_config())
    monkeypatch.setattr(LLM, "json", lambda *a, **k: [{"index": 0}])
    assert h.json("s", "u", key="scores") == {"scores": [{"index": 0}]}
    assert h.json("s", "u") == {"index": 0}


def test_trend_videos_are_limited_per_week():
    import datetime as dt
    from autodoc.crew import analysts
    today = dt.date.today()
    vids = [{"topic": "a", "origin": "trend", "date": (today - dt.timedelta(days=d)).isoformat()} for d in (0, 3, 9)]
    assert analysts.trend_quota_left({"crew": {"trends": {"max_per_week": 3}}}, {"videos": vids}) == 1


def test_writers_improve_and_stay_in_bounds():
    from autodoc import crew
    from autodoc.crew import writers
    s, res = _crew_script(), _crew_research(day=4, total=30)
    llm = FakeLLM(hook_doctor={"pick": "Can one root switch off nausea?", "answer": "current"},
                  You_package={"title": "The Root That Calms Your Stomach", "thumbnail_text": "IT WORKS",
                               "instagram": "Try it?", "tiktok": "x" * 900},
                  medical_safety_editor={"fixes": [{"where": "scene", "index": 1, "text": "It may help."},
                                                   {"where": "scene", "index": 99, "text": "ignored"}, "junk"]})
    rep = crew.Report()
    writers.before_factcheck(llm, s, res, rep)
    writers.after_factcheck(llm, s, res, rep)
    assert [x.narration for x in s.scenes] == ["Can one root switch off nausea?", "It may help."]
    assert s.title == "The Root That Calms Your Stomach (Day 4/30) #Shorts"
    assert len(s.captions["tiktok"]) == 300 and script.from_dict(s.to_dict()).captions == s.captions


def _clip(path, vf="testsrc2=", af="sine=frequency=300", secs=10):
    from autodoc.util import run
    run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"{vf}s=108x192:r=10", "-f", "lavfi", "-i",
         af, "-t", str(secs), "-af", "volume=2.5", "-c:v", "libx264", "-preset", "ultrafast", "-shortest", str(path)])


def test_inspectors_pass_hold_and_block(tmp_path):
    from autodoc import crew
    from autodoc.crew import inspectors
    cfg, s, res = load_config(), _crew_script(), _crew_research()
    s.factcheck = {"checked": True, "issues": []}
    fmt = {"width": 108, "height": 192, "max_seconds": 58}
    srt = tmp_path / "s.srt"
    srt.write_text("1\n00:00:00,000 --> 00:00:05,000\nGinger calms your stomach.\n\n"
                   "2\n00:00:05,000 --> 00:00:09,500\nHere is why it works.\n")
    good, bad = tmp_path / "good.mp4", tmp_path / "bad.mp4"
    _clip(good)
    _clip(bad, vf="color=c=black:", af="anullsrc")
    meta = {"title": s.title, "description": "https://w/Ginger " + cfg["channel"]["disclaimer"], "srt": str(srt),
            "video": str(good), "seconds": 10.0}
    ok = FakeLLM(last_reviewer={"problems": [{"level": "minor", "what": "slow middle"}], "hook_score": 8})

    def verdict(llm=ok, **kw):
        return inspectors.inspect(llm, {**meta, **kw}, s, res, cfg, fmt, crew.Report())
    q = verdict()
    assert q["verdict"] == "pass", q
    assert verdict(FakeLLM())["verdict"] == "hold"                       # the reviewer was not available
    assert verdict(FakeLLM(last_reviewer={"problems": [{"level": "serious", "what": "wrong"}]}))["verdict"] == "block"
    q = verdict(video=str(bad))
    assert q["verdict"] == "block" and "black" in str(q) and "silent" in str(q)
    assert verdict(description="no sources")["verdict"] == "block"
    s.scenes[1].narration = "Take 500 mg twice."
    assert verdict()["verdict"] == "hold"


def test_publishers_respect_the_verdict(monkeypatch, tmp_path):
    from autodoc import crew, postiz, upload
    from autodoc.crew import publishers
    cfg = load_config()
    video = tmp_path / "short.mp4"
    video.write_bytes(b"v")
    sent = []

    def fake(method, path, **kw):
        sent.append((path, kw.get("json")))
        return {"/integrations": [{"id": "T", "identifier": "tiktok"}, {"id": "I", "identifier": "instagram-standalone"},
                                  {"id": "X", "identifier": "x"}],
                "/upload": {"id": "M", "path": "https://u/v.mp4"}, "/posts": [{"postId": "P"}]}[path]
    monkeypatch.setenv("POSTIZ_API_KEY", "k")
    monkeypatch.delenv("IG_ACCESS_TOKEN", raising=False)
    monkeypatch.setattr(postiz, "_call", fake)
    monkeypatch.setattr(upload, "configured", lambda: True)
    monkeypatch.setattr(upload, "upload", lambda *a, **k: "YT")

    def run(verdict):
        sent.clear()
        meta = {"kind": "short", "title": "T #Shorts", "description": "d", "tags": [], "video": str(video), "thumbnail": "t",
                "srt": "s", "captions": {"tiktok": "Hello?"}, "quality": {"verdict": verdict}}
        assert publishers.publish(meta, cfg, tmp_path, crew.Report()) is False
        return meta
    m = run("pass")
    assert (m["youtube_id"], m["tiktok_post"], m["instagram_post"]) == ("YT", "P", "P")
    assert [p for p, _ in sent] == ["/integrations", "/upload", "/posts", "/posts"]   # one upload, two posts
    body = sent[-1][1]["posts"][0]
    assert body["settings"]["content_posting_method"] == "DIRECT_POST" and body["value"][0]["content"].startswith("Hello?")
    m = run("hold")
    assert m["youtube_id"] == "YT" and "tiktok_post" not in m and not sent
    cfg["upload"]["privacy"] = "public"
    assert "youtube_id" not in run("hold")
    assert "youtube_id" not in run("block")
    assert "Hello?" in (tmp_path / "post_pack.md").read_text()


def test_instagram_unified_login(monkeypatch, tmp_path):
    from autodoc import instagram as ig
    accts, calls = [{"id": "7", "username": "mebodyo"}], []

    def fake(method, url, params=None, data=None, headers=None, timeout=120):
        calls.append(url)
        if url.endswith("/me/assigned_instagram_accounts"):
            return {"data": accts}
        return {"id": "Z", "status_code": "FINISHED", "permalink": "p"}
    monkeypatch.setenv("IG_ACCESS_TOKEN", "EAAx")
    monkeypatch.setattr(ig, "_call", fake)
    v = tmp_path / "short.mp4"
    v.write_bytes(b"video")
    assert ig.post_reel(v, {"title": "T"}, {}) == {"id": "Z", "permalink": "p"}
    assert "https://graph.facebook.com/v26.0/7/media_publish" in calls
    assert not any("graph.instagram.com" in c for c in calls)
    assert ig.check({}) == 1                                            # connected, but posting not allowed
    accts.append({"id": "8", "username": "other"})
    assert ig.check({}) == 1                                            # several accounts: never guess
    assert ig.account("EAAx", {"instagram": {"username": "@Other"}})["id"] == "8"


def test_late_evening_run_keeps_its_day():
    import datetime as dt
    from autodoc.pipeline import _schedule_day
    utc = dt.timezone.utc
    assert _schedule_day(dt.datetime(2026, 12, 23, 23, 47, tzinfo=utc)) == "wed"
    assert _schedule_day(dt.datetime(2026, 12, 24, 0, 20, tzinfo=utc)) == "wed"    # started late
    assert _schedule_day(dt.datetime(2026, 12, 23, 0, 20, tzinfo=utc)) == "tue"    # late Tuesday run: no film
    assert _schedule_day(dt.datetime(2026, 12, 24, 13, 23, tzinfo=utc)) == "thu"


def test_plain_words_editor_keeps_numbers_and_length():
    from autodoc.crew import writers
    s = _crew_script()
    s.scenes[0].narration = "Severe peripheral vasoconstriction starts within 30 seconds of immersion."
    s.scenes[1].narration = "The shock lasts under 5 minutes in most people."
    llm = FakeLLM(everyday_words={"rewrites": [
        {"index": 0, "text": "Within 30 seconds, the blood vessels in your skin squeeze tight."},
        {"index": 1, "text": "The shock lasts under 3 minutes in most people."},      # changed a number
        {"index": 0, "text": "Brr."}, {"index": 9, "text": "ignored"}, "junk"]})
    assert writers.plain(llm, s, _crew_research()) == "1 scene(s) put in simpler words"
    assert s.scenes[0].narration.startswith("Within 30 seconds, the blood vessels")
    assert "5 minutes" in s.scenes[1].narration


class _Api:
    """A Google API client: every call chains, execute() gives the next answer."""
    def __init__(self, *answers):
        self.answers = list(answers)

    def __getattr__(self, _):
        return lambda **kw: self

    def execute(self):
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a


def _posted(views, kind="short", days=3, **kw):
    import datetime as dt
    i = f"v{views}{kind}{days}"
    return {"date": (dt.date.today() - dt.timedelta(days=days)).isoformat(), "topic": i, "title": f"T {i}", "kind": kind,
            "youtube_id": i, "privacy": "public", "views": views, "likes": views // 50, "comments": 0, **kw}


def test_coaches_results_and_watch_time():
    import pytest
    from autodoc.crew import coaches
    state = {"videos": [_posted(4000), _posted(1000), _posted(1000, days=2), _posted(900), _posted(100),
                        _posted(5, days=0), _posted(3, "long"), _posted(9, privacy="private")]}
    rows, note = coaches.results(state)
    assert [(r["views"], r["label"]) for r in rows] == [
        (4000, "breakout"), (1000, "usual"), (1000, "usual"), (900, "usual"), (100, "stalled"), (3, "too few views to judge")]
    assert "1 breakout" in note and rows[0]["likes_per_1000"] == 20
    curve = {"rows": [[0.01, 1.2], [0.1, 0.62], [0.5, 0.4]]}
    coaches.watch_time(rows, _Api({"rows": [[rows[0]["id"], 4000, 31.4, 63.7, 5], [rows[1]["id"], 2, 7, 14, 0]]}, curve))
    assert (rows[0]["watched"], rows[0]["after_hook"], rows[0]["subs"]) == (64, 62, 5) and "watched" not in rows[1]
    with pytest.raises(RuntimeError, match="watch time"):
        coaches.watch_time(rows, _Api(Exception("HttpError 403 insufficient scopes")))


def test_coaches_review_saves_lessons_the_writers_read(monkeypatch):
    from autodoc import stats, upload
    from autodoc.crew import coaches
    boom = lambda: (_ for _ in ()).throw(RuntimeError("no key"))
    monkeypatch.setattr(upload, "analytics_client", boom)
    monkeypatch.setattr(upload, "_client", boom)
    cfg = load_config()
    state = {"videos": [_posted(v) for v in (1400, 1000, 990, 950, 900, 200)]}
    llm = FakeLLM(head_coach={"reasons": ["Views stop near 1,000."], "lessons": ["Open with a body question"] * 5},
                  compare_the_titles={"patterns": ["Body questions win"]})
    text = coaches.review(cfg, state, llm)
    assert "Views stop near 1,000." in text and text.count("off duty") == 2
    assert len(state["lessons"]["items"]) == 3 and not coaches.due(cfg, state)
    assert "Open with a body question" not in script._system(cfg)
    cfg["_lessons"] = state["lessons"]
    assert "Open with a body question" in script._system(cfg)
    few = {"videos": [_posted(900)]}   # too little data: no advice, and none saved
    coaches.review(cfg, few, llm)
    assert "lessons" not in few and coaches.due(cfg, few) and stats.lessons({}) == ""


def test_ready_video_posts_to_both_places_and_never_twice(tmp_path, monkeypatch):
    import json
    from autodoc import upload_ready as UR
    d = tmp_path / "ready" / "x"
    d.mkdir(parents=True)
    (tmp_path / "state").mkdir()
    sp = tmp_path / "state" / "published.json"
    sp.write_text(json.dumps({"videos": [{"kind": "short", "title": "T #Shorts", "date": "2026-12-27"}]}))
    (d / "x.mp4").write_bytes(b"v")
    (d / "short_meta.json").write_text(json.dumps(
        {"kind": "short", "title": "T #Shorts", "description": "d", "tags": [], "video": "x.mp4", "instagram": True}))
    calls = []
    monkeypatch.setattr(UR, "ROOT", tmp_path)
    monkeypatch.setattr(UR, "load_config", lambda: {})
    monkeypatch.setattr(UR.upload, "configured", lambda: True)
    monkeypatch.setattr(UR.upload, "upload", lambda *a: calls.append("yt") or "abc")
    monkeypatch.setattr(UR.instagram, "configured", lambda: True)

    def broken(*a):
        raise RuntimeError("down")
    monkeypatch.setattr(UR.instagram, "post_reel", broken)
    assert UR.main(str(d)) == 1            # YouTube worked and is remembered, Instagram is retried
    monkeypatch.setattr(UR.instagram, "post_reel", lambda *a: calls.append("ig") or {"id": "1", "permalink": "u"})
    assert UR.main(str(d)) == 0 and UR.main(str(d)) == 0
    assert calls == ["yt", "ig"]
    vids = json.loads(sp.read_text())["videos"]
    assert len(vids) == 1 and vids[0]["youtube_id"] == "abc" and vids[0]["instagram_url"] == "u"


def test_rivals_numbers():
    from autodoc import rivals
    assert rivals.seconds("PT1M5S") == 65 and rivals.seconds("P1DT1S") == 86401 and rivals.seconds("") == 0
    vid = lambda views, days=2.0, secs=40, ch="a": {"id": "x", "title": "t", "views": views, "days": days, "secs": secs, "channel_id": ch}
    s = rivals.summary({"name": "A"}, [vid(10), vid(30), vid(20), vid(999, days=45), vid(999, secs=600)])
    assert (s["n"], s["median"], s["per_week"], s["top"][0]["views"]) == (3, 20, 0.7, 30)
    # a new channel is rated over the days it has existed, not the whole month
    assert rivals.summary({}, [vid(1, days=5.0)] * 50)["per_week"] == 70
    assert rivals.summary({}, [vid(1, days=7.0)] * 3)["per_week"] == 3
    hits = rivals.breakouts([vid(5), vid(9, ch="big"), vid(7, secs=400), vid(8)], {"a": 100, "big": 10**6}, 1000)
    assert [h["views"] for h in hits] == [8, 5]


def test_instagram_stats_without_insights_permission(monkeypatch):
    from autodoc import instagram
    monkeypatch.setenv("IG_ACCESS_TOKEN", "IGtest")
    calls = []

    def call(method, url, params=None, **kw):
        calls.append(url)
        if url.endswith("/me"):
            return {"user_id": "1", "username": "me"}
        if url.endswith("/media"):
            return {"data": [{"id": "7", "caption": "Hi | there\nmore", "like_count": 3}, {"id": "8", "like_count": 5}]}
        if url.endswith("/insights"):
            raise RuntimeError("no permission")
        return {"username": "me", "followers_count": 12, "media_count": 2}
    monkeypatch.setattr(instagram, "_call", call)
    text = instagram.stats({})
    assert "12 followers" in text and "Hi / there" in text and "no permission" in text
    assert sum(u.endswith("/insights") for u in calls) == 1


def test_voice_only_narrator_is_never_drawn():
    from autodoc import anim, pipeline, script as S
    from autodoc.research import Research
    from autodoc.util import load_config
    cfg = load_config()
    res = Research("Blister", "Blister", "u", "src")
    res.day, res.total = 4, 30
    host = pipeline.host_info(cfg, res)
    assert host == {"name": "", "hidden": True, "day": 4, "total": 30}
    for spec in ({"type": "talk", "sign": "11 days awake"}, {"type": "host", "text": "Hi"},
                 {"type": "pov", "who": "doctor", "pose": "point"}):
        out = anim.without_host(anim.validate(spec))
        assert out["type"] == "pov" and out["who"] == "you"
    seen = []

    class FakeLLM:
        offline = False

        def json(self, system, user, max_tokens=3500):
            seen.append(system + user)
            return {"title": "T", "scenes": [{"narration": "A blister forms.", "visual": {"type": "closeup", "subject": "blister"}}]}
    out = S.write(FakeLLM(), cfg, res, "short")
    assert out.scenes[0].visual["subject"] == "blister"
    assert "Bean" not in seen[0] and '"type":"talk"' not in seen[0] and "blister" in seen[0]


def test_daylight_closeups_are_bright(tmp_path):
    from autodoc import anim, closeups
    from PIL import Image, ImageStat
    for i, sub in enumerate(closeups.SUBJECTS):
        f = tmp_path / f"{sub}.png"
        anim.still(dict(anim.validate({"type": "closeup", "subject": sub, "sign": "x"}), _style="daylight"), (216, 384), 2.0, str(f), seed=i)
        assert ImageStat.Stat(Image.open(f).convert("L")).mean[0] > 110, sub


def test_draft_tool_prints_the_planned_pictures(monkeypatch):
    from autodoc import anim, channel, crew, research, script as S
    from autodoc.crew import inspectors, writers
    res = research.Research("Blister", "Blister", "u", "src")
    sc = S.Script("short", "T", "d", [], "", [S.Scene("A blister forms.", "", visual=anim.validate({"type": "closeup", "subject": "blister"}))])
    monkeypatch.setattr(channel, "_llm", lambda cfg: None)
    monkeypatch.setattr(crew, "HelperLLM", lambda cfg: None)
    monkeypatch.setattr(channel.topics, "pick", lambda *a, **k: res)
    monkeypatch.setattr(S, "write", lambda *a, **k: sc)
    monkeypatch.setattr(S, "fact_check", lambda llm, s, r: s)
    monkeypatch.setattr(writers, "before_factcheck", lambda *a: None)
    monkeypatch.setattr(writers, "after_factcheck", lambda *a: None)
    monkeypatch.setattr(inspectors, "content", lambda *a: ([], [], []))
    from autodoc.util import load_config
    out = channel.draft(load_config())
    assert "SCENE {" in out and '"subject": "blister"' in out


def test_3d_specs_cover_every_subject_and_word():
    import re as _re
    from pathlib import Path
    from autodoc import anim, body3d as B
    js = (Path(B.WEB) / "scene.js").read_text()
    sp = anim.validate({"type": "3d", "subject": "Kidney", "action": "dance", "item": "water", "sign": "x" * 90})
    assert (sp["subject"], sp["action"], sp["item"], len(sp["sign"])) == ("kidneys", "still", "water", 44)
    assert anim.validate({"type": "3d", "subject": "spaceship"}) is None
    for table, ok in ((B.WORDS, B.SUBJECTS), (B.ITEM_WORDS, B.ITEMS), (B.ACTION_WORDS, B.ACTIONS)):
        assert {k for k, _ in table} <= set(ok)
    assert set(B.ALIASES.values()) <= set(B.SUBJECTS)
    for name in B.SUBJECTS + B.ITEMS:   # everything the writer may ask for exists in the drawing code
        assert _re.search(rf"\b{name}\b", js), name
    assert B.from_words("Your bladder fills up with urine.")["subject"] == "bladder"
    assert B.from_words("It just waits.", "What Your Body Is Building Under a Blister")["subject"] == "blister"
    for s in B.SUBJECTS:   # the backup look can draw every one of them
        flat = anim.flat(dict(B.spec({"subject": s, "sign": "x"}), _host={"day": 1}))
        assert flat["type"] in ("closeup", "body", "pov") and flat["_host"]
    assert "fibres" not in anim.visible_text(B.spec({"subject": "fibres", "sign": "3 days"}))


def test_question_first_answer_last():
    from autodoc import script as S
    from autodoc.research import Research
    res = Research("nail", "Why an Ingrown Toenail Hurts So Much", "u", "t")
    assert S.topic_question("What Happens If You Swallow Chewing Gum") == "What happens if you swallow chewing gum?"
    assert S.topic_question("Does Drinking Water Before Bed Really Prevent a Hangover?").endswith("hangover?")
    assert S.topic_question("Why an Ingrown Toenail Hurts So Much") == "Ever wondered why an ingrown toenail hurts so much?"
    assert S.topic_question("The Coffee Nap: Drink Coffee, Then Sleep 20 Minutes") == "What is the truth about the coffee nap?"
    mk = lambda *n: S.Script("short", "T", "d", [], "", [S.Scene(x, "") for x in n])  # noqa: E731
    s = mk("Your nail is a knife.", "It digs in.", "Germs follow.", "The skin swells around it. Would you dare to look?")
    assert S.question_first_answer_last(s, res)
    assert s.scenes[0].narration.startswith("Ever wondered") and s.scenes[-1].narration == "The skin swells around it."
    good = mk("Why does a toenail hurt?", "a", "b", "Because it cuts into live skin.")
    assert S.question_first_answer_last(good, res) == [] and S.opening_question(good.scenes[0].narration)
    gone = mk("Why does a toenail hurt?", "a", "b", "It cuts live skin.", "So, ready?")
    S.question_first_answer_last(gone, res)
    assert gone.scenes[-1].narration == "It cuts live skin."


def test_3d_failure_falls_back_to_the_cartoon(tmp_path, monkeypatch):
    from autodoc import body3d as B
    monkeypatch.setattr(B, "assets", lambda: (_ for _ in ()).throw(OSError("offline")))
    with pytest.raises(B.Unavailable):
        B.render([({"type": "3d"}, str(tmp_path / "a.mp4"), 1.0, (108, 192), 10, 0)])


def test_3d_scene_renders(tmp_path):
    from PIL import Image, ImageStat
    from autodoc import body3d as B
    try:
        B.assets()
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"no 3D files here: {e}")
    out = tmp_path / "a.png"
    try:
        B.still(dict(B.spec({"subject": "heart", "sign": "80 beats"}), _role="question", _question="Why?"), (270, 480), 1.0, str(out))
    finally:
        B.close()
    st = ImageStat.Stat(Image.open(out).convert("RGB"))
    assert min(st.mean) > 60 and max(st.stddev) > 20   # bright, and not an empty picture


def test_optimizer_scores_and_improves(tmp_path):
    from PIL import Image
    from autodoc.crew import optimizer as O
    from autodoc.research import Research
    weak, strong = "The Science of Toenails: An Overview", "What Happens If You Never Cut Your Toenails?"
    assert O.title_score(strong)[0] >= 90 > O.title_score(weak)[0] + 30
    assert O.best_title(weak, [strong, "short", 7]) == strong and O.best_title(strong, [weak]) == strong
    foods = "Which Foods Does Your Brain Love Most?"
    assert O.best_title(foods, ["What Happens To Your Brain When You Eat Olive Oil?"]) == foods
    organ = "Which Food Helps Which Organ the Most?"
    assert O.best_title(organ, ["What Food Helps Your Heart The Most?"]) == organ
    assert O.best_title("What One Night as Santa Would Do", ["What Happens to Your Brain After 31 Hours Awake?"]) == "What One Night as Santa Would Do"
    dark = tmp_path / "d.png"
    Image.new("RGB", (320, 180), (12, 12, 14)).save(dark)
    s, tips = O.thumbnail_score(dark, "TOO MANY WORDS ON THIS PICTURE")
    assert s < 30 and "too dark" in tips
    assert O.clean_tags(["#Toe Nail", "toe nail", "x" * 60, "nail care"]) == ["toe nail", "nail care"]
    sc = script.Script("short", weak + " #Shorts", "Old.", ["nail"], "T", [script.Scene("Why?", ""), script.Scene("Because.", "")])
    llm = FakeLLM(You_optimize={"titles": [strong], "tags": [f"toenail fact {i}" for i in range(12)],
                                "first_line": "What happens to your toenails when you never cut them, explained in 3D."})
    note = O.words(llm, sc, Research("n", "Nails", "u", "t"))
    assert sc.title == strong + " #Shorts" and len(sc.tags) == 13 and sc.description.endswith("Old.") and "→" in note


def test_optimizer_saves_only_the_approved_title():
    from autodoc.crew import optimizer as O
    sent = []

    class YT:
        def videos(self): return self
        def list(self, **k): return self
        def update(self, **k): sent.append(k["body"]); return self
        def execute(self): return {"items": [{"snippet": {"title": "Old", "description": "D", "tags": ["a"], "categoryId": "27", "thumbnails": {}}}]}
    out = O.save_titles(YT(), "abcdefghijk=What Happens If You Never Sleep? ;; broken")
    assert sent == [{"id": "abcdefghijk", "snippet": {"title": "What Happens If You Never Sleep?", "description": "D", "tags": ["a"], "categoryId": "27"}}]
    assert "skipped" in out


def test_broken_json_goes_to_the_next_model_without_waiting(monkeypatch):
    from autodoc import llm as L
    cfg = {"llm": {"providers": ["gemini"], "models": {"gemini": ["a", "b"]}, "busy_retry_waits": [999]}}
    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(L.time, "sleep", lambda s: (_ for _ in ()).throw(AssertionError("waited")))
    asked = []

    def reply(self, provider, url, model, *a):
        asked.append(model)
        return '{"options": [="broken' if model == "a" else '{"ok": 1}'
    monkeypatch.setattr(L.LLM, "_call_url", reply)
    assert L.LLM(cfg).json("s", "u") == {"ok": 1} and asked == ["a", "b"]


def _joke_script():
    from autodoc import script as S
    return S.Script("short", "Seawater", "d", [], "", [S.Scene(x, "") for x in (
        "What happens if you drink seawater?", "Seawater is about 3.5% salt.", "Your kidneys try to flush the salt out.",
        "It can cause seizures and dangerous heartbeats.", "It dries you out.")])


def test_jokes_keep_facts_and_stay_off_serious_lines():
    from autodoc.crew import writers

    class LLM:
        def json(self, system, user, max_tokens=6000):   # the head writer's model takes no "key"
            return {"rewrites": [
                {"index": 0, "text": "What happens if you drink the big soup?", "sound": "laugh"},
                {"index": 1, "text": "Seawater is about 3.5% salt. That's not a drink, that's soup! [laugh]", "sound": "laugh"},
                {"index": 2, "text": "Your 2 kidneys try to flush the salt out. Rude!", "sound": "sigh"},
                {"index": 3, "text": "It can cause seizures. Ha!", "sound": "laugh"}]}
    s = _joke_script()
    before = [x.narration for x in s.scenes]
    assert writers.jokes(LLM(), s, None).startswith("1 joke(s), 1 laugh")
    assert s.scenes[1].narration == "Seawater is about 3.5% salt. That's not a drink, that's soup!" and s.scenes[1].sound == "laugh"
    assert [x.narration for i, x in enumerate(s.scenes) if i != 1] == [x for i, x in enumerate(before) if i != 1]
    s = _joke_script()
    assert writers.jokes(LLM(), s, None, budget=s.words) == "no jokes fit this one"   # never so long that a scene is cut


def test_a_corrected_line_loses_its_laugh():
    from types import SimpleNamespace
    from autodoc import script as S
    s = _joke_script()
    s.scenes[1].sound = "laugh"
    llm = SimpleNamespace(offline=False, json=lambda *a, **k: {"issues": [{"scene": 1, "fixed_narration": "Seawater is salty."}]})
    S.fact_check(llm, s, SimpleNamespace(text="x"))
    assert (s.scenes[1].narration, s.scenes[1].sound) == ("Seawater is salty.", "")
    s.scenes[2].sound = "sigh"
    assert S.from_dict(s.to_dict()).scenes[2].sound == "sigh"


def test_lively_voice_falls_back_and_hears_missing_words(monkeypatch, tmp_path):
    from autodoc import tts
    from autodoc.voice import worker
    assert worker.tagged("Rude!", "laugh") == "Rude! [laugh]" and worker.tagged("Oh no.", "sigh") == "[sigh] Oh no."
    assert worker.heard_share("Seawater is about three and a half percent salt.", "Sea water is about 3.5% salt.") == 1
    assert worker.heard_share("Your kidneys jump up and shout, we got this!", "We got this.") < 0.75
    monkeypatch.setenv("AUTODOC_VOICE_PY", str(tmp_path / "missing"))
    tts._WORKER.clear()
    got = {}
    monkeypatch.setitem(tts.ENGINES, "kokoro", lambda t, out, cfg: got.update(text=t, sound=cfg["_sound"]))
    monkeypatch.setattr(tts, "duration", lambda p: 1.0)
    nar = tts.Narrator({"tts": {"engine": "chatterbox", "fallback": ["kokoro", "edge"]}})
    nar.say("Rude!", tmp_path / "a.wav", "laugh")
    assert nar.used == "kokoro" and got == {"text": "Rude!", "sound": "laugh"}


def test_nothing_is_posted_without_the_code_of_that_exact_version(monkeypatch, tmp_path):
    import json
    from autodoc import approval, instagram, missed_reel, upload
    cfg = load_config()
    assert cfg["approval"]["required"] is True
    d = tmp_path / "videos-1" / "x"
    d.mkdir(parents=True)
    (d / "short.mp4").write_bytes(b"video")
    meta = {"kind": "short", "title": "T #Shorts", "description": "D", "tags": ["a"], "video": "/other/machine/short.mp4",
            "quality": {"verdict": "hold"}}
    (d / "short_meta.json").write_text(json.dumps(meta))
    monkeypatch.setattr(approval, "STATE", tmp_path / "state.json")
    approval.STATE.write_text(json.dumps({"videos": [{"kind": "short", "title": "T #Shorts", "youtube_id": None}]}))
    sent = []
    monkeypatch.setattr(upload, "upload", lambda v, *a: sent.append(("yt", v.name)) or "ID")
    monkeypatch.setattr(missed_reel, "find_posted", lambda *a: "")
    monkeypatch.setattr(instagram, "post_reel", lambda v, *a: sent.append(("ig", v.name)) or {"id": "1", "permalink": "L"})
    good, both = approval.code(d, meta, cfg), ["youtube", "instagram"]
    (d / "short.mp4").write_bytes(b"changed after the yes")
    assert approval.post(str(tmp_path / "videos-1"), good, both, cfg) == 1 and sent == []
    (d / "short.mp4").write_bytes(b"video")
    assert approval.code(d, {**meta, "title": "Other"}, cfg) != good
    assert approval.post(str(tmp_path / "videos-1"), good, both, cfg) == 0
    assert approval.post(str(tmp_path / "videos-1"), good, both, cfg) == 0   # a second press posts nothing more
    assert sent == [("yt", "short.mp4"), ("ig", "short.mp4")]
    v = json.loads(approval.STATE.read_text())["videos"]
    assert len(v) == 1 and v[0]["youtube_id"] == "ID" and v[0]["instagram_url"] == "L"


def test_json_with_a_missing_opening_quote_is_repaired():
    from autodoc.llm import parse_json
    bad = '{\n  "options": [\n    Why does it growl when hungry?",\n    "What is that noise?"\n  ],\n  "pick": "current"\n}'
    assert parse_json(bad) == {"options": ["Why does it growl when hungry?", "What is that noise?"], "pick": "current"}
    assert parse_json(bad.replace('hungry?"', "hungry?"))["options"][0] == "Why does it growl when hungry?"


def test_3d_captions_stay_off_the_app_buttons(tmp_path):
    from autodoc import captions
    captions.write_ass([(0, 1, "dangerous heartbeats")], tmp_path / "a.ass", (1080, 1920), True, "3d")
    style = next(x for x in (tmp_path / "a.ass").read_text().splitlines() if x.startswith("Style:")).split(",")
    assert 1080 - int(style[20]) <= 895 and int(style[21]) >= 480
