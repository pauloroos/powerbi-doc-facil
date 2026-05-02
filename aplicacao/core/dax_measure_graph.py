from __future__ import annotations

import json
import os
import re
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, Iterable, List, Set

import pandas as pd


CLASSIFICATIONS = ("base", "derived", "top_level", "standalone")


def _safe_text(value: Any) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value).strip()


def _measure_name(row: Dict[str, Any]) -> str:
    return _safe_text(row.get("name") or row.get("Name") or row.get("MeasureName"))


def _measure_table(row: Dict[str, Any]) -> str:
    return _safe_text(row.get("tableName") or row.get("TableName") or row.get("Table"))


def build_dependency_graph(measures: Iterable[Dict[str, Any]]) -> Dict[str, List[str]]:
    rows = list(measures)
    measure_names = {_measure_name(row) for row in rows if _measure_name(row)}
    ref_pattern = re.compile(r"\[([^\]]+)\]")
    graph: Dict[str, List[str]] = {}
    for row in rows:
        name = _measure_name(row)
        if not name:
            continue
        expression = _safe_text(row.get("expression") or row.get("Expression"))
        candidates = ref_pattern.findall(expression)
        graph[name] = sorted({candidate for candidate in candidates if candidate in measure_names and candidate != name})
    return graph


def build_reverse_graph(graph: Dict[str, List[str]]) -> Dict[str, List[str]]:
    reverse: Dict[str, List[str]] = defaultdict(list)
    for measure, dependencies in graph.items():
        for dependency in dependencies:
            reverse[dependency].append(measure)
    return {name: sorted(used_by) for name, used_by in reverse.items()}


def classify_measure(name: str, graph: Dict[str, List[str]], reverse: Dict[str, List[str]]) -> str:
    has_dependencies = bool(graph.get(name))
    has_impact = bool(reverse.get(name))
    if not has_dependencies and has_impact:
        return "base"
    if has_dependencies and has_impact:
        return "derived"
    if has_dependencies and not has_impact:
        return "top_level"
    return "standalone"


def compute_depth(name: str, graph: Dict[str, List[str]], cache: Dict[str, int], stack: Set[str] | None = None) -> int:
    if name in cache:
        return cache[name]
    stack = set(stack or set())
    if name in stack:
        return 0
    dependencies = graph.get(name, [])
    if not dependencies:
        cache[name] = 0
        return 0
    stack.add(name)
    depth = 1 + max(compute_depth(dependency, graph, cache, stack) for dependency in dependencies)
    cache[name] = depth
    return depth


def build_measure_graph_payload(file_name: str, measures: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    measure_rows = [row for row in measures if _measure_name(row)]
    graph = build_dependency_graph(measure_rows)
    reverse = build_reverse_graph(graph)
    depth_cache: Dict[str, int] = {}
    enriched = []
    summary = {classification: 0 for classification in CLASSIFICATIONS}

    for row in measure_rows:
        name = _measure_name(row)
        classification = classify_measure(name, graph, reverse)
        summary[classification] += 1
        enriched.append(
            {
                "name": name,
                "table": _measure_table(row),
                "expression": _safe_text(row.get("expression") or row.get("Expression")),
                "description": _safe_text(row.get("description") or row.get("Description")),
                "format": _safe_text(row.get("format") or row.get("Format") or row.get("FormatString")),
                "dependencies": graph.get(name, []),
                "used_by": reverse.get(name, []),
                "classification": classification,
                "dependency_depth": compute_depth(name, graph, depth_cache),
            }
        )

    enriched.sort(key=lambda item: (-item["dependency_depth"], item["name"].lower()))
    return {
        "file": file_name,
        "total_measures": len(enriched),
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "summary": summary,
        "measures": enriched,
    }


def build_measure_graph_from_directory(dataset_name: str, directory: str) -> Dict[str, Any]:
    path = os.path.join(directory, "measures.csv")
    if not os.path.isfile(path):
        payload = build_measure_graph_payload(f"{dataset_name}.pbix", [])
        payload["warning"] = "measures.csv não encontrado."
        return payload
    frame = pd.read_csv(path, sep=";", encoding="utf-8").fillna("")
    return build_measure_graph_payload(f"{dataset_name}.pbix", frame.to_dict(orient="records"))


def save_measure_graph(dataset_name: str, directory: str) -> Dict[str, Any]:
    payload = build_measure_graph_from_directory(dataset_name, directory)
    out_path = os.path.join(directory, "measure_graph.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return payload


def load_or_create_measure_graph(dataset_name: str, directory: str) -> Dict[str, Any]:
    path = os.path.join(directory, "measure_graph.json")
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return save_measure_graph(dataset_name, directory)
