#!/usr/bin/env python3

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SCRIPTS_DIR = ROOT / "scripts"
ENGINES_DIR = ROOT / "engines"

BUILDER_PATH = SCRIPTS_DIR / "build_full_graph_starter.py"
PARSER_PATH = ENGINES_DIR / "graph_parser.py"


def run_step(step_name: str, script_path: Path) -> None:
    print()
    print("=" * 72)
    print(f"{step_name}")
    print(f"Running: {script_path}")
    print("=" * 72)
    print()

    if not script_path.exists():
        raise FileNotFoundError(f"Missing required script: {script_path}")

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=str(ROOT),
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"{step_name} failed with exit code {result.returncode}: {script_path}"
        )


def print_summary() -> None:
    cache_dir = ROOT / "cache"
    expected_outputs = [
        cache_dir / "nodes.json",
        cache_dir / "edges.json",
        cache_dir / "backlinks.json",
        cache_dir / "validation_report.json",
    ]

    print()
    print("=" * 72)
    print("GRAPH SYSTEM COMPLETE")
    print("=" * 72)
    print(f"Root: {ROOT}")
    print()

    for output_path in expected_outputs:
        status = "OK" if output_path.exists() else "MISSING"
        print(f"[{status}] {output_path}")

    print()
    print("Next useful commands:")
    print(f"  code {cache_dir}")
    print(f"  cat {cache_dir / 'validation_report.json'}")
    print()


def main() -> int:
    print()
    print("=" * 72)
    print("LIFE OS GRAPH SYSTEM LAUNCHER")
    print("=" * 72)
    print(f"Root: {ROOT}")
    print()

    try:
        run_step("STEP 1: BUILD GRAPH STARTER", BUILDER_PATH)
        run_step("STEP 2: PARSE GRAPH", PARSER_PATH)
        print_summary()
        return 0

    except Exception as exc:
        print()
        print("=" * 72)
        print("GRAPH SYSTEM FAILED")
        print("=" * 72)
        print(f"Error: {exc}")
        print()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())