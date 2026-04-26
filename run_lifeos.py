#!/usr/bin/env python3

from __future__ import annotations

import subprocess
import sys
import webbrowser
from pathlib import Path


ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")

IPHONE_INGEST = ROOT / "engines" / "iphone_capture_ingest.py"
GEO_ENRICH = ROOT / "engines" / "geo_context_enrich.py"
LOCATION_CLUSTER = ROOT / "scripts" / "build_location_cluster_engine.py"
GRAPH_RUNNER = ROOT / "run_graph_system.py"
GRAPH_VIEWER_SERVER = ROOT / "serve_graph_viewer.py"

VIEWER_URL = "http://127.0.0.1:8010/graph-viewer.html"


def run_script(label: str, script_path: Path) -> None:
    print()
    print("=" * 72)
    print(label)
    print("=" * 72)
    print(f"Running: {script_path}")
    print()

    if not script_path.exists():
        raise FileNotFoundError(f"Missing script: {script_path}")

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(ROOT),
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(f"{label} failed with exit code {result.returncode}")


def start_viewer_server() -> subprocess.Popen:
    print()
    print("=" * 72)
    print("STEP 5: START GRAPH VIEWER SERVER")
    print("=" * 72)
    print(f"Starting: {GRAPH_VIEWER_SERVER}")
    print(f"Opening: {VIEWER_URL}")
    print()

    if not GRAPH_VIEWER_SERVER.exists():
        raise FileNotFoundError(f"Missing viewer server: {GRAPH_VIEWER_SERVER}")

    process = subprocess.Popen(
        [sys.executable, str(GRAPH_VIEWER_SERVER)],
        cwd=str(ROOT),
    )

    webbrowser.open(VIEWER_URL)
    return process


def main() -> int:
    print()
    print("=" * 72)
    print("LIFEOS FULL PIPELINE LAUNCHER")
    print("=" * 72)
    print(f"Root: {ROOT}")
    print()

    try:
        run_script("STEP 1: INGEST IPHONE CAPTURES", IPHONE_INGEST)
        run_script("STEP 2: GEO / WEATHER ENRICHMENT", GEO_ENRICH)
        run_script("STEP 3: LOCATION CLUSTERING", LOCATION_CLUSTER)
        run_script("STEP 4: REBUILD GRAPH SYSTEM", GRAPH_RUNNER)

        server_process = start_viewer_server()

        print()
        print("=" * 72)
        print("LIFEOS RUNNING")
        print("=" * 72)
        print(f"Viewer: {VIEWER_URL}")
        print()
        print("Keep this terminal open while using the viewer.")
        print("Press Control+C here to stop the server.")
        print()

        try:
            server_process.wait()
        except KeyboardInterrupt:
            print()
            print("Stopping LifeOS viewer server...")
            server_process.terminate()
            server_process.wait(timeout=5)

        return 0

    except Exception as exc:
        print()
        print("=" * 72)
        print("LIFEOS FAILED")
        print("=" * 72)
        print(f"Error: {exc}")
        print()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())