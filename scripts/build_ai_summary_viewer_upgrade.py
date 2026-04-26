#!/usr/bin/env python3

from pathlib import Path

ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")
SERVER_PATH = ROOT / "serve_graph_viewer.py"
HTML_PATH = ROOT / "ui" / "graph-viewer.html"


def patch_server(text: str) -> str:
    if 'if route.startswith("/api/node-summary"):' not in text:
        text = text.replace(
            '''        if route.startswith("/api/enrichment"):
            self.serve_enrichment_payload(parsed)
            return
''',
            '''        if route.startswith("/api/enrichment"):
            self.serve_enrichment_payload(parsed)
            return

        if route.startswith("/api/node-summary"):
            self.serve_node_summary(parsed)
            return
'''
        )

    if "def serve_node_summary(self, parsed):" not in text:
        insert_after = '''    def serve_enrichment_payload(self, parsed):
'''
        method = r'''    def serve_node_summary(self, parsed):
        params = parse_qs(parsed.query)
        node_path = params.get("path", [None])[0]

        if not node_path:
            self.serve_json({"ok": False, "error": "Missing path"}, status=400)
            return

        full_path = ROOT / node_path

        if not full_path.exists():
            self.serve_json({"ok": False, "error": f"File not found: {node_path}"}, status=404)
            return

        try:
            text = full_path.read_text(encoding="utf-8")
            summary = self.extract_callout(text, "[!ai-summary]")
            weather = self.extract_callout(text, "[!weather]")

            self.serve_json({
                "ok": True,
                "path": node_path,
                "has_ai_summary": bool(summary.strip()),
                "ai_summary": summary,
                "has_weather": bool(weather.strip()),
                "weather": weather,
            })
        except Exception as exc:
            self.serve_json({"ok": False, "error": str(exc)}, status=500)

    def extract_callout(self, text, marker):
        lines = text.splitlines()
        output = []
        collecting = False

        for line in lines:
            stripped = line.strip()

            if stripped.startswith("> ") and marker in stripped:
                collecting = True
                output.append(line)
                continue

            if collecting:
                if stripped.startswith("> [!") and marker not in stripped:
                    break

                if stripped.startswith("---"):
                    break

                output.append(line)

        if not output:
            return ""

        cleaned = []
        for line in output:
            clean = line
            if clean.startswith(">"):
                clean = clean[1:].lstrip()
            cleaned.append(clean)

        return "\\n".join(cleaned).strip()


'''
        text = text.replace(insert_after, method + insert_after)

    return text


