#!/usr/bin/env python3

from __future__ import annotations

import json
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any


SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent

CONFIG_PATH = ROOT / "config" / "graph-config.json"
CACHE_DIR = ROOT / "cache"


REQUIRED_FIELDS = ["id", "type", "title", "created", "updated"]

DEFAULT_ALLOWED_RELATIONS = [
    "related_to",
    "references",
    "supports",
    "blocks",
    "part_of",
    "contains",
    "parent_of",
    "child_of",
    "next",
    "previous",
    "depends_on",
    "generated_from",
    "generates",
    "assigned_to",
    "owned_by",
    "collaborates_with",
    "logged_on",
    "happened_on",
    "planned_for",
    "embeds",
]

DEFAULT_CONFIG = {
    "content_roots": ["content", "journal"],
    "ignore_dirs": [".git", "node_modules", "_build", "_archive", "__pycache__"],
    "allowed_relations": DEFAULT_ALLOWED_RELATIONS,
}

# Full token patterns:
# [[target]]
# [[target|alias]]
# [[target#anchor]]
# [[target#anchor|alias]]
# ![[target]]
# ![[target#anchor]]
LINK_TOKEN_RE = re.compile(r'(!)?\[\[([^\]\n]+)\]\]')
TYPED_RELATION_RE = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s*$')


@dataclass
class ParseWarning:
    kind: str
    message: str
    path: str
    line: int | None = None


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with CONFIG_PATH.open("w", encoding="utf-8") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        return DEFAULT_CONFIG

    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)

    merged = DEFAULT_CONFIG.copy()
    merged.update(data or {})
    return merged


def ensure_cache_dir() -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)


def write_json(path: Path, data: Any) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def parse_scalar(value: str) -> Any:
    stripped = value.strip()
    if stripped.lower() == "true":
        return True
    if stripped.lower() == "false":
        return False
    if stripped.lower() == "null":
        return None
    return stripped.strip('"').strip("'")


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    if not text.startswith("---\n"):
        return {}, text

    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text

    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break

    if end_idx is None:
        return {}, text

    fm_lines = lines[1:end_idx]
    body_lines = lines[end_idx + 1 :]

    frontmatter: dict[str, Any] = {}
    current_key: str | None = None
    current_list: list[str] | None = None

    for raw_line in fm_lines:
        if not raw_line.strip():
            continue

        if raw_line.startswith("  - ") or raw_line.startswith("- "):
            if current_key is not None and current_list is not None:
                item = raw_line.split("-", 1)[1].strip()
                current_list.append(item)
            continue

        if ":" in raw_line:
            key, value = raw_line.split(":", 1)
            key = key.strip()
            value = value.strip()

            if value == "":
                # Possible list block follows
                current_key = key
                current_list = []
                frontmatter[current_key] = current_list
            else:
                current_key = None
                current_list = None
                frontmatter[key] = parse_scalar(value)

    return frontmatter, "\n".join(body_lines)


def normalize_link_target(raw: str) -> tuple[str, str | None, str | None]:
    """
    Returns: (target_id, anchor, alias)
    Parses:
      target
      target|alias
      target#anchor
      target#anchor|alias
    """
    alias = None
    anchor = None
    target = raw.strip()

    if "|" in target:
        target, alias = target.split("|", 1)
        target = target.strip()
        alias = alias.strip()

    if "#" in target:
        target, anchor = target.split("#", 1)
        target = target.strip()
        anchor = anchor.strip()

    return target, anchor, alias


