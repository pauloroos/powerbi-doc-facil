"""Geração de relatório HTML interativo (modelo semântico + relatório PBIR)."""
from __future__ import annotations

import base64
import html
import json
import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

from core.helpers import get_base_path, normalize_path


def _resolve_doc_title(doc_i18n: dict, has_semantic: bool, has_report: bool) -> str:
    if has_semantic and has_report:
        return doc_i18n.get("title_full", doc_i18n["title"])
    if has_report and not has_semantic:
        return doc_i18n.get("title_report_only", doc_i18n.get("title_full", doc_i18n["title"]))
    return doc_i18n["title"]


def _resolve_cover_subtitle(doc_i18n: dict, has_semantic: bool, has_report: bool) -> str:
    if has_semantic and has_report:
        return doc_i18n.get("cover_subtitle_full", doc_i18n["cover_subtitle"])
    if has_report and not has_semantic:
        return doc_i18n.get("cover_subtitle_report", doc_i18n.get("cover_subtitle_full", doc_i18n["cover_subtitle"]))
    return doc_i18n["cover_subtitle"]


def _build_about_items(
    doc_i18n: dict,
    has_semantic: bool,
    has_report: bool,
    *,
    has_bookmarks: bool = False,
) -> List[tuple[str, str]]:
    items: List[tuple[str, str]] = []
    if has_semantic:
        items.extend(
            [
                ("overview_section_numbered", "overview_section_description"),
                ("diagram_section_numbered", "diagram_section_description"),
                ("columns_section_numbered", "columns_section_description"),
                ("measures_section_numbered", "measures_section_description"),
                ("relationships_section_numbered", "relationships_section_description"),
                ("partitions_section_numbered", "partitions_section_description"),
                ("parameters_section_numbered", "parameters_section_description"),
            ]
        )
    if has_report:
        items.extend(
            [
                ("report_overview_section_numbered", "report_overview_section_description"),
                ("report_pages_section_numbered", "report_pages_section_description"),
                ("report_visuals_section_numbered", "report_visuals_section_description"),
            ]
        )
        if has_bookmarks:
            items.append(
                ("report_bookmarks_section_numbered", "report_bookmarks_section_description")
            )
    return items


def _escape(value: Any) -> str:
    return html.escape(str(value) if value is not None else "")


def _strip_inline_markdown(text: str) -> str:
    return re.sub(r"\*\*(.+?)\*\*", r"\1", text)


def _markdown_to_html(text: str) -> str:
    if not text:
        return ""
    text = text.replace("`", "'")
    parts: List[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("### "):
            parts.append(f"<h4>{_escape(_strip_inline_markdown(line[4:].strip()))}</h4>")
            continue
        if line.startswith("## "):
            parts.append(f"<h3>{_escape(_strip_inline_markdown(line[3:].strip()))}</h3>")
            continue
        if line.startswith("# "):
            parts.append(f"<h2>{_escape(_strip_inline_markdown(line[2:].strip()))}</h2>")
            continue
        if line.startswith("* ") or line.startswith("- "):
            content = _format_inline_markdown(line[2:])
            parts.append(f"<ul><li>{content}</li></ul>")
            continue
        parts.append(f"<p>{_format_inline_markdown(line)}</p>")
    return "\n".join(parts)


def _format_inline_markdown(text: str) -> str:
    escaped = _escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)


def _load_csv_frames(directory: str) -> Dict[str, pd.DataFrame]:
    file_paths = {
        "Calculation Groups": os.path.join(directory, "calculation_groups.csv"),
        "Columns": os.path.join(directory, "columns.csv"),
        "Measures": os.path.join(directory, "measures.csv"),
        "Parameters": os.path.join(directory, "parameters.csv"),
        "Partitions": os.path.join(directory, "partitions.csv"),
        "Relationships": os.path.join(directory, "relationships.csv"),
    }
    return {
        name: pd.read_csv(path, encoding="utf-8", delimiter=";").fillna("")
        for name, path in file_paths.items()
        if os.path.exists(path)
    }


