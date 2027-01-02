import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

PLUGIN = Path(__file__).parents[1] / "plugins" / "credit-saver"
spec = importlib.util.spec_from_file_location("guard", PLUGIN / "hooks" / "guard.py")
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

HF = "mcp__Higgsfield__"


@pytest.fixture(autouse=True)
def tmp_state(tmp_path, monkeypatch):
    monkeypatch.setattr(guard.tempfile, "gettempdir", lambda: str(tmp_path))


def call(tool, args=None, event="PreToolUse", session="s1"):
    return guard.decide({"hook_event_name": event, "session_id": session, "tool_name": tool, "tool_input": args or {}})


def tier(tool, args=None):
    found = guard.classify(tool, args or {})
    return found and found[3]


@pytest.mark.parametrize("tool,args", [
    (HF + "balance", {}), (HF + "estimate_video_cost", {"params": {"model": "auto"}}), (HF + "show_generations", {}),
    ("mcp__vidIQ__vidiq_balance", {}), ("mcp__vidIQ__vidiq_generate_video", {"prompt": "x", "quoteOnly": True}),
    ("mcp__Elevenlabs_MCP__creative_generate_video", {"estimate_only": True}),
    ("mcp__memory__memory_list", {}), ("Bash", {"command": "ffmpeg -i a.mp4 b.mp4"}),
    ("Bash", {"command": "curl https://queue.fal.run/fal-ai/x/requests/123/status"}),
])
def test_free_calls_are_left_alone(tool, args):
    assert call(tool, args) is None


@pytest.mark.parametrize("tool,args,want", [
    (HF + "generate_video", {"params": {"model": "seedance_2_0_mini"}}, "cheap"),
    (HF + "generate_video", {"params": '{"model": "seedance_2_0_mini"}'}, "cheap"),
    (HF + "generate_video", {"params": {"model": "auto"}}, "premium"),
    (HF + "generate_video", {"params": {"prompt": "x"}}, "premium"),
    (HF + "generate_video", {"params": {"ref": "quote:abc"}}, "premium"),
    (HF + "generate_video", {"params": {"model": "happy_wan", "resolution": "1080p"}}, "premium"),
    (HF + "generate_video_batch", {"items": [{"model": "seedance_2_0_mini"}, {"model": "auto"}]}, "premium"),
    (HF + "generate_image_batch", {"items": [{"model": "auto"}] * 11}, "premium"),
    (HF + "generate_image", {"params": {"model": "auto"}}, "cheap"),
    (HF + "gpu_rent", {}, "premium"),
    ("mcp__Elevenlabs_MCP__creative_generate_speech", {}, "cheap"),
    ("mcp__vidIQ__vidiq_generate_video", {"prompt": "x"}, "cheap"),
    ("mcp__vidIQ__vidiq_generate_video", {"prompt": "x", "model": "veo-3.1"}, "premium"),
    ("mcp__vidIQ__vidiq_generate_video", {"planId": "p1"}, "premium"),
    ("mcp__Elevenlabs_MCP__creative_run_flow_nodes", {}, "premium"),
    ("mcp__OpenArt__openart_generate_image", {}, "cheap"),
    ("Bash", {"command": "curl -X POST https://queue.fal.run/fal-ai/x -d '{}'"}, "premium"),
])
def test_tiers(tool, args, want):
    assert tier(tool, args) == want


def test_cheap_sent_back_once_then_asks_then_one_yes_covers_a_few():
    tool, args = HF + "generate_image", {"params": {"model": "auto"}}
    assert call(tool, args)[0] == "deny"
    assert call(tool, args)[0] == "ask"
    assert call(tool, args)[0] == "ask"          # refused: it never ran, so nothing is covered
    call(tool, args, "PostToolUse")              # approved and ran
    assert [call(tool, args) for _ in range(guard.CHEAP_PASSES)] == [None] * guard.CHEAP_PASSES
    assert call(tool, args)[0] == "ask"


def test_covered_calls_do_not_renew_the_pass():
    tool, args = HF + "generate_image", {"params": {"model": "auto"}}
    call(tool, args), call(tool, args), call(tool, args, "PostToolUse")
    for _ in range(guard.CHEAP_PASSES):
        assert call(tool, args) is None
        call(tool, args, "PostToolUse")
    assert call(tool, args)[0] == "ask"


def test_premium_always_asks_even_after_a_yes():
    tool, args = HF + "generate_video", {"params": {"model": "auto"}}
    assert call(tool, args)[0] == "deny"
    for _ in range(3):
        assert call(tool, args)[0] == "ask"
        call(tool, args, "PostToolUse")


def test_plugin_files_are_valid():
    hooks = json.loads((PLUGIN / "hooks" / "hooks.json").read_text())["hooks"]
    assert set(hooks) == {"SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse"}
    assert json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text())["name"] == "credit-saver"


def test_a_broken_guard_asks_instead_of_letting_it_through():
    out = subprocess.run([sys.executable, PLUGIN / "hooks" / "guard.py"], input="not json", capture_output=True, text=True)
    assert json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"] == "ask"
