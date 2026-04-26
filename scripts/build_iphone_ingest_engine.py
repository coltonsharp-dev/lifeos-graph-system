#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path


ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")
ENGINE_PATH = ROOT / "engines" / "iphone_capture_ingest.py"
RUNNER_PATH = ROOT / "scripts" / "run_iphone_ingest.py"


ENGINE_CODE = r'''#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent

SOURCE_FILE = Path(
    "/Users/coltonsharp/Documents/Debello Master Link/DebelloAI/system/inbox/Chs-iPhone-capture.md"
)

RAW_DIR = ROOT / "intake" / "raw" / "iphone"
NORMALIZED_DIR = ROOT / "intake" / "normalized" / "iphone"
CAPTURE_CONTENT_DIR = ROOT / "content" / "captures" / "iphone"

INDEX_PATH = NORMALIZED_DIR / "iphone_capture_index.json"


def ensure_dirs() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    NORMALIZED_DIR.mkdir(parents=True, exist_ok=True)
    CAPTURE_CONTENT_DIR.mkdir(parents=True, exist_ok=True)


def clean_line(line: str) -> str:
    line = line.rstrip()
    while line.startswith(">"):
        line = line[1:].lstrip()
    return line.strip()


def clean_heading(text: str) -> str:
    text = clean_line(text)
    text = re.sub(r"^#+\s*", "", text)
    text = re.sub(r"[^\w\s+.-]", "", text)
    return text.strip().lower()


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = value.replace("+", " plus ")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    value = value.strip("-")
    return value or "unknown"


def parse_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    clean = value.strip().lower()
    if clean in {"yes", "true", "y", "1"}:
        return True
    if clean in {"no", "false", "n", "0"}:
        return False
    return None


def parse_number(value: str | None) -> int | float | None:
    if value is None:
        return None
    clean = value.strip()
    if clean == "":
        return None
    clean = clean.replace(",", "")
    clean = clean.replace("%", "")
    clean = clean.replace("mi", "").strip()
    try:
        if "." in clean:
            return float(clean)
        return int(clean)
    except ValueError:
        return None


def parse_tags(lines: list[str], start_index: int) -> list[str]:
    tags: list[str] = []
    for line in lines[start_index + 1 :]:
        c = clean_line(line)
        if c.startswith("## "):
            break
        if c.startswith("- "):
            tag = c[2:].strip()
            if tag.startswith("#"):
                tag = tag[1:]
            if tag:
                tags.append(tag)
    return tags


def split_capture_blocks(text: str) -> list[str]:
    marker = "# 📸Capture Log Entry"
    if marker not in text:
        return []

    parts = text.split(marker)
    blocks: list[str] = []

    for part in parts[1:]:
        block = marker + part
        if "[!reflect] END OF LOG" in block:
            block = block.split("[!reflect] END OF LOG", 1)[0] + "[!reflect] END OF LOG"
        blocks.append(block.strip())

    return blocks


def extract_sections(block: str) -> dict[str, dict[str, str]]:
    lines = block.splitlines()
    sections: dict[str, dict[str, str]] = defaultdict(dict)
    current_section = "root"

    for i, raw_line in enumerate(lines):
        line = clean_line(raw_line)

        if line.startswith("## "):
            current_section = clean_heading(line)
            continue

        if not line.startswith("- "):
            continue

        item = line[2:].strip()

        if ":" not in item:
            continue

        key, value = item.split(":", 1)
        key = key.strip()
        value = value.strip()

        if key.lower() == "tags":
            sections[current_section]["Tags"] = json.dumps(parse_tags(lines, i))
        else:
            sections[current_section][key] = value

    return dict(sections)


def get_value(sections: dict[str, dict[str, str]], section_contains: str, key: str) -> str | None:
    section_contains = section_contains.lower()
    for section_name, values in sections.items():
        if section_contains in section_name:
            return values.get(key)
    return None


def parse_destination(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"\[\[([^\]]+)\]\]", value)
    if match:
        return match.group(1)
    return value.strip()


def parse_capture_block(block: str) -> dict[str, Any]:
    sections = extract_sections(block)

    timestamp_raw = get_value(sections, "time context", "Timestamp")
    date_key = "unknown-date"
    iso_timestamp = None

    if timestamp_raw:
        try:
            dt = datetime.strptime(timestamp_raw, "%Y-%m-%d %H:%M:%S")
            date_key = dt.date().isoformat()
            iso_timestamp = dt.isoformat()
        except ValueError:
            iso_timestamp = timestamp_raw

    tags_raw = get_value(sections, "routing", "Tags")
    try:
        tags = json.loads(tags_raw) if tags_raw else []
    except json.JSONDecodeError:
        tags = []

    latitude = parse_number(get_value(sections, "location data", "Latitude"))
    longitude = parse_number(get_value(sections, "location data", "Longitude"))

    normalized = {
        "record_type": "iphone_capture",
        "source_file": str(SOURCE_FILE),
        "date": date_key,
        "timestamp": timestamp_raw,
        "timestamp_iso": iso_timestamp,

        "identity": {
            "user_id": get_value(sections, "identity", "User ID"),
            "device_name": get_value(sections, "identity", "Device Name"),
            "hostname": get_value(sections, "identity", "Hostname"),
            "device_model": get_value(sections, "identity", "Device Model"),
            "ios_version": get_value(sections, "identity", "iOS Version"),
        },

        "time_context": {
            "day": get_value(sections, "time context", "Day"),
            "time_block": get_value(sections, "time context", "Time Block"),
        },

        "location": {
            "label": get_value(sections, "location data", "Location Label"),
            "latitude": latitude,
            "longitude": longitude,
        },

        "device_state": {
            "battery_level": parse_number(get_value(sections, "device state", "Battery Level")),
            "charging": parse_bool(get_value(sections, "device state", "Charging")),
            "connected_to_charger": parse_bool(get_value(sections, "device state", "Connected to Charger")),
            "focus_mode": get_value(sections, "device state", "Focus Mode"),
            "volume_level": parse_number(get_value(sections, "device state", "Volume Level")),
            "appearance_mode": get_value(sections, "device state", "Appearance Mode"),
            "device_locked": parse_bool(get_value(sections, "device state", "Device Locked")),
        },

        "device_specs": {
            "screen_width": parse_number(get_value(sections, "device specs", "Screen Width")),
            "screen_height": parse_number(get_value(sections, "device specs", "Screen Height")),
        },

        "health_metrics_today": {
            "total_steps": parse_number(get_value(sections, "health metrics today", "Total Steps")),
            "flights_climbed": parse_number(get_value(sections, "health metrics today", "Flights Climbed")),
            "active_energy": parse_number(get_value(sections, "health metrics today", "Active Energy")),
            "walking_running_distance_mi": parse_number(get_value(sections, "health metrics today", "Walking + Running Distance")),
            "mood_changes_logged": parse_number(get_value(sections, "health metrics today", "Mood Changes Logged")),
        },

        "routing": {
            "destination": parse_destination(get_value(sections, "routing", "Destination")),
            "tags": tags,
        },

        "notes": extract_notes(block),
        "raw_hash": hashlib.sha256(block.encode("utf-8")).hexdigest(),
    }

    normalized["id"] = build_record_id(normalized)
    return normalized


def extract_notes(block: str) -> str:
    lines = block.splitlines()
    in_notes = False
    note_lines: list[str] = []

    for raw_line in lines:
        line = clean_line(raw_line)

        if line.startswith("## ") and "notes" in clean_heading(line):
            in_notes = True
            continue

        if in_notes and line.startswith("## "):
            break

        if in_notes:
            if "[!reflect] END OF LOG" in line:
                break
            if line:
                note_lines.append(line)

    return "\n".join(note_lines).strip()


def build_record_id(record: dict[str, Any]) -> str:
    timestamp = record.get("timestamp") or "unknown-time"
    device = record.get("identity", {}).get("device_name") or "iphone"
    digest = record.get("raw_hash", "")[:10]
    base = f"iphone-{timestamp}-{device}-{digest}"
    return slugify(base)


def load_existing_index() -> dict[str, Any]:
    if not INDEX_PATH.exists():
        return {"records": []}
    try:
        return json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"records": []}


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def archive_raw_source(text: str) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    raw_path = RAW_DIR / f"chs-iphone-capture-source-{timestamp}.md"
    raw_path.write_text(text, encoding="utf-8")
    return raw_path


def write_normalized_records(records: list[dict[str, Any]]) -> list[Path]:
    written: list[Path] = []
    for record in records:
        date_key = record.get("date") or "unknown-date"
        date_dir = NORMALIZED_DIR / date_key
        date_dir.mkdir(parents=True, exist_ok=True)

        path = date_dir / f"{record['id']}.json"
        write_json(path, record)
        written.append(path)
    return written


def group_records_by_date(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        grouped[record.get("date") or "unknown-date"].append(record)
    return dict(grouped)


def average(values: list[int | float | None]) -> float | None:
    nums = [v for v in values if isinstance(v, (int, float))]
    if not nums:
        return None
    return round(sum(nums) / len(nums), 2)


def max_number(values: list[int | float | None]) -> int | float | None:
    nums = [v for v in values if isinstance(v, (int, float))]
    if not nums:
        return None
    return max(nums)


def count_by(records: list[dict[str, Any]], getter) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for record in records:
        value = getter(record) or "Unknown"
        counts[str(value)] += 1
    return dict(sorted(counts.items()))


def format_counts(counts: dict[str, int]) -> str:
    if not counts:
        return "- None"
    return "\n".join(f"- {key}: {value}" for key, value in counts.items())


def make_daily_capture_markdown(date_key: str, records: list[dict[str, Any]]) -> str:
    sorted_records = sorted(records, key=lambda r: r.get("timestamp") or "")

    node_id = f"iphone-capture-{date_key}"
    title = f"iPhone Capture — {date_key}"

    total_captures = len(sorted_records)
    latest_steps = max_number([r["health_metrics_today"].get("total_steps") for r in sorted_records])
    latest_distance = max_number([r["health_metrics_today"].get("walking_running_distance_mi") for r in sorted_records])
    avg_battery = average([r["device_state"].get("battery_level") for r in sorted_records])

    time_blocks = count_by(sorted_records, lambda r: r["time_context"].get("time_block"))
    locations = count_by(sorted_records, lambda r: r["location"].get("label"))
    focus_modes = count_by(sorted_records, lambda r: r["device_state"].get("focus_mode"))

    devices = sorted({
        slugify(r["identity"].get("device_name") or "iphone")
        for r in sorted_records
    })

    location_nodes = sorted({
        slugify(r["location"].get("label") or "unknown-location")
        for r in sorted_records
    })

    frontmatter = f"""---
id: {node_id}
type: capture
title: "{title}"
status: active
created: {date_key}
updated: {datetime.now().date().isoformat()}
tags:
  - capture
  - iphone
  - intake
  - telemetry
---
"""

    links = [
        f"- [[daily-{date_key}]]::logged_on",
        "- [[user-colton-sharp]]::owned_by",
    ]

    for device in devices:
        links.append(f"- [[device-{device}]]::generated_from")

    for location in location_nodes:
        links.append(f"- [[location-{location}]]::happened_on")

    timeline_lines = []
    for record in sorted_records:
        time = record.get("timestamp") or "unknown time"
        block = record["time_context"].get("time_block") or "Unknown"
        location = record["location"].get("label") or "Unknown"
        battery = record["device_state"].get("battery_level")
        steps = record["health_metrics_today"].get("total_steps")
        distance = record["health_metrics_today"].get("walking_running_distance_mi")
        focus = record["device_state"].get("focus_mode") or "Unknown"
        timeline_lines.append(
            f"- **{time}** — {block} | {location} | Battery: {battery}% | Steps: {steps} | Distance: {distance} mi | Focus: {focus}"
        )

    markdown = f"""{frontmatter}
# 📱 {title}

> [!core]
> ## 🧠 System Role
> This node is the daily aggregated graph record for iPhone capture telemetry.
>
> Raw capture events are stored as normalized JSON and summarized here for graph navigation.

> [!links]
> ## 🔗 Graph Links
{chr(10).join("> " + line for line in links)}

> [!summary]
> ## 📊 Daily Summary
> - Total Captures: {total_captures}
> - Latest Steps: {latest_steps if latest_steps is not None else ""}
> - Latest Walking + Running Distance: {latest_distance if latest_distance is not None else ""} mi
> - Average Battery: {avg_battery if avg_battery is not None else ""}%

> [!time]
> ## ⏰ Time Blocks
{chr(10).join("> " + line for line in format_counts(time_blocks).splitlines())}

> [!location]
> ## 📍 Locations
{chr(10).join("> " + line for line in format_counts(locations).splitlines())}

> [!focus]
> ## 🎯 Focus Modes
{chr(10).join("> " + line for line in format_counts(focus_modes).splitlines())}

> [!timeline]
> ## 🧾 Capture Timeline
{chr(10).join("> " + line for line in timeline_lines)}

> [!source]
> ## 📦 Normalized Record Storage
> Records are stored in:
> ```text
> intake/normalized/iphone/{date_key}/
> ```

> [!status]
> ## ✅ Status
> - Source: iPhone Shortcut → Obsidian synced intake file
> - Ingested: {datetime.now().isoformat(timespec="seconds")}
> - Capture Count: {total_captures}
"""
    return markdown


def write_daily_capture_nodes(records: list[dict[str, Any]]) -> list[Path]:
    written: list[Path] = []
    grouped = group_records_by_date(records)

    for date_key, date_records in grouped.items():
        if date_key == "unknown-date":
            continue

        path = CAPTURE_CONTENT_DIR / f"iphone-capture-{date_key}.md"
        path.write_text(make_daily_capture_markdown(date_key, date_records), encoding="utf-8")
        written.append(path)

    return written


def update_index(records: list[dict[str, Any]]) -> dict[str, Any]:
    existing = load_existing_index()
    existing_records = existing.get("records", [])

    by_id: dict[str, dict[str, Any]] = {
        item.get("id"): item
        for item in existing_records
        if item.get("id")
    }

    for record in records:
        by_id[record["id"]] = {
            "id": record["id"],
            "date": record.get("date"),
            "timestamp": record.get("timestamp"),
            "raw_hash": record.get("raw_hash"),
            "normalized_path": f"intake/normalized/iphone/{record.get('date')}/{record['id']}.json",
        }

    index = {
        "source_file": str(SOURCE_FILE),
        "updated": datetime.now().isoformat(timespec="seconds"),
        "record_count": len(by_id),
        "records": sorted(by_id.values(), key=lambda x: (x.get("timestamp") or "", x.get("id") or "")),
    }

    write_json(INDEX_PATH, index)
    return index


def main() -> int:
    ensure_dirs()

    print()
    print("=" * 72)
    print("IPHONE CAPTURE INGEST")
    print("=" * 72)
    print(f"LifeOS root: {ROOT}")
    print(f"Source file: {SOURCE_FILE}")
    print()

    if not SOURCE_FILE.exists():
        print("ERROR: Source file does not exist.")
        print(f"Missing: {SOURCE_FILE}")
        return 1

    text = SOURCE_FILE.read_text(encoding="utf-8")
    raw_archive_path = archive_raw_source(text)

    blocks = split_capture_blocks(text)
    records = [parse_capture_block(block) for block in blocks]

    normalized_paths = write_normalized_records(records)
    daily_nodes = write_daily_capture_nodes(records)
    index = update_index(records)

    print(f"Raw archive written: {raw_archive_path}")
    print(f"Capture blocks found: {len(blocks)}")
    print(f"Normalized records written: {len(normalized_paths)}")
    print(f"Daily capture nodes written: {len(daily_nodes)}")
    print(f"Index record count: {index['record_count']}")
    print()
    print("Output folders:")
    print(f"- {RAW_DIR}")
    print(f"- {NORMALIZED_DIR}")
    print(f"- {CAPTURE_CONTENT_DIR}")
    print()
    print("Done.")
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
ENGINE = ROOT / "engines" / "iphone_capture_ingest.py"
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
        run_script("STEP 1: INGEST IPHONE CAPTURES", ENGINE)
        run_script("STEP 2: REBUILD GRAPH SYSTEM", GRAPH_RUNNER)

        print()
        print("=" * 72)
        print("IPHONE INTAKE PIPELINE COMPLETE")
        print("=" * 72)
        print("Outputs updated:")
        print(f"- {ROOT / 'intake' / 'normalized' / 'iphone'}")
        print(f"- {ROOT / 'content' / 'captures' / 'iphone'}")
        print(f"- {ROOT / 'cache'}")
        print()

        return 0

    except Exception as exc:
        print()
        print("=" * 72)
        print("IPHONE INTAKE PIPELINE FAILED")
        print("=" * 72)
        print(f"Error: {exc}")
        print()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''


def main() -> int:
    (ROOT / "engines").mkdir(parents=True, exist_ok=True)
    (ROOT / "scripts").mkdir(parents=True, exist_ok=True)
    (ROOT / "intake" / "raw" / "iphone").mkdir(parents=True, exist_ok=True)
    (ROOT / "intake" / "normalized" / "iphone").mkdir(parents=True, exist_ok=True)
    (ROOT / "content" / "captures" / "iphone").mkdir(parents=True, exist_ok=True)

    ENGINE_PATH.write_text(ENGINE_CODE, encoding="utf-8")
    RUNNER_PATH.write_text(RUNNER_CODE, encoding="utf-8")

    print()
    print("=" * 72)
    print("IPHONE INGEST ENGINE BUILT")
    print("=" * 72)
    print(f"Wrote: {ENGINE_PATH}")
    print(f"Wrote: {RUNNER_PATH}")
    print()
    print("Next command:")
    print("cd /Volumes/DevDrive/Portable_Python")
    print("source .venv-mac/bin/activate")
    print("python3 LifeOS/life_os_graph_starter/scripts/run_iphone_ingest.py")
    print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())