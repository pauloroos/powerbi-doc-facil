from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


EXTRACTION_ENGINE_DAXSTUDIO = "daxstudio"
EXTRACTION_ENGINE_PBIXRAY = "pbixray"
# Motor legado "daxstudio" não é mais exposto; valores antigos viram pbixray.
SUPPORTED_EXTRACTION_ENGINES = (EXTRACTION_ENGINE_PBIXRAY,)


CSV_COLUMNS: Dict[str, List[str]] = {
    "measures.csv": [
        "tableName",
        "name",
        "expression",
        "format",
        "isHidden",
        "description",
        "type",
        "displayFolder",
    ],
    "columns.csv": [
        "tableName",
        "tableDescription",
        "name",
        "column",
        "sortedBy",
        "format",
        "displayFolder",
        "isHidden",
        "expression",
    ],
    "relationships.csv": [
        "from",
        "fromCardinality",
        "to",
        "toCardinality",
        "isActive",
        "isBidirectional",
        "relationship",
    ],
    "calculation_groups.csv": [
        "calculationGroup",
        "precedence",
        "calculationItem",
        "expression",
        "format",
        "ordinal",
        "calculationGroupColumn",
        "ordinalColumn",
    ],
    "parameters.csv": ["name", "expression", "description"],
    "partitions.csv": [
        "tableName",
        "description",
        "queryDefinition",
        "modifiedTime",
        "refreshedTime",
        "type",
    ],
}


def normalize_extraction_engine(value: str | None) -> str:
    normalized = (value or "").strip().lower()
    if normalized == EXTRACTION_ENGINE_DAXSTUDIO:
        return EXTRACTION_ENGINE_PBIXRAY
    if normalized in SUPPORTED_EXTRACTION_ENGINES:
        return normalized
    return EXTRACTION_ENGINE_PBIXRAY


def _empty_frame(name: str) -> pd.DataFrame:
    return pd.DataFrame(columns=CSV_COLUMNS[name])


def _safe_str(value: Any) -> str:
    if value is None:
        return ""
    try:
        if pd.isna(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value)


def _bool_text(value: Any) -> str:
    if isinstance(value, bool):
        return "True" if value else "False"
    text = _safe_str(value).strip().lower()
    return "True" if text in {"true", "1", "yes", "sim"} else "False"


def _object_ref(table: Any, column: Any) -> str:
    table_name = _safe_str(table)
    column_name = _safe_str(column)
    if not table_name or not column_name:
        return ""
    return f"'{table_name}'[{column_name}]"


def _get_frame(model: Any, attr: str, report: Dict[str, Any]) -> pd.DataFrame:
    try:
        value = getattr(model, attr)
    except Exception as exc:
        report["warnings"].append(f"{attr}: {exc}")
        return pd.DataFrame()
    if value is None:
        return pd.DataFrame()
    if isinstance(value, pd.DataFrame):
        return value.fillna("")
    try:
        return pd.DataFrame(value).fillna("")
    except Exception as exc:
        report["warnings"].append(f"{attr}: não foi possível converter para DataFrame ({exc})")
        return pd.DataFrame()


def _pick(row: pd.Series, *names: str) -> Any:
    for name in names:
        if name in row:
            return row[name]
    return ""


def _relationship_cardinality(value: Any) -> Tuple[str, str]:
    text = _safe_str(value).replace("_", "").replace(" ", "").lower()
    mapping = {
        "manytoone": ("*", "1"),
        "onetomany": ("1", "*"),
        "manytomany": ("*", "*"),
        "onetoone": ("1", "1"),
        "m:1": ("*", "1"),
        "1:m": ("1", "*"),
        "m:m": ("*", "*"),
        "1:1": ("1", "1"),
    }
    return mapping.get(text, ("", ""))


def _is_bidirectional(value: Any) -> str:
    text = _safe_str(value).replace("_", "").replace(" ", "").lower()
    return "True" if any(token in text for token in ("both", "bidirectional", "twoway")) else "False"


def _ordered_frame(rows: List[Dict[str, Any]], name: str) -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=CSV_COLUMNS[name])
    if frame.empty:
        return _empty_frame(name)
    return frame.fillna("")


