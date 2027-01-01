import importlib.util
import json
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).parents[1] / "plugins" / "credit-saver"
sys.path.insert(0, str(PLUGIN / "hooks"))
spec = importlib.util.spec_from_file_location("detect", PLUGIN / "hooks" / "detect.py")
detect = importlib.util.module_from_spec(spec)
spec.loader.exec_module(detect)
LONG_PROMPT = "Please write the full script for tomorrow's video and check every fact in it."


@pytest.fixture
def chat(tmp_path, monkeypatch):
    monkeypatch.setattr(sys.modules["guard"].tempfile, "gettempdir", lambda: str(tmp_path))
    log = tmp_path / "t.jsonl"

    def send(prompt=LONG_PROMPT, model="claude-sonnet-5-6", size=1000, now=0, cfg=None):
        turn = {"type": "assistant", "message": {"model": model, "usage": {"input_tokens": 2, "cache_read_input_tokens": size}}}
        log.write_text(json.dumps(turn) + "\n" + json.dumps({"type": "user"}) + "\n")
        out = detect.decide({"hook_event_name": "UserPromptSubmit", "session_id": "s", "prompt": prompt,
                             "transcript_path": str(log)}, cfg or settings(), now)
        return out["hookSpecificOutput"]["additionalContext"] if out else ""
    return send


def settings():
    return json.loads((PLUGIN / "settings.json").read_text())


def test_ordinary_chat_gets_no_tips(chat):
    assert chat() == ""


def test_first_message_without_a_transcript_is_fine():
    assert detect.last_turn("/nowhere") == ("", 0) == detect.last_turn(None)


def test_big_model_tip_comes_once(chat):
    assert "Sonnet" in chat(model="claude-opus-5-6")
    assert chat(model="claude-opus-5-6") == ""


def test_long_chat_tip_repeats_only_after_more_growth(chat):
    assert "260,000" in chat(size=260_000)
    assert chat(size=300_000) == ""
    assert "start a new chat" in chat(size=420_000)


def test_short_messages_tip(chat):
    assert [chat("Done", now=i * 60) for i in range(4)] == [""] * 4
    assert "one message" in chat("Hows it?", now=300)
    assert chat("ok", now=310) == ""


def test_short_messages_spread_out_are_fine(chat):
    assert not any(chat("Done", now=i * 600) for i in range(8))


def test_automatic_messages_are_ignored(chat):
    assert chat("[SYSTEM NOTIFICATION - NOT USER INPUT]", model="claude-opus-5-6", size=900_000) == ""


def test_a_detector_can_be_turned_off(chat):
    cfg = settings()
    for c in cfg.values():
        c["on"] = False
    assert chat("ok", model="claude-opus-5-6", size=900_000, cfg=cfg) == ""


@pytest.mark.parametrize("cron,runs", [
    ("40 11,14,17,20,23 * * *", 5), ("CRON_TZ=America/Halifax 38 7,15 * * *", 2), ("10 12 * * *", 1), ("0 * * * *", 24),
    ("0 */4 * * *", 6), ("*/30 9-17 * * 1-5", 18), ("", 0), ("rubbish x", 0),
])
def test_runs_a_day(cron, runs):
    assert detect.runs_a_day(cron) == runs


def test_busy_schedule_asks_and_quiet_one_does_not():
    def ask(args):
        return detect.decide({"hook_event_name": "PreToolUse", "tool_input": args}, settings())
    assert ask({"cron_expression": "0 * * * *"})["hookSpecificOutput"]["permissionDecision"] == "ask"
    assert ask({"cron_expression": "10 12 * * *"}) is None
    assert ask({"run_once_at": "2027-01-04T01:15:00Z"}) is None
    assert ask({"enabled": False, "cron_expression": "0 * * * *"}) is None
