"""Free LLM access through OpenAI-compatible endpoints, with automatic fallback."""
from __future__ import annotations

import json
import os
import re
import time

import requests

from .util import log

ENDPOINTS = {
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
                "No LLM provider available. Add a free GEMINI_API_KEY (aistudio.google.com) or "
                "GROQ_API_KEY (console.groq.com) as a repository secret, or add 'ollama' to llm.providers."
            )

    @staticmethod
    def _available(provider: str) -> bool:
        if provider not in ENDPOINTS:
            return False
        env = ENDPOINTS[provider][1]
        return env is None or bool(os.environ.get(env))

    def json(self, system: str, user: str, max_tokens: int = 6000) -> dict:
        """Ask for a JSON object. Tries every provider in the chain; if they are all just busy
        (overloaded / rate limited, which on free tiers passes in minutes), waits and tries again."""
        waits = self.cfg.get("busy_retry_waits", [60, 180, 300])
        for i in range(len(waits) + 1):
            try:
                return self._json_once(system, user, max_tokens)
            except LLMError as e:
                busy = any(k in str(e) for k in ("overloaded", "rate limited", "not JSON", "cut off"))
                if not busy or i == len(waits):
                    raise
                log.warning("All LLM providers are busy; waiting %ss and trying again (%d/%d)", waits[i], i + 1, len(waits))
                time.sleep(waits[i])
        raise LLMError("unreachable")

    def _json_once(self, system: str, user: str, max_tokens: int) -> dict:
        errors = []
        for provider in self.chain:
            try:
                return self._call(provider, system, user, max_tokens)
            except Exception as e:  # noqa: BLE001 - fall through to the next provider
                log.warning("LLM provider %s failed: %s", provider, e)
                errors.append(f"{provider}: {e}")
        raise LLMError("All LLM providers failed:\n" + "\n".join(errors))

    def _call(self, provider: str, system: str, user: str, max_tokens: int) -> dict:
        """Try each configured model of the provider (a string or a list in config) until one answers with JSON."""
        models = self.cfg["models"][provider]
        models = models if isinstance(models, list) else [models]
        errors = []
        for model in models:
            try:
                text = self._call_url(provider, ENDPOINTS[provider][0], model, system, user, max_tokens)
                try:
                    return parse_json(text)
                except ValueError:   # broken JSON: the next model usually gets it right, so don't wait minutes first
                    raise LLMError(f"reply was not JSON: {text[:300]!r}") from None
            except (LLMError, requests.RequestException) as e:
                log.info("%s model %s failed: %s", provider, model, str(e)[:300])
                errors.append(f"{model}: {e}")
        raise LLMError(" | ".join(errors))

    def _call_url(self, provider: str, url: str, model: str, system: str, user: str, max_tokens: int) -> str:
        env = ENDPOINTS[provider][1]
        headers = {"Content-Type": "application/json"}
        if env:
            headers["Authorization"] = f"Bearer {os.environ[env]}"
        body = {
            "model": model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": self.cfg.get("temperature", 0.7),
            "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
        }
        if provider == "gemini":
            body["max_tokens"] = max_tokens + 4000   # thinking tokens count against the limit
            body["reasoning_effort"] = "low"         # much faster; plenty for script writing
        for attempt in range(5):
            r = requests.post(url, headers=headers, json=body, timeout=300, allow_redirects=False)
            if 300 <= r.status_code < 400:
                raise LLMError(f"redirected ({r.status_code}) to {r.headers.get('location')}")
            if r.status_code in (500, 502, 503, 504) and attempt >= 1:
                raise LLMError(f"HTTP {r.status_code} (overloaded); trying the next model")
            if r.status_code in (429, 500, 502, 503, 504):
                wait = int(r.headers.get("retry-after", 0) or 0) or 15 * (attempt + 1)
                if wait > 120:
                    raise LLMError(f"rate limited for {wait}s")
                log.info("%s returned %s, retrying in %ss", provider, r.status_code, wait)
                time.sleep(wait)
                continue
            if r.status_code == 400 and "reasoning_effort" in body and "reason" in r.text.lower():
                log.info("%s/%s does not accept reasoning_effort; retrying without it", provider, model)
                body.pop("reasoning_effort")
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
            if content.strip() and choice.get("finish_reason") == "length":
                if body["max_tokens"] < 16000:   # cut off mid-answer: give it more room once
                    log.info("%s/%s reply was cut off; retrying with more room", provider, model)
                    body["max_tokens"] = int(body["max_tokens"] * 2)
                    continue
                raise LLMError("reply was cut off (too long)")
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
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:   # the light Gemini model forgets the opening quote of a list's first text
            return json.loads(re.sub(r'(\[\s*\n\s*)(?=[A-Za-z][^"\n]*"?,?\s*\n)(?!(?:true|false|null)\b)([^"\n]*?)"?(,?)(?=\s*\n)', r'\1"\2"\3', m.group(0)))
