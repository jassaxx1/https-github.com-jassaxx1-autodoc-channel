import json

import pytest

from autodoc import instagram, missed_reel


@pytest.fixture
def run(tmp_path, monkeypatch):
    out = tmp_path / "run" / "videos-1" / "day-3"
    out.mkdir(parents=True)
    (out / "short.mp4").write_bytes(b"video")
    (out / "short_meta.json").write_text(json.dumps({
        "kind": "short", "youtube_id": "abc", "title": "Hold It? (Day 3/30) #Shorts", "video": "/home/runner/x/short.mp4"}))
    state = tmp_path / "published.json"
    state.write_text(json.dumps({"videos": [{"kind": "short", "youtube_id": "abc", "quality": "pass"}]}))
    monkeypatch.setattr(missed_reel, "STATE", state)
    monkeypatch.setenv("IG_ACCESS_TOKEN", "IGtest")
    monkeypatch.setattr(instagram, "account", lambda *a: {"user_id": "1"})
    posted, captions = [], []
    monkeypatch.setattr(instagram, "_call", lambda *a, **k: {
        "data": [{"caption": c, "permalink": "https://ig/old"} for c in captions]})
    monkeypatch.setattr(instagram, "post_reel", lambda video, meta, cfg: posted.append(video) or {
        "id": "9", "permalink": "https://ig/new"})
    return tmp_path / "run", state, out, posted, captions


def _entry(state):
    return json.loads(state.read_text())["videos"][0]


def test_posts_once_and_records_the_link(run):
    folder, state, out, posted, _ = run
    assert missed_reel.main(str(folder)) == 0
    assert posted == [out / "short.mp4"] and _entry(state)["instagram_url"] == "https://ig/new"
    assert missed_reel.main(str(folder)) == 0 and len(posted) == 1


def test_skips_a_short_already_on_instagram(run):
    folder, state, _, posted, captions = run
    captions.append("Hold It? (Day 3/30)\n\nThe story")
    assert missed_reel.main(str(folder)) == 0
    assert posted == [] and _entry(state)["instagram_url"] == "https://ig/old"


def test_refuses_a_short_that_did_not_pass_the_quality_check(run):
    folder, state, _, posted, _ = run
    state.write_text(json.dumps({"videos": [{"kind": "short", "youtube_id": "abc", "quality": "review"}]}))
    assert missed_reel.main(str(folder)) == 1 and posted == []
