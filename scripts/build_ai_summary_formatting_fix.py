#!/usr/bin/env python3

from pathlib import Path

ROOT = Path("/Volumes/DevDrive/Portable_Python/LifeOS/life_os_graph_starter")
HTML_PATH = ROOT / "ui" / "graph-viewer.html"


def patch_html(text: str) -> str:
    old = r'''    function markdownCalloutToHtml(text) {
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
    }'''

    new = r'''    function markdownCalloutToHtml(text, mode = "full") {
      if (!text || !text.trim()) return `<div class="empty">No summary found.</div>`;

      const rawLines = text
        .split("\n")
        .map(line => line.trim())
        .filter(Boolean);

      let title = "Local AI Summary";
      let generated = "";
      const bullets = [];
      const notes = [];

      for (const line of rawLines) {
        if (line.includes("[!ai-summary]")) continue;

        if (line.startsWith("##")) {
          title = line.replace(/^#+\s*/, "").replace(/^🧠\s*/, "").trim();
          continue;
        }

        if (line.toLowerCase().startsWith("generated:")) {
          generated = line.replace(/^generated:\s*/i, "").trim();
          continue;
        }

        if (line.startsWith("- ")) {
          bullets.push(line.slice(2).trim());
          continue;
        }

        if (line.startsWith("• ")) {
          bullets.push(line.slice(2).trim());
          continue;
        }

        notes.push(line);
      }

      const visibleBullets = mode === "preview" ? bullets.slice(0, 3) : bullets;
      const visibleNotes = mode === "preview" ? notes.slice(0, 2) : notes;

      const header = `
        <div style="display:flex; align-items:center; justify-content:space-between; gap:10px; margin-bottom:10px;">
          <div style="font-weight:950; letter-spacing:-0.03em; color:var(--text);">${escapeHtml(title)}</div>
          ${generated ? `<span class="chip" style="font-size:11px; padding:5px 8px;">${escapeHtml(generated)}</span>` : ""}
        </div>
      `;

      const bulletHtml = visibleBullets.length
        ? `
          <div style="display:grid; gap:8px;">
            ${visibleBullets.map(item => `
              <div style="
                display:grid;
                grid-template-columns:18px minmax(0,1fr);
                gap:8px;
                align-items:start;
                padding:9px 10px;
                border:1px solid rgba(180,215,255,0.13);
                border-radius:14px;
                background:rgba(255,255,255,0.045);
              ">
                <span style="
                  width:9px;
                  height:9px;
                  margin-top:5px;
                  border-radius:999px;
                  background:linear-gradient(135deg, var(--cyan), var(--violet));
                  box-shadow:0 0 18px rgba(105,228,255,0.35);
                "></span>
                <span style="color:var(--muted); line-height:1.42;">${escapeHtml(item)}</span>
              </div>
            `).join("")}
          </div>
        `
        : "";

      const noteHtml = visibleNotes.length
        ? `
          <div style="display:grid; gap:8px; margin-top:${bulletHtml ? "10px" : "0"};">
            ${visibleNotes.map(item => `
              <div style="
                color:var(--muted);
                line-height:1.45;
                padding:10px 12px;
                border-radius:14px;
                background:rgba(255,255,255,0.035);
                border:1px solid rgba(180,215,255,0.10);
              ">${escapeHtml(item)}</div>
            `).join("")}
          </div>
        `
        : "";

      const more = mode === "preview" && bullets.length > 3
        ? `<div class="status-line" style="margin-top:10px;">+ ${bullets.length - 3} more in View Details</div>`
        : "";

      return `
        <div>
          ${header}
          ${bulletHtml || noteHtml ? bulletHtml + noteHtml : `<div class="empty">Summary exists, but no readable content was found.</div>`}
          ${more}
        </div>
      `;
    }'''

    if old not in text:
        print("WARNING: Exact old formatter block not found. Applying fallback patch.")
        start = text.find("    function markdownCalloutToHtml(text")
        if start == -1:
            raise RuntimeError("Could not find markdownCalloutToHtml function.")

        end = text.find("\n    async function fetchNodeSummary", start)
        if end == -1:
            raise RuntimeError("Could not locate end of formatter function.")

        text = text[:start] + new + "\n" + text[end:]
    else:
        text = text.replace(old, new)

    text = text.replace(
        "${markdownCalloutToHtml(shortText)}",
        '${markdownCalloutToHtml(shortText, "preview")}'
    )

    text = text.replace(
        "${markdownCalloutToHtml(payload.ai_summary)}",
        '${markdownCalloutToHtml(payload.ai_summary, "full")}'
    )

    return text


def main() -> int:
    html = HTML_PATH.read_text(encoding="utf-8")
    HTML_PATH.write_text(patch_html(html), encoding="utf-8")

    print()
    print("=" * 72)
    print("AI SUMMARY CARD FORMATTED")
    print("=" * 72)
    print(f"Patched: {HTML_PATH}")
    print()
    print("Next:")
    print("python3 LifeOS/life_os_graph_starter/serve_graph_viewer.py")
    print("Then hard refresh with Command+Shift+R")
    print()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())