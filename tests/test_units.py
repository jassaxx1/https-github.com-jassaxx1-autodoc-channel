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
    assert research.parse_topic("Tunguska event") == ("Tunguska event", ["Tunguska event"])


def test_health_backlog_is_well_formed():
    from autodoc import topics
    lines = topics.backlog()
    assert len(lines) >= 30
    for ln in lines:
        title, arts = research.parse_topic(ln)
        assert title and 1 <= len(arts) <= 5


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
    assert v["type"] == "person" and v["action"] == "tired"
    assert pipeline.auto_visual("Your heart pumps faster.", 1, "T")["type"] == "scene"
    assert pipeline.auto_visual("Nothing matches here.", 2, "T")["type"] == "person"