def _diagram_data_uri(path: Optional[str]) -> Optional[str]:
    if not path or not os.path.isfile(path):
        return None
    ext = os.path.splitext(path)[1].lower().lstrip(".") or "png"
    mime = "image/png" if ext == "png" else f"image/{ext}"
    with open(path, "rb") as handle:
        encoded = base64.b64encode(handle.read()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _resolve_logo_path(logo_path: str) -> Optional[str]:
    configured_logo_path = normalize_path(logo_path) if logo_path else ""
    default_logo_path = os.path.join(get_base_path(), "assets", "report-default-logo.png")
    logo_to_use = (
        configured_logo_path
        if configured_logo_path and os.path.exists(configured_logo_path)
        else default_logo_path
    )
    return logo_to_use if os.path.exists(logo_to_use) else None


def _has_bookmark_data(directory: str) -> bool:
    bookmarks_csv = os.path.join(directory, "bookmarks.csv")
    if not os.path.isfile(bookmarks_csv):
        return False
    bookmarks_df = pd.read_csv(bookmarks_csv, encoding="utf-8", delimiter=";").fillna("")
    return not bookmarks_df.empty


def _table_html(
    headers: List[str],
    rows: List[List[str]],
    *,
    doc_i18n: dict,
    header_keys: Optional[List[str]] = None,
    expression_cols: Optional[set[int]] = None,
    searchable: bool = False,
) -> str:
    if not rows:
        return ""
    expression_cols = expression_cols or set()
    header_keys = header_keys or headers
    thead = "".join(
        f"<th>{_escape(doc_i18n.get('headers', {}).get(key, doc_i18n.get('report_headers', {}).get(key, key)))}</th>"
        for key in header_keys
    )
    body_rows: List[str] = []
    for row in rows:
        cells: List[str] = []
        search_bits: List[str] = []
        for idx, cell in enumerate(row):
            search_bits.append(str(cell))
            if idx in expression_cols:
                cells.append(f"<td><pre class=\"expr\">{_escape(cell)}</pre></td>")
            else:
                cells.append(f"<td>{_escape(cell)}</td>")
        attrs = f' data-search="{_escape(" ".join(search_bits).lower())}"' if searchable else ""
        body_rows.append(f"<tr{attrs}>{''.join(cells)}</tr>")
    search_attr = ' class="searchable-table"' if searchable else ""
    return (
        f'<div class="table-wrap"><table{search_attr}>'
        f"<thead><tr>{thead}</tr></thead>"
        f"<tbody>{''.join(body_rows)}</tbody>"
        "</table></div>"
    )


def _build_nav_items(
    doc_i18n: dict,
    has_semantic: bool,
    has_report: bool,
    *,
    has_bookmarks: bool = False,
) -> List[tuple[str, str, str]]:
    items: List[tuple[str, str, str]] = []
    if has_semantic:
        items.extend(
            [
                ("overview", doc_i18n.get("html_nav_overview", doc_i18n["overview_title"]), "overview"),
                ("diagram", doc_i18n.get("html_nav_diagram", doc_i18n["diagram_title"]), "diagram"),
                ("columns", doc_i18n["sections"]["Columns"], "columns"),
                ("measures", doc_i18n["sections"]["Measures"], "measures"),
                ("relationships", doc_i18n["sections"]["Relationships"], "relationships"),
                ("partitions", doc_i18n["sections"]["Partitions"], "partitions"),
                ("parameters", doc_i18n["sections"]["Parameters"], "parameters"),
            ]
        )
        calc_label = doc_i18n["sections"].get("Calculation Groups")
        if calc_label:
            items.append(("calculation-groups", calc_label, "calculation-groups"))
    if has_report:
        items.extend(
            [
                ("report-overview", doc_i18n.get("report_overview_title", "Relatório"), "report-overview"),
                ("report-pages", doc_i18n.get("report_pages_title", "Páginas"), "report-pages"),
                ("report-visuals", doc_i18n.get("report_visuals_title", "Visuais"), "report-visuals"),
            ]
        )
        if has_bookmarks:
            items.append(
                (
                    "report-bookmarks",
                    doc_i18n.get("report_bookmarks_title", "Bookmarks"),
                    "report-bookmarks",
                )
            )
    return items


def _section_header(title: str, section_id: str, doc_i18n: dict) -> str:
    anchor_label = _escape(doc_i18n.get("html_section_anchor", "Link para esta seção"))
    return (
        f'<div class="section-header">'
        f'<h2 id="{section_id}-heading">{_escape(title)}</h2>'
        f'<a class="section-anchor" href="#{section_id}" aria-label="{anchor_label}" title="{anchor_label}">#</a>'
        f"</div>"
    )


def _inline_css() -> str:
    return """
:root {
  --bg: #f8f9fb;
  --surface: #ffffff;
  --surface-elevated: #ffffff;
  --text: #111827;
  --muted: #6b7280;
  --border: #e5e7eb;
  --border-subtle: #f0f1f3;
  --accent: #0d9488;
  --accent-hover: #0f766e;
  --accent-soft: #ecfdf5;
  --accent-muted: rgba(13, 148, 136, 0.08);
  --header-h: 3.25rem;
  --sidebar-w: 15.5rem;
  --shadow-sm: 0 1px 2px rgba(16, 24, 40, 0.06);
  --shadow-md: 0 4px 12px rgba(16, 24, 40, 0.08);
  --radius: 0.5rem;
  --radius-lg: 0.75rem;
  --font-sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-mono: ui-monospace, "Cascadia Code", Consolas, "Courier New", monospace;
  --prose-width: 75ch;
  --transition: 0.22s ease;
}
html[data-theme="dark"] {
  --bg: #0b0f14;
  --surface: #131920;
  --surface-elevated: #1a222d;
  --text: #f3f4f6;
  --muted: #9ca3af;
  --border: #2a3441;
  --border-subtle: #1e2630;
  --accent: #2dd4bf;
  --accent-hover: #5eead4;
  --accent-soft: #134e4a;
  --accent-muted: rgba(45, 212, 191, 0.1);
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 4px 16px rgba(0, 0, 0, 0.4);
}
*, *::before, *::after { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: var(--font-sans);
  background: var(--bg);
  color: var(--text);
  line-height: 1.6;
  font-size: 0.9375rem;
  -webkit-font-smoothing: antialiased;
}
.app-shell {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}
.topbar {
  position: sticky;
  top: 0;
  z-index: 400;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  height: var(--header-h);
  padding: 0 1rem 0 0.75rem;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}
.topbar-left {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  min-width: 0;
  flex-shrink: 0;
}
.topbar-brand {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-width: 0;
  text-decoration: none;
  color: inherit;
}
.header-logo {
  display: block;
  max-height: 1.75rem;
  max-width: 7rem;
  width: auto;
  height: auto;
  object-fit: contain;
  flex-shrink: 0;
}
.topbar-title {
  font-size: 0.875rem;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 14rem;
  color: var(--text);
}
.topbar-center {
  flex: 1;
  min-width: 0;
  display: flex;
  justify-content: center;
  padding: 0 0.5rem;
}
.search-box {
  width: 100%;
  max-width: 22rem;
  padding: 0.4rem 0.75rem 0.4rem 2rem;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--bg);
  color: var(--text);
  font-size: 0.8125rem;
  font-family: inherit;
  transition: border-color var(--transition), box-shadow var(--transition);
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' fill='%236b7280' viewBox='0 0 16 16'%3E%3Cpath d='M11.742 10.344a6.5 6.5 0 1 0-1.397 1.398h-.001l3.85 3.85a1 1 0 0 0 1.415-1.414l-3.85-3.85zm-5.242 1.1a5.5 5.5 0 1 1 0-11 5.5 5.5 0 0 1 0 11z'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: 0.6rem center;
}
.search-box:focus {
  outline: none;
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-muted);
}
.topbar-right {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-shrink: 0;
}
.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2rem;
  height: 2rem;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: transparent;
  color: var(--muted);
  cursor: pointer;
  font-size: 0.95rem;
  line-height: 1;
  padding: 0;
  transition: background var(--transition), color var(--transition), border-color var(--transition);
}
.icon-btn:hover {
  background: var(--accent-muted);
  color: var(--accent);
  border-color: var(--accent);
}
.icon-btn .icon-expand { display: none; }
.app-shell.sidebar-collapsed .sidebar-toggle .icon-collapse { display: none; }
.app-shell.sidebar-collapsed .sidebar-toggle .icon-expand { display: inline; }
.app-body {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
  transition: grid-template-columns var(--transition);
}
.app-shell.sidebar-collapsed .app-body {
  grid-template-columns: 0 minmax(0, 1fr);
}
.sidebar-backdrop {
  display: none;
  position: fixed;
  inset: 0;
  top: var(--header-h);
  background: rgba(11, 15, 20, 0.5);
  z-index: 250;
  backdrop-filter: blur(2px);
}
.sidebar {
  grid-column: 1;
  min-width: 0;
  width: var(--sidebar-w);
  background: var(--surface);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  position: sticky;
  top: var(--header-h);
  align-self: start;
  height: calc(100vh - var(--header-h));
  overflow-x: hidden;
  overflow-y: auto;
  z-index: 300;
  transition: opacity var(--transition), visibility var(--transition);
}
.app-shell.sidebar-collapsed .sidebar {
  visibility: hidden;
  opacity: 0;
  pointer-events: none;
  border-right-color: transparent;
}
.nav-section-label {
  font-size: 0.6875rem;
  font-weight: 600;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--muted);
  padding: 1rem 1rem 0.4rem;
  margin: 0;
}
.nav {
  list-style: none;
  padding: 0.25rem 0.65rem 1rem;
  margin: 0;
  flex: 1;
}
.nav a {
  display: block;
  padding: 0.38rem 0.6rem;
  border-radius: calc(var(--radius) - 0.1rem);
  color: var(--muted);
  text-decoration: none;
  font-size: 0.8125rem;
  font-weight: 500;
  transition: background var(--transition), color var(--transition);
  border-left: 2px solid transparent;
}
.nav a:hover {
  background: var(--accent-muted);
  color: var(--text);
}
.nav a.active {
  background: var(--accent-soft);
  color: var(--accent);
  border-left-color: var(--accent);
  font-weight: 600;
}
.sidebar-footer {
  padding: 0.75rem 1rem 1rem;
  border-top: 1px solid var(--border);
  margin-top: auto;
}
.sidebar-footer .meta {
  font-size: 0.6875rem;
  color: var(--muted);
  margin: 0.2rem 0 0;
  line-height: 1.45;
}
.content {
  grid-column: 2;
  min-width: 0;
  padding: 0 2rem 3rem;
}
.doc-hero {
  margin: 0 -2rem 1.75rem;
  padding: 2.5rem 2rem 2rem;
  background: linear-gradient(180deg, var(--accent-muted) 0%, transparent 100%);
  border-bottom: 1px solid var(--border-subtle);
}
.doc-hero-eyebrow {
  margin: 0 0 0.5rem;
  font-size: 0.8125rem;
  font-weight: 500;
  color: var(--accent);
  letter-spacing: 0.02em;
  text-transform: uppercase;
}
.doc-hero-title {
  margin: 0 0 0.35rem;
  font-size: clamp(1.75rem, 4vw, 2.25rem);
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--text);
}
.doc-hero-dataset {
  margin: 0 0 0.75rem;
  font-size: 1.0625rem;
  font-weight: 500;
  color: var(--muted);
}
.doc-hero-meta {
  margin: 0;
  font-size: 0.8125rem;
  color: var(--muted);
}
.about-panel {
  margin-bottom: 1.5rem;
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  background: var(--surface);
  overflow: hidden;
}
.about-panel summary {
  padding: 0.75rem 1rem;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  list-style: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  color: var(--text);
  user-select: none;
  transition: background var(--transition);
}
.about-panel summary::-webkit-details-marker { display: none; }
.about-panel summary::after {
  content: "+";
  font-size: 1.1rem;
  font-weight: 400;
  color: var(--muted);
  transition: transform var(--transition);
}
.about-panel[open] summary::after {
  content: "−";
}
.about-panel summary:hover { background: var(--accent-muted); }
.about-panel-body {
  padding: 0 1rem 1rem;
  border-top: 1px solid var(--border-subtle);
}
.about-panel-body .lead {
  font-size: 0.875rem;
  color: var(--muted);
  margin: 0.75rem 0;
  max-width: var(--prose-width);
}
.about-list {
  margin: 0;
  padding: 0;
  list-style: none;
  font-size: 0.8125rem;
}
.about-list li {
  padding: 0.45rem 0;
  border-bottom: 1px solid var(--border-subtle);
  color: var(--muted);
  line-height: 1.5;
}
.about-list li:last-child { border-bottom: none; }
.about-list strong { color: var(--text); font-weight: 600; }
section {
  scroll-margin-top: calc(var(--header-h) + 1rem);
  margin-bottom: 2rem;
}
section.hidden-by-search { display: none; }
.section-header {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 1rem;
  padding-bottom: 0.65rem;
  border-bottom: 1px solid var(--border);
}
.section-header h2 {
  margin: 0;
  font-size: 1.375rem;
  font-weight: 700;
  letter-spacing: -0.01em;
  line-height: 1.3;
}
.section-anchor {
  opacity: 0;
  color: var(--muted);
  text-decoration: none;
  font-size: 1rem;
  font-weight: 400;
  padding: 0.15rem 0.35rem;
  border-radius: 0.25rem;
  transition: opacity var(--transition), color var(--transition), background var(--transition);
}
.section-header:hover .section-anchor,
.section-anchor:focus {
  opacity: 1;
  color: var(--accent);
  background: var(--accent-muted);
}
.section-body {
  max-width: var(--prose-width);
}
section h3 {
  margin: 1.5rem 0 0.65rem;
  font-size: 1rem;
  font-weight: 600;
  color: var(--text);
}
section h3:first-of-type { margin-top: 0; }
.lead { color: var(--muted); margin-top: 0; font-size: 0.9375rem; }
.overview-body { max-width: var(--prose-width); }
.overview-body h2, .overview-body h3, .overview-body h4 { text-align: left; }
.overview-body p { text-align: justify; }
.overview-fallback {
  max-width: var(--prose-width);
  border-left: 3px solid var(--accent);
  padding: 0.75rem 0 0.75rem 1rem;
  color: var(--muted);
  background: var(--accent-muted);
  border-radius: 0 var(--radius) var(--radius) 0;
}
.diagram-wrap {
  text-align: center;
  overflow-x: auto;
  position: relative;
  margin-top: 0.5rem;
}
.diagram-wrap img.diagram-img {
  max-width: 100%;
  height: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  cursor: zoom-in;
  background: var(--surface);
}
.diagram-fullscreen-btn {
  position: absolute;
  top: 0.5rem;
  right: 0.5rem;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
  color: var(--text);
  padding: 0.35rem 0.55rem;
  cursor: pointer;
  font-size: 0.85rem;
  box-shadow: var(--shadow-sm);
  opacity: 0.85;
  transition: opacity var(--transition);
}
.diagram-wrap:hover .diagram-fullscreen-btn { opacity: 1; }
.diagram-lightbox {
  position: fixed;
  inset: 0;
  z-index: 600;
  background: rgba(11, 15, 20, 0.94);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1.5rem;
}
.diagram-lightbox[hidden] { display: none !important; }
.diagram-lightbox img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: var(--radius);
}
.diagram-lightbox-close {
  position: absolute;
  top: 1rem;
  right: 1rem;
  border: none;
  border-radius: var(--radius);
  background: rgba(255, 255, 255, 0.12);
  color: #fff;
  font-size: 1.5rem;
  line-height: 1;
  width: 2.5rem;
  height: 2.5rem;
  cursor: pointer;
}
.table-wrap {
  overflow-x: auto;
  margin-top: 0.75rem;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  background: var(--surface);
}
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.8125rem;
}
th, td {
  border-bottom: 1px solid var(--border-subtle);
  padding: 0.55rem 0.75rem;
  vertical-align: top;
  text-align: left;
}
tr:last-child td { border-bottom: none; }
th {
  background: var(--bg);
  font-weight: 600;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--muted);
  white-space: nowrap;
}
tbody tr:hover td { background: var(--accent-muted); }
tr.hidden-row { display: none; }
pre.expr {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: var(--font-mono);
  font-size: 0.78rem;
  text-align: left;
  line-height: 1.45;
}
.meta { font-size: 0.8125rem; color: var(--muted); }
@media (max-width: 900px) {
  .topbar-title { display: none; }
  .topbar-center { flex: 1; }
  .search-box { max-width: none; }
  .app-body {
    display: block;
    grid-template-columns: none;
  }
  .content {
    grid-column: auto;
    padding: 0 1rem 2.5rem;
  }
  .doc-hero {
    margin: 0 -1rem 1.25rem;
    padding: 1.75rem 1rem 1.5rem;
  }
  .sidebar {
    position: fixed;
    top: var(--header-h);
    left: 0;
    bottom: 0;
    grid-column: auto;
    height: auto;
    visibility: visible;
    opacity: 1;
    pointer-events: auto;
    transform: translateX(-105%);
    box-shadow: var(--shadow-md);
    transition: transform var(--transition);
  }
  .app-shell.sidebar-open .sidebar { transform: translateX(0); }
  .app-shell.sidebar-open .sidebar-backdrop { display: block; }
  .app-shell.sidebar-collapsed .sidebar { transform: translateX(-105%); }
}
@media (min-width: 901px) {
  .app-shell.sidebar-collapsed .sidebar-backdrop { display: none !important; }
  .sidebar-backdrop { display: none !important; }
}
"""


def _inline_js() -> str:
    return """
(function () {
  var root = document.documentElement;
  var stored = localStorage.getItem('pbi-doc-theme');
  if (stored === 'dark' || stored === 'light') root.setAttribute('data-theme', stored);
  var themeBtn = document.getElementById('theme-toggle');
  if (themeBtn) {
    themeBtn.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      localStorage.setItem('pbi-doc-theme', next);
    });
  }
  var layout = document.getElementById('app-shell');
  var sidebarToggle = document.getElementById('sidebar-toggle');
  var sidebarBackdrop = document.getElementById('sidebar-backdrop');
  var sidebarStorageKey = 'pbi-doc-sidebar-collapsed';
  var mobileMq = window.matchMedia('(max-width: 900px)');

  function isMobileSidebar() {
    return mobileMq.matches;
  }

  function syncSidebarToggleState() {
    if (!layout || !sidebarToggle) return;
    if (isMobileSidebar()) {
      var mobileOpen = layout.classList.contains('sidebar-open');
      sidebarToggle.setAttribute('aria-expanded', mobileOpen ? 'true' : 'false');
      return;
    }
    layout.classList.remove('sidebar-open');
    if (sidebarBackdrop) sidebarBackdrop.hidden = true;
    var collapsed = sessionStorage.getItem(sidebarStorageKey) === '1';
    layout.classList.toggle('sidebar-collapsed', collapsed);
    sidebarToggle.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
  }

  function toggleSidebar() {
    if (!layout) return;
    if (isMobileSidebar()) {
      var open = layout.classList.toggle('sidebar-open');
      if (sidebarBackdrop) sidebarBackdrop.hidden = !open;
      if (sidebarToggle) sidebarToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      return;
    }
    var collapsed = layout.classList.toggle('sidebar-collapsed');
    sessionStorage.setItem(sidebarStorageKey, collapsed ? '1' : '0');
    if (sidebarToggle) sidebarToggle.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
  }

  if (sidebarToggle) sidebarToggle.addEventListener('click', toggleSidebar);
  if (sidebarBackdrop) {
    sidebarBackdrop.addEventListener('click', function () {
      if (!layout) return;
      layout.classList.remove('sidebar-open');
      sidebarBackdrop.hidden = true;
      if (sidebarToggle) sidebarToggle.setAttribute('aria-expanded', 'false');
    });
  }
  if (mobileMq.addEventListener) {
    mobileMq.addEventListener('change', syncSidebarToggleState);
  } else if (mobileMq.addListener) {
    mobileMq.addListener(syncSidebarToggleState);
  }
  syncSidebarToggleState();

  var search = document.getElementById('global-search');
  if (search) {
    search.addEventListener('input', function () {
      var q = search.value.trim().toLowerCase();
      document.querySelectorAll('.searchable-table tbody tr').forEach(function (row) {
        var text = row.getAttribute('data-search') || '';
        row.classList.toggle('hidden-row', q.length > 0 && text.indexOf(q) === -1);
      });
      document.querySelectorAll('section[data-searchable]').forEach(function (section) {
        if (!q) { section.classList.remove('hidden-by-search'); return; }
        var rows = section.querySelectorAll('.searchable-table tbody tr:not(.hidden-row)');
        section.classList.toggle('hidden-by-search', rows.length === 0);
      });
    });
  }
  var navLinks = document.querySelectorAll('.nav a');
  var sections = Array.prototype.slice.call(document.querySelectorAll('main section[id]'));
  function setActive(id) {
    navLinks.forEach(function (link) {
      link.classList.toggle('active', link.getAttribute('href') === '#' + id);
    });
  }
  window.addEventListener('scroll', function () {
    var headerH = 56;
    var pos = window.scrollY + headerH + 24;
    var current = sections[0] ? sections[0].id : '';
    sections.forEach(function (sec) {
      if (sec.offsetTop <= pos) current = sec.id;
    });
    setActive(current);
  }, { passive: true });

  var lightbox = document.getElementById('diagram-lightbox');
  var lightboxImg = lightbox ? lightbox.querySelector('img') : null;
  var lightboxClose = document.getElementById('diagram-lightbox-close');

  function openDiagramLightbox(src, alt) {
    if (!lightbox || !lightboxImg || !src) return;
    lightboxImg.src = src;
    lightboxImg.alt = alt || '';
    lightbox.hidden = false;
    document.body.style.overflow = 'hidden';
  }

  function closeDiagramLightbox() {
    if (!lightbox) return;
    lightbox.hidden = true;
    document.body.style.overflow = '';
  }

  document.querySelectorAll('[data-diagram-fullscreen]').forEach(function (trigger) {
    trigger.addEventListener('click', function (event) {
      event.preventDefault();
      event.stopPropagation();
      var img = document.querySelector('.diagram-img');
      if (!img) return;
      openDiagramLightbox(img.getAttribute('src'), img.getAttribute('alt'));
    });
  });
  document.querySelectorAll('.diagram-img').forEach(function (img) {
    img.addEventListener('click', function () {
      openDiagramLightbox(img.getAttribute('src'), img.getAttribute('alt'));
    });
    img.addEventListener('keydown', function (event) {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        openDiagramLightbox(img.getAttribute('src'), img.getAttribute('alt'));
      }
    });
  });
  if (lightboxClose) lightboxClose.addEventListener('click', closeDiagramLightbox);
  if (lightbox) {
    lightbox.addEventListener('click', function (event) {
      if (event.target === lightbox) closeDiagramLightbox();
    });
  }
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && lightbox && !lightbox.hidden) closeDiagramLightbox();
  });
})();
"""


def create_project_html_report(
    *,
    dataset_name: str,
    doc_lang: str,
    directory: str,
    dataset_result_dir: str,
    imagem_diagrama_path: Optional[str],
    logo_path: str = "",
    doc_i18n: dict,
    has_semantic: bool,
    has_report: bool,
    overview_text: Optional[str],
    ai_status: str = "skipped",
    generated_at: Optional[datetime] = None,
) -> str:
    generated_at = generated_at or datetime.now()
    doc_title = _resolve_doc_title(doc_i18n, has_semantic, has_report)
    cover_subtitle = _resolve_cover_subtitle(doc_i18n, has_semantic, has_report)
    has_bookmarks = has_report and _has_bookmark_data(directory)
    nav_items = _build_nav_items(doc_i18n, has_semantic, has_report, has_bookmarks=has_bookmarks)
    diagram_uri = _diagram_data_uri(imagem_diagrama_path)
    logo_file = _resolve_logo_path(logo_path)
    logo_uri = _diagram_data_uri(logo_file)

    sections_html: List[str] = []

    hero_html = (
        f'<header class="doc-hero">'
        f'<p class="doc-hero-eyebrow">{_escape(cover_subtitle)}</p>'
        f'<h1 class="doc-hero-title">{_escape(doc_title)}</h1>'
        f'<p class="doc-hero-dataset">{_escape(dataset_name)}</p>'
        f'<p class="doc-hero-meta">{_escape(generated_at.strftime("%Y-%m-%d"))}</p>'
        f"</header>"
    )
    sections_html.append(hero_html)

    about_items = _build_about_items(
        doc_i18n, has_semantic, has_report, has_bookmarks=has_bookmarks
    )
    if about_items:
        about_li = []
        for label_key, desc_key in about_items:
            about_li.append(
                f"<li><strong>{_escape(doc_i18n[label_key])}</strong> — {_escape(doc_i18n[desc_key])}</li>"
            )
        about_summary = _escape(doc_i18n.get("html_about_summary", doc_i18n["about_title"]))
        sections_html.append(
            f'<details class="about-panel" id="about">'
            f"<summary>{about_summary}</summary>"
            f'<div class="about-panel-body">'
            f'<p class="lead">{_escape(doc_i18n["about_intro"])}</p>'
            f'<ul class="about-list">{"".join(about_li)}</ul>'
            f"</div></details>"
        )

    if has_semantic:
        overview_html = ""
        if overview_text and ai_status == "ok":
            overview_html = f'<div class="overview-body">{_markdown_to_html(overview_text)}</div>'
        elif overview_text:
            overview_html = f'<div class="overview-fallback"><p>{_escape(overview_text)}</p></div>'

        sections_html.append(
            f'<section id="overview">'
            f'{_section_header(doc_i18n["overview_title"], "overview", doc_i18n)}'
            f'<div class="section-body">'
            f'<p><strong>{_escape(doc_i18n["semantic_model_label"].format(dataset=dataset_name))}</strong></p>'
            f'<p class="lead">{_escape(doc_i18n["overview_summary"])}</p>'
            f"{overview_html}</div></section>"
        )

        if diagram_uri:
            diagram_alt = _escape(doc_i18n.get("figure_diagram_caption", "Diagram"))
            fullscreen_label = _escape(doc_i18n.get("html_diagram_fullscreen", "Ver diagrama em tela cheia"))
            sections_html.append(
                f'<section id="diagram">'
                f'{_section_header(doc_i18n["diagram_title"], "diagram", doc_i18n)}'
                f'<div class="diagram-wrap">'
                f'<img class="diagram-img" src="{diagram_uri}" alt="{diagram_alt}" tabindex="0" role="button" aria-label="{fullscreen_label}">'
                f'<button type="button" class="diagram-fullscreen-btn" data-diagram-fullscreen aria-label="{fullscreen_label}">⛶</button>'
                f"</div>"
                f'<p class="meta">{_escape(doc_i18n.get("figure_diagram_caption", ""))}</p></section>'
            )

        dataframes = _load_csv_frames(directory)

        if "Columns" in dataframes and not dataframes["Columns"].empty:
            df_columns = dataframes["Columns"]
            tables = [
                table_name
                for table_name in df_columns["tableName"].unique()
                if not (
                    str(table_name).startswith("DateTableTemplate")
                    or str(table_name).startswith("LocalDateTable")
                )
            ]
            parts = [
                f'<section id="columns" data-searchable>'
                f'{_section_header(doc_i18n["sections"]["Columns"], "columns", doc_i18n)}'
            ]
            table_label = doc_i18n["headers"].get("Table", "Tabela")
            for table_name in tables:
                table_description = (
                    df_columns[df_columns["tableName"] == table_name]["tableDescription"].iloc[0]
                    if "tableDescription" in df_columns.columns
                    else ""
                )
                rows = []
                for _, row in df_columns[df_columns["tableName"] == table_name].iterrows():
                    rows.append(
                        [
                            str(row.get("name", "")),
                            str(row.get("sortedBy", "")),
                            str(row.get("format", "")),
                            str(row.get("expression", "")),
                        ]
                    )
                parts.append(
                    f"<h3>{_escape(table_label)}: {_escape(table_name)}</h3>"
                    f"<p><strong>{_escape(doc_i18n['table_description_label'])}</strong>{_escape(table_description)}</p>"
                    + _table_html(
                        ["Column", "Sorted By", "Format", "Expression"],
                        rows,
                        doc_i18n=doc_i18n,
                        header_keys=["Column", "Sorted By", "Format", "Expression"],
                        expression_cols={3},
                        searchable=True,
                    )
                )
            parts.append("</section>")
            sections_html.append("".join(parts))

        semantic_sections = [
            (
                "Measures",
                "measures",
                ["Name", "Expression", "Description", "Format"],
                ["name", "expression", "description", "format"],
                {1},
            ),
            (
                "Relationships",
                "relationships",
                ["Relationship", "isActive", "isBidirectional"],
                ["relationship", "isActive", "isBidirectional"],
                set(),
            ),
            (
                "Partitions",
                "partitions",
                ["Table", "Type", "Query"],
                ["tableName", "type", "queryDefinition"],
                {2},
            ),
            (
                "Parameters",
                "parameters",
                ["Name", "Description", "Expression"],
                ["name", "description", "expression"],
                {2},
            ),
            (
                "Calculation Groups",
                "calculation-groups",
                ["Group", "Item", "Expression", "Ordinal", "Format"],
                ["calculationGroup", "calculationItem", "expression", "ordinal", "format"],
                {2},
            ),
        ]
        for key, section_id, headers, columns, expr_cols in semantic_sections:
            if key not in dataframes or dataframes[key].empty:
                continue
            rows = []
            for _, row in dataframes[key].iterrows():
                rows.append([str(row.get(col, "")) for col in columns])
            sections_html.append(
                f'<section id="{section_id}" data-searchable>'
                f'{_section_header(doc_i18n["sections"].get(key, key), section_id, doc_i18n)}'
                + _table_html(
                    headers,
                    rows,
                    doc_i18n=doc_i18n,
                    header_keys=headers,
                    expression_cols=expr_cols,
                    searchable=True,
                )
                + "</section>"
            )

    if has_report:
        if not has_semantic:
            note = doc_i18n.get("report_remote_model_note", "")
            if note:
                sections_html.append(f'<section id="report-note"><p class="lead">{_escape(note)}</p></section>')

        summary_path = os.path.join(directory, "report_summary.json")
        if os.path.isfile(summary_path):
            with open(summary_path, "r", encoding="utf-8") as handle:
                summary = json.load(handle)
            sections_html.append(
                f'<section id="report-overview">'
                f'{_section_header(doc_i18n.get("report_overview_title", "Relatório"), "report-overview", doc_i18n)}'
                f'<div class="section-body"><p>{_escape(doc_i18n.get("report_overview_body", "").format(name=summary.get("reportName", ""), pages=summary.get("pageCount", 0), visuals=summary.get("visualCount", 0), bookmarks=summary.get("bookmarkCount", 0), connection=summary.get("connectionType", ""), theme=summary.get("theme", "")))}</p></div></section>'
            )

        pages_csv = os.path.join(directory, "pages.csv")
        if os.path.isfile(pages_csv):
            pages_df = pd.read_csv(pages_csv, encoding="utf-8", delimiter=";").fillna("")
            if not pages_df.empty:
                rows = [
                    [str(row.get(h, "")) for h in ["order", "displayName", "visualCount", "filters"]]
                    for _, row in pages_df.iterrows()
                ]
                sections_html.append(
                    f'<section id="report-pages">'
                    f'{_section_header(doc_i18n.get("report_pages_title", "Páginas"), "report-pages", doc_i18n)}'
                    + _table_html(
                        ["order", "displayName", "visualCount", "filters"],
                        rows,
                        doc_i18n=doc_i18n,
                        header_keys=["order", "displayName", "visualCount", "filters"],
                    )
                    + "</section>"
                )

        visuals_csv = os.path.join(directory, "visuals.csv")
        if os.path.isfile(visuals_csv):
            visuals_df = pd.read_csv(visuals_csv, encoding="utf-8", delimiter=";").fillna("")
            if not visuals_df.empty:
                headers = ["page", "visual", "visualType", "title", "bindings", "width", "height"]
                rows = [[str(row.get(h, "")) for h in headers] for _, row in visuals_df.iterrows()]
                sections_html.append(
                    f'<section id="report-visuals" data-searchable>'
                    f'{_section_header(doc_i18n.get("report_visuals_title", "Visuais"), "report-visuals", doc_i18n)}'
                    + _table_html(headers, rows, doc_i18n=doc_i18n, header_keys=headers, searchable=True)
                    + "</section>"
                )

        bookmarks_csv = os.path.join(directory, "bookmarks.csv")
        if has_bookmarks and os.path.isfile(bookmarks_csv):
            bookmarks_df = pd.read_csv(bookmarks_csv, encoding="utf-8", delimiter=";").fillna("")
            if not bookmarks_df.empty:
                headers = ["displayName", "name", "group", "state"]
                rows = [[str(row.get(h, "")) for h in headers] for _, row in bookmarks_df.iterrows()]
                sections_html.append(
                    f'<section id="report-bookmarks">'
                    f'{_section_header(doc_i18n.get("report_bookmarks_title", "Bookmarks"), "report-bookmarks", doc_i18n)}'
                    + _table_html(headers, rows, doc_i18n=doc_i18n, header_keys=headers)
                    + "</section>"
                )

    nav_html = "".join(f'<li><a href="#{sid}">{_escape(label)}</a></li>' for sid, label, _ in nav_items)
    lang_attr = doc_i18n.get("language_code", doc_lang)
    generated_label = doc_i18n.get("cover_generated_on", "Generated on {date}").format(
        date=generated_at.strftime("%Y-%m-%d")
    )
    footer_label = doc_i18n.get("html_generated_footer", doc_i18n.get("footer_generated", "")).format(
        datetime=generated_at.strftime("%Y-%m-%d %H:%M")
    )
    sidebar_toggle_label = _escape(doc_i18n.get("html_sidebar_toggle", "Alternar menu"))
    sidebar_collapse_icon = _escape(doc_i18n.get("html_sidebar_collapse", "Recolher menu"))
    sidebar_expand_icon = _escape(doc_i18n.get("html_sidebar_expand", "Expandir menu"))
    logo_alt = _escape(doc_i18n.get("html_logo_alt", "Logo"))
    lightbox_close_label = _escape(doc_i18n.get("html_diagram_close", "Fechar"))
    nav_label = _escape(doc_i18n.get("html_nav_label", "Navegação"))
    header_logo_html = (
        f'<img class="header-logo" src="{logo_uri}" alt="{logo_alt}">' if logo_uri else ""
    )
    theme_toggle_label = _escape(doc_i18n.get("html_theme_toggle", "Alternar tema"))
    lightbox_html = ""
    if diagram_uri:
        lightbox_html = (
            f'<div id="diagram-lightbox" class="diagram-lightbox" role="dialog" aria-modal="true" hidden>'
            f'<button type="button" id="diagram-lightbox-close" class="diagram-lightbox-close" aria-label="{lightbox_close_label}">&times;</button>'
            f'<img src="{diagram_uri}" alt="{_escape(doc_i18n.get("figure_diagram_caption", "Diagram"))}">'
            f"</div>"
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="{_escape(lang_attr)}" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_escape(dataset_name)} — {_escape(doc_title)}</title>
<style>{_inline_css()}</style>
</head>
<body>
<div class="app-shell" id="app-shell">
<header class="topbar">
<div class="topbar-left">
<button type="button" id="sidebar-toggle" class="icon-btn sidebar-toggle" aria-controls="sidebar" aria-expanded="true" aria-label="{sidebar_toggle_label}" title="{sidebar_toggle_label}">
<span class="icon-collapse" aria-hidden="true" title="{sidebar_collapse_icon}">☰</span>
<span class="icon-expand" aria-hidden="true" title="{sidebar_expand_icon}">☰</span>
</button>
<div class="topbar-brand">{header_logo_html}<span class="topbar-title">{_escape(doc_title)}</span></div>
</div>
<div class="topbar-center">
<input type="search" id="global-search" class="search-box" placeholder="{_escape(doc_i18n.get("html_search_placeholder", "Buscar…"))}" aria-label="{_escape(doc_i18n.get("html_search_placeholder", "Buscar"))}">
</div>
<div class="topbar-right">
<button type="button" id="theme-toggle" class="icon-btn" aria-label="{theme_toggle_label}" title="{theme_toggle_label}">◐</button>
</div>
</header>
<div class="app-body">
<div class="sidebar-backdrop" id="sidebar-backdrop" hidden></div>
<aside class="sidebar" id="sidebar">
<p class="nav-section-label">{nav_label}</p>
<ul class="nav">{nav_html}</ul>
<div class="sidebar-footer">
<p class="meta">{_escape(generated_label)}</p>
<p class="meta">{_escape(footer_label)}</p>
</div>
</aside>
<main class="content">
{"".join(sections_html)}
</main>
</div>
</div>
{lightbox_html}
<script>{_inline_js()}</script>
</body>
</html>
"""

    dir_path = os.path.join(dataset_result_dir, "Documentacao")
    os.makedirs(dir_path, exist_ok=True)
    file_path = os.path.join(dir_path, f"{dataset_name}.{doc_lang}.html")
    with open(file_path, "w", encoding="utf-8") as handle:
        handle.write(html_doc)
    return file_path
