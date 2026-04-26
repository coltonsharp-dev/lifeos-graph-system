#!/usr/bin/env python3

from __future__ import annotations

import json
import re
import subprocess
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs


ROOT = Path(__file__).resolve().parent
UI_DIR = ROOT / "ui"
CACHE_DIR = ROOT / "cache"
ENRICHED_IPHONE_DIR = ROOT / "intake" / "enriched" / "iphone"


class GraphViewerHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(UI_DIR), **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        route = parsed.path

        if route.startswith("/api/graph"):
            self.serve_graph_payload()
            return

        if route.startswith("/api/open"):
            self.open_in_vscode(parsed)
            return

        if route.startswith("/api/enrichment"):
            self.serve_enrichment_payload(parsed)
            return

        if route.startswith("/api/node-summary"):
            self.serve_node_summary(parsed)
            return

        if route in ("/", "/graph-viewer", "/graph-viewer.html"):
            self.path = "/graph-viewer.html"

        return super().do_GET()

    def serve_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def serve_graph_payload(self):
        payload = {
            "nodes": self.read_json_file(CACHE_DIR / "nodes.json", []),
            "edges": self.read_json_file(CACHE_DIR / "edges.json", []),
            "backlinks": self.read_json_file(CACHE_DIR / "backlinks.json", {}),
            "validation_report": self.read_json_file(CACHE_DIR / "validation_report.json", {}),
            "root": str(ROOT),
        }
        self.serve_json(payload)

    def serve_node_summary(self, parsed):
        params = parse_qs(parsed.query)
        node_path = params.get("path", [None])[0]

        if not node_path:
            self.serve_json({"ok": False, "error": "Missing path"}, status=400)
            return

        full_path = ROOT / node_path

        if not full_path.exists():
            self.serve_json({"ok": False, "error": f"File not found: {node_path}"}, status=404)
            return

        try:
            text = full_path.read_text(encoding="utf-8")
            summary = self.extract_callout(text, "[!ai-summary]")
            weather = self.extract_callout(text, "[!weather]")

            self.serve_json({
                "ok": True,
                "path": node_path,
                "has_ai_summary": bool(summary.strip()),
                "ai_summary": summary,
                "has_weather": bool(weather.strip()),
                "weather": weather,
            })
        except Exception as exc:
            self.serve_json({"ok": False, "error": str(exc)}, status=500)

    def extract_callout(self, text, marker):
        lines = text.splitlines()
        output = []
        collecting = False

        for line in lines:
            stripped = line.strip()

            if stripped.startswith("> ") and marker in stripped:
                collecting = True
                output.append(line)
                continue

            if collecting:
                if stripped.startswith("> [!") and marker not in stripped:
                    break

                if stripped.startswith("---"):
                    break

                output.append(line)

        if not output:
            return ""

        cleaned = []
        for line in output:
            clean = line
            if clean.startswith(">"):
                clean = clean[1:].lstrip()
            cleaned.append(clean)

        return "\\n".join(cleaned).strip()


    def serve_enrichment_payload(self, parsed):
        params = parse_qs(parsed.query)
        node_id = params.get("node_id", [None])[0]

        if not node_id:
            self.serve_json({"ok": False, "error": "Missing node_id"}, status=400)
            return

        date_key = self.extract_date_from_node_id(node_id)

        if not date_key:
            self.serve_json({
                "ok": True,
                "node_id": node_id,
                "has_enrichment": False,
                "message": "Node is not an iPhone daily capture node.",
                "records": [],
                "summary": {},
            })
            return

        date_dir = ENRICHED_IPHONE_DIR / date_key

        if not date_dir.exists():
            self.serve_json({
                "ok": True,
                "node_id": node_id,
                "date": date_key,
                "has_enrichment": False,
                "message": "No enriched records found for this date.",
                "records": [],
                "summary": {},
            })
            return

        records = []
        for path in sorted(date_dir.glob("*.json")):
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                record["_enriched_path"] = path.relative_to(ROOT).as_posix()
                records.append(record)
            except Exception as exc:
                records.append({
                    "_enriched_path": path.relative_to(ROOT).as_posix(),
                    "error": str(exc),
                })

        payload = {
            "ok": True,
            "node_id": node_id,
            "date": date_key,
            "has_enrichment": bool(records),
            "message": "Enrichment loaded." if records else "No enriched records found.",
            "summary": self.build_enrichment_summary(records),
            "records": records,
        }

        self.serve_json(payload)

    def extract_date_from_node_id(self, node_id):
        match = re.match(r"^iphone-capture-(\d{4}-\d{2}-\d{2})$", node_id)
        if match:
            return match.group(1)
        return None

    def build_enrichment_summary(self, records):
        enriched = [
            record for record in records
            if record.get("context", {}).get("enrichment_status") == "enriched"
        ]

        weather_summaries = []
        locations = {}
        focus_modes = {}
        devices = {}

        latest_steps = None
        latest_distance = None
        latest_battery = None

        for record in records:
            identity = record.get("identity", {})
            location = record.get("location", {})
            device_state = record.get("device_state", {})
            health = record.get("health_metrics_today", {})
            context = record.get("context", {})

            device_name = identity.get("device_name") or "Unknown"
            location_label = location.get("label") or "Unknown"
            focus_mode = device_state.get("focus_mode") or "Unknown"

            devices[device_name] = devices.get(device_name, 0) + 1
            locations[location_label] = locations.get(location_label, 0) + 1
            focus_modes[focus_mode] = focus_modes.get(focus_mode, 0) + 1

            if isinstance(health.get("total_steps"), (int, float)):
                latest_steps = health.get("total_steps")

            if isinstance(health.get("walking_running_distance_mi"), (int, float)):
                latest_distance = health.get("walking_running_distance_mi")

            if isinstance(device_state.get("battery_level"), (int, float)):
                latest_battery = device_state.get("battery_level")

            weather = context.get("weather")
            if isinstance(weather, dict):
                summary = weather.get("summary")
                if isinstance(summary, dict):
                    weather_summaries.append(summary)

        return {
            "record_count": len(records),
            "enriched_count": len(enriched),
            "failed_or_missing_count": len(records) - len(enriched),
            "latest_steps": latest_steps,
            "latest_distance_mi": latest_distance,
            "latest_battery": latest_battery,
            "devices": dict(sorted(devices.items())),
            "locations": dict(sorted(locations.items())),
            "focus_modes": dict(sorted(focus_modes.items())),
            "weather": self.summarize_weather(weather_summaries),
        }

    def summarize_weather(self, summaries):
        def nums(key):
            return [
                float(item[key]) for item in summaries
                if isinstance(item.get(key), (int, float))
            ]

        def avg(key):
            values = nums(key)
            if not values:
                return None
            return round(sum(values) / len(values), 2)

        def maxv(key):
            values = nums(key)
            return max(values) if values else None

        def minv(key):
            values = nums(key)
            return min(values) if values else None

        return {
            "average_temperature_f": avg("hourly_avg_temperature_f"),
            "high_temperature_f": maxv("temperature_max_f"),
            "low_temperature_f": minv("temperature_min_f"),
            "average_humidity": avg("hourly_avg_humidity"),
            "max_wind_speed_mph": maxv("wind_speed_max_mph"),
            "max_uv_index": maxv("uv_index_max"),
            "total_precipitation_in": round(sum(nums("precipitation_sum_in")), 3) if nums("precipitation_sum_in") else None,
        }

    def read_json_file(self, path, fallback):
        if not path.exists():
            return fallback
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return fallback

    def open_in_vscode(self, parsed):
        params = parse_qs(parsed.query)
        path_param = params.get("path", [None])[0]

        if not path_param:
            self.send_error(400, "Missing path")
            return

        full_path = ROOT / path_param

        if not full_path.exists():
            self.send_error(404, f"File not found: {full_path}")
            return

        try:
            subprocess.Popen(["open", "-a", "Visual Studio Code", str(full_path)])
        except Exception as e:
            self.send_error(500, f"Failed to open file in VS Code: {e}")
            return

        self.serve_json({"ok": True, "opened": str(full_path)})


def main() -> int:
    host = "127.0.0.1"
    port = 8010

    UI_DIR.mkdir(parents=True, exist_ok=True)

    server = ThreadingHTTPServer((host, port), GraphViewerHandler)

    print()
    print("=" * 72)
    print("LIFE OS GRAPH VIEWER SERVER")
    print("=" * 72)
    print(f"Root: {ROOT}")
    print(f"UI:   {UI_DIR}")
    print(f"API:  http://{host}:{port}/api/graph")
    print(f"Open: http://{host}:{port}/graph-viewer.html")
    print()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\\nStopping graph viewer server.\\n")
    finally:
        server.server_close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
