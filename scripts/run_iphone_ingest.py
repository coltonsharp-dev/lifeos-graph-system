#!/usr/bin/env python3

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
