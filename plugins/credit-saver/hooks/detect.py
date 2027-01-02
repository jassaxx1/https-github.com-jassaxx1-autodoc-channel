#!/usr/bin/env python3
"""Detectors for waste of the Claude limit. Settings: ../settings.json.

UserPromptSubmit: a dear model, a long chat, many short messages. Each gives Claude a one-line tip to pass on.
PreToolUse on scheduled tasks: asks the user before one that runs many times a day.
A detector only advises, so on any error it stays silent and the work goes on.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from guard import load, save, state_path  # noqa: E402

SETTINGS = Path(__file__).parents[1] / "settings.json"
TAIL = 2_000_000        # bytes read from the end of a transcript
AUTOMATIC = ("<system-reminder>\n[SYSTEM NOTIFICATION", "[SYSTEM NOTIFICATION", "<task-notification", "<wake ",
             "<cross-session")


def last_turn(transcript):
    """(model, tokens in the chat) at Claude's last reply, or ("", 0)."""
    try:
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - TAIL))
            lines = f.read().splitlines()
    except (OSError, TypeError):
        return "", 0
    for line in reversed(lines):
        if b'"assistant"' not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("type") != "assistant" or d.get("isSidechain"):
            continue
        u = d.get("message", {}).get("usage") or {}
        size = sum(u.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
        if size:
            return str(d["message"].get("model", "")), size
    return "", 0


def field_count(field, size):
    """How many values one cron field matches, out of `size`."""
    total = 0
    for part in field.split(","):
        span, _, step = part.partition("/")
        if span == "*":
            n = size
        elif "-" in span:
            a, b = span.split("-")
            n = int(b) - int(a) + 1
        else:
            start = int(span)
            n = size - start if step else 1
        total += -(-n // int(step or 1))
    return total


def runs_a_day(cron):
    """Runs on a day the schedule is active; 0 when it cannot be read."""
    fields = [f for f in cron.split() if not f.startswith("CRON_TZ=")]
    try:
        return field_count(fields[0], 60) * field_count(fields[1], 24)
    except (ValueError, IndexError, ZeroDivisionError):
        return 0


def tips(event, cfg, state, now):
    """Tips for this message. Changes `state`, which remembers what was already said."""
    prompt = event.get("prompt", "")
    if prompt.lstrip().startswith(AUTOMATIC):
        return []
    out, said = [], state.setdefault("said", {})
    model, size = last_turn(event.get("transcript_path"))

    c = cfg["big_model"]
    if c["on"] and "model" not in said and any(m in model for m in c["models"]):
        said["model"] = True
        out.append("This chat runs on a dear Claude model. If the current job is everyday work, say: Sonnet in the model "
                   "picker would use less of your limit. If the job is hard, say nothing.")

    c = cfg["long_chat"]
    if c["on"] and size >= said.get("next_size", c["tokens"]):
        said["next_size"] = size + c["repeat_every"]
        out.append(f"This chat is long (about {round(size, -3):,} tokens, used again with every message). Say: for the "
                   "next new job, start a new chat. Offer a short summary to paste into it.")

    c = cfg["short_messages"]
    if c["on"] and "short" not in said:
        recent = [t for t in state.get("short", []) if now - t < c["minutes"] * 60]
        if len(prompt.strip()) <= c["max_letters"]:
            recent.append(now)
        state["short"] = recent
        if len(recent) >= c["count"]:
            said["short"] = True
            out.append("Many short messages in a row. Say: several requests in one message use less of your limit.")
    return out


def decide(event, cfg, now=None):
    """The hook's JSON answer, or None."""
    name = event.get("hook_event_name")
    if name == "PreToolUse":
        args, c = event.get("tool_input") or {}, cfg["scheduled_tasks"]
        if not c["on"] or args.get("enabled") is False:
            return None
        runs = runs_a_day(str(args.get("cron_expression") or args.get("cron") or ""))
        if runs <= c["max_runs_a_day"]:
            return None
        return {"hookSpecificOutput": {
            "hookEventName": name, "permissionDecision": "ask",
            "permissionDecisionReason": f"This scheduled task would run {runs} times a day and use your Claude limit "
                                        "each time. Say no to have Claude suggest fewer runs."}}
    path = state_path(f"{event.get('session_id', '')}-tips")
    state = load(path)
    found = tips(event, cfg, state, time.time() if now is None else now)
    save(path, state)
    if not found:
        return None
    return {"hookSpecificOutput": {
        "hookEventName": name,
        "additionalContext": "credit-saver noticed something. Do the user's request first, then end the reply with one "
                             "short plain line for each of these:\n- " + "\n- ".join(found)}}


def main():
    try:
        answer = decide(json.load(sys.stdin), json.loads(SETTINGS.read_text()))
    except Exception as e:  # noqa: BLE001 - only advice: never get in the way of the work
        print(f"credit-saver detector: {type(e).__name__}", file=sys.stderr)
        return
    if answer:
        print(json.dumps(answer))


if __name__ == "__main__":
    main()
