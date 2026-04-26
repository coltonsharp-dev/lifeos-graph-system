#!/usr/bin/env python3
"""Create the Life OS graph starter folder structure and write all starter files.

Usage:
    python scripts/bootstrap_graph_starter.py /path/to/output/life_os_graph_starter

If no output path is provided, the script creates ./life_os_graph_starter in the
current working directory.
"""

from __future__ import annotations

from pathlib import Path
import sys

FILES = {
    "GRAPH_SPEC.md": r'''# GRAPH_SPEC.md

Version: 1.0
Status: Active
Purpose: Define the markdown linking standard, parser contract, and starter graph data model for the Life OS local-first knowledge system.

This file is the canonical spec copy for the generated starter scaffold. Use the top-level project copy as the source of truth after generation.
''',
    "config/graph-config.json": r'''{
  "content_roots": ["./content", "./journal"],
  "ignore_dirs": [".git", "node_modules", "_build", "_archive", "cache"],
  "allowed_node_types": ["daily", "project", "lesson", "reference", "person", "system", "task", "artifact"],
  "allowed_relations": ["related_to", "references", "supports", "blocks", "part_of", "contains", "parent_of", "child_of", "next", "previous", "depends_on", "generated_from", "generates", "assigned_to", "owned_by", "collaborates_with", "logged_on", "happened_on", "planned_for", "embeds"],
  "default_relation": "related_to",
  "embed_relation": "embeds"
}
''',
    "templates/node-template.md": r'''---
id: replace-with-stable-id
type: project
title: Replace With Title
status: active
created: 2026-04-22
updated: 2026-04-22
tags:
  - starter
summary: Replace with a one-sentence summary.
---

# Replace With Title

## Summary
Write the main purpose of this node.

## Links
- [[related-node-id]]

## Notes
Add supporting notes here.
''',
}

DIRS = [
    "content/projects",
    "content/lessons",
    "content/people",
    "content/systems",
    "content/artifacts",
    "content/references",
    "journal/2026",
    "templates",
    "cache",
    "config",
    "engines",
    "scripts",
]


def main() -> int:
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd() / "life_os_graph_starter"
    output.mkdir(parents=True, exist_ok=True)

    for directory in DIRS:
        (output / directory).mkdir(parents=True, exist_ok=True)

    for relative_path, content in FILES.items():
        file_path = output / relative_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content.strip() + "\n", encoding="utf-8")

    print(f"Created starter scaffold at: {output}")
    print("Note: this bootstrap script writes the core scaffold files. Copy the sample vault markdown files from the packaged starter if you want the full demo content.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