def patch_html(text: str) -> str:
    # Add AI summary preview card in right panel.
    if 'id="aiSummaryPreview"' not in text:
        text = text.replace(
            '''        <div class="inspector-card">
          <h3>Enrichment Preview</h3>
          <div class="preview-list" id="enrichmentPreview">
            <div class="empty">Select an iPhone capture node.</div>
          </div>
        </div>
''',
            '''        <div class="inspector-card">
          <h3>AI Summary</h3>
          <div class="preview-list" id="aiSummaryPreview">
            <div class="empty">Select a node with a local AI summary.</div>
          </div>
        </div>

        <div class="inspector-card">
          <h3>Enrichment Preview</h3>
          <div class="preview-list" id="enrichmentPreview">
            <div class="empty">Select an iPhone capture node.</div>
          </div>
        </div>
'''
        )

    # Add modal AI card.
    if 'id="modalAiSummary"' not in text:
        text = text.replace(
            '''          <section class="modal-card">
            <h3>Enrichment Context</h3>
            <div id="modalEnrichment"></div>
          </section>
''',
            '''          <section class="modal-card">
            <h3>AI Summary</h3>
            <div id="modalAiSummary"></div>
          </section>

          <section class="modal-card">
            <h3>Enrichment Context</h3>
            <div id="modalEnrichment"></div>
          </section>
'''
        )

    # Add JS element references.
    if 'const aiSummaryPreviewEl = $("aiSummaryPreview");' not in text:
        text = text.replace(
            '''    const enrichmentPreviewEl = $("enrichmentPreview");
''',
            '''    const aiSummaryPreviewEl = $("aiSummaryPreview");
    const enrichmentPreviewEl = $("enrichmentPreview");
'''
        )

    if 'const modalAiSummary = $("modalAiSummary");' not in text:
        text = text.replace(
            '''    const modalEnrichment = $("modalEnrichment");
''',
            '''    const modalAiSummary = $("modalAiSummary");
    const modalEnrichment = $("modalEnrichment");
'''
        )

    # Add helper functions before setSelectedNode.
    if "async function renderAiSummaryPreview(node)" not in text:
        funcs = r'''
    function markdownCalloutToHtml(text) {
      if (!text || !text.trim()) return `<div class="empty">No summary found.</div>`;

      const lines = text.split("\\n").filter(line => line.trim() !== "");
      return lines.map(line => {
        const clean = line.trim();

        if (clean.startsWith("[!ai-summary]")) return "";
        if (clean.startsWith("##")) return `<div style="font-weight:900; margin-bottom:8px;">${escapeHtml(clean.replace(/^#+\\s*/, ""))}</div>`;
        if (clean.startsWith("- ")) return `<div class="muted">• ${escapeHtml(clean.slice(2))}</div>`;
        if (clean.toLowerCase().startsWith("generated:")) return `<div class="muted">${escapeHtml(clean)}</div>`;
        return `<div class="muted">${escapeHtml(clean)}</div>`;
      }).join("");
    }

    async function fetchNodeSummary(node) {
      if (!node || !node.path) return null;

      const response = await fetch(`/api/node-summary?path=${encodeURIComponent(node.path)}&ts=${Date.now()}`);
      if (!response.ok) throw new Error(`Node summary request failed: ${response.status}`);
      return await response.json();
    }

    async function renderAiSummaryPreview(node) {
      if (!node) {
        aiSummaryPreviewEl.innerHTML = `<div class="empty">Select a node with a local AI summary.</div>`;
        return;
      }

      aiSummaryPreviewEl.innerHTML = `<div class="empty">Checking for AI summary...</div>`;

      try {
        const payload = await fetchNodeSummary(node);

        if (!payload || !payload.has_ai_summary) {
          aiSummaryPreviewEl.innerHTML = `<div class="empty">No AI summary found for this node.</div>`;
          return;
        }

        const shortText = payload.ai_summary
          .split("\\n")
          .filter(line => line.trim() && !line.includes("[!ai-summary]") && !line.trim().startsWith("##"))
          .slice(0, 5)
          .join("\\n");

        aiSummaryPreviewEl.innerHTML = `
          <div class="preview-item">
            ${markdownCalloutToHtml(shortText)}
          </div>
        `;
      } catch (error) {
        aiSummaryPreviewEl.innerHTML = `<div class="preview-item warn">AI summary failed: ${escapeHtml(error.message)}</div>`;
      }
    }

    async function renderModalAiSummary(node) {
      if (!node) {
        modalAiSummary.innerHTML = `<div class="empty">No node selected.</div>`;
        return;
      }

      modalAiSummary.innerHTML = `<div class="empty">Loading AI summary...</div>`;

      try {
        const payload = await fetchNodeSummary(node);

        if (!payload || !payload.has_ai_summary) {
          modalAiSummary.innerHTML = `<div class="empty">No AI summary found for this node.</div>`;
          return;
        }

        modalAiSummary.innerHTML = `
          <div class="preview-item">
            ${markdownCalloutToHtml(payload.ai_summary)}
          </div>
        `;
      } catch (error) {
        modalAiSummary.innerHTML = `<div class="preview-item warn">AI summary failed: ${escapeHtml(error.message)}</div>`;
      }
    }

'''
        text = text.replace("    function setSelectedNode(nodeId) {", funcs + "    function setSelectedNode(nodeId) {")

    # Reset preview on no node.
    if 'aiSummaryPreviewEl.innerHTML = `<div class="empty">Select a node with a local AI summary.</div>`;' not in text:
        text = text.replace(
            '''        compactMetaEl.innerHTML = `<div class="empty">No node selected yet.</div>`;
        enrichmentPreviewEl.innerHTML = `<div class="empty">Select an iPhone capture node.</div>`;
''',
            '''        compactMetaEl.innerHTML = `<div class="empty">No node selected yet.</div>`;
        aiSummaryPreviewEl.innerHTML = `<div class="empty">Select a node with a local AI summary.</div>`;
        enrichmentPreviewEl.innerHTML = `<div class="empty">Select an iPhone capture node.</div>`;
'''
        )

    # Render preview when selected.
    if "renderAiSummaryPreview(node);" not in text:
        text = text.replace(
            '''      renderBacklinkPreview(node);
      renderEnrichmentPreview(node);
      draw();
''',
            '''      renderBacklinkPreview(node);
      renderAiSummaryPreview(node);
      renderEnrichmentPreview(node);
      draw();
'''
        )

    # Render modal summary.
    if "renderModalAiSummary(node);" not in text:
        text = text.replace(
            '''      renderModalEnrichment(node);
      detailModal.classList.add("open");
''',
            '''      renderModalAiSummary(node);
      renderModalEnrichment(node);
      detailModal.classList.add("open");
'''
        )

    return text


def main() -> int:
    if not SERVER_PATH.exists():
        raise FileNotFoundError(f"Missing server file: {SERVER_PATH}")
    if not HTML_PATH.exists():
        raise FileNotFoundError(f"Missing HTML file: {HTML_PATH}")

    SERVER_PATH.write_text(patch_server(SERVER_PATH.read_text(encoding="utf-8")), encoding="utf-8")
    HTML_PATH.write_text(patch_html(HTML_PATH.read_text(encoding="utf-8")), encoding="utf-8")

    print()
    print("=" * 72)
    print("AI SUMMARY VIEWER UPGRADE BUILT")
    print("=" * 72)
    print(f"Patched: {SERVER_PATH}")
    print(f"Patched: {HTML_PATH}")
    print()
    print("Next:")
    print("cd /Volumes/DevDrive/Portable_Python")
    print("source .venv-mac/bin/activate")
    print("python3 LifeOS/life_os_graph_starter/scripts/run_local_ai_summaries.py")
    print("python3 LifeOS/life_os_graph_starter/serve_graph_viewer.py")
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
