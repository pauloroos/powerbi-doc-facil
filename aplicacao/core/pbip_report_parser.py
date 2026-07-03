"""Parser PBIR → artefatos tabulares para documentação."""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional


def _read_json(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _safe_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _literal_text(node: Any) -> str:
    if not isinstance(node, dict):
        return ""
    literal = node.get("Literal")
    if isinstance(literal, dict):
        raw = _safe_str(literal.get("Value"))
        return raw.strip("'\"")
    expr = node.get("expr")
    if isinstance(expr, dict):
        return _literal_text(expr)
    return ""


def _extract_field_binding(field_node: Any) -> str:
    if not isinstance(field_node, dict):
        return ""
    for key in ("Measure", "Column", "Aggregation", "HierarchyLevel"):
        payload = field_node.get(key)
        if not isinstance(payload, dict):
            continue
        entity = ""
        expression = payload.get("Expression")
        if isinstance(expression, dict):
            source_ref = expression.get("SourceRef") or expression.get("Property")
            if isinstance(source_ref, dict):
                entity = _safe_str(source_ref.get("Entity") or source_ref.get("Source"))
        prop = _safe_str(payload.get("Property"))
        if entity and prop:
            return f"{entity}[{prop}]"
        if prop:
            return prop
    return ""


def _extract_visual_bindings(visual_payload: dict) -> List[str]:
    bindings: List[str] = []
    query = visual_payload.get("query") or {}
    query_state = query.get("queryState") or {}
    if isinstance(query_state, dict):
        for bucket in query_state.values():
            if not isinstance(bucket, dict):
                continue
            projections = bucket.get("projections") or []
            if isinstance(projections, list):
                for projection in projections:
                    if not isinstance(projection, dict):
                        continue
                    field = projection.get("field")
                    binding = _extract_field_binding(field)
                    if binding:
                        bindings.append(binding)
                    query_ref = _safe_str(projection.get("queryRef"))
                    if query_ref and query_ref not in bindings:
                        bindings.append(query_ref)
    return bindings


def _visual_title(visual_payload: dict) -> str:
    title = visual_payload.get("title")
    if isinstance(title, dict):
        text = title.get("text")
        if isinstance(text, dict):
            parsed = _literal_text(text.get("expr") or text)
            if parsed:
                return parsed
    return ""


def _connection_type(report_dir: Path) -> str:
    pbir_path = report_dir / "definition.pbir"
    if not pbir_path.is_file():
        return "unknown"
    try:
        payload = _read_json(pbir_path)
    except Exception:
        return "unknown"
    dataset_ref = payload.get("datasetReference") or {}
    if isinstance(dataset_ref, dict):
        if dataset_ref.get("byPath"):
            return "byPath"
        if dataset_ref.get("byConnection"):
            return "byConnection"
    return "unknown"


def parse_pbir_report(report_dir: str | os.PathLike[str], output_dir: str | os.PathLike[str]) -> Dict[str, Any]:
    """Gera report_summary.json, pages.csv, visuals.csv e bookmarks.csv."""
    report_path = Path(report_dir)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    definition_dir = report_path / "definition"
    report_json_path = definition_dir / "report.json"
    report_meta: dict = {}
    if report_json_path.is_file():
        try:
            report_meta = _read_json(report_json_path) or {}
        except Exception:
            report_meta = {}

    pages_root = definition_dir / "pages"
    pages_index_path = pages_root / "pages.json"
    page_order: List[str] = []
    if pages_index_path.is_file():
        try:
            pages_payload = _read_json(pages_index_path) or {}
            page_order = list(pages_payload.get("order") or [])
        except Exception:
            page_order = []

    if not page_order and pages_root.is_dir():
        page_order = sorted(
            p.name
            for p in pages_root.iterdir()
            if p.is_dir() and (p / "page.json").is_file()
        )

    page_rows: List[dict] = []
    visual_rows: List[dict] = []
    for order_idx, page_name in enumerate(page_order, start=1):
        page_dir = pages_root / page_name
        page_json_path = page_dir / "page.json"
        if not page_json_path.is_file():
            continue
        try:
            page_payload = _read_json(page_json_path) or {}
        except Exception:
            page_payload = {}
        display_name = _safe_str(page_payload.get("displayName") or page_name)
        filters = _safe_str(page_payload.get("filters") or "")

        visuals_dir = page_dir / "visuals"
        page_visuals = 0
        if visuals_dir.is_dir():
            for visual_dir in sorted(visuals_dir.iterdir()):
                if not visual_dir.is_dir():
                    continue
                visual_json_path = visual_dir / "visual.json"
                if not visual_json_path.is_file():
                    continue
                try:
                    visual_payload = _read_json(visual_json_path) or {}
                except Exception:
                    continue
                page_visuals += 1
                visual_body = visual_payload.get("visual") or {}
                position = visual_payload.get("position") or {}
                bindings = _extract_visual_bindings(visual_body if isinstance(visual_body, dict) else {})
                visual_rows.append(
                    {
                        "page": display_name,
                        "pageId": page_name,
                        "visual": visual_dir.name,
                        "visualType": _safe_str(visual_body.get("visualType") if isinstance(visual_body, dict) else ""),
                        "x": _safe_str(position.get("x")),
                        "y": _safe_str(position.get("y")),
                        "width": _safe_str(position.get("width")),
                        "height": _safe_str(position.get("height")),
                        "bindings": "; ".join(bindings),
                        "title": _visual_title(visual_body if isinstance(visual_body, dict) else {}),
                    }
                )

        page_rows.append(
            {
                "pageId": page_name,
                "order": order_idx,
                "displayName": display_name,
                "filters": filters,
                "visualCount": page_visuals,
            }
        )

    bookmark_rows: List[dict] = []
    bookmarks_path = definition_dir / "bookmarks" / "bookmarks.json"
    if bookmarks_path.is_file():
        try:
            bookmarks_payload = _read_json(bookmarks_path) or {}
            for item in bookmarks_payload.get("bookmarks") or []:
                if not isinstance(item, dict):
                    continue
                bookmark_rows.append(
                    {
                        "name": _safe_str(item.get("name")),
                        "displayName": _safe_str(item.get("displayName")),
                        "group": _safe_str(item.get("group") or item.get("bookmarkGroup")),
                        "state": "parsed" if item.get("explorationState") is not None else "",
                    }
                )
        except Exception:
            pass

    summary = {
        "reportName": report_path.name.replace(".Report", "").replace(".report", ""),
        "reportDir": str(report_path.resolve()),
        "theme": _safe_str(((report_meta.get("themeCollection") or {}).get("baseTheme") or {}).get("name")),
        "reportFilters": _safe_str(report_meta.get("filters") or ""),
        "connectionType": _connection_type(report_path),
        "pageCount": len(page_rows),
        "visualCount": len(visual_rows),
        "bookmarkCount": len(bookmark_rows),
    }

    with open(out_path / "report_summary.json", "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=False)

    def _write_csv(name: str, fieldnames: List[str], rows: List[dict]) -> None:
        with open(out_path / name, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, delimiter=";", extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow(row)

    _write_csv(
        "pages.csv",
        ["pageId", "order", "displayName", "filters", "visualCount"],
        page_rows,
    )
    _write_csv(
        "visuals.csv",
        ["page", "pageId", "visual", "visualType", "x", "y", "width", "height", "bindings", "title"],
        visual_rows,
    )
    _write_csv(
        "bookmarks.csv",
        ["name", "displayName", "group", "state"],
        bookmark_rows,
    )
    return summary
