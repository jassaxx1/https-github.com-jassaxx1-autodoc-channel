import wave
from pathlib import Path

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

    monkeypatch.setenv("IG_ACCESS_TOKEN", "t")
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
    assert anim.validate({"type": "closeup", "subject": "toenail"}) is None
    story = anim.validate({"type": "story", "setting": "bedroom_night", "characters": [{"who": "you", "action": "phone"}]})
    for i, sp in enumerate((pov, cu, story, anim.validate({"type": "talk"}))):
        for style in ("cozy", "bright", ""):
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
