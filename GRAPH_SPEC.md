# GRAPH_SPEC.md

Version: 1.0
Status: Active
Purpose: Define the markdown linking standard, parser contract, and starter graph data model for the Life OS local-first knowledge system.

## 1. System Goal

This system treats markdown files as graph nodes. Each file is a typed document with stable identity, structured metadata, and explicit links to other files.

The graph layer must support:
- backlinks
- graph visualization
- unresolved links
- navigation history
- future self-hosting and NAS migration

The graph is built from markdown files, not from a separate proprietary database.

## 2. Design Principles

1. Local-first
2. Human-readable source files
3. Stable identity independent of file name
4. Small files with strict linking
5. Deterministic parsing over fuzzy inference
6. Typed nodes and typed edges
7. Graph cache can always be rebuilt from source markdown

## 3. Canonical File Contract

Every markdown file must begin with YAML frontmatter.

Required fields:
- id
- type
- title
- created
- updated

Optional fields:
- status
- tags
- links
- summary

Example:

```markdown
---
id: lesson-week35-day1
type: lesson
title: Week 35 Day 1
status: active
created: 2026-04-22
updated: 2026-04-22
tags:
  - science
  - ocean
links:
  - week-35
  - ocean-conservation
summary: Launch lesson for the ocean conservation project.
---

# Week 35 Day 1

## Links
- [[week-35]]::part_of
- [[ocean-conservation]]::supports
- [[student-group-a]]::assigned_to
```

## 4. Identity Rules

- `id` is the canonical identity for a node.
- File names may change.
- Titles may change.
- Graph resolution must use `id`, not file path or title.
- Duplicate IDs are invalid and must raise a parser warning or error.

## 5. Node Types

Initial allowed node types:
- daily
- project
- lesson
- reference
- person
- system
- task
- artifact

These types are enough for the first version of the system and can be extended later.

## 6. Directory Guidance

Paths are organizational only. Meaning should come from metadata and links.

Recommended starter layout:

```text
/content
  /projects
  /lessons
  /people
  /systems
  /artifacts
  /references
/journal
/templates
/cache
/config
/engines
/scripts
```

## 7. Link Syntax Standard

### 7.1 Basic wiki links

```markdown
[[week-35]]
```

Meaning:
- target node id = `week-35`
- default relation = `related_to`

### 7.2 Aliased wiki links

```markdown
[[week-35|Week 35 Overview]]
```

Meaning:
- target node id = `week-35`
- display label = `Week 35 Overview`
- relation = `related_to`

### 7.3 Anchored links

```markdown
[[week-35#objectives]]
[[week-35#objectives|Objectives]]
```

Meaning:
- target node id = `week-35`
- target anchor = `objectives`

Anchors are supported in the parser contract but do not need full UI support in the first graph version.

### 7.4 Embedded links

```markdown
![[week-35]]
![[week-35#objectives]]
```

Meaning:
- target node id = `week-35`
- relation = `embeds`

### 7.5 Typed relation links

```markdown
[[week-35]]::part_of
[[student-group-a]]::assigned_to
[[ocean-conservation|Ocean Project]]::supports
```

Meaning:
- relation is explicit and overrides the default `related_to`

## 8. Allowed Edge Relations

Initial allowed relation types:

Generic:
- related_to
- references
- supports
- blocks

Structure:
- part_of
- contains
- parent_of
- child_of

Workflow:
- next
- previous
- depends_on
- generated_from
- generates

People and assignment:
- assigned_to
- owned_by
- collaborates_with

Time and planning:
- logged_on
- happened_on
- planned_for

System:
- embeds

If a relation is not recognized, the parser should warn.

## 9. Tags

Tags are lightweight metadata for filtering only.

Rules:
- tags are not graph nodes by default
- tags should not replace explicit graph links
- tags may be used for filtering in the UI

Example:

```yaml
tags:
  - science
  - priority-high
  - active
```

## 10. Authoring Rules

1. One file = one primary concept.
2. Every file must have a stable `id`.
3. Prefer `[[id]]` over plain text references.
4. Use typed links when the relationship matters.
5. Avoid giant catch-all files.
6. Use hub notes to route to smaller notes.
7. Do not rely on folders alone for semantics.

