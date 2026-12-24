"""The crew: teams of five specialist agents, one team per stage of making a video.

  scouts      find what people are watching, searching and reading right now
  analysts    turn those signals into topics, score them and veto the bad ones
  writers     head writer, hook doctor, packager, fact-checker, safety editor
  editors     voice, scenes, captions, sound, cut (the render code in pipeline.produce)
  inspectors  check the finished file before anything is posted
  publishers  YouTube, Instagram, TikTok, the post pack and the records
  coaches     after posting: why videos stall, and what to try next

Some agents ask the AI, others are plain code where code is more reliable (measuring loudness, for example).
An optional agent that fails is reported as "off duty" and never stops the daily video.
"""
from __future__ import annotations

from ..llm import LLM, LLMError
from ..util import log


class Report:
    """What each agent did, for REVIEW.md and the run page."""

    def __init__(self):
        self.rows: list[tuple[str, str, str]] = []

    def add(self, team: str, agent: str, note: str) -> None:
        self.rows.append((team, agent, note))
        log.info("[%s] %s: %s", team, agent, note)

    def run(self, team: str, agent: str, fn, default=None):
        """Run an optional agent. fn returns (result, note)."""
        try:
            result, note = fn()
        except Exception as e:  # noqa: BLE001 - an optional agent must not stop the video
            self.add(team, agent, f"off duty ({str(e)[:160]})")
            return default
        self.add(team, agent, note)
        return result

    def markdown(self, title: str = "## Team report") -> str:
        clean = [[c.replace("|", "/").replace("\n", " ") for c in r] for r in self.rows]
        return "\n".join([title, "", "| Team | Agent | Result |", "|---|---|---|"]
                         + [f"| {t} | {a} | {n} |" for t, a, n in clean]) + "\n"


def enabled(cfg: dict) -> bool:
    return bool((cfg.get("crew") or {}).get("enabled"))


class HelperLLM(LLM):
    """The AI for optional agents: its own (lighter) models, so it does not use up the free quota of the
    head writer and the fact-checker, no long waits, and it stops asking after two failures in a row."""

    def __init__(self, cfg: dict, offline: bool = False):
        models = {**cfg["llm"]["models"], **((cfg.get("crew") or {}).get("models") or {})}
        super().__init__({"llm": {**cfg["llm"], "models": models, "busy_retry_waits": []}}, offline)
        self.failures = 0

    def json(self, system: str, user: str, max_tokens: int = 4000, key: str = "") -> dict:
        """key: the list the answer should hold; small models sometimes send the bare list."""
        if self.offline:
            raise LLMError("no AI in this run")
        if self.failures >= 2:
            raise LLMError("the free AI is busy")
        try:
            out = super().json(system, user, max_tokens)
        except Exception:
            self.failures += 1
            raise
        self.failures = 0
        if isinstance(out, list):
            out = {key: out} if key else out[0] if len(out) == 1 else out
        if not isinstance(out, dict):
            raise LLMError("unexpected answer shape")
        return out
