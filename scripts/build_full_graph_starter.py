import os
from pathlib import Path
import json
from datetime import datetime

# -----------------------------
# AUTO-DETECT ROOT
# -----------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent  # life_os_graph_starter

print(f"\n🔧 Using root: {ROOT}\n")

# -----------------------------
# REQUIRED STRUCTURE
# -----------------------------
REQUIRED_DIRS = [
    "cache",
    "config",
    "content/projects",
    "content/lessons",
    "content/people",
    "content/systems",
    "content/references",
    "content/artifacts",
    "journal/2026",
    "templates",
    "engines"
]

# -----------------------------
# CREATE DIRECTORIES
# -----------------------------
for d in REQUIRED_DIRS:
    path = ROOT / d
    path.mkdir(parents=True, exist_ok=True)

# -----------------------------
# DEFAULT CONFIG
# -----------------------------
config_path = ROOT / "config/graph-config.json"

if not config_path.exists():
    config_data = {
        "content_roots": ["content", "journal"],
        "ignore_dirs": [".git", "node_modules", "_build", "_archive"],
        "allowed_relations": [
            "related_to",
            "part_of",
            "supports",
            "depends_on",
            "assigned_to",
            "references",
            "embeds"
        ]
    }

    with open(config_path, "w") as f:
        json.dump(config_data, f, indent=2)

    print("✅ Created graph-config.json")

# -----------------------------
# CACHE FILES
# -----------------------------
cache_files = [
    "nodes.json",
    "edges.json",
    "backlinks.json",
    "validation_report.json"
]

for file in cache_files:
    p = ROOT / "cache" / file
    if not p.exists():
        with open(p, "w") as f:
            json.dump([], f, indent=2)

# -----------------------------
# TEMPLATE FILE
# -----------------------------
template_path = ROOT / "templates/node-template.md"

if not template_path.exists():
    template_content = f"""---
id: example-node
type: project
title: Example Node
created: {datetime.now().date()}
updated: {datetime.now().date()}
tags: []
---

# Example Node

## Summary
Describe this node.

## Links
- [[another-node]]

## Notes
Content here.
"""
    with open(template_path, "w") as f:
        f.write(template_content)

    print("✅ Created node template")

# -----------------------------
# DONE
# -----------------------------
print("\n🚀 Graph Starter System Ready")
print("Next Step → Build graph_parser.py\n")