## 11. Parser Scope

The parser scans configured markdown roots and ignores generated or irrelevant directories.

Example config:

```json
{
  "content_roots": ["./content", "./journal"],
  "ignore_dirs": [".git", "node_modules", "_build", "_archive", "cache"]
}
```

## 12. Parser Output Files

The parser must produce:
- `cache/nodes.json`
- `cache/edges.json`
- `cache/backlinks.json`
- `cache/validation_report.json`

### 12.1 nodes.json shape

```json
[
  {
    "id": "week-35",
    "type": "project",
    "title": "Week 35",
    "path": "content/projects/week-35.md",
    "status": "active",
    "created": "2026-04-22",
    "updated": "2026-04-22",
    "tags": ["science", "week"],
    "summary": "Weekly project hub.",
    "outgoing_count": 3,
    "incoming_count": 2
  }
]
```

### 12.2 edges.json shape

```json
[
  {
    "source": "lesson-week35-day1",
    "target": "week-35",
    "relation": "part_of",
    "display_text": null,
    "is_embed": false,
    "target_anchor": null,
    "resolved": true,
    "source_path": "content/lessons/week-35-day-1.md",
    "line": 16
  }
]
```

### 12.3 backlinks.json shape

```json
{
  "week-35": [
    {
      "source": "lesson-week35-day1",
      "relation": "part_of",
      "line": 16,
      "source_path": "content/lessons/week-35-day-1.md"
    }
  ]
}
```

### 12.4 validation_report.json shape

```json
{
  "errors": [],
  "warnings": [
    {
      "type": "unresolved_link",
      "source": "daily-2026-04-22",
      "target": "future-project"
    }
  ]
}
```

## 13. Default Relation Rules

- `[[target]]` -> `related_to`
- `[[target|alias]]` -> `related_to`
- `![[target]]` -> `embeds`
- `[[target]]::relation` -> explicit relation

## 14. Unresolved Links

Unresolved links must be preserved, not dropped.

Example:

```json
{
  "source": "daily-2026-04-22",
  "target": "future-project",
  "relation": "planned_for",
  "resolved": false
}
```

This supports planning, placeholders, and dangling graph ideas.

## 15. Backlink Rules

Backlinks are computed by target id. The UI should be able to group backlinks by:
- relation type
- source node type
- source path

## 16. Navigation History

Navigation history is separate from graph parsing.

Suggested history log format:

```json
[
  {
    "timestamp": "2026-04-22T10:14:00Z",
    "node_id": "week-35",
    "action": "open"
  },
  {
    "timestamp": "2026-04-22T10:15:02Z",
    "node_id": "lesson-week35-day1",
    "action": "open",
    "from_node_id": "week-35"
  }
]
```

## 17. Validation Rules

The parser should report:

Errors:
- missing required frontmatter
- invalid YAML
- duplicate node id

Warnings:
- unresolved link
- invalid relation type
- malformed link syntax
- unsupported node type

## 18. Parse Order

1. Discover markdown files
2. Read and validate frontmatter
3. Create node registry by id
4. Parse markdown body for links
5. Resolve targets
6. Build backlinks
7. Compute counts
8. Export cache JSON
9. Export validation report

## 19. Recommended UI Views

First useful views:
- Node detail
- Outgoing links panel
- Backlinks panel
- Unresolved links view
- Graph view
- Recent activity

## 20. Version 1 Success Criteria

The graph system is considered working when it can:
- index all markdown files under configured roots
- validate node frontmatter
- parse wiki links, aliases, embeds, and typed links
- mark unresolved links
- export nodes, edges, backlinks, and validation report
- support graph visualization from exported JSON

## 21. Non-Goals for Version 1

Do not build these first:
- rich text editor
- live collaborative editing
- plugin marketplace
- mobile sync
- full transclusion renderer
- semantic natural-language link inference

## 22. Next Stage

After version 1 parser and cache are stable, add:
- graph UI with Cytoscape.js or similar
- anchor-aware navigation
- history/timeline view
- relation and type filters
- file templates and generators