def build_pbixray_csv_frames(model: Any) -> Tuple[Dict[str, pd.DataFrame], Dict[str, Any]]:
    report: Dict[str, Any] = {
        "engine": EXTRACTION_ENGINE_PBIXRAY,
        "status": "success",
        "warnings": [],
        "relationships_skipped": 0,
        "generated_at": datetime.utcnow().isoformat() + "Z",
    }

    measures = _get_frame(model, "dax_measures", report)
    schema = _get_frame(model, "schema", report)
    dax_columns = _get_frame(model, "dax_columns", report)
    relationships = _get_frame(model, "relationships", report)
    power_query = _get_frame(model, "power_query", report)
    m_parameters = _get_frame(model, "m_parameters", report)
    dax_tables = _get_frame(model, "dax_tables", report)

    measure_rows = []
    for _, row in measures.iterrows():
        measure_rows.append(
            {
                "tableName": _pick(row, "TableName", "tableName"),
                "name": _pick(row, "Name", "name"),
                "expression": _pick(row, "Expression", "expression"),
                "format": _pick(row, "Format", "FormatString", "format"),
                "isHidden": _pick(row, "IsHidden", "isHidden"),
                "description": _pick(row, "Description", "description"),
                "type": _pick(row, "DataType", "type"),
                "displayFolder": _pick(row, "DisplayFolder", "displayFolder"),
            }
        )

    column_rows_by_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
    for _, row in schema.iterrows():
        table_name = _safe_str(_pick(row, "TableName", "tableName"))
        column_name = _safe_str(_pick(row, "ColumnName", "name", "columnName"))
        if not table_name or not column_name:
            continue
        column_rows_by_key[(table_name, column_name)] = {
            "tableName": table_name,
            "tableDescription": "",
            "name": column_name,
            "column": _object_ref(table_name, column_name),
            "sortedBy": "",
            "format": _pick(row, "PandasDataType", "DataType", "format"),
            "displayFolder": "",
            "isHidden": "",
            "expression": "",
        }

    for _, row in dax_columns.iterrows():
        table_name = _safe_str(_pick(row, "TableName", "tableName"))
        column_name = _safe_str(_pick(row, "ColumnName", "name", "columnName"))
        if not table_name or not column_name:
            continue
        existing = column_rows_by_key.get((table_name, column_name))
        if existing is None:
            existing = {
                "tableName": table_name,
                "tableDescription": "",
                "name": column_name,
                "column": _object_ref(table_name, column_name),
                "sortedBy": "",
                "format": "",
                "displayFolder": "",
                "isHidden": "",
                "expression": "",
            }
            column_rows_by_key[(table_name, column_name)] = existing
        existing["expression"] = _pick(row, "Expression", "expression")

    relationship_rows = []
    for _, row in relationships.iterrows():
        from_table = _pick(row, "FromTableName", "fromTableName")
        from_column = _pick(row, "FromColumnName", "fromColumnName")
        to_table = _pick(row, "ToTableName", "toTableName")
        to_column = _pick(row, "ToColumnName", "toColumnName")
        from_cardinality, to_cardinality = _relationship_cardinality(_pick(row, "Cardinality", "cardinality"))
        is_bidirectional = _is_bidirectional(_pick(row, "CrossFilteringBehavior", "crossFilteringBehavior"))
        from_ref = _object_ref(from_table, from_column)
        to_ref = _object_ref(to_table, to_column)
        if not from_ref or not to_ref:
            report["relationships_skipped"] += 1
            continue
        arrow = "<-->" if is_bidirectional == "True" else "<--"
        relationship_rows.append(
            {
                "from": from_ref,
                "fromCardinality": from_cardinality,
                "to": to_ref,
                "toCardinality": to_cardinality,
                "isActive": _bool_text(_pick(row, "IsActive", "isActive")),
                "isBidirectional": is_bidirectional,
                "relationship": f"{from_ref} ( {from_cardinality} {arrow} {to_cardinality} ) {to_ref}",
            }
        )

    partition_rows = []
    for _, row in power_query.iterrows():
        partition_rows.append(
            {
                "tableName": _pick(row, "TableName", "tableName"),
                "description": _pick(row, "Description", "description"),
                "queryDefinition": _pick(row, "Expression", "expression"),
                "modifiedTime": _pick(row, "ModifiedTime", "modifiedTime"),
                "refreshedTime": "",
                "type": "M",
            }
        )
    for _, row in dax_tables.iterrows():
        partition_rows.append(
            {
                "tableName": _pick(row, "TableName", "tableName"),
                "description": _pick(row, "Description", "description"),
                "queryDefinition": _pick(row, "Expression", "expression"),
                "modifiedTime": _pick(row, "ModifiedTime", "modifiedTime"),
                "refreshedTime": "",
                "type": "DAX",
            }
        )

    parameter_rows = []
    for _, row in m_parameters.iterrows():
        parameter_rows.append(
            {
                "name": _pick(row, "ParameterName", "Name", "name"),
                "expression": _pick(row, "Expression", "expression"),
                "description": _pick(row, "Description", "description"),
            }
        )

    frames = {
        "measures.csv": _ordered_frame(measure_rows, "measures.csv"),
        "columns.csv": _ordered_frame(list(column_rows_by_key.values()), "columns.csv"),
        "relationships.csv": _ordered_frame(relationship_rows, "relationships.csv"),
        "calculation_groups.csv": _empty_frame("calculation_groups.csv"),
        "parameters.csv": _ordered_frame(parameter_rows, "parameters.csv"),
        "partitions.csv": _ordered_frame(partition_rows, "partitions.csv"),
    }
    return frames, report


