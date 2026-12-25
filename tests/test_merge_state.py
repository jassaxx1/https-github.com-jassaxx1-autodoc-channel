from autodoc.merge_state import merge


def test_a_title_edited_on_youtube_does_not_make_a_second_entry():
    main = {"videos": [{"youtube_id": "a", "kind": "short", "title": "Old", "date": "2026-12-24"}]}
    mine = {"videos": [{"youtube_id": "a", "kind": "short", "title": "New", "date": "2026-12-24", "views": 5,
                        "stats_at": "2026-12-25"}]}
    assert merge(mine, main)["videos"] == mine["videos"]


def test_doubled_entries_are_joined_and_nothing_is_lost():
    main = {"videos": [{"youtube_id": "a", "title": "Old", "instagram_url": "ig"},
                       {"youtube_id": "a", "title": "New", "views": 5, "stats_at": "2026-12-25"},
                       {"title": "No id", "date": "d", "kind": "long"}], "other": 1}
    out = merge({"videos": [{"youtube_id": "b", "title": "Mine"}]}, main)
    assert [v["title"] for v in out["videos"]] == ["New", "No id", "Mine"]
    assert out["videos"][0]["instagram_url"] == "ig" and out["other"] == 1


def test_newest_lessons_win():
    old, new = {"lessons": {"date": "2026-12-18"}}, {"lessons": {"date": "2026-12-25"}}
    assert merge(new, old)["lessons"] == merge(old, new)["lessons"] == new["lessons"]
    assert merge(new, {})["lessons"] == new["lessons"]
