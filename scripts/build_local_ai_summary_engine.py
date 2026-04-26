#!/usr/bin/env python3

from pathlib import Path

ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")
ENGINE_PATH = ROOT / "engines" / "local_ai_capture_summary.py"
RUNNER_PATH = ROOT / "scripts" / "run_local_ai_summaries.py"

ENGINE_CODE = r'''#!/usr/bin/env python3

from __future__ import annotations

import json
import sys
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
ENGINES_DIR = ROOT / "engines"
CAPTURE_DIR = ROOT / "content" / "captures" / "iphone"
ENRICHED_DIR = ROOT / "intake" / "enriched" / "iphone"

sys.path.insert(0, str(ENGINES_DIR))

from local_llm_bridge import summarize_capture_context


def extract_date_from_capture_path(path: Path) -> str | None:
    stem = path.stem
    prefix = "iphone-capture-"
    if stem.startswith(prefix):
        return stem.replace(prefix, "", 1)
    return None


def read_enriched_records(date_key: str) -> list[dict]:
    date_dir = ENRICHED_DIR / date_key
    if not date_dir.exists():
        return []

    records = []
    for path in sorted(date_dir.glob("*.json")):
        try:
            records.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return records


def compact_record_line(record: dict) -> str:
    timestamp = record.get("timestamp", "")
    time_block = record.get("time_context", {}).get("time_block", "")
    location = record.get("location", {}).get("label", "")
    battery = record.get("device_state", {}).get("battery_level", "")
    focus = record.get("device_state", {}).get("focus_mode", "")
    steps = record.get("health_metrics_today", {}).get("total_steps", "")
    distance = record.get("health_metrics_today", {}).get("walking_running_distance_mi", "")

    weather = record.get("context", {}).get("weather", {})
    summary = weather.get("summary", {}) if isinstance(weather, dict) else {}

    avg_temp = summary.get("hourly_avg_temperature_f", "")
    humidity = summary.get("hourly_avg_humidity", "")
    wind = summary.get("hourly_avg_wind_speed_mph", "")
    uv = summary.get("uv_index_max", "")

    cluster = record.get("context", {}).get("location_cluster", "")

    return (
        f"- {timestamp} | block={time_block} | location={location} | cluster={cluster} | "
        f"battery={battery}% | focus={focus} | steps={steps} | distance={distance} mi | "
        f"weather_avg_temp={avg_temp}F | humidity={humidity}% | wind={wind}mph | uv={uv}"
    )


def build_context(date_key: str, records: list[dict]) -> str:
    lines = [f"Date: {date_key}", f"Capture count: {len(records)}", ""]

    if not records:
        lines.append("No enriched records found.")
        return "\n".join(lines)

    lines.append("Records:")
    for record in records:
        lines.append(compact_record_line(record))

    return "\n".join(lines)


def build_ai_callout(summary: str) -> str:
    generated = datetime.now().isoformat(timespec="seconds")

    clean_summary = summary.strip()
    quoted = "\n".join(f"> {line}" if line.strip() else ">" for line in clean_summary.splitlines())

    return f"""> [!ai-summary]
> ## 🧠 Local AI Summary
> Generated: {generated}
>
{quoted}
"""


def replace_ai_summary_block(text: str, new_block: str) -> str:
    marker = "> [!ai-summary]"
    callout_markers = [
        "> [!weather]",
        "> [!status]",
        "> [!source]",
        "> [!timeline]",
        "> [!focus]",
        "> [!location]",
        "> [!time]",
        "> [!summary]",
        "> [!links]",
        "> [!core]",
    ]

    if marker not in text:
        return text.rstrip() + "\n\n" + new_block + "\n"

    before, after = text.split(marker, 1)
    after_with_marker_removed = after

    next_positions = []
    for other_marker in callout_markers:
        pos = after_with_marker_removed.find(other_marker)
        if pos != -1:
            next_positions.append(pos)

    if next_positions:
        cut = min(next_positions)
        rest = after_with_marker_removed[cut:].lstrip()
        return before.rstrip() + "\n\n" + new_block + "\n\n" + rest

    return before.rstrip() + "\n\n" + new_block + "\n"


def process_capture_node(path: Path) -> bool:
    date_key = extract_date_from_capture_path(path)
    if not date_key:
        return False

    records = read_enriched_records(date_key)
    context = build_context(date_key, records)
    summary = summarize_capture_context(context)
    callout = build_ai_callout(summary)

    text = path.read_text(encoding="utf-8")
    updated = replace_ai_summary_block(text, callout)
    path.write_text(updated, encoding="utf-8")

    return True


def main() -> int:
    print()
    print("=" * 72)
    print("LOCAL AI CAPTURE SUMMARY")
    print("=" * 72)

    if not CAPTURE_DIR.exists():
        print(f"No capture directory found: {CAPTURE_DIR}")
        return 1

    capture_nodes = sorted(CAPTURE_DIR.glob("iphone-capture-*.md"))
    updated_count = 0

    for node_path in capture_nodes:
      try:
          if process_capture_node(node_path):
              updated_count += 1
              print(f"Updated: {node_path}")
      except Exception as exc:
          print(f"ERROR updating {node_path}: {exc}")

    print()
    print(f"Capture nodes found: {len(capture_nodes)}")
    print(f"Capture nodes updated: {updated_count}")
    print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
'''

RUNNER_CODE = r'''#!/usr/bin/env python3

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AI_SUMMARY_ENGINE = ROOT / "engines" / "local_ai_capture_summary.py"
GRAPH_RUNNER = ROOT / "run_graph_system.py"


def run_script(label: str, script: Path) -> None:
    print()
    print("=" * 72)
    print(label)
    print("=" * 72)
    print(f"Running: {script}")
    print()

    if not script.exists():
        raise FileNotFoundError(f"Missing script: {script}")

    result = subprocess.run([sys.executable, str(script)], cwd=str(ROOT), text=True)

    if result.returncode != 0:
        raise RuntimeError(f"{label} failed with exit code {result.returncode}")


def main() -> int:
    try:
        run_script("STEP 1: LOCAL AI CAPTURE SUMMARIES", AI_SUMMARY_ENGINE)
        run_script("STEP 2: REBUILD GRAPH SYSTEM", GRAPH_RUNNER)

        print()
        print("=" * 72)
        print("LOCAL AI SUMMARY PIPELINE COMPLETE")
        print("=" * 72)
        print()

        return 0

    except Exception as exc:
        print()
        print("=" * 72)
        print("LOCAL AI SUMMARY PIPELINE FAILED")
        print("=" * 72)
        print(f"Error: {exc}")
        print()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''

def main() -> int:
    ENGINE_PATH.write_text(ENGINE_CODE, encoding="utf-8")
    RUNNER_PATH.write_text(RUNNER_CODE, encoding="utf-8")

    print()
    print("=" * 72)
    print("LOCAL AI SUMMARY ENGINE BUILT")
    print("=" * 72)
    print(f"Wrote: {ENGINE_PATH}")
    print(f"Wrote: {RUNNER_PATH}")
    print()
    print("Next:")
    print("cd /Volumes/DevDrive/Portable_Python")
    print("source .venv-mac/bin/activate")
    print("python3 LifeOS/life_os_graph_starter/scripts/run_local_ai_summaries.py")
    print()

    return 0

if __name__ == "__main__":
    raise SystemExit(main())