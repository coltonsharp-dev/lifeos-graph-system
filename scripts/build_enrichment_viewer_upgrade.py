#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path


ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")
SERVER_PATH = ROOT / "serve_graph_viewer.py"
HTML_PATH = ROOT / "ui" / "graph-viewer.html"


SERVER_CODE = r'''#!/usr/bin/env python3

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
'''


ENRICHMENT_CARD = '''          <section class="detail-card">
            <h3>Enrichment Context</h3>
            <div class="link-list" id="enrichmentList">
              <div class="empty">Select an iPhone capture node to view enrichment context.</div>
            </div>
          </section>

'''


ENRICHMENT_JS_CONST = '''    const enrichmentListEl = document.getElementById("enrichmentList");
'''


ENRICHMENT_JS_FUNCTIONS = r'''
    function renderCountMap(title, data) {
      const entries = Object.entries(data || {});
      if (!entries.length) return "";

      return `
        <div class="link-item">
          <div class="link-topline">
            <strong>${escapeHtml(title)}</strong>
            <span class="pill">${entries.length}</span>
          </div>
          ${entries.map(([key, value]) => `<div class="muted">${escapeHtml(key)}: ${escapeHtml(value)}</div>`).join("")}
        </div>
      `;
    }

    function renderValue(label, value, suffix = "") {
      const clean = value === null || value === undefined || value === "" ? "—" : `${value}${suffix}`;
      return `<div class="muted">${escapeHtml(label)}: ${escapeHtml(clean)}</div>`;
    }

    async function renderEnrichment(node) {
      if (!node) {
        enrichmentListEl.innerHTML = `<div class="empty">Select an iPhone capture node to view enrichment context.</div>`;
        return;
      }

      if (!String(node.id || "").startsWith("iphone-capture-")) {
        enrichmentListEl.innerHTML = `<div class="empty">This node has no iPhone enrichment context.</div>`;
        return;
      }

      enrichmentListEl.innerHTML = `<div class="empty">Loading enrichment context...</div>`;

      try {
        const response = await fetch(`/api/enrichment?node_id=${encodeURIComponent(node.id)}&ts=${Date.now()}`);
        if (!response.ok) {
          throw new Error(`Enrichment request failed: ${response.status}`);
        }

        const payload = await response.json();

        if (!payload.has_enrichment) {
          enrichmentListEl.innerHTML = `
            <div class="link-item">
              <div class="link-topline">
                <strong>No enrichment found</strong>
                <span class="pill warn">missing</span>
              </div>
              <div class="muted">${escapeHtml(payload.message || "No enriched records available.")}</div>
            </div>
          `;
          return;
        }

        const summary = payload.summary || {};
        const weather = summary.weather || {};

        enrichmentListEl.innerHTML = `
          <div class="link-item">
            <div class="link-topline">
              <strong>Daily Enrichment Summary</strong>
              <span class="pill good">${escapeHtml(summary.enriched_count || 0)} enriched</span>
            </div>
            ${renderValue("Date", payload.date)}
            ${renderValue("Total Records", summary.record_count)}
            ${renderValue("Failed / Missing", summary.failed_or_missing_count)}
            ${renderValue("Latest Steps", summary.latest_steps)}
            ${renderValue("Latest Distance", summary.latest_distance_mi, " mi")}
            ${renderValue("Latest Battery", summary.latest_battery, "%")}
          </div>

          <div class="link-item">
            <div class="link-topline">
              <strong>Weather Context</strong>
              <span class="pill">Open-Meteo</span>
            </div>
            ${renderValue("Average Temperature", weather.average_temperature_f, "°F")}
            ${renderValue("High Temperature", weather.high_temperature_f, "°F")}
            ${renderValue("Low Temperature", weather.low_temperature_f, "°F")}
            ${renderValue("Average Humidity", weather.average_humidity, "%")}
            ${renderValue("Max Wind Speed", weather.max_wind_speed_mph, " mph")}
            ${renderValue("Max UV Index", weather.max_uv_index)}
            ${renderValue("Total Precipitation", weather.total_precipitation_in, " in")}
          </div>

          ${renderCountMap("Locations", summary.locations)}
          ${renderCountMap("Focus Modes", summary.focus_modes)}
          ${renderCountMap("Devices", summary.devices)}

          <div class="link-item">
            <div class="link-topline">
              <strong>Enriched Record Files</strong>
              <span class="pill">${escapeHtml((payload.records || []).length)}</span>
            </div>
            ${(payload.records || []).slice(0, 8).map(record => `
              <div class="muted">${escapeHtml(record._enriched_path || record.id || "record")}</div>
            `).join("")}
          </div>
        `;
      } catch (error) {
        console.error(error);
        enrichmentListEl.innerHTML = `
          <div class="warning-item">
            <div><strong>enrichment_load_failed</strong></div>
            <div class="muted">${escapeHtml(error.message)}</div>
          </div>
        `;
      }
    }

'''


def patch_html(html: str) -> str:
    if 'id="enrichmentList"' not in html:
        marker = '''          <section class="detail-card">
            <h3>Validation Warnings</h3>'''
        html = html.replace(marker, ENRICHMENT_CARD + marker)

    if 'const enrichmentListEl = document.getElementById("enrichmentList");' not in html:
        marker = '''    const warningListEl = document.getElementById("warningList");
'''
        html = html.replace(marker, marker + ENRICHMENT_JS_CONST)

    if "async function renderEnrichment(node)" not in html:
        marker = '''    function setSelectedNode(nodeId) {
'''
        html = html.replace(marker, ENRICHMENT_JS_FUNCTIONS + marker)

    old = '''      renderMetadata(node);
      renderOutgoing(node);
      renderBacklinks(node);
      draw();
'''
    new = '''      renderMetadata(node);
      renderOutgoing(node);
      renderBacklinks(node);
      renderEnrichment(node);
      draw();
'''
    if "renderEnrichment(node);" not in html:
        html = html.replace(old, new)

    return html


def main() -> int:
    if not HTML_PATH.exists():
        raise FileNotFoundError(f"Missing graph viewer HTML: {HTML_PATH}")

    SERVER_PATH.write_text(SERVER_CODE, encoding="utf-8")
    html = HTML_PATH.read_text(encoding="utf-8")
    HTML_PATH.write_text(patch_html(html), encoding="utf-8")

    print()
    print("=" * 72)
    print("ENRICHMENT VIEWER UPGRADE BUILT")
    print("=" * 72)
    print(f"Wrote server: {SERVER_PATH}")
    print(f"Patched HTML: {HTML_PATH}")
    print()
    print("Next commands:")
    print("cd /Volumes/DevDrive/Portable_Python")
    print("source .venv-mac/bin/activate")
    print("python3 LifeOS/life_os_graph_starter/scripts/run_geo_enrichment.py")
    print("python3 LifeOS/life_os_graph_starter/serve_graph_viewer.py")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())