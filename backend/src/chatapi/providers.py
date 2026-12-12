"""Model providers behind one streaming interface, so routing is a config choice, not a code change.

``EchoProvider`` is deterministic and keyless — it streams a reply built from the prompt, so the whole
app runs offline and the tests are stable. ``OpenAIProvider`` streams from a real OpenAI-compatible
upstream. Both yield text chunks; the HTTP layer turns chunks into server-sent events.
"""

from __future__ import annotations

import json
import os
from collections.abc import Iterator
from typing import Protocol

import httpx

from chatapi.config import Settings


class Provider(Protocol):
    name: str

    def stream(self, prompt: str) -> Iterator[str]: ...


class EchoProvider:
    name = "echo"

    def stream(self, prompt: str) -> Iterator[str]:
        reply = f"You said: {prompt.strip()}. This is a deterministic, keyless reply for local runs."
        for word in reply.split(" "):
            yield word + " "


class OpenAIProvider:
    name = "openai"

    def __init__(self, base_url: str, model: str = "gpt-4o-mini") -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model

    def stream(self, prompt: str) -> Iterator[str]:
        key = os.environ.get("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY is not set; the openai provider cannot be used")
        with httpx.stream(
            "POST",
            f"{self._base_url}/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": self._model, "stream": True, "messages": [{"role": "user", "content": prompt}]},
            timeout=60.0,
        ) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line.startswith("data: "):
                    continue
                payload = line.removeprefix("data: ")
                if payload == "[DONE]":
                    break
                delta = json.loads(payload)["choices"][0]["delta"].get("content")
                if delta:
                    yield delta


def route(model: str, settings: Settings) -> Provider:
    if settings.provider == "echo":
        return EchoProvider()
    if settings.provider == "openai":
        return OpenAIProvider(settings.openai_base_url, model or "gpt-4o-mini")
    raise ValueError(f"unknown provider {settings.provider!r}; use 'echo' or 'openai'")
