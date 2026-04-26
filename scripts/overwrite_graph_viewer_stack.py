#!/usr/bin/env python3

from __future__ import annotations

from pathlib import Path


ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")
UI_DIR = ROOT / "ui"
SERVER_PATH = ROOT / "serve_graph_viewer.py"
HTML_PATH = UI_DIR / "graph-viewer.html"


SERVER_CODE = r'''#!/usr/bin/env python3

from __future__ import annotations

import json
import subprocess
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs


ROOT = Path(__file__).resolve().parent
UI_DIR = ROOT / "ui"
CACHE_DIR = ROOT / "cache"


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

        if route in ("/", "/graph-viewer", "/graph-viewer.html"):
            self.path = "/graph-viewer.html"

        return super().do_GET()

    def serve_graph_payload(self):
        nodes_path = CACHE_DIR / "nodes.json"
        edges_path = CACHE_DIR / "edges.json"
        backlinks_path = CACHE_DIR / "backlinks.json"
        validation_path = CACHE_DIR / "validation_report.json"

        payload = {
            "nodes": [],
            "edges": [],
            "backlinks": {},
            "validation_report": {},
            "root": str(ROOT),
        }

        if nodes_path.exists():
            payload["nodes"] = json.loads(nodes_path.read_text(encoding="utf-8"))

        if edges_path.exists():
            payload["edges"] = json.loads(edges_path.read_text(encoding="utf-8"))

        if backlinks_path.exists():
            payload["backlinks"] = json.loads(backlinks_path.read_text(encoding="utf-8"))

        if validation_path.exists():
            payload["validation_report"] = json.loads(validation_path.read_text(encoding="utf-8"))

        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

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

        body = json.dumps(
            {
                "ok": True,
                "opened": str(full_path),
            },
            ensure_ascii=False,
        ).encode("utf-8")

        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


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


HTML_CODE = r'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LifeOS Graph Viewer</title>
  <style>
    :root {
      --bg: #071018;
      --panel: #0d1722;
      --panel-2: #101d2b;
      --line: #1e3247;
      --text: #e8f0f8;
      --muted: #9ab0c6;
      --accent: #6db8ff;
      --accent-2: #9d7dff;
      --good: #59d499;
      --warn: #ffbf69;
      --bad: #ff7a7a;
      --shadow: 0 18px 45px rgba(0, 0, 0, 0.28);
      --radius: 18px;
    }

    * {
      box-sizing: border-box;
    }

    html, body {
      margin: 0;
      height: 100%;
      background: radial-gradient(circle at top, #102033 0%, #071018 58%);
      color: var(--text);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    }

    body {
      min-height: 100vh;
    }

    .app-shell {
      display: grid;
      grid-template-columns: 340px minmax(0, 1fr) 380px;
      gap: 16px;
      padding: 16px;
      min-height: 100vh;
    }

    .panel {
      background: linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01));
      border: 1px solid var(--line);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      overflow: hidden;
      min-height: 0;
    }

    .panel-inner {
      padding: 16px;
      height: 100%;
      overflow: auto;
    }

    .left-panel,
    .right-panel {
      display: flex;
      flex-direction: column;
      min-height: calc(100vh - 32px);
    }

    .center-panel {
      min-height: calc(100vh - 32px);
      position: relative;
    }

    .eyebrow {
      color: var(--accent);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.14em;
      margin-bottom: 8px;
      font-weight: 700;
    }

    h1, h2, h3 {
      margin: 0 0 10px 0;
      line-height: 1.1;
    }

    h1 {
      font-size: 28px;
    }

    h2 {
      font-size: 18px;
    }

    h3 {
      font-size: 15px;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.08em;
    }

    p {
      color: var(--muted);
      margin: 0 0 12px 0;
      line-height: 1.5;
    }

    .controls {
      display: grid;
      gap: 12px;
      margin-top: 16px;
    }

    .field {
      display: grid;
      gap: 6px;
    }

    .field label {
      font-size: 12px;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.08em;
      font-weight: 700;
    }

    input, select, button {
      width: 100%;
      border: 1px solid var(--line);
      background: var(--panel-2);
      color: var(--text);
      border-radius: 12px;
      padding: 11px 12px;
      font: inherit;
      outline: none;
    }

    input:focus, select:focus, button:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px rgba(109, 184, 255, 0.16);
    }

    .button-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }

    button {
      cursor: pointer;
      font-weight: 700;
      transition: transform 120ms ease, border-color 120ms ease, background 120ms ease;
    }

    button:hover {
      transform: translateY(-1px);
      border-color: var(--accent);
    }

    button.primary {
      background: linear-gradient(135deg, rgba(109,184,255,0.18), rgba(157,125,255,0.16));
    }

    .stats-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin-top: 16px;
    }

    .stat-card {
      padding: 12px;
      border-radius: 14px;
      background: rgba(255,255,255,0.02);
      border: 1px solid var(--line);
    }

    .stat-label {
      color: var(--muted);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      margin-bottom: 6px;
    }

    .stat-value {
      font-size: 22px;
      font-weight: 800;
    }

    #graphCanvas {
      width: 100%;
      height: calc(100vh - 32px);
      display: block;
      background:
        radial-gradient(circle at center, rgba(255,255,255,0.035) 0 1px, transparent 1px 100%),
        linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0));
      background-size: 30px 30px, auto;
      cursor: grab;
    }

    #graphCanvas:active {
      cursor: grabbing;
    }

    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 14px;
    }

    .legend-chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 6px 10px;
      font-size: 12px;
      color: var(--muted);
      background: rgba(255,255,255,0.02);
    }

    .legend-dot {
      width: 10px;
      height: 10px;
      border-radius: 999px;
      display: inline-block;
    }

    .detail-stack {
      display: grid;
      gap: 12px;
    }

    .detail-card {
      border: 1px solid var(--line);
      border-radius: 14px;
      padding: 12px;
      background: rgba(255,255,255,0.02);
    }

    .meta-list, .link-list {
      display: grid;
      gap: 8px;
      margin-top: 8px;
    }

    .meta-row {
      display: grid;
      grid-template-columns: 110px minmax(0, 1fr);
      gap: 8px;
      align-items: start;
    }

    .meta-key {
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      font-weight: 700;
    }

    .meta-val {
      word-break: break-word;
    }

    .link-item {
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 10px;
      background: rgba(255,255,255,0.02);
    }

    .link-topline {
      display: flex;
      justify-content: space-between;
      gap: 8px;
      align-items: center;
      margin-bottom: 6px;
    }

    .pill {
      display: inline-flex;
      align-items: center;
      border-radius: 999px;
      padding: 4px 8px;
      font-size: 11px;
      font-weight: 700;
      border: 1px solid var(--line);
      color: var(--muted);
      background: rgba(255,255,255,0.03);
    }

    .pill.good {
      color: var(--good);
    }

    .pill.warn {
      color: var(--warn);
    }

    .muted {
      color: var(--muted);
    }

    .empty {
      color: var(--muted);
      font-style: italic;
    }

    .warning-list {
      display: grid;
      gap: 8px;
      margin-top: 10px;
    }

    .warning-item {
      border: 1px solid rgba(255, 191, 105, 0.25);
      background: rgba(255, 191, 105, 0.06);
      border-radius: 12px;
      padding: 10px;
    }

    .footer-note {
      font-size: 12px;
      color: var(--muted);
      margin-top: 14px;
      word-break: break-word;
    }

    .action-stack {
      display: grid;
      gap: 10px;
      margin: 10px 0 12px 0;
    }

    .status-line {
      min-height: 18px;
      font-size: 12px;
      color: var(--muted);
    }

    @media (max-width: 1420px) {
      .app-shell {
        grid-template-columns: 300px minmax(0, 1fr) 340px;
      }
    }

    @media (max-width: 1180px) {
      .app-shell {
        grid-template-columns: 1fr;
      }

      .left-panel,
      .center-panel,
      .right-panel {
        min-height: auto;
      }

      #graphCanvas {
        height: 65vh;
      }
    }
  </style>
</head>
<body>
  <div class="app-shell">
    <aside class="panel left-panel">
      <div class="panel-inner">
        <div class="eyebrow">LifeOS</div>
        <h1>Graph Viewer</h1>
        <p>
          Interactive local graph for your markdown system. Search, filter, inspect backlinks,
          and click through nodes without relying on Obsidian.
        </p>

        <div class="controls">
          <div class="field">
            <label for="searchInput">Search nodes</label>
            <input id="searchInput" type="text" placeholder="Search by id or title" />
          </div>

          <div class="field">
            <label for="typeFilter">Filter by type</label>
            <select id="typeFilter">
              <option value="all">All types</option>
            </select>
          </div>

          <div class="button-row">
            <button id="resetViewBtn" class="primary">Reset View</button>
            <button id="reloadBtn">Reload Data</button>
          </div>
        </div>

        <div class="stats-grid">
          <div class="stat-card">
            <div class="stat-label">Nodes</div>
            <div class="stat-value" id="nodeCount">0</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Edges</div>
            <div class="stat-value" id="edgeCount">0</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Warnings</div>
            <div class="stat-value" id="warningCount">0</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">Visible</div>
            <div class="stat-value" id="visibleCount">0</div>
          </div>
        </div>

        <div class="legend" id="legend"></div>

        <div class="footer-note" id="rootPath">
          Waiting for graph data...
        </div>
      </div>
    </aside>

    <main class="panel center-panel">
      <canvas id="graphCanvas"></canvas>
    </main>

    <aside class="panel right-panel">
      <div class="panel-inner">
        <div class="eyebrow">Inspector</div>
        <h2 id="detailTitle">No node selected</h2>

        <div class="action-stack">
          <button id="openFileBtn">Open in VS Code</button>
          <div class="status-line" id="openStatus">Select a node, then open its file.</div>
        </div>

        <p id="detailSubtitle">Click a node in the graph to inspect metadata, outgoing links, and backlinks.</p>

        <div class="detail-stack">
          <section class="detail-card">
            <h3>Node Metadata</h3>
            <div class="meta-list" id="metadataList">
              <div class="empty">No node selected yet.</div>
            </div>
          </section>

          <section class="detail-card">
            <h3>Outgoing Links</h3>
            <div class="link-list" id="outgoingList">
              <div class="empty">No node selected yet.</div>
            </div>
          </section>

          <section class="detail-card">
            <h3>Backlinks</h3>
            <div class="link-list" id="backlinkList">
              <div class="empty">No node selected yet.</div>
            </div>
          </section>

          <section class="detail-card">
            <h3>Validation Warnings</h3>
            <div class="warning-list" id="warningList">
              <div class="empty">No warnings loaded yet.</div>
            </div>
          </section>
        </div>
      </div>
    </aside>
  </div>

  <script>
    const TYPE_COLORS = {
      project: "#6db8ff",
      lesson: "#9d7dff",
      person: "#59d499",
      daily: "#ffbf69",
      system: "#ff7a7a",
      reference: "#79d8ff",
      artifact: "#d0a7ff",
      task: "#7ee0b0",
      unknown: "#9ab0c6"
    };

    const state = {
      nodes: [],
      edges: [],
      backlinks: {},
      validationReport: {},
      nodeMap: new Map(),
      filteredNodeIds: new Set(),
      selectedNodeId: null,
      cameraX: 0,
      cameraY: 0,
      zoom: 1,
      dragging: false,
      dragStartX: 0,
      dragStartY: 0,
      searchTerm: "",
      typeFilter: "all"
    };

    const canvas = document.getElementById("graphCanvas");
    const ctx = canvas.getContext("2d");

    const searchInput = document.getElementById("searchInput");
    const typeFilter = document.getElementById("typeFilter");
    const resetViewBtn = document.getElementById("resetViewBtn");
    const reloadBtn = document.getElementById("reloadBtn");

    const nodeCountEl = document.getElementById("nodeCount");
    const edgeCountEl = document.getElementById("edgeCount");
    const warningCountEl = document.getElementById("warningCount");
    const visibleCountEl = document.getElementById("visibleCount");
    const legendEl = document.getElementById("legend");
    const rootPathEl = document.getElementById("rootPath");

    const detailTitleEl = document.getElementById("detailTitle");
    const detailSubtitleEl = document.getElementById("detailSubtitle");
    const metadataListEl = document.getElementById("metadataList");
    const outgoingListEl = document.getElementById("outgoingList");
    const backlinkListEl = document.getElementById("backlinkList");
    const warningListEl = document.getElementById("warningList");
    const openFileBtn = document.getElementById("openFileBtn");
    const openStatusEl = document.getElementById("openStatus");

    function resizeCanvas() {
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.floor(rect.width * dpr);
      canvas.height = Math.floor(rect.height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      draw();
    }

    function colorForType(type) {
      return TYPE_COLORS[type] || TYPE_COLORS.unknown;
    }

    function buildLegend(types) {
      legendEl.innerHTML = "";
      types.forEach(type => {
        const chip = document.createElement("div");
        chip.className = "legend-chip";
        chip.innerHTML = `<span class="legend-dot" style="background:${colorForType(type)}"></span>${escapeHtml(type)}`;
        legendEl.appendChild(chip);
      });
    }

    function escapeHtml(str) {
      return String(str ?? "")
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
    }

    function hashString(str) {
      let h = 0;
      for (let i = 0; i < str.length; i++) {
        h = ((h << 5) - h) + str.charCodeAt(i);
        h |= 0;
      }
      return Math.abs(h);
    }

    function computeLayout(nodes) {
      const typeBuckets = new Map();

      nodes.forEach(node => {
        const type = node.type || "unknown";
        if (!typeBuckets.has(type)) typeBuckets.set(type, []);
        typeBuckets.get(type).push(node);
      });

      const types = Array.from(typeBuckets.keys()).sort();
      const radiusBase = 280;

      types.forEach((type, ringIndex) => {
        const bucket = typeBuckets.get(type);
        const ringRadius = radiusBase + ringIndex * 150;
        const count = bucket.length;

        bucket.forEach((node, index) => {
          const angle = (Math.PI * 2 * index) / Math.max(count, 1);
          const jitter = (hashString(node.id || node.title || String(index)) % 30) - 15;
          node._x = Math.cos(angle) * (ringRadius + jitter);
          node._y = Math.sin(angle) * (ringRadius + jitter);
          node._radius = 14 + Math.min(12, (node.incoming_count || 0) + (node.outgoing_count || 0));
        });
      });
    }

    function applyFilters() {
      const search = state.searchTerm.trim().toLowerCase();
      state.filteredNodeIds.clear();

      for (const node of state.nodes) {
        const nodeType = node.type || "unknown";
        const matchesType = state.typeFilter === "all" || nodeType === state.typeFilter;
        const haystack = `${node.id || ""} ${node.title || ""} ${node.path || ""}`.toLowerCase();
        const matchesSearch = !search || haystack.includes(search);

        if (matchesType && matchesSearch) {
          state.filteredNodeIds.add(node.id);
        }
      }

      visibleCountEl.textContent = String(state.filteredNodeIds.size);
    }

    function worldToScreen(x, y) {
      const rect = canvas.getBoundingClientRect();
      return {
        x: rect.width / 2 + (x + state.cameraX) * state.zoom,
        y: rect.height / 2 + (y + state.cameraY) * state.zoom
      };
    }

    function screenToWorld(x, y) {
      const rect = canvas.getBoundingClientRect();
      return {
        x: (x - rect.width / 2) / state.zoom - state.cameraX,
        y: (y - rect.height / 2) / state.zoom - state.cameraY
      };
    }

    function drawEdge(edge, selectedId) {
      if (!state.filteredNodeIds.has(edge.source) || !state.filteredNodeIds.has(edge.target)) return;

      const source = state.nodeMap.get(edge.source);
      const target = state.nodeMap.get(edge.target);
      if (!source || !target) return;

      const a = worldToScreen(source._x, source._y);
      const b = worldToScreen(target._x, target._y);

      const isSelected = selectedId && (edge.source === selectedId || edge.target === selectedId);

      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.lineWidth = isSelected ? 2.2 : 1;
      ctx.strokeStyle = isSelected ? "rgba(109,184,255,0.85)" : "rgba(154,176,198,0.18)";
      ctx.stroke();
    }

    function drawNode(node, selectedId) {
      if (!state.filteredNodeIds.has(node.id)) return;

      const p = worldToScreen(node._x, node._y);
      const selected = node.id === selectedId;
      const radius = node._radius * state.zoom * 0.75;

      ctx.beginPath();
      ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
      ctx.fillStyle = colorForType(node.type || "unknown");
      ctx.globalAlpha = selected ? 1 : 0.92;
      ctx.fill();
      ctx.globalAlpha = 1;

      ctx.lineWidth = selected ? 3 : 1.5;
      ctx.strokeStyle = selected ? "#ffffff" : "rgba(255,255,255,0.22)";
      ctx.stroke();

      if (state.zoom >= 0.7) {
        ctx.fillStyle = "rgba(232,240,248,0.92)";
        ctx.font = `${selected ? 700 : 600} ${Math.max(11, 12 * state.zoom)}px Inter, system-ui, sans-serif`;
        ctx.textAlign = "center";
        ctx.fillText(node.title || node.id, p.x, p.y - radius - 10);
      }
    }

    function draw() {
      const rect = canvas.getBoundingClientRect();
      ctx.clearRect(0, 0, rect.width, rect.height);

      for (const edge of state.edges) {
        drawEdge(edge, state.selectedNodeId);
      }

      for (const node of state.nodes) {
        drawNode(node, state.selectedNodeId);
      }
    }

    function pickNodeAt(clientX, clientY) {
      const world = screenToWorld(clientX, clientY);
      let best = null;
      let bestDist = Infinity;

      for (const node of state.nodes) {
        if (!state.filteredNodeIds.has(node.id)) continue;

        const dx = node._x - world.x;
        const dy = node._y - world.y;
        const dist = Math.sqrt(dx * dx + dy * dy);

        if (dist <= node._radius / Math.max(state.zoom, 0.6) && dist < bestDist) {
          best = node;
          bestDist = dist;
        }
      }

      return best;
    }

    function renderMetadata(node) {
      if (!node) {
        metadataListEl.innerHTML = `<div class="empty">No node selected yet.</div>`;
        return;
      }

      const rows = [
        ["ID", node.id],
        ["Title", node.title],
        ["Type", node.type || "unknown"],
        ["Path", node.path],
        ["Created", node.created || "—"],
        ["Updated", node.updated || "—"],
        ["Status", node.status || "—"],
        ["Tags", Array.isArray(node.tags) && node.tags.length ? node.tags.join(", ") : "—"],
        ["Outgoing", node.outgoing_count ?? 0],
        ["Incoming", node.incoming_count ?? 0]
      ];

      metadataListEl.innerHTML = rows.map(([key, val]) => `
        <div class="meta-row">
          <div class="meta-key">${escapeHtml(key)}</div>
          <div class="meta-val">${escapeHtml(val)}</div>
        </div>
      `).join("");
    }

    function renderOutgoing(node) {
      if (!node) {
        outgoingListEl.innerHTML = `<div class="empty">No node selected yet.</div>`;
        return;
      }

      const outgoing = state.edges.filter(edge => edge.source === node.id);

      if (!outgoing.length) {
        outgoingListEl.innerHTML = `<div class="empty">This node has no outgoing links.</div>`;
        return;
      }

      outgoingListEl.innerHTML = outgoing.map(edge => {
        const targetNode = state.nodeMap.get(edge.target);
        const title = targetNode?.title || edge.target;
        const type = targetNode?.type || "unknown";
        return `
          <div class="link-item">
            <div class="link-topline">
              <strong>${escapeHtml(title)}</strong>
              <span class="pill ${edge.resolved ? "good" : "warn"}">${edge.resolved ? "resolved" : "unresolved"}</span>
            </div>
            <div class="muted">target: ${escapeHtml(edge.target)}</div>
            <div class="muted">relation: ${escapeHtml(edge.relation)}</div>
            <div class="muted">type: ${escapeHtml(type)}</div>
            ${edge.target_anchor ? `<div class="muted">anchor: ${escapeHtml(edge.target_anchor)}</div>` : ""}
            ${edge.display_text ? `<div class="muted">alias: ${escapeHtml(edge.display_text)}</div>` : ""}
          </div>
        `;
      }).join("");
    }

    function renderBacklinks(node) {
      if (!node) {
        backlinkListEl.innerHTML = `<div class="empty">No node selected yet.</div>`;
        return;
      }

      const backlinks = state.backlinks[node.id] || [];

      if (!backlinks.length) {
        backlinkListEl.innerHTML = `<div class="empty">This node has no backlinks.</div>`;
        return;
      }

      backlinkListEl.innerHTML = backlinks.map(item => {
        const sourceNode = state.nodeMap.get(item.source);
        const title = sourceNode?.title || item.source;
        const type = sourceNode?.type || "unknown";
        return `
          <div class="link-item">
            <div class="link-topline">
              <strong>${escapeHtml(title)}</strong>
              <span class="pill">${escapeHtml(item.relation)}</span>
            </div>
            <div class="muted">source: ${escapeHtml(item.source)}</div>
            <div class="muted">type: ${escapeHtml(type)}</div>
            <div class="muted">line: ${escapeHtml(item.line)}</div>
            <div class="muted">path: ${escapeHtml(item.source_path)}</div>
          </div>
        `;
      }).join("");
    }

    function renderWarnings() {
      const warnings = state.validationReport.warnings || [];

      if (!warnings.length) {
        warningListEl.innerHTML = `<div class="empty">No warnings detected.</div>`;
        return;
      }

      warningListEl.innerHTML = warnings.map(w => `
        <div class="warning-item">
          <div><strong>${escapeHtml(w.kind)}</strong></div>
          <div class="muted">${escapeHtml(w.message)}</div>
          <div class="muted">${escapeHtml(w.path)}${w.line ? ` : line ${escapeHtml(w.line)}` : ""}</div>
        </div>
      `).join("");
    }

    function setSelectedNode(nodeId) {
      state.selectedNodeId = nodeId;
      const node = nodeId ? state.nodeMap.get(nodeId) : null;

      if (!node) {
        detailTitleEl.textContent = "No node selected";
        detailSubtitleEl.textContent = "Click a node in the graph to inspect metadata, outgoing links, and backlinks.";
        openStatusEl.textContent = "Select a node, then open its file.";
      } else {
        detailTitleEl.textContent = node.title || node.id;
        detailSubtitleEl.textContent = `${node.type || "unknown"} • ${node.path}`;
        openStatusEl.textContent = `Ready to open: ${node.path}`;
      }

      renderMetadata(node);
      renderOutgoing(node);
      renderBacklinks(node);
      draw();
    }

    function populateTypeFilter(nodes) {
      const types = Array.from(new Set(nodes.map(n => n.type || "unknown"))).sort();
      typeFilter.innerHTML = "";

      const allOption = document.createElement("option");
      allOption.value = "all";
      allOption.textContent = "All types";
      typeFilter.appendChild(allOption);

      types.forEach(type => {
        const option = document.createElement("option");
        option.value = type;
        option.textContent = type;
        typeFilter.appendChild(option);
      });

      buildLegend(types);
    }

    async function loadGraphData() {
      const response = await fetch(`/api/graph?ts=${Date.now()}`);
      if (!response.ok) {
        throw new Error(`Failed to load graph data: ${response.status}`);
      }

      const payload = await response.json();

      state.nodes = Array.isArray(payload.nodes) ? payload.nodes : [];
      state.edges = Array.isArray(payload.edges) ? payload.edges : [];
      state.backlinks = payload.backlinks || {};
      state.validationReport = payload.validation_report || {};
      state.nodeMap = new Map();

      computeLayout(state.nodes);

      for (const node of state.nodes) {
        state.nodeMap.set(node.id, node);
      }

      nodeCountEl.textContent = String(state.nodes.length);
      edgeCountEl.textContent = String(state.edges.length);
      warningCountEl.textContent = String((state.validationReport.warnings || []).length);
      rootPathEl.textContent = payload.root || "Unknown root";

      populateTypeFilter(state.nodes);
      applyFilters();
      renderWarnings();

      if (state.selectedNodeId && !state.nodeMap.has(state.selectedNodeId)) {
        state.selectedNodeId = null;
      }

      setSelectedNode(state.selectedNodeId);
      draw();
    }

    searchInput.addEventListener("input", () => {
      state.searchTerm = searchInput.value;
      applyFilters();
      draw();
    });

    typeFilter.addEventListener("change", () => {
      state.typeFilter = typeFilter.value;
      applyFilters();
      draw();
    });

    resetViewBtn.addEventListener("click", () => {
      state.cameraX = 0;
      state.cameraY = 0;
      state.zoom = 1;
      draw();
    });

    reloadBtn.addEventListener("click", async () => {
      openStatusEl.textContent = "Reloading graph data...";
      await loadGraphData();
      openStatusEl.textContent = state.selectedNodeId
        ? `Ready to open: ${state.nodeMap.get(state.selectedNodeId)?.path || ""}`
        : "Select a node, then open its file.";
    });

    openFileBtn.addEventListener("click", async () => {
      if (!state.selectedNodeId) {
        openStatusEl.textContent = "No node selected.";
        return;
      }

      const node = state.nodeMap.get(state.selectedNodeId);
      if (!node) {
        openStatusEl.textContent = "Selected node is missing.";
        return;
      }

      openStatusEl.textContent = `Opening ${node.path}...`;

      try {
        const response = await fetch(`/api/open?path=${encodeURIComponent(node.path)}`);
        if (!response.ok) {
          throw new Error(`Open failed: ${response.status}`);
        }

        const result = await response.json();
        openStatusEl.textContent = `Opened: ${result.opened}`;
      } catch (error) {
        console.error(error);
        openStatusEl.textContent = `Failed to open file: ${error.message}`;
      }
    });

    canvas.addEventListener("mousedown", (event) => {
      state.dragging = true;
      state.dragStartX = event.clientX;
      state.dragStartY = event.clientY;
    });

    window.addEventListener("mouseup", () => {
      state.dragging = false;
    });

    window.addEventListener("mousemove", (event) => {
      if (!state.dragging) return;

      const dx = event.clientX - state.dragStartX;
      const dy = event.clientY - state.dragStartY;
      state.dragStartX = event.clientX;
      state.dragStartY = event.clientY;

      state.cameraX += dx / state.zoom;
      state.cameraY += dy / state.zoom;
      draw();
    });

    canvas.addEventListener("click", (event) => {
      const node = pickNodeAt(event.clientX, event.clientY);
      if (node) {
        setSelectedNode(node.id);
      }
    });

    canvas.addEventListener("wheel", (event) => {
      event.preventDefault();
      const scale = event.deltaY < 0 ? 1.1 : 0.9;
      state.zoom = Math.min(2.8, Math.max(0.25, state.zoom * scale));
      draw();
    }, { passive: false });

    window.addEventListener("resize", resizeCanvas);

    resizeCanvas();
    loadGraphData().catch((error) => {
      console.error("Graph load failed:", error);
      rootPathEl.textContent = `Failed to load graph data: ${error.message}`;
      warningListEl.innerHTML = `
        <div class="warning-item">
          <div><strong>graph_load_failed</strong></div>
          <div class="muted">${escapeHtml(error.message)}</div>
          <div class="muted">Check /api/graph directly in the browser.</div>
        </div>
      `;
      openStatusEl.textContent = "Graph data failed to load.";
    });
  </script>
</body>
</html>
'''


def main() -> int:
    UI_DIR.mkdir(parents=True, exist_ok=True)

    SERVER_PATH.write_text(SERVER_CODE, encoding="utf-8")
    HTML_PATH.write_text(HTML_CODE, encoding="utf-8")

    print()
    print("=" * 72)
    print("GRAPH VIEWER STACK OVERWRITTEN")
    print("=" * 72)
    print(f"Wrote: {SERVER_PATH}")
    print(f"Wrote: {HTML_PATH}")
    print()
    print("Next commands:")
    print("cd /Volumes/DevDrive/Portable_Python")
    print("source .venv-mac/bin/activate")
    print("python3 LifeOS/life_os_graph_starter/run_graph_system.py")
    print("python3 LifeOS/life_os_graph_starter/serve_graph_viewer.py")
    print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())