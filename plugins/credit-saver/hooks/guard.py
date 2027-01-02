#!/usr/bin/env python3
"""Credit guard: free first, then cheap, then premium.

PreToolUse: the first paid call of each kind in a session is sent back once with the free
options. After that a paid call asks the user. One yes to a cheap call covers the next
few cheap calls of the same tool (PostToolUse records it); premium calls always ask.
"""
import json
import os
import re
import sys
import tempfile
from pathlib import Path

CHEAP_PASSES = 9        # cheap calls of one tool that follow one yes
BIG_BATCH = 10          # more items than this in one call counts as premium
CHEAP_VIDEO = {"seedance_2_0_mini", "happy_wan", "minimax-h3"}
HIGH_RES = {"1080p", "2k", "4k", "8k"}

# Tools that spend credits, by platform (found in the server part of the tool name).
PAID = {
    "higgsfield": r"generate_(image|video|audio|3d)(_batch)?|ads_studio_generate|ai_influencer_generate|"
                  r"build_ai_influencer|apps_invoke|canvas_run|create_voice\w*|execute_preset|gpu_generate|"
                  r"gpu_job_start|gpu_rent|gpu_rental_generate|moodboard_train|motion_control|outpaint_image|"
                  r"reframe|remove_background|scene_builder_3d_generate_\w+|separate_stems|upscale_\w+|"
                  r"video_analysis_create|virality_predictor|voice_change|soul_train_wizard",
    "eleven": r"creative_(generate_\w+|edit_image|transcribe_audio|design_voice|run_app|run_flow_nodes)|"
              r"agents_(outbound_call|submit_batch_call|retry_batch_call|run_tests|run_attached_tests)",
    "vidiq": r"vidiq_(generate_\w+|\w+_generate|motion_graphics|media_upscale|video_lip_sync|video_motion_control|"
             r"audio_separate_stems|refine_thumbnail|script_film_start|edit_media|compose|keyword_research|outliers|"
             r"instagram_tiktok_outlier_search|instagram_my_post_analytics|get_videos_by_ids|update_video_thumbnail)",
    "openart": r"openart_(generate_\w+|run_(audio|video)_tool)",
    "descript": r"prompt_project_agent|create_social_clips|transcribe_audio_video",
    "hyperframes": r"compose|render_video|video_edits_render",
    "base44": r"create_base44_app|edit_base44_app",
}
ALWAYS_PREMIUM = re.compile(r"gpu_\w+|apps_invoke|execute_preset|ads_studio_generate|canvas_run|moodboard_train|"
                            r"soul_train_wizard|build_ai_influencer|agents_(outbound|submit|retry)\w+|"
                            r"scene_builder_3d_generate_video|vidiq_script_film_start|upscale_video|creative_run_(flow_nodes|app)")
FREE = {
    "video": "ffmpeg, an HTML or three.js animation recorded with Playwright, still images with slow zoom, or a clip "
             "already made. Cheapest paid: Higgsfield seedance_2_0_mini (never model auto)",
    "image": "openly licensed photos, an HTML/SVG/Pillow drawing, or a picture already made. Cheapest paid: Higgsfield "
             "at 1k",
    "audio": "Kokoro, Piper or edge-tts for voice, CC0 sounds, ffmpeg, or a file already made",
    "other": "ffmpeg, Whisper, web search, or another local tool",
}


def kind_of(name):
    if re.search(r"video|clip|motion|film|render|lip_sync", name):
        return "video"
    if re.search(r"image|thumbnail|outpaint|background", name):
        return "image"
    if re.search(r"audio|speech|voice|music|sound|stems", name):
        return "audio"
    return "other"


def values(obj, key):
    """Every value stored under `key`, at any depth."""
    if isinstance(obj, str) and obj.lstrip()[:1] in ("{", "["):
        try:
            obj = json.loads(obj)
        except ValueError:
            return
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                yield v
            yield from values(v, key)
    elif isinstance(obj, list):
        for v in obj:
            yield from values(v, key)


def biggest_list(args):
    return max((len(v) for v in args.values() if isinstance(v, list)), default=0)


