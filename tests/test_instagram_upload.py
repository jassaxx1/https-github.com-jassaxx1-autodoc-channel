"""Reels: what happens when Meta's upload server gives up on a good file."""
from contextlib import nullcontext

import pytest

from autodoc import instagram, public_file

FAIL = RuntimeError('Instagram API 400: {"debug_info":{"type":"ProcessingFailedError"}}')


@pytest.fixture
def api(monkeypatch, tmp_path):
    video = tmp_path / "v.mp4"
    video.write_bytes(b"x")
    state = {"calls": [], "upload": None, "status": {}, "video": video}

    def call(method, url, params=None, data=None, headers=None, timeout=120):
        params = params or {}
        state["calls"].append((url, params))
        if "rupload" in url:
            if state["upload"]:
                raise state["upload"]
            return {}
        if url.endswith("/media_publish"):
            return {"id": "m1"}
        if url.endswith("/media"):
            return {"id": "fetched" if "video_url" in params else "uploaded"}
        if "status_code" in params.get("fields", ""):
            return {"status_code": state["status"].get(url.rsplit("/", 1)[1], "FINISHED")}
        return {"permalink": "https://ig/m1"}

    monkeypatch.setattr(instagram, "_call", call)
    monkeypatch.setattr(instagram, "account", lambda *a: {"id": "7", "username": "me"})
    monkeypatch.setattr(instagram.time, "sleep", lambda s: None)
    monkeypatch.setenv("IG_ACCESS_TOKEN", "tok")
    monkeypatch.setattr(public_file, "available", lambda: True)
    monkeypatch.setattr(public_file, "shared", lambda p: nullcontext("https://x/v.mp4"))
    return state


def published(state):
    return [p["creation_id"] for u, p in state["calls"] if u.endswith("/media_publish")]


def test_normal_upload(api):
    assert instagram.post_reel(api["video"], {}, {})["permalink"] == "https://ig/m1"
    assert published(api) == ["uploaded"]


def test_container_that_still_finishes_is_used(api):
    api["upload"] = FAIL
    instagram.post_reel(api["video"], {}, {})
    assert published(api) == ["uploaded"]


def test_falls_back_to_public_address_once(api):
    api["upload"], api["status"] = FAIL, {"uploaded": "ERROR"}
    instagram.post_reel(api["video"], {}, {})
    assert published(api) == ["fetched"]


def test_no_public_address_fails_without_publishing(api, monkeypatch):
    monkeypatch.setattr(public_file, "available", lambda: False)
    api["upload"], api["status"] = FAIL, {"uploaded": "ERROR"}
    with pytest.raises(RuntimeError, match="could not process"):
        instagram.post_reel(api["video"], {}, {})
    assert published(api) == []


def test_other_upload_errors_are_not_retried(api):
    api["upload"] = RuntimeError("Instagram API 401: bad token")
    with pytest.raises(RuntimeError, match="401"):
        instagram.post_reel(api["video"], {}, {})
    assert published(api) == []


@pytest.mark.parametrize("breaks", [False, True])
def test_temporary_file_is_always_removed(monkeypatch, tmp_path, breaks):
    calls = []

    def fake(method, url, data=None, kind=""):
        calls.append((method, url))
        return {"id": 5, "upload_url": "https://up/assets{?name}", "browser_download_url": "https://dl/reel.mp4"}

    monkeypatch.setattr(public_file, "_api", fake)
    monkeypatch.setattr(public_file, "_direct", lambda u: u)
    monkeypatch.setenv("GITHUB_REPOSITORY", "me/repo")
    video = tmp_path / "v.mp4"
    video.write_bytes(b"x")
    try:
        with public_file.shared(video) as url:
            assert url == "https://dl/reel.mp4"
            if breaks:
                raise ValueError
    except ValueError:
        pass
    deleted = [u for m, u in calls if m == "DELETE"]
    assert len(deleted) == 2 and deleted[0].endswith("/releases/5") and "/git/refs/tags/reel-upload-" in deleted[1]
