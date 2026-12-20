"""Free LLM access through OpenAI-compatible endpoints, with automatic fallback."""
from __future__ import annotations

import json
import os
import re
import time

import requests

from .util import log

ENDPOINTS = {
    "github": ("https://models.github.ai/inference/chat/completions", "GITHUB_TOKEN"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "GEMINI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY"),
    "ollama": (os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/v1/chat/completions", None),
}


class LLMError(RuntimeError):
    pass


class LLM:
    def __init__(self, cfg: dict, offline: bool = False):
        self.cfg = cfg["llm"]
        self.offline = offline
        self.chain = [] if offline else [p for p in self.cfg["providers"] if self._available(p)]
        if not offline and not self.chain:
            raise LLMError(
                "No LLM provider available. Set GITHUB_TOKEN (free in Actions), "
                "GEMINI_API_KEY or GROQ_API_KEY, or add 'ollama' to llm.providers."
            )

    @staticmethod
    def _available(provider: str) -> bool:
        if provider not in ENDPOINTS:
            return False
        env = ENDPOINTS[provider][1]
        return env is None or bool(os.environ.get(env))

    def json(self, system: str, user: str, max_tokens: int = 3500) -> dict:
        """Ask for a JSON object. Tries every provider in the chain before giving up."""
        errors = []
        for provider in self.chain:
            try:
                text = self._call(provider, system, user, max_tokens)
                return parse_json(text)
            except Exception as e:  # noqa: BLE001 - fall through to the next provider
                log.warning("LLM provider %s failed: %s", provider, e)
                errors.append(f"{provider}: {e}")
        raise LLMError("All LLM providers failed:\n" + "\n".join(errors))

    def _call(self, provider: str, system: str, user: str, max_tokens: int) -> str:
        url, env = ENDPOINTS[provider]
        headers = {"Content-Type": "application/json"}
        if env:
            headers["Authorization"] = f"Bearer {os.environ[env]}"
        body = {
            "model": self.cfg["models"][provider],
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": self.cfg.get("temperature", 0.7),
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }
        for attempt in range(4):
            r = requests.post(url, headers=headers, json=body, timeout=180)
            if r.status_code in (429, 500, 502, 503, 504):
                wait = int(r.headers.get("retry-after", 0) or 0) or 15 * (attempt + 1)
                if wait > 120:
                    raise LLMError(f"rate limited for {wait}s")
                log.info("%s returned %s, retrying in %ss", provider, r.status_code, wait)
                time.sleep(wait)
                continue
            if r.status_code >= 400:
                raise LLMError(f"HTTP {r.status_code}: {r.text[:400]}")
            return r.json()["choices"][0]["message"]["content"]
        raise LLMError("gave up after retries")


def parse_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            raise
        return json.loads(m.group(0))
