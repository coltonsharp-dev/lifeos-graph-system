#!/usr/bin/env python3

from pathlib import Path

ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")
HTML_PATH = ROOT / "ui" / "graph-viewer.html"

HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>LifeOS Graph Viewer</title>
  <style>
    :root {
      --bg0: #030711;
      --bg1: #071323;
      --glass: rgba(16, 28, 44, 0.56);
      --glass-strong: rgba(18, 33, 52, 0.74);
      --glass-soft: rgba(255, 255, 255, 0.065);
      --line: rgba(180, 215, 255, 0.18);
      --line-strong: rgba(180, 215, 255, 0.34);
      --text: #eef7ff;
      --muted: #a9bbcf;
      --accent: #73c5ff;
      --cyan: #69e4ff;
      --violet: #b59cff;
      --pink: #ff8bd7;
      --green: #72f0b5;
      --yellow: #ffd27a;
      --red: #ff8d8d;
      --shadow: 0 28px 90px rgba(0, 0, 0, 0.42);
      --radius-xl: 30px;
      --radius-lg: 22px;
      --radius-md: 16px;
      --blur: blur(24px) saturate(170%);
    }

    * { box-sizing: border-box; }

    html, body {
      margin: 0;
      min-height: 100%;
      background:
        radial-gradient(circle at 15% 10%, rgba(105, 228, 255, 0.22), transparent 28%),
        radial-gradient(circle at 82% 14%, rgba(181, 156, 255, 0.22), transparent 32%),
        radial-gradient(circle at 70% 88%, rgba(255, 139, 215, 0.14), transparent 28%),
        linear-gradient(145deg, var(--bg0), var(--bg1) 58%, #050814);
      color: var(--text);
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      overflow: hidden;
    }

    body::before {
      content: "";
      position: fixed;
      inset: 0;
      pointer-events: none;
      background-image:
        linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,255,255,0.028) 1px, transparent 1px);
      background-size: 44px 44px;
      mask-image: radial-gradient(circle at center, black, transparent 78%);
    }

    button, input, select {
      font: inherit;
    }

    .app-shell {
      height: 100vh;
      display: grid;
      grid-template-columns: 320px minmax(0, 1fr) 340px;
      gap: 16px;
      padding: 16px;
    }

    .glass {
      background: linear-gradient(145deg, rgba(255,255,255,0.11), rgba(255,255,255,0.035));
      border: 1px solid var(--line);
      box-shadow: var(--shadow), inset 0 1px 0 rgba(255,255,255,0.10);
      backdrop-filter: var(--blur);
      -webkit-backdrop-filter: var(--blur);
      border-radius: var(--radius-xl);
      overflow: hidden;
    }

    .panel {
      min-height: 0;
      display: flex;
      flex-direction: column;
      position: relative;
    }

    .panel.collapsed {
      width: 76px;
    }

    .panel-inner {
      padding: 18px;
      overflow: auto;
      min-height: 0;
      height: 100%;
    }

    .panel.collapsed .panel-content {
      display: none;
    }

    .collapse-btn {
      position: absolute;
      top: 14px;
      right: 14px;
      width: 38px;
      height: 38px;
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.08);
      color: var(--text);
      cursor: pointer;
      z-index: 5;
    }

    .brand {
      padding-right: 44px;
    }

    .eyebrow {
      color: var(--cyan);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.16em;
      font-weight: 800;
      margin-bottom: 8px;
    }

    h1, h2, h3, p { margin-top: 0; }

    h1 {
      font-size: 27px;
      line-height: 1.02;
      letter-spacing: -0.04em;
      margin-bottom: 10px;
    }

    h2 {
      font-size: 21px;
      line-height: 1.08;
      letter-spacing: -0.03em;
      margin-bottom: 8px;
    }

    h3 {
      color: var(--muted);
      font-size: 12px;
      text-transform: uppercase;
      letter-spacing: 0.13em;
      margin-bottom: 10px;
    }

    p {
      color: var(--muted);
      line-height: 1.45;
      font-size: 14px;
    }

    .control-stack {
      display: grid;
      gap: 12px;
      margin-top: 18px;
    }

    .field {
      display: grid;
      gap: 7px;
    }

    .field label {
      color: var(--muted);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      font-weight: 800;
    }

    input, select {
      width: 100%;
      border: 1px solid var(--line);
      background: rgba(5, 12, 22, 0.5);
      color: var(--text);
      border-radius: 16px;
      padding: 12px 13px;
      outline: none;
    }

    input:focus, select:focus {
      border-color: rgba(115,197,255,0.65);
      box-shadow: 0 0 0 4px rgba(115,197,255,0.15);
    }

    .btn {
      border: 1px solid var(--line);
      color: var(--text);
      background: rgba(255,255,255,0.075);
      border-radius: 16px;
      padding: 12px 13px;
      cursor: pointer;
      font-weight: 800;
      transition: transform 120ms ease, border-color 120ms ease, background 120ms ease;
    }

    .btn:hover {
      transform: translateY(-1px);
      border-color: var(--line-strong);
      background: rgba(255,255,255,0.11);
    }

    .btn.primary {
      background: linear-gradient(135deg, rgba(105,228,255,0.20), rgba(181,156,255,0.18));
    }

    .btn.green {
      background: linear-gradient(135deg, rgba(114,240,181,0.18), rgba(105,228,255,0.12));
    }

    .btn-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }

    .stat-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
      margin-top: 16px;
    }

    .stat {
      border: 1px solid var(--line);
      border-radius: 20px;
      padding: 13px;
      background: rgba(255,255,255,0.055);
      min-height: 74px;
    }

    .stat-label {
      color: var(--muted);
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      font-weight: 800;
      margin-bottom: 7px;
    }

    .stat-value {
      font-size: 25px;
      font-weight: 900;
      letter-spacing: -0.04em;
    }

    .legend {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 16px;
    }

    .chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 7px 10px;
      font-size: 12px;
      color: var(--muted);
      background: rgba(255,255,255,0.055);
    }

    .dot {
      width: 10px;
      height: 10px;
      border-radius: 999px;
    }

    .graph-panel {
      position: relative;
      overflow: hidden;
    }

    #graphCanvas {
      width: 100%;
      height: 100%;
      display: block;
      cursor: grab;
    }

    #graphCanvas:active { cursor: grabbing; }

    .floating-toolbar {
      position: absolute;
      left: 18px;
      top: 18px;
      display: flex;
      gap: 10px;
      z-index: 3;
    }

    .floating-pill {
      border: 1px solid var(--line);
      border-radius: 999px;
      padding: 10px 13px;
      background: rgba(7, 14, 24, 0.56);
      backdrop-filter: var(--blur);
      -webkit-backdrop-filter: var(--blur);
      color: var(--muted);
      font-size: 12px;
      font-weight: 800;
      box-shadow: 0 10px 34px rgba(0,0,0,0.25);
    }

    .inspector-card {
      border: 1px solid var(--line);
      border-radius: 22px;
      padding: 14px;
      background: rgba(255,255,255,0.055);
      margin-bottom: 12px;
    }

    .node-title {
      display: flex;
      gap: 10px;
      align-items: flex-start;
      justify-content: space-between;
    }

    .type-badge {
      border-radius: 999px;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.08);
      padding: 6px 9px;
      font-size: 11px;
      color: var(--muted);
      font-weight: 800;
      white-space: nowrap;
    }

    .mini-meta {
      display: grid;
      gap: 7px;
      margin-top: 10px;
      color: var(--muted);
      font-size: 13px;
      word-break: break-word;
    }

    .quick-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 8px;
      margin-top: 12px;
    }

    .quick {
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 10px;
      background: rgba(255,255,255,0.05);
    }

    .quick-label {
      color: var(--muted);
      font-size: 10px;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      font-weight: 800;
      margin-bottom: 4px;
    }

    .quick-value {
      font-weight: 900;
      font-size: 17px;
    }

    .preview-list {
      display: grid;
      gap: 8px;
      margin-top: 10px;
    }

    .preview-item {
      border: 1px solid var(--line);
      border-radius: 16px;
      padding: 10px;
      background: rgba(255,255,255,0.045);
      font-size: 13px;
      color: var(--muted);
      word-break: break-word;
    }

    .status-line {
      color: var(--muted);
      font-size: 12px;
      line-height: 1.35;
      margin-top: 8px;
      word-break: break-word;
    }

    .modal-backdrop {
      position: fixed;
      inset: 0;
      z-index: 50;
      display: none;
      align-items: center;
      justify-content: center;
      padding: 18px;
      background: rgba(0,0,0,0.36);
      backdrop-filter: blur(14px);
      -webkit-backdrop-filter: blur(14px);
    }

    .modal-backdrop.open {
      display: flex;
    }

    .modal {
      width: min(1180px, 96vw);
      max-height: 88vh;
      display: grid;
      grid-template-rows: auto minmax(0, 1fr);
      overflow: hidden;
      border-radius: 34px;
      background:
        linear-gradient(145deg, rgba(255,255,255,0.16), rgba(255,255,255,0.055)),
        rgba(8, 16, 28, 0.74);
      border: 1px solid var(--line-strong);
      box-shadow: 0 40px 140px rgba(0,0,0,0.56), inset 0 1px 0 rgba(255,255,255,0.16);
      backdrop-filter: blur(32px) saturate(180%);
      -webkit-backdrop-filter: blur(32px) saturate(180%);
    }

    .modal-header {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 16px;
      padding: 22px 24px 14px;
      border-bottom: 1px solid var(--line);
    }

    .modal-body {
      overflow: auto;
      padding: 18px 24px 24px;
    }

    .modal-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 14px;
    }

    .modal-card {
      border: 1px solid var(--line);
      border-radius: 22px;
      padding: 14px;
      background: rgba(255,255,255,0.055);
      min-width: 0;
    }

    .modal-card.wide {
      grid-column: 1 / -1;
    }

    .detail-row {
      display: grid;
      grid-template-columns: 150px minmax(0, 1fr);
      gap: 10px;
      padding: 7px 0;
      border-bottom: 1px solid rgba(255,255,255,0.07);
    }

    .detail-key {
      color: var(--muted);
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.1em;
      font-weight: 800;
    }

    .detail-val {
      color: var(--text);
      word-break: break-word;
    }

    .empty {
      color: var(--muted);
      font-style: italic;
      font-size: 13px;
    }

    .warn {
      border-color: rgba(255,210,122,0.32);
      background: rgba(255,210,122,0.08);
    }

    .good {
      color: var(--green);
    }

    @media (max-width: 1180px) {
      html, body { overflow: auto; }

      .app-shell {
        height: auto;
        min-height: 100vh;
        grid-template-columns: 1fr;
      }

      .graph-panel {
        height: 68vh;
      }

      .panel {
        max-height: none;
      }

      .modal-grid {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>
  <div class="app-shell">
    <aside class="glass panel" id="leftPanel">
      <button class="collapse-btn" id="leftCollapseBtn">☰</button>
      <div class="panel-inner panel-content">
        <div class="brand">
          <div class="eyebrow">LifeOS</div>
          <h1>Graph Viewer</h1>
          <p>Liquid-glass navigation surface for markdown nodes, backlinks, and enrichment context.</p>
        </div>

        <div class="control-stack">
          <div class="field">
            <label for="searchInput">Search</label>
            <input id="searchInput" type="text" placeholder="node id, title, path" />
          </div>

          <div class="field">
            <label for="typeFilter">Node Type</label>
            <select id="typeFilter"><option value="all">All types</option></select>
          </div>

          <div class="btn-row">
            <button class="btn primary" id="resetViewBtn">Reset</button>
            <button class="btn" id="reloadBtn">Reload</button>
          </div>
        </div>

        <div class="stat-grid">
          <div class="stat"><div class="stat-label">Nodes</div><div class="stat-value" id="nodeCount">0</div></div>
          <div class="stat"><div class="stat-label">Edges</div><div class="stat-value" id="edgeCount">0</div></div>
          <div class="stat"><div class="stat-label">Warnings</div><div class="stat-value" id="warningCount">0</div></div>
          <div class="stat"><div class="stat-label">Visible</div><div class="stat-value" id="visibleCount">0</div></div>
        </div>

        <div class="legend" id="legend"></div>
        <div class="status-line" id="rootPath">Waiting for graph data...</div>
      </div>
    </aside>

    <main class="glass graph-panel">
      <div class="floating-toolbar">
        <div class="floating-pill">Click = inspect</div>
        <div class="floating-pill">Double-click = open file</div>
        <div class="floating-pill">Wheel = zoom</div>
      </div>
      <canvas id="graphCanvas"></canvas>
    </main>

    <aside class="glass panel" id="rightPanel">
      <button class="collapse-btn" id="rightCollapseBtn">◨</button>
      <div class="panel-inner panel-content">
        <div class="eyebrow">Inspector</div>
        <div class="inspector-card">
          <div class="node-title">
            <div>
              <h2 id="detailTitle">No node selected</h2>
              <p id="detailSubtitle">Click a node to preview it here.</p>
            </div>
            <div class="type-badge" id="typeBadge">none</div>
          </div>

          <div class="quick-grid">
            <div class="quick"><div class="quick-label">Incoming</div><div class="quick-value" id="incomingQuick">—</div></div>
            <div class="quick"><div class="quick-label">Outgoing</div><div class="quick-value" id="outgoingQuick">—</div></div>
          </div>

          <div class="control-stack">
            <button class="btn green" id="openFileBtn">Open in VS Code</button>
            <button class="btn primary" id="viewDetailsBtn">View Details</button>
          </div>

          <div class="status-line" id="openStatus">Select a node, then open its file.</div>
        </div>

        <div class="inspector-card">
          <h3>Preview</h3>
          <div class="mini-meta" id="compactMeta">
            <div class="empty">No node selected yet.</div>
          </div>
        </div>

        <div class="inspector-card">
          <h3>Enrichment Preview</h3>
          <div class="preview-list" id="enrichmentPreview">
            <div class="empty">Select an iPhone capture node.</div>
          </div>
        </div>

        <div class="inspector-card">
          <h3>Top Backlinks</h3>
          <div class="preview-list" id="backlinkPreview">
            <div class="empty">No node selected yet.</div>
          </div>
        </div>
      </div>
    </aside>
  </div>

  <div class="modal-backdrop" id="detailModal">
    <section class="modal">
      <header class="modal-header">
        <div>
          <div class="eyebrow">Node Detail</div>
          <h2 id="modalTitle">Node Detail</h2>
          <p id="modalSubtitle">Full node inspection view.</p>
        </div>
        <button class="btn" id="closeModalBtn" style="width:auto;">Close</button>
      </header>
      <div class="modal-body">
        <div class="modal-grid">
          <section class="modal-card">
            <h3>Metadata</h3>
            <div id="modalMetadata"></div>
          </section>

          <section class="modal-card">
            <h3>Enrichment Context</h3>
            <div id="modalEnrichment"></div>
          </section>

          <section class="modal-card">
            <h3>Outgoing Links</h3>
            <div id="modalOutgoing"></div>
          </section>

          <section class="modal-card">
            <h3>Backlinks</h3>
            <div id="modalBacklinks"></div>
          </section>

          <section class="modal-card wide">
            <h3>Validation Warnings</h3>
            <div id="modalWarnings"></div>
          </section>
        </div>
      </div>
    </section>
  </div>

  <script>
    const TYPE_COLORS = {
      project: "#73c5ff", lesson: "#b59cff", person: "#72f0b5", daily: "#ffd27a",
      system: "#ff8d8d", reference: "#69e4ff", artifact: "#ff8bd7", capture: "#7cffd4",
      device: "#9de7ff", location: "#ffe58d", task: "#72f0b5", unknown: "#a9bbcf"
    };

    const state = {
      nodes: [], edges: [], backlinks: {}, validationReport: {},
      nodeMap: new Map(), filteredNodeIds: new Set(), selectedNodeId: null,
      selectedEnrichment: null,
      cameraX: 0, cameraY: 0, zoom: 1,
      dragging: false, didDrag: false, dragStartX: 0, dragStartY: 0,
      searchTerm: "", typeFilter: "all"
    };

    const $ = id => document.getElementById(id);

    const canvas = $("graphCanvas");
    const ctx = canvas.getContext("2d");

    const searchInput = $("searchInput");
    const typeFilter = $("typeFilter");
    const resetViewBtn = $("resetViewBtn");
    const reloadBtn = $("reloadBtn");
    const nodeCountEl = $("nodeCount");
    const edgeCountEl = $("edgeCount");
    const warningCountEl = $("warningCount");
    const visibleCountEl = $("visibleCount");
    const legendEl = $("legend");
    const rootPathEl = $("rootPath");

    const detailTitleEl = $("detailTitle");
    const detailSubtitleEl = $("detailSubtitle");
    const typeBadgeEl = $("typeBadge");
    const incomingQuickEl = $("incomingQuick");
    const outgoingQuickEl = $("outgoingQuick");
    const compactMetaEl = $("compactMeta");
    const enrichmentPreviewEl = $("enrichmentPreview");
    const backlinkPreviewEl = $("backlinkPreview");
    const openFileBtn = $("openFileBtn");
    const viewDetailsBtn = $("viewDetailsBtn");
    const openStatusEl = $("openStatus");

    const detailModal = $("detailModal");
    const closeModalBtn = $("closeModalBtn");
    const modalTitle = $("modalTitle");
    const modalSubtitle = $("modalSubtitle");
    const modalMetadata = $("modalMetadata");
    const modalEnrichment = $("modalEnrichment");
    const modalOutgoing = $("modalOutgoing");
    const modalBacklinks = $("modalBacklinks");
    const modalWarnings = $("modalWarnings");

    function escapeHtml(str) {
      return String(str ?? "")
        .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;").replaceAll("'", "&#39;");
    }

    function colorForType(type) { return TYPE_COLORS[type] || TYPE_COLORS.unknown; }

    function resizeCanvas() {
      const dpr = window.devicePixelRatio || 1;
      const rect = canvas.getBoundingClientRect();
      canvas.width = Math.floor(rect.width * dpr);
      canvas.height = Math.floor(rect.height * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      draw();
    }

    function hashString(str) {
      let h = 0;
      for (let i = 0; i < str.length; i++) { h = ((h << 5) - h) + str.charCodeAt(i); h |= 0; }
      return Math.abs(h);
    }

    function computeLayout(nodes) {
      const buckets = new Map();
      nodes.forEach(node => {
        const type = node.type || "unknown";
        if (!buckets.has(type)) buckets.set(type, []);
        buckets.get(type).push(node);
      });

      Array.from(buckets.keys()).sort().forEach((type, ringIndex) => {
        const bucket = buckets.get(type);
        const ringRadius = 260 + ringIndex * 145;
        bucket.forEach((node, index) => {
          const angle = (Math.PI * 2 * index) / Math.max(bucket.length, 1);
          const jitter = (hashString(node.id || node.title || String(index)) % 34) - 17;
          node._x = Math.cos(angle) * (ringRadius + jitter);
          node._y = Math.sin(angle) * (ringRadius + jitter);
          node._radius = 16 + Math.min(14, (node.incoming_count || 0) + (node.outgoing_count || 0));
        });
      });
    }

    function worldToScreen(x, y) {
      const rect = canvas.getBoundingClientRect();
      return {
        x: rect.width / 2 + (x + state.cameraX) * state.zoom,
        y: rect.height / 2 + (y + state.cameraY) * state.zoom
      };
    }

    function clientToCanvas(clientX, clientY) {
      const rect = canvas.getBoundingClientRect();
      return { x: clientX - rect.left, y: clientY - rect.top };
    }

    function canvasToWorld(canvasX, canvasY) {
      const rect = canvas.getBoundingClientRect();
      return {
        x: (canvasX - rect.width / 2) / state.zoom - state.cameraX,
        y: (canvasY - rect.height / 2) / state.zoom - state.cameraY
      };
    }

    function applyFilters() {
      const search = state.searchTerm.trim().toLowerCase();
      state.filteredNodeIds.clear();

      for (const node of state.nodes) {
        const type = node.type || "unknown";
        const matchesType = state.typeFilter === "all" || type === state.typeFilter;
        const haystack = `${node.id || ""} ${node.title || ""} ${node.path || ""}`.toLowerCase();
        const matchesSearch = !search || haystack.includes(search);
        if (matchesType && matchesSearch) state.filteredNodeIds.add(node.id);
      }

      visibleCountEl.textContent = String(state.filteredNodeIds.size);
    }

    function draw() {
      const rect = canvas.getBoundingClientRect();
      ctx.clearRect(0, 0, rect.width, rect.height);

      ctx.save();
      for (const edge of state.edges) drawEdge(edge);
      for (const node of state.nodes) drawNode(node);
      ctx.restore();
    }

    function drawEdge(edge) {
      if (!state.filteredNodeIds.has(edge.source) || !state.filteredNodeIds.has(edge.target)) return;
      const source = state.nodeMap.get(edge.source);
      const target = state.nodeMap.get(edge.target);
      if (!source || !target) return;

      const a = worldToScreen(source._x, source._y);
      const b = worldToScreen(target._x, target._y);
      const selected = state.selectedNodeId && (edge.source === state.selectedNodeId || edge.target === state.selectedNodeId);

      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.lineWidth = selected ? 2.4 : 1;
      ctx.strokeStyle = selected ? "rgba(115,197,255,0.86)" : "rgba(190,220,255,0.16)";
      ctx.stroke();
    }

    function drawNode(node) {
      if (!state.filteredNodeIds.has(node.id)) return;

      const p = worldToScreen(node._x, node._y);
      const selected = node.id === state.selectedNodeId;
      const radius = node._radius * state.zoom * 0.78;
      const color = colorForType(node.type || "unknown");

      const glow = ctx.createRadialGradient(p.x, p.y, radius * 0.2, p.x, p.y, radius * 2.2);
      glow.addColorStop(0, color + "88");
      glow.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = glow;
      ctx.beginPath();
      ctx.arc(p.x, p.y, radius * 2.2, 0, Math.PI * 2);
      ctx.fill();

      ctx.beginPath();
      ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.globalAlpha = selected ? 1 : 0.9;
      ctx.fill();
      ctx.globalAlpha = 1;

      ctx.lineWidth = selected ? 3 : 1.5;
      ctx.strokeStyle = selected ? "#ffffff" : "rgba(255,255,255,0.28)";
      ctx.stroke();

      if (state.zoom >= 0.62) {
        ctx.fillStyle = "rgba(238,247,255,0.95)";
        ctx.font = `${selected ? 800 : 650} ${Math.max(11, 12 * state.zoom)}px Inter, system-ui`;
        ctx.textAlign = "center";
        ctx.fillText(node.title || node.id, p.x, p.y - radius - 10);
      }
    }

    function pickNodeAtClientPoint(clientX, clientY) {
      const c = clientToCanvas(clientX, clientY);
      const world = canvasToWorld(c.x, c.y);
      let best = null;
      let bestDist = Infinity;

      for (const node of state.nodes) {
        if (!state.filteredNodeIds.has(node.id)) continue;
        const dx = node._x - world.x;
        const dy = node._y - world.y;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist <= node._radius && dist < bestDist) { best = node; bestDist = dist; }
      }
      return best;
    }

    function buildLegend(types) {
      legendEl.innerHTML = "";
      types.forEach(type => {
        const chip = document.createElement("div");
        chip.className = "chip";
        chip.innerHTML = `<span class="dot" style="background:${colorForType(type)}"></span>${escapeHtml(type)}`;
        legendEl.appendChild(chip);
      });
    }

    function populateTypeFilter(nodes) {
      const types = Array.from(new Set(nodes.map(n => n.type || "unknown"))).sort();
      typeFilter.innerHTML = "";
      const all = document.createElement("option");
      all.value = "all";
      all.textContent = "All types";
      typeFilter.appendChild(all);
      types.forEach(type => {
        const option = document.createElement("option");
        option.value = type;
        option.textContent = type;
        typeFilter.appendChild(option);
      });
      buildLegend(types);
    }

    function detailRow(key, val) {
      return `<div class="detail-row"><div class="detail-key">${escapeHtml(key)}</div><div class="detail-val">${escapeHtml(val ?? "—")}</div></div>`;
    }

    function setSelectedNode(nodeId) {
      state.selectedNodeId = nodeId;
      state.selectedEnrichment = null;
      const node = nodeId ? state.nodeMap.get(nodeId) : null;

      if (!node) {
        detailTitleEl.textContent = "No node selected";
        detailSubtitleEl.textContent = "Click a node to preview it here.";
        typeBadgeEl.textContent = "none";
        incomingQuickEl.textContent = "—";
        outgoingQuickEl.textContent = "—";
        compactMetaEl.innerHTML = `<div class="empty">No node selected yet.</div>`;
        enrichmentPreviewEl.innerHTML = `<div class="empty">Select an iPhone capture node.</div>`;
        backlinkPreviewEl.innerHTML = `<div class="empty">No node selected yet.</div>`;
        openStatusEl.textContent = "Select a node, then open its file.";
        draw();
        return;
      }

      detailTitleEl.textContent = node.title || node.id;
      detailSubtitleEl.textContent = node.path || "";
      typeBadgeEl.textContent = node.type || "unknown";
      incomingQuickEl.textContent = node.incoming_count ?? 0;
      outgoingQuickEl.textContent = node.outgoing_count ?? 0;
      openStatusEl.textContent = `Ready: ${node.path}`;

      compactMetaEl.innerHTML = `
        <div>id: ${escapeHtml(node.id)}</div>
        <div>status: ${escapeHtml(node.status || "—")}</div>
        <div>updated: ${escapeHtml(node.updated || "—")}</div>
        <div>tags: ${escapeHtml((node.tags || []).join(", ") || "—")}</div>
      `;

      renderBacklinkPreview(node);
      renderEnrichmentPreview(node);
      draw();
    }

    function renderBacklinkPreview(node) {
      const backlinks = state.backlinks[node.id] || [];
      if (!backlinks.length) {
        backlinkPreviewEl.innerHTML = `<div class="empty">No backlinks.</div>`;
        return;
      }

      backlinkPreviewEl.innerHTML = backlinks.slice(0, 4).map(item => `
        <div class="preview-item">
          <strong>${escapeHtml(item.source)}</strong><br>
          ${escapeHtml(item.relation)} · line ${escapeHtml(item.line)}
        </div>
      `).join("");
    }

    async function renderEnrichmentPreview(node) {
      if (!String(node.id || "").startsWith("iphone-capture-")) {
        enrichmentPreviewEl.innerHTML = `<div class="empty">No enrichment context for this node.</div>`;
        return;
      }

      enrichmentPreviewEl.innerHTML = `<div class="empty">Loading enrichment...</div>`;

      try {
        const payload = await fetchEnrichment(node.id);
        state.selectedEnrichment = payload;

        if (!payload.has_enrichment) {
          enrichmentPreviewEl.innerHTML = `<div class="preview-item warn">${escapeHtml(payload.message || "No enrichment found.")}</div>`;
          return;
        }

        const s = payload.summary || {};
        const w = s.weather || {};
        enrichmentPreviewEl.innerHTML = `
          <div class="preview-item"><strong>Weather</strong><br>
            Avg ${escapeHtml(w.average_temperature_f ?? "—")}°F · High ${escapeHtml(w.high_temperature_f ?? "—")}°F · Wind ${escapeHtml(w.max_wind_speed_mph ?? "—")} mph
          </div>
          <div class="preview-item"><strong>Activity</strong><br>
            Steps ${escapeHtml(s.latest_steps ?? "—")} · Distance ${escapeHtml(s.latest_distance_mi ?? "—")} mi · Battery ${escapeHtml(s.latest_battery ?? "—")}%
          </div>
        `;
      } catch (error) {
        enrichmentPreviewEl.innerHTML = `<div class="preview-item warn">Enrichment failed: ${escapeHtml(error.message)}</div>`;
      }
    }

    async function fetchEnrichment(nodeId) {
      const response = await fetch(`/api/enrichment?node_id=${encodeURIComponent(nodeId)}&ts=${Date.now()}`);
      if (!response.ok) throw new Error(`Enrichment request failed: ${response.status}`);
      return await response.json();
    }

    async function loadGraphData() {
      const response = await fetch(`/api/graph?ts=${Date.now()}`);
      if (!response.ok) throw new Error(`Failed to load graph data: ${response.status}`);
      const payload = await response.json();

      state.nodes = Array.isArray(payload.nodes) ? payload.nodes : [];
      state.edges = Array.isArray(payload.edges) ? payload.edges : [];
      state.backlinks = payload.backlinks || {};
      state.validationReport = payload.validation_report || {};
      state.nodeMap = new Map();

      computeLayout(state.nodes);
      for (const node of state.nodes) state.nodeMap.set(node.id, node);

      nodeCountEl.textContent = state.nodes.length;
      edgeCountEl.textContent = state.edges.length;
      warningCountEl.textContent = (state.validationReport.warnings || []).length;
      rootPathEl.textContent = payload.root || "Unknown root";

      populateTypeFilter(state.nodes);
      applyFilters();

      if (state.selectedNodeId && !state.nodeMap.has(state.selectedNodeId)) state.selectedNodeId = null;
      setSelectedNode(state.selectedNodeId);
      draw();
    }

    async function openSelectedFile() {
      if (!state.selectedNodeId) { openStatusEl.textContent = "No node selected."; return; }
      const node = state.nodeMap.get(state.selectedNodeId);
      if (!node) return;
      openStatusEl.textContent = `Opening ${node.path}...`;
      const response = await fetch(`/api/open?path=${encodeURIComponent(node.path)}`);
      if (!response.ok) { openStatusEl.textContent = `Open failed: ${response.status}`; return; }
      const result = await response.json();
      openStatusEl.textContent = `Opened: ${result.opened}`;
    }

    function renderModal() {
      const node = state.selectedNodeId ? state.nodeMap.get(state.selectedNodeId) : null;
      if (!node) return;

      modalTitle.textContent = node.title || node.id;
      modalSubtitle.textContent = `${node.type || "unknown"} · ${node.path}`;

      modalMetadata.innerHTML = [
        ["ID", node.id], ["Type", node.type], ["Title", node.title], ["Path", node.path],
        ["Status", node.status], ["Created", node.created], ["Updated", node.updated],
        ["Tags", (node.tags || []).join(", ")], ["Incoming", node.incoming_count], ["Outgoing", node.outgoing_count]
      ].map(([k,v]) => detailRow(k,v)).join("");

      const outgoing = state.edges.filter(e => e.source === node.id);
      modalOutgoing.innerHTML = outgoing.length ? outgoing.map(e => `
        <div class="preview-item"><strong>${escapeHtml(e.target)}</strong><br>${escapeHtml(e.relation)} · ${e.resolved ? "resolved" : "unresolved"}</div>
      `).join("") : `<div class="empty">No outgoing links.</div>`;

      const backlinks = state.backlinks[node.id] || [];
      modalBacklinks.innerHTML = backlinks.length ? backlinks.map(b => `
        <div class="preview-item"><strong>${escapeHtml(b.source)}</strong><br>${escapeHtml(b.relation)} · ${escapeHtml(b.source_path)}:${escapeHtml(b.line)}</div>
      `).join("") : `<div class="empty">No backlinks.</div>`;

      const warnings = (state.validationReport.warnings || []).filter(w => w.path === node.path);
      modalWarnings.innerHTML = warnings.length ? warnings.map(w => `
        <div class="preview-item warn"><strong>${escapeHtml(w.kind)}</strong><br>${escapeHtml(w.message)}${w.line ? ` · line ${escapeHtml(w.line)}` : ""}</div>
      `).join("") : `<div class="empty">No warnings for this node.</div>`;

      renderModalEnrichment(node);
      detailModal.classList.add("open");
    }

    async function renderModalEnrichment(node) {
      if (!String(node.id || "").startsWith("iphone-capture-")) {
        modalEnrichment.innerHTML = `<div class="empty">No enrichment context for this node.</div>`;
        return;
      }

      let payload = state.selectedEnrichment;
      if (!payload || payload.node_id !== node.id) {
        modalEnrichment.innerHTML = `<div class="empty">Loading enrichment...</div>`;
        payload = await fetchEnrichment(node.id);
        state.selectedEnrichment = payload;
      }

      if (!payload.has_enrichment) {
        modalEnrichment.innerHTML = `<div class="preview-item warn">${escapeHtml(payload.message || "No enrichment found.")}</div>`;
        return;
      }

      const s = payload.summary || {};
      const w = s.weather || {};
      modalEnrichment.innerHTML = `
        ${detailRow("Date", payload.date)}
        ${detailRow("Records", s.record_count)}
        ${detailRow("Enriched", s.enriched_count)}
        ${detailRow("Latest Steps", s.latest_steps)}
        ${detailRow("Distance", s.latest_distance_mi ? `${s.latest_distance_mi} mi` : "—")}
        ${detailRow("Battery", s.latest_battery ? `${s.latest_battery}%` : "—")}
        ${detailRow("Avg Temp", w.average_temperature_f ? `${w.average_temperature_f}°F` : "—")}
        ${detailRow("High Temp", w.high_temperature_f ? `${w.high_temperature_f}°F` : "—")}
        ${detailRow("Low Temp", w.low_temperature_f ? `${w.low_temperature_f}°F` : "—")}
        ${detailRow("Humidity", w.average_humidity ? `${w.average_humidity}%` : "—")}
        ${detailRow("Wind", w.max_wind_speed_mph ? `${w.max_wind_speed_mph} mph` : "—")}
        ${detailRow("UV Index", w.max_uv_index)}
        ${detailRow("Precip", w.total_precipitation_in ? `${w.total_precipitation_in} in` : "—")}
      `;
    }

    searchInput.addEventListener("input", () => { state.searchTerm = searchInput.value; applyFilters(); draw(); });
    typeFilter.addEventListener("change", () => { state.typeFilter = typeFilter.value; applyFilters(); draw(); });
    resetViewBtn.addEventListener("click", () => { state.cameraX = 0; state.cameraY = 0; state.zoom = 1; draw(); });
    reloadBtn.addEventListener("click", loadGraphData);
    openFileBtn.addEventListener("click", openSelectedFile);
    viewDetailsBtn.addEventListener("click", renderModal);
    closeModalBtn.addEventListener("click", () => detailModal.classList.remove("open"));
    detailModal.addEventListener("click", e => { if (e.target === detailModal) detailModal.classList.remove("open"); });

    $("leftCollapseBtn").addEventListener("click", () => $("leftPanel").classList.toggle("collapsed"));
    $("rightCollapseBtn").addEventListener("click", () => $("rightPanel").classList.toggle("collapsed"));

    canvas.addEventListener("mousedown", e => {
      state.dragging = true; state.didDrag = false; state.dragStartX = e.clientX; state.dragStartY = e.clientY;
    });

    window.addEventListener("mouseup", () => state.dragging = false);

    window.addEventListener("mousemove", e => {
      if (!state.dragging) return;
      const dx = e.clientX - state.dragStartX;
      const dy = e.clientY - state.dragStartY;
      if (Math.abs(dx) > 2 || Math.abs(dy) > 2) state.didDrag = true;
      state.dragStartX = e.clientX; state.dragStartY = e.clientY;
      state.cameraX += dx / state.zoom;
      state.cameraY += dy / state.zoom;
      draw();
    });

    canvas.addEventListener("click", e => {
      if (state.didDrag) { state.didDrag = false; return; }
      const node = pickNodeAtClientPoint(e.clientX, e.clientY);
      if (node) setSelectedNode(node.id);
    });

    canvas.addEventListener("dblclick", async e => {
      const node = pickNodeAtClientPoint(e.clientX, e.clientY);
      if (!node) return;
      setSelectedNode(node.id);
      await openSelectedFile();
    });

    canvas.addEventListener("wheel", e => {
      e.preventDefault();
      const scale = e.deltaY < 0 ? 1.1 : 0.9;
      state.zoom = Math.min(2.8, Math.max(0.25, state.zoom * scale));
      draw();
    }, { passive: false });

    window.addEventListener("resize", resizeCanvas);
    document.addEventListener("keydown", e => {
      if (e.key === "Escape") detailModal.classList.remove("open");
    });

    resizeCanvas();
    loadGraphData().catch(error => {
      rootPathEl.textContent = `Failed to load graph data: ${error.message}`;
      console.error(error);
    });
  </script>
</body>
</html>
'''

def main() -> int:
    HTML_PATH.parent.mkdir(parents=True, exist_ok=True)
    HTML_PATH.write_text(HTML, encoding="utf-8")
    print()
    print("=" * 72)
    print("GLASS GRAPH VIEWER BUILT")
    print("=" * 72)
    print(f"Wrote: {HTML_PATH}")
    print()
    print("Next:")
    print("cd /Volumes/DevDrive/Portable_Python")
    print("source .venv-mac/bin/activate")
    print("python3 LifeOS/life_os_graph_starter/serve_graph_viewer.py")
    print("Hard refresh browser with Command+Shift+R")
    print()
    return 0

if __name__ == "__main__":
    raise SystemExit(main())