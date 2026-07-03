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
EXTRACTION_ENGINE_PBIP = "pbip"
EXTRACTION_ENGINE_AUTO = "auto"
# Motor legado "daxstudio" não é mais exposto; valores antigos viram pbixray.
SUPPORTED_EXTRACTION_ENGINES = (
    EXTRACTION_ENGINE_PBIXRAY,
    EXTRACTION_ENGINE_PBIP,
    EXTRACTION_ENGINE_AUTO,
)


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
    if normalized in {"", "default"}:
        return EXTRACTION_ENGINE_AUTO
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


def _sanitize_name(value: Any) -> str:
    text = _safe_str(value).strip()
    if "\n" in text:
        text = text.split("\n", 1)[0].strip()
    if "\t" in text:
        text = text.split("\t", 1)[0].strip()
    return text


def _unwrap_pbip_model(raw: Any) -> Dict[str, Any]:
    if isinstance(raw, dict) and isinstance(raw.get("model"), dict):
        inner = raw["model"]
        if "tables" in inner or "relationships" in inner or "expressions" in inner:
            return inner
    if isinstance(raw, dict):
        return raw
    return {}


def _load_tmsl_model_bim(semantic_model_dir: str) -> Dict[str, Any]:
    bim_path = os.path.join(semantic_model_dir, "definition", "model.bim")
    if not os.path.isfile(bim_path):
        bim_path = os.path.join(semantic_model_dir, "model.bim")
    if not os.path.isfile(bim_path):
        return {}
    with open(bim_path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)
    model = payload.get("model") if isinstance(payload, dict) else payload
    return model if isinstance(model, dict) else {}


def _load_pbip_model_dict(source: Any) -> Tuple[Dict[str, Any], List[str]]:
    warnings: List[str] = []
    if isinstance(source, dict):
        return _unwrap_pbip_model(source), warnings
    path = str(source)
    try:
        from pbipinspect.inspect import create_inspect

        inspect = create_inspect(path)
        raw = getattr(inspect.pbip, "_model", None) or getattr(inspect.pbip, "model", None)
        if isinstance(raw, dict):
            return _unwrap_pbip_model(raw), warnings
    except Exception as exc:
        warnings.append(f"pbipinspect: {exc}")

    semantic_dir = path
    if os.path.isfile(path) and path.lower().endswith(".pbip"):
        from core.pbip_discovery import _resolve_pbip_artifacts
        from pathlib import Path

        report_dir, semantic_dir_path = _resolve_pbip_artifacts(Path(path))
        semantic_dir = str(semantic_dir_path) if semantic_dir_path else ""
    if semantic_dir and os.path.isdir(semantic_dir):
        tmsl = _load_tmsl_model_bim(semantic_dir)
        if tmsl:
            return tmsl, warnings
        warnings.append(f"TMSL model.bim não encontrado em {semantic_dir}")
    return {}, warnings


def build_pbip_csv_frames(model: Any) -> Tuple[Dict[str, pd.DataFrame], Dict[str, Any]]:
    report: Dict[str, Any] = {
        "engine": EXTRACTION_ENGINE_PBIP,
        "status": "success",
        "warnings": [],
        "relationships_skipped": 0,
        "generated_at": datetime.utcnow().isoformat() + "Z",
    }
    model_dict, load_warnings = _load_pbip_model_dict(model)
    report["warnings"].extend(load_warnings)
    if not model_dict:
        report["status"] = "error"
        report["error"] = "Modelo semântico não encontrado ou ilegível."
        empty = {name: _empty_frame(name) for name in CSV_COLUMNS}
        return empty, report

    measure_rows: List[Dict[str, Any]] = []
    column_rows_by_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
    partition_rows: List[Dict[str, Any]] = []
    calculation_rows: List[Dict[str, Any]] = []

    for table in model_dict.get("tables") or []:
        if not isinstance(table, dict):
            continue
        table_name = _sanitize_name(table.get("name"))
        table_description = _safe_str(table.get("description"))
        if not table_name:
            continue

        for column in table.get("columns") or []:
            if not isinstance(column, dict):
                continue
            column_name = _sanitize_name(column.get("name"))
            if not column_name:
                continue
            expression = _safe_str(column.get("expression") or column.get("calculated"))
            column_rows_by_key[(table_name, column_name)] = {
                "tableName": table_name,
                "tableDescription": table_description,
                "name": column_name,
                "column": _object_ref(table_name, column_name),
                "sortedBy": _safe_str(column.get("sortByColumn") or column.get("sortedBy")),
                "format": _safe_str(column.get("formatString") or column.get("dataType")),
                "displayFolder": _safe_str(column.get("displayFolder")),
                "isHidden": _bool_text(column.get("isHidden")),
                "expression": expression,
            }

        for measure in table.get("measures") or []:
            if not isinstance(measure, dict):
                continue
            measure_name = _sanitize_name(measure.get("name"))
            if not measure_name:
                continue
            measure_rows.append(
                {
                    "tableName": table_name,
                    "name": measure_name,
                    "expression": _safe_str(measure.get("expression")),
                    "format": _safe_str(measure.get("formatString") or measure.get("format")),
                    "isHidden": _bool_text(measure.get("isHidden")),
                    "description": _safe_str(measure.get("description")),
                    "type": _safe_str(measure.get("dataType") or measure.get("type")),
                    "displayFolder": _safe_str(measure.get("displayFolder")),
                }
            )

        for partition in table.get("partitions") or []:
            if not isinstance(partition, dict):
                continue
            partition_type = _safe_str(partition.get("type") or partition.get("mode") or "M").upper()
            if partition_type.lower() in {"m", "import"}:
                ptype = "M"
            elif partition_type.lower() in {"calculated", "dax"}:
                ptype = "DAX"
            else:
                ptype = partition_type or "M"
            partition_rows.append(
                {
                    "tableName": table_name,
                    "description": _safe_str(partition.get("description")),
                    "queryDefinition": _safe_str(
                        partition.get("expression") or partition.get("raw_expression") or partition.get("queryDefinition")
                    ),
                    "modifiedTime": _safe_str(partition.get("modifiedTime")),
                    "refreshedTime": _safe_str(partition.get("refreshedTime")),
                    "type": ptype,
                }
            )

        for calc_group in table.get("calculationGroups") or []:
            if not isinstance(calc_group, dict):
                continue
            group_name = _safe_str(calc_group.get("name") or table_name)
            precedence = _safe_str(calc_group.get("precedence"))
            for item in calc_group.get("calculationItems") or []:
                if not isinstance(item, dict):
                    continue
                calculation_rows.append(
                    {
                        "calculationGroup": group_name,
                        "precedence": precedence,
                        "calculationItem": _safe_str(item.get("name")),
                        "expression": _safe_str(item.get("expression")),
                        "format": _safe_str(item.get("formatString")),
                        "ordinal": _safe_str(item.get("ordinal")),
                        "calculationGroupColumn": _safe_str(calc_group.get("column")),
                        "ordinalColumn": _safe_str(calc_group.get("ordinalColumn")),
                    }
                )

    relationship_rows: List[Dict[str, Any]] = []
    for rel in model_dict.get("relationships") or []:
        if not isinstance(rel, dict):
            continue
        from_table = _safe_str(rel.get("fromTable"))
        from_column = _safe_str(rel.get("fromColumn"))
        to_table = _safe_str(rel.get("toTable"))
        to_column = _safe_str(rel.get("toColumn"))
        from_ref = _object_ref(from_table, from_column)
        to_ref = _object_ref(to_table, to_column)
        if not from_ref or not to_ref:
            report["relationships_skipped"] += 1
            continue
        from_cardinality = _safe_str(rel.get("fromCardinalitySymbol") or rel.get("fromCardinality"))
        to_cardinality = _safe_str(rel.get("toCardinalitySymbol") or rel.get("toCardinality"))
        if not from_cardinality or not to_cardinality:
            from_cardinality, to_cardinality = _relationship_cardinality(rel.get("cardinality"))
        is_bidirectional = _is_bidirectional(rel.get("crossFilteringBehavior"))
        arrow = "<-->" if is_bidirectional == "True" else "<--"
        relationship_rows.append(
            {
                "from": from_ref,
                "fromCardinality": from_cardinality,
                "to": to_ref,
                "toCardinality": to_cardinality,
                "isActive": _bool_text(rel.get("isActive")),
                "isBidirectional": is_bidirectional,
                "relationship": f"{from_ref} ( {from_cardinality} {arrow} {to_cardinality} ) {to_ref}",
            }
        )

    parameter_rows: List[Dict[str, Any]] = []
    for expression in model_dict.get("expressions") or []:
        if not isinstance(expression, dict):
            continue
        parameter_rows.append(
            {
                "name": _safe_str(expression.get("name")),
                "expression": _safe_str(expression.get("expression")),
                "description": _safe_str(expression.get("description")),
            }
        )

    frames = {
        "measures.csv": _ordered_frame(measure_rows, "measures.csv"),
        "columns.csv": _ordered_frame(list(column_rows_by_key.values()), "columns.csv"),
        "relationships.csv": _ordered_frame(relationship_rows, "relationships.csv"),
        "calculation_groups.csv": _ordered_frame(calculation_rows, "calculation_groups.csv"),
        "parameters.csv": _ordered_frame(parameter_rows, "parameters.csv"),
        "partitions.csv": _ordered_frame(partition_rows, "partitions.csv"),
    }
    return frames, report