def get_relative_path(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def should_ignore_path(path: Path, ignore_dirs: set[str]) -> bool:
    return any(part in ignore_dirs for part in path.parts)


def discover_markdown_files(content_roots: list[str], ignore_dirs: set[str]) -> list[Path]:
    files: list[Path] = []
    for root_name in content_roots:
        root_path = ROOT / root_name
        if not root_path.exists():
            continue

        for path in root_path.rglob("*.md"):
            if should_ignore_path(path, ignore_dirs):
                continue
            files.append(path)

    return sorted(files)


def extract_title_from_body(body: str) -> str | None:
    for line in body.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def validate_frontmatter(frontmatter: dict[str, Any], path: Path) -> list[ParseWarning]:
    warnings: list[ParseWarning] = []
    rel = get_relative_path(path)

    for field in REQUIRED_FIELDS:
        if field not in frontmatter or frontmatter[field] in ("", None, []):
            warnings.append(
                ParseWarning(
                    kind="missing_required_field",
                    message=f"Missing required frontmatter field: {field}",
                    path=rel,
                    line=None,
                )
            )

    return warnings


def parse_links_from_body(
    body: str,
    source_id: str,
    source_path: Path,
    allowed_relations: set[str],
) -> tuple[list[dict[str, Any]], list[ParseWarning]]:
    edges: list[dict[str, Any]] = []
    warnings: list[ParseWarning] = []
    rel_path = get_relative_path(source_path)

    for line_number, line in enumerate(body.splitlines(), start=1):
        for match in LINK_TOKEN_RE.finditer(line):
            is_embed = bool(match.group(1))
            raw_inner = match.group(2).strip()

            target_id, target_anchor, alias = normalize_link_target(raw_inner)

            relation = "embeds" if is_embed else "related_to"

            tail = line[match.end() :]

            if not is_embed:
                typed_match = re.match(r"\s*::\s*([A-Za-z_][A-Za-z0-9_]*)", tail)
                if typed_match:
                    parsed_relation = typed_match.group(1).strip()
                    if parsed_relation in allowed_relations:
                        relation = parsed_relation
                    else:
                        warnings.append(
                            ParseWarning(
                                kind="invalid_relation",
                                message=f"Invalid relation '{parsed_relation}'",
                                path=rel_path,
                                line=line_number,
                            )
                        )
                        relation = parsed_relation

            edge = {
                "source": source_id,
                "target": target_id,
                "relation": relation,
                "display_text": alias,
                "is_embed": is_embed,
                "target_anchor": target_anchor,
                "source_path": rel_path,
                "line": line_number,
                "resolved": False,
            }
            edges.append(edge)

    return edges, warnings


def main() -> None:
    config = load_config()
    ensure_cache_dir()

    content_roots = config.get("content_roots", DEFAULT_CONFIG["content_roots"])
    ignore_dirs = set(config.get("ignore_dirs", DEFAULT_CONFIG["ignore_dirs"]))
    allowed_relations = set(config.get("allowed_relations", DEFAULT_ALLOWED_RELATIONS))

    markdown_files = discover_markdown_files(content_roots, ignore_dirs)

    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    warnings: list[ParseWarning] = []

    id_to_node: dict[str, dict[str, Any]] = {}
    duplicate_ids: dict[str, list[str]] = defaultdict(list)

    # Pass 1: discover nodes
    for path in markdown_files:
        text = path.read_text(encoding="utf-8")
        frontmatter, body = parse_frontmatter(text)
        rel_path = get_relative_path(path)

        warnings.extend(validate_frontmatter(frontmatter, path))

        node_id = frontmatter.get("id")
        node_type = frontmatter.get("type")
        title = frontmatter.get("title") or extract_title_from_body(body) or path.stem

        node = {
            "id": node_id,
            "type": node_type,
            "title": title,
            "path": rel_path,
            "status": frontmatter.get("status"),
            "created": frontmatter.get("created"),
            "updated": frontmatter.get("updated"),
            "tags": frontmatter.get("tags", []) if isinstance(frontmatter.get("tags", []), list) else [],
            "outgoing_count": 0,
            "incoming_count": 0,
        }
        nodes.append(node)

        if node_id:
            if node_id in id_to_node:
                duplicate_ids[node_id].append(rel_path)
            else:
                id_to_node[node_id] = node

    # Report duplicates
    for node_id, dup_paths in duplicate_ids.items():
        original_path = id_to_node[node_id]["path"] if node_id in id_to_node else "unknown"
        all_paths = [original_path] + dup_paths
        for p in all_paths:
            warnings.append(
                ParseWarning(
                    kind="duplicate_id",
                    message=f"Duplicate id '{node_id}' found in: {', '.join(all_paths)}",
                    path=p,
                    line=None,
                )
            )

    # Pass 2: parse edges
    for path in markdown_files:
        text = path.read_text(encoding="utf-8")
        frontmatter, body = parse_frontmatter(text)
        source_id = frontmatter.get("id")
        if not source_id:
            continue

        file_edges, file_warnings = parse_links_from_body(
            body=body,
            source_id=source_id,
            source_path=path,
            allowed_relations=allowed_relations,
        )
        edges.extend(file_edges)
        warnings.extend(file_warnings)

    # Pass 3: resolve edges
    for edge in edges:
        if edge["target"] in id_to_node:
            edge["resolved"] = True
        else:
            warnings.append(
                ParseWarning(
                    kind="unresolved_link",
                    message=f"Unresolved link target '{edge['target']}'",
                    path=edge["source_path"],
                    line=edge["line"],
                )
            )

    # Pass 4: compute counts
    outgoing_counts: dict[str, int] = defaultdict(int)
    incoming_counts: dict[str, int] = defaultdict(int)
    backlinks: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for edge in edges:
        outgoing_counts[edge["source"]] += 1
        incoming_counts[edge["target"]] += 1
        backlinks[edge["target"]].append(
            {
                "source": edge["source"],
                "relation": edge["relation"],
                "line": edge["line"],
                "source_path": edge["source_path"],
                "resolved": edge["resolved"],
            }
        )

    for node in nodes:
        node_id = node.get("id")
        if node_id:
            node["outgoing_count"] = outgoing_counts.get(node_id, 0)
            node["incoming_count"] = incoming_counts.get(node_id, 0)

    # Stable sort for clean output
    nodes = sorted(nodes, key=lambda n: ((n.get("type") or ""), (n.get("id") or ""), n["path"]))
    edges = sorted(
        edges,
        key=lambda e: (e["source"], e["target"], e["relation"], e["source_path"], e["line"]),
    )
    backlinks = dict(
        sorted(
            (
                target,
                sorted(items, key=lambda x: (x["relation"], x["source"], x["line"])),
            )
            for target, items in backlinks.items()
        )
    )

    validation_report = {
        "root": str(ROOT),
        "content_roots": content_roots,
        "file_count": len(markdown_files),
        "node_count": len(nodes),
        "edge_count": len(edges),
        "warning_count": len(warnings),
        "warnings": [
            {
                "kind": w.kind,
                "message": w.message,
                "path": w.path,
                "line": w.line,
            }
            for w in warnings
        ],
    }

    # Write outputs
    write_json(CACHE_DIR / "nodes.json", nodes)
    write_json(CACHE_DIR / "edges.json", edges)
    write_json(CACHE_DIR / "backlinks.json", backlinks)
    write_json(CACHE_DIR / "validation_report.json", validation_report)

    print()
    print("Graph parse complete.")
    print(f"Root: {ROOT}")
    print(f"Files scanned: {len(markdown_files)}")
    print(f"Nodes: {len(nodes)}")
    print(f"Edges: {len(edges)}")
    print(f"Warnings: {len(warnings)}")
    print()
    print(f"Wrote: {CACHE_DIR / 'nodes.json'}")
    print(f"Wrote: {CACHE_DIR / 'edges.json'}")
    print(f"Wrote: {CACHE_DIR / 'backlinks.json'}")
    print(f"Wrote: {CACHE_DIR / 'validation_report.json'}")
    print()


if __name__ == "__main__":
    main()