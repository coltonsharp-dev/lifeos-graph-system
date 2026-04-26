#!/usr/bin/env python3

from pathlib import Path

ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")
BRIDGE_PATH = ROOT / "engines" / "local_llm_bridge.py"
TEST_PATH = ROOT / "scripts" / "test_local_llm.py"

BRIDGE_CODE = r'''#!/usr/bin/env python3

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
'''

TEST_CODE = r'''#!/usr/bin/env python3

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "engines"))

from local_llm_bridge import ask_local_llm, summarize_capture_context


def main() -> int:
    print()
    print("=" * 72)
    print("TESTING LOCAL LLM BRIDGE")
    print("=" * 72)

    response = ask_local_llm("Say exactly: Ollama is connected to LifeOS.")
    print()
    print("Raw response:")
    print(response)

    sample = """
Date: 2026-04-25
Time Block: Midday
Location: Personal
Steps: 2027
Distance: 0.94 mi
Battery: 81%
Weather: warm, low wind, clear
Focus Mode: Personal
"""

    summary = summarize_capture_context(sample)

    print()
    print("Capture summary:")
    print(summary)
    print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''


def main() -> int:
    (ROOT / "engines").mkdir(parents=True, exist_ok=True)
    (ROOT / "scripts").mkdir(parents=True, exist_ok=True)

    BRIDGE_PATH.write_text(BRIDGE_CODE, encoding="utf-8")
    TEST_PATH.write_text(TEST_CODE, encoding="utf-8")

    print()
    print("=" * 72)
    print("LOCAL LLM BRIDGE BUILT")
    print("=" * 72)
    print(f"Wrote: {BRIDGE_PATH}")
    print(f"Wrote: {TEST_PATH}")
    print()
    print("Next:")
    print("cd /Volumes/DevDrive/Portable_Python")
    print("source .venv-mac/bin/activate")
    print("python3 LifeOS/life_os_graph_starter/scripts/test_local_llm.py")
    print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())