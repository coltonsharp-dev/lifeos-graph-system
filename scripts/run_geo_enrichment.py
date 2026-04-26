#!/usr/bin/env python3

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
