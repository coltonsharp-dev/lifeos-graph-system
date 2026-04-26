#!/usr/bin/env python3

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