@dataclass
class PbipExtractionEngine:
    def extract(
        self,
        sources: List[Any],
        resultado_dir: str,
        language: str = "pt-BR",
        result_dirs_by_dataset: Dict[str, str] | None = None,
        dataset_timings: Optional[Dict[str, Dict[str, float]]] = None,
    ) -> List[str]:
        from core.pbip_discovery import ProjectSource
        from core.pbip_report_parser import parse_pbir_report

        processed: List[str] = []
        for item in sources:
            if isinstance(item, ProjectSource):
                source = item
            else:
                continue
            dataset_name = source.display_name
            dataset_result_dir = (result_dirs_by_dataset or {}).get(dataset_name, resultado_dir)
            output_dir = os.path.join(dataset_result_dir, "Arquivos", dataset_name)
            os.makedirs(output_dir, exist_ok=True)
            t0 = time.monotonic()
            report: Dict[str, Any]
            try:
                if source.semantic_model_dir and os.path.isdir(source.semantic_model_dir):
                    inspect_path = source.root_path if source.root_path.lower().endswith(".pbip") else source.semantic_model_dir
                    frames, report = build_pbip_csv_frames(inspect_path)
                    for file_name, frame in frames.items():
                        frame.to_csv(os.path.join(output_dir, file_name), sep=";", index=False, encoding="utf-8")
                else:
                    report = {
                        "engine": EXTRACTION_ENGINE_PBIP,
                        "status": "report_only",
                        "warnings": ["Modelo semântico local ausente (live connection ou relatório isolado)."],
                        "generated_at": datetime.utcnow().isoformat() + "Z",
                    }
                if source.report_dir and os.path.isdir(source.report_dir):
                    parse_pbir_report(source.report_dir, output_dir)
            except Exception as exc:
                report = {
                    "engine": EXTRACTION_ENGINE_PBIP,
                    "status": "error",
                    "dataset": dataset_name,
                    "error": str(exc),
                    "generated_at": datetime.utcnow().isoformat() + "Z",
                }
            report["dataset"] = dataset_name
            report["source_type"] = "pbip"
            report["report_dir"] = source.report_dir
            report["semantic_model_dir"] = source.semantic_model_dir
            elapsed = max(0.0, time.monotonic() - t0)
            report["extraction_seconds"] = round(elapsed, 3)
            if dataset_timings is not None:
                bucket = dataset_timings.setdefault(dataset_name, {})
                bucket["extraction_seconds"] = bucket.get("extraction_seconds", 0.0) + elapsed
            with open(os.path.join(output_dir, "extraction_report.json"), "w", encoding="utf-8") as handle:
                json.dump(report, handle, indent=2, ensure_ascii=False)
            processed.append(dataset_name)
        return processed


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
