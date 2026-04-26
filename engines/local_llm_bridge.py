#!/usr/bin/env python3

from __future__ import annotations

import json
import urllib.request
import urllib.error
from typing import Any


OLLAMA_URL = "http://127.0.0.1:11434/api/generate"
DEFAULT_MODEL = "llama3.2:3b"


def ask_local_llm(
    prompt: str,
    model: str = DEFAULT_MODEL,
    system: str | None = None,
    temperature: float = 0.2,
) -> str:
    payload: dict[str, Any] = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature
        }
    }

    if system:
        payload["system"] = system

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        raise RuntimeError(
            "Could not connect to Ollama. Make sure Ollama is running."
        ) from exc

    return result.get("response", "").strip()


def summarize_capture_context(capture_text: str) -> str:
    system = (
        "You are a local LifeOS assistant. "
        "Summarize telemetry in a practical, concise way. "
        "Do not invent data. "
        "Focus on time, location, activity, weather, battery, and useful pattern signals."
    )

    prompt = f"""
Summarize this LifeOS capture context in 4-6 concise bullets.

Capture context:
{capture_text}
""".strip()

    return ask_local_llm(prompt=prompt, system=system, temperature=0.15)


if __name__ == "__main__":
    print(ask_local_llm("Reply with: LifeOS local AI bridge online."))