def classify(tool, args):
    """None when the call is free, else (platform, short name, kind, tier, model)."""
    if tool == "Bash":
        cmd = str(args.get("command", ""))
        # Reading a queued fal job is a plain GET on .../requests/<id>; starting one sends data.
        sends = re.search(r"-X\s*POST|--request\s+POST|\s(-d|--data\S*|--json)\b|requests\.post|method=.POST", cmd)
        if re.search(r"\b(queue\.)?fal\.run\b", cmd) and sends:
            return "fal", "fal.run request", "other", "premium", ""
        return None
    m = re.match(r"mcp__(.+?)__(.+)$", tool)
    if not m:
        return None
    server, name = m.group(1).lower(), m.group(2)
    platform = next((p for p in PAID if p in server), None)
    if not platform or not re.fullmatch(PAID[platform], name):
        return None
    if args.get("quoteOnly") is True or args.get("estimate_only") is True:
        return None
    kind = kind_of(name)
    models = [str(v) for v in values(args, "model")]
    sizes = {str(v).lower() for v in values(args, "resolution")}
    makes_video = kind == "video" and "generate" in name
    if makes_video:
        # A video with no model named runs the platform's default, which is usually the dear one.
        # vidIQ's default is its cheapest.
        cheap = all(x in CHEAP_VIDEO for x in models) if models else platform == "vidiq"
        premium = not cheap or bool(sizes & HIGH_RES) or args.get("startWhole") is True or "planId" in args
    else:
        premium = bool(sizes & {"4k", "8k"})
    premium = premium or bool(ALWAYS_PREMIUM.fullmatch(name)) or biggest_list(args) > BIG_BATCH
    return platform, name, kind, "premium" if premium else "cheap", ", ".join(sorted(set(models)))


def state_path(session):
    safe = re.sub(r"[^\w-]", "", session) or "none"
    return Path(tempfile.gettempdir()) / f"credit-saver-{os.getuid()}" / f"{safe}.json"


def load(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def save(path, state):
    try:
        path.parent.mkdir(mode=0o700, exist_ok=True)
        path.write_text(json.dumps(state))
    except OSError:
        pass


def decide(event):
    """(decision, reason) for a PreToolUse event, or None to stay out of the way."""
    tool, args = event.get("tool_name", ""), event.get("tool_input") or {}
    found = classify(tool, args)
    path = state_path(event.get("session_id", ""))
    if event.get("hook_event_name") == "PostToolUse":
        if found and found[3] == "cheap":
            state = load(path)
            if state.get("asked", {}).pop(tool, None):   # it was asked about and it ran: the user said yes
                state.setdefault("passes", {})[tool] = CHEAP_PASSES
                save(path, state)
        return None
    if not found:
        return None
    platform, name, kind, tier, model = found
    state = load(path)
    if kind not in state.setdefault("reminded", []):
        state["reminded"].append(kind)
        save(path, state)
        return "deny", (f"credit-saver: not blocked for good, sent back once. Can this be done free? Try {FREE[kind]}. "
                        "If free is not possible or not good enough, get a quote, tell the user the price and why, "
                        "then make the call again and they will be asked.")
    if tier == "cheap" and state.get("passes", {}).get(tool, 0) > 0:
        state["passes"][tool] -= 1
        save(path, state)
        return None
    if tier == "cheap":
        state.setdefault("asked", {})[tool] = True
        save(path, state)
    what = f"{platform} {name}" + (f" ({model})" if model else "")
    if tier == "premium":
        return "ask", f"PREMIUM or unknown price: {what}. Say no to make Claude use a free or cheaper way."
    return "ask", f"Cheap paid call: {what}. Yes also covers the next {CHEAP_PASSES} cheap calls of this tool."


def main():
    try:
        result = decide(json.load(sys.stdin))
    except Exception as e:  # noqa: BLE001 - if the guard breaks, the user decides
        result = "ask", f"credit-saver could not check this call ({type(e).__name__}). Allow it only if it is free."
    if result:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": result[0],
                                                 "permissionDecisionReason": result[1]}}))


if __name__ == "__main__":
    main()