@dataclass
class PbixrayExtractionEngine:
    def extract(
        self,
        pbix_folder: str,
        resultado_dir: str,
        language: str = "pt-BR",
        result_dirs_by_dataset: Dict[str, str] | None = None,
        dataset_timings: Optional[Dict[str, Dict[str, float]]] = None,
    ) -> List[str]:
        from pbixray import PBIXRay

        dataset_names = [
            os.path.splitext(name)[0]
            for name in os.listdir(pbix_folder)
            if name.lower().endswith(".pbix")
        ]

        for dataset_name in dataset_names:
            pbix_path = os.path.join(pbix_folder, f"{dataset_name}.pbix")
            dataset_result_dir = (result_dirs_by_dataset or {}).get(dataset_name, resultado_dir)
            output_dir = os.path.join(dataset_result_dir, "Arquivos", dataset_name)
            os.makedirs(output_dir, exist_ok=True)
            t0 = time.monotonic()
            try:
                model = PBIXRay(pbix_path)
                frames, report = build_pbixray_csv_frames(model)
                report["dataset"] = dataset_name
                report["pbix_file"] = os.path.basename(pbix_path)
                for file_name, frame in frames.items():
                    frame.to_csv(os.path.join(output_dir, file_name), sep=";", index=False, encoding="utf-8")
            except Exception as exc:
                report = {
                    "engine": EXTRACTION_ENGINE_PBIXRAY,
                    "status": "error",
                    "dataset": dataset_name,
                    "pbix_file": os.path.basename(pbix_path),
                    "error": str(exc),
                    "generated_at": datetime.utcnow().isoformat() + "Z",
                }
            elapsed = max(0.0, time.monotonic() - t0)
            report["extraction_seconds"] = round(elapsed, 3)
            if dataset_timings is not None:
                bucket = dataset_timings.setdefault(dataset_name, {})
                bucket["extraction_seconds"] = bucket.get("extraction_seconds", 0.0) + elapsed
            with open(os.path.join(output_dir, "extraction_report.json"), "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2, ensure_ascii=False)

        return dataset_names


@dataclass
class DaxStudioExtractionEngine:
    cmd: str
    ssas_dll: str
    pbi_desktop: str

    def describe(self) -> Dict[str, str]:
        return {
            "engine": EXTRACTION_ENGINE_DAXSTUDIO,
            "cmd": self.cmd,
            "ssas_dll": self.ssas_dll,
            "pbi_desktop": self.pbi_desktop,
        }
