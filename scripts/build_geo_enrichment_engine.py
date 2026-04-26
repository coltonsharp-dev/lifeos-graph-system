#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path


ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")
ENGINE_PATH = ROOT / "engines" / "geo_context_enrich.py"
RUNNER_PATH = ROOT / "scripts" / "run_geo_enrichment.py"


ENGINE_CODE = r'''#!/usr/bin/env python3

from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent.parent

NORMALIZED_DIR = ROOT / "intake" / "normalized" / "iphone"
ENRICHED_DIR = ROOT / "intake" / "enriched" / "iphone"
WEATHER_CACHE_DIR = ROOT / "intake" / "cache" / "weather"
CAPTURE_CONTENT_DIR = ROOT / "content" / "captures" / "iphone"

OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def ensure_dirs() -> None:
    ENRICHED_DIR.mkdir(parents=True, exist_ok=True)
    WEATHER_CACHE_DIR.mkdir(parents=True, exist_ok=True)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def round_coord(value: Any, digits: int = 4) -> float | None:
    if not isinstance(value, (int, float)):
        return None
    if math.isnan(float(value)):
        return None
    return round(float(value), digits)


def build_cache_key(latitude: float, longitude: float, date_key: str) -> str:
    return f"{latitude:.4f}_{longitude:.4f}_{date_key}"


def get_weather_cache_path(latitude: float, longitude: float, date_key: str) -> Path:
    return WEATHER_CACHE_DIR / f"{build_cache_key(latitude, longitude, date_key)}.json"


def should_use_archive(date_key: str) -> bool:
    try:
        target = datetime.strptime(date_key, "%Y-%m-%d").date()
        today = datetime.now().date()
        return target < today
    except ValueError:
        return False


def fetch_weather(latitude: float, longitude: float, date_key: str) -> dict[str, Any]:
    cache_path = get_weather_cache_path(latitude, longitude, date_key)

    if cache_path.exists():
        cached = read_json(cache_path)
        cached["cache_hit"] = True
        return cached

    use_archive = should_use_archive(date_key)
    base_url = OPEN_METEO_ARCHIVE_URL if use_archive else OPEN_METEO_FORECAST_URL

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": date_key,
        "end_date": date_key,
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "auto",
        "daily": ",".join([
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "wind_speed_10m_max",
        ]),
        "hourly": ",".join([
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "wind_speed_10m",
        ]),
    }

    if not use_archive:
        params["daily"] += ",uv_index_max"

    url = base_url + "?" + urllib.parse.urlencode(params)

    with urllib.request.urlopen(url, timeout=20) as response:
        payload = json.loads(response.read().decode("utf-8"))

    weather = {
        "provider": "open-meteo",
        "source_url": url,
        "cache_hit": False,
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "date": date_key,
        "latitude": latitude,
        "longitude": longitude,
        "mode": "archive" if use_archive else "forecast",
        "raw": payload,
        "summary": summarize_weather_payload(payload),
    }

    write_json(cache_path, weather)
    return weather


def summarize_weather_payload(payload: dict[str, Any]) -> dict[str, Any]:
    daily = payload.get("daily", {})
    hourly = payload.get("hourly", {})

    def first_value(key: str):
        values = daily.get(key)
        if isinstance(values, list) and values:
            return values[0]
        return None

    temperatures = hourly.get("temperature_2m", [])
    humidities = hourly.get("relative_humidity_2m", [])
    wind_speeds = hourly.get("wind_speed_10m", [])
    precipitation = hourly.get("precipitation", [])

    return {
        "temperature_max_f": first_value("temperature_2m_max"),
        "temperature_min_f": first_value("temperature_2m_min"),
        "precipitation_sum_in": first_value("precipitation_sum"),
        "wind_speed_max_mph": first_value("wind_speed_10m_max"),
        "uv_index_max": first_value("uv_index_max"),
        "hourly_avg_temperature_f": average(temperatures),
        "hourly_avg_humidity": average(humidities),
        "hourly_avg_wind_speed_mph": average(wind_speeds),
        "hourly_total_precipitation_in": round(sum_number_list(precipitation), 3),
    }


def average(values: list[Any]) -> float | None:
    nums = [float(v) for v in values if isinstance(v, (int, float))]
    if not nums:
        return None
    return round(sum(nums) / len(nums), 2)


def sum_number_list(values: list[Any]) -> float:
    nums = [float(v) for v in values if isinstance(v, (int, float))]
    return sum(nums)


def discover_normalized_records() -> list[Path]:
    if not NORMALIZED_DIR.exists():
        return []
    return sorted(NORMALIZED_DIR.rglob("*.json"))


def enrich_record(record: dict[str, Any]) -> dict[str, Any]:
    date_key = record.get("date")
    location = record.get("location", {})
    latitude = round_coord(location.get("latitude"), 4)
    longitude = round_coord(location.get("longitude"), 4)

    enriched = dict(record)
    enriched["context"] = {
        "geo": {
            "latitude_rounded": latitude,
            "longitude_rounded": longitude,
            "location_label": location.get("label"),
        },
        "weather": None,
        "enrichment_status": "not_enriched",
        "enriched_at": datetime.now().isoformat(timespec="seconds"),
    }

    if not date_key or latitude is None or longitude is None:
        enriched["context"]["enrichment_status"] = "missing_coordinates_or_date"
        return enriched

    try:
        weather = fetch_weather(latitude, longitude, date_key)
        enriched["context"]["weather"] = weather
        enriched["context"]["enrichment_status"] = "enriched"
    except Exception as exc:
        enriched["context"]["enrichment_status"] = "weather_fetch_failed"
        enriched["context"]["weather_error"] = str(exc)

    return enriched


def write_enriched_record(record: dict[str, Any]) -> Path:
    date_key = record.get("date") or "unknown-date"
    record_id = record.get("id") or f"unknown-{datetime.now().timestamp()}"
    path = ENRICHED_DIR / date_key / f"{record_id}.json"
    write_json(path, record)
    return path


def group_by_date(records: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in records:
        grouped[record.get("date") or "unknown-date"].append(record)
    return dict(grouped)


def weather_summaries(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summaries = []
    for record in records:
        weather = record.get("context", {}).get("weather")
        if isinstance(weather, dict):
            summary = weather.get("summary", {})
            if isinstance(summary, dict):
                summaries.append(summary)
    return summaries


def avg_from_summaries(summaries: list[dict[str, Any]], key: str) -> float | None:
    return average([item.get(key) for item in summaries])


def max_from_summaries(summaries: list[dict[str, Any]], key: str):
    nums = [item.get(key) for item in summaries if isinstance(item.get(key), (int, float))]
    if not nums:
        return None
    return max(nums)


def min_from_summaries(summaries: list[dict[str, Any]], key: str):
    nums = [item.get(key) for item in summaries if isinstance(item.get(key), (int, float))]
    if not nums:
        return None
    return min(nums)


def update_daily_capture_node(date_key: str, records: list[dict[str, Any]]) -> bool:
    node_path = CAPTURE_CONTENT_DIR / f"iphone-capture-{date_key}.md"
    if not node_path.exists():
        return False

    text = node_path.read_text(encoding="utf-8")
    summaries = weather_summaries(records)

    if summaries:
        weather_block = build_weather_callout(date_key, records, summaries)
    else:
        weather_block = build_no_weather_callout(date_key, records)

    marker = "> [!weather]"
    if marker in text:
        before = text.split(marker, 1)[0].rstrip()
        text = before + "\n\n" + weather_block + "\n"
    else:
        text = text.rstrip() + "\n\n" + weather_block + "\n"

    node_path.write_text(text, encoding="utf-8")
    return True


def build_weather_callout(date_key: str, records: list[dict[str, Any]], summaries: list[dict[str, Any]]) -> str:
    avg_temp = avg_from_summaries(summaries, "hourly_avg_temperature_f")
    high_temp = max_from_summaries(summaries, "temperature_max_f")
    low_temp = min_from_summaries(summaries, "temperature_min_f")
    avg_humidity = avg_from_summaries(summaries, "hourly_avg_humidity")
    max_wind = max_from_summaries(summaries, "wind_speed_max_mph")
    total_precip = round(sum_number_list([s.get("precipitation_sum_in") for s in summaries]), 3)
    max_uv = max_from_summaries(summaries, "uv_index_max")

    enriched_count = len([
        r for r in records
        if r.get("context", {}).get("enrichment_status") == "enriched"
    ])

    return f"""> [!weather]
> ## 🌤️ Weather Context
> - Date: {date_key}
> - Enriched Records: {enriched_count}
> - Average Temperature: {blank_if_none(avg_temp)}°F
> - High Temperature: {blank_if_none(high_temp)}°F
> - Low Temperature: {blank_if_none(low_temp)}°F
> - Average Humidity: {blank_if_none(avg_humidity)}%
> - Max Wind Speed: {blank_if_none(max_wind)} mph
> - Total Precipitation: {blank_if_none(total_precip)} in
> - Max UV Index: {blank_if_none(max_uv)}
>
> [!source]
> Weather data enriched through Open-Meteo using rounded latitude/longitude from iPhone capture telemetry.
"""


def build_no_weather_callout(date_key: str, records: list[dict[str, Any]]) -> str:
    failed = len([
        r for r in records
        if r.get("context", {}).get("enrichment_status") != "enriched"
    ])

    return f"""> [!weather]
> ## 🌤️ Weather Context
> - Date: {date_key}
> - Status: Not enriched
> - Failed / Missing Records: {failed}
>
> [!source]
> Weather enrichment could not be completed for this date. Check enriched JSON records for error details.
"""


def blank_if_none(value: Any) -> Any:
    if value is None:
        return ""
    return value


def main() -> int:
    ensure_dirs()

    print()
    print("=" * 72)
    print("GEO CONTEXT ENRICHMENT")
    print("=" * 72)
    print(f"Root: {ROOT}")
    print(f"Normalized source: {NORMALIZED_DIR}")
    print(f"Enriched output: {ENRICHED_DIR}")
    print()

    record_paths = discover_normalized_records()
    enriched_records: list[dict[str, Any]] = []
    written_paths: list[Path] = []

    for path in record_paths:
        try:
            record = read_json(path)
            enriched = enrich_record(record)
            output_path = write_enriched_record(enriched)
            enriched_records.append(enriched)
            written_paths.append(output_path)
        except Exception as exc:
            print(f"ERROR enriching {path}: {exc}")

    grouped = group_by_date(enriched_records)
    updated_nodes = 0

    for date_key, records in grouped.items():
        if update_daily_capture_node(date_key, records):
            updated_nodes += 1

    enriched_count = len([
        r for r in enriched_records
        if r.get("context", {}).get("enrichment_status") == "enriched"
    ])

    failed_count = len(enriched_records) - enriched_count

    print(f"Normalized records discovered: {len(record_paths)}")
    print(f"Enriched records written: {len(written_paths)}")
    print(f"Successful enrichments: {enriched_count}")
    print(f"Failed / incomplete enrichments: {failed_count}")
    print(f"Daily capture nodes updated: {updated_nodes}")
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
GEO_ENGINE = ROOT / "engines" / "geo_context_enrich.py"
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
        run_script("STEP 1: GEO / WEATHER ENRICHMENT", GEO_ENGINE)
        run_script("STEP 2: REBUILD GRAPH SYSTEM", GRAPH_RUNNER)

        print()
        print("=" * 72)
        print("GEO ENRICHMENT PIPELINE COMPLETE")
        print("=" * 72)
        print(f"Enriched records: {ROOT / 'intake' / 'enriched' / 'iphone'}")
        print(f"Weather cache: {ROOT / 'intake' / 'cache' / 'weather'}")
        print()

        return 0

    except Exception as exc:
        print()
        print("=" * 72)
        print("GEO ENRICHMENT PIPELINE FAILED")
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
    (ROOT / "intake" / "enriched" / "iphone").mkdir(parents=True, exist_ok=True)
    (ROOT / "intake" / "cache" / "weather").mkdir(parents=True, exist_ok=True)

    ENGINE_PATH.write_text(ENGINE_CODE, encoding="utf-8")
    RUNNER_PATH.write_text(RUNNER_CODE, encoding="utf-8")

    print()
    print("=" * 72)
    print("GEO ENRICHMENT ENGINE BUILT")
    print("=" * 72)
    print(f"Wrote: {ENGINE_PATH}")
    print(f"Wrote: {RUNNER_PATH}")
    print()
    print("Next command:")
    print("cd /Volumes/DevDrive/Portable_Python")
    print("source .venv-mac/bin/activate")
    print("python3 LifeOS/life_os_graph_starter/scripts/run_geo_enrichment.py")
    print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())