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
                try:
                    return parse_json(text)
                except ValueError:
                    raise LLMError(f"reply was not JSON: {text[:300]!r}") from None
            except Exception as e:  # noqa: BLE001 - fall through to the next provider
                log.warning("LLM provider %s failed: %s", provider, e)
                errors.append(f"{provider}: {e}")
        raise LLMError("All LLM providers failed:\n" + "\n".join(errors))

    def _call(self, provider: str, system: str, user: str, max_tokens: int) -> str:
        if provider != "github":
            return self._call_url(provider, ENDPOINTS[provider][0], self.cfg["models"][provider], system, user, max_tokens)
        # GitHub Models has two published endpoints; try the current one, then the Azure-hosted one.
        model = self.cfg["models"]["github"]
        errors = []
        for url, m in ((ENDPOINTS["github"][0], model),
                       ("https://models.inference.ai.azure.com/chat/completions", model.split("/", 1)[-1])):
            try:
                return self._call_url(provider, url, m, system, user, max_tokens)
            except LLMError as e:
                log.info("GitHub Models endpoint %s failed: %s", url, e)
                errors.append(str(e))
        raise LLMError(" | ".join(errors))

    def _call_url(self, provider: str, url: str, model: str, system: str, user: str, max_tokens: int) -> str:
        env = ENDPOINTS[provider][1]
        headers = {"Content-Type": "application/json"}
        if env:
            headers["Authorization"] = f"Bearer {os.environ[env]}"
        if provider == "github":
            headers["Accept"] = "application/vnd.github+json"
            headers["X-GitHub-Api-Version"] = "2022-11-28"
        body = {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": self.cfg.get("temperature", 0.7),
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }
        for attempt in range(4):
            r = requests.post(url, headers=headers, json=body, timeout=180, allow_redirects=False)
            if 300 <= r.status_code < 400:
                raise LLMError(f"redirected ({r.status_code}) to {r.headers.get('location')}")
            if r.status_code in (429, 500, 502, 503, 504):
                wait = int(r.headers.get("retry-after", 0) or 0) or 15 * (attempt + 1)
                if wait > 120:
                    raise LLMError(f"rate limited for {wait}s")
                log.info("%s returned %s, retrying in %ss", provider, r.status_code, wait)
                time.sleep(wait)
                continue
            if r.status_code >= 400:
                raise LLMError(f"HTTP {r.status_code}: {r.text[:400]}")
            try:
                data = r.json()
                choice = data["choices"][0]
                content = (choice.get("message") or {}).get("content") or ""
            except (ValueError, KeyError, IndexError, TypeError):
                raise LLMError(f"unexpected response (HTTP {r.status_code}, "
                               f"{r.headers.get('content-type')}): {r.text[:400]!r}") from None
            if content.strip():
                return content
            if "response_format" in body:
                log.info("%s returned empty content (finish_reason=%s); retrying without JSON mode",
                         provider, choice.get("finish_reason"))
                body.pop("response_format")
                continue
            raise LLMError(f"empty content (finish_reason={choice.get('finish_reason')}): {r.text[:300]!r}")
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
