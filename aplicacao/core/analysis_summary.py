from __future__ import annotations

import os
import re
from collections import Counter, defaultdict
from typing import Any, Dict

import pandas as pd


TABLE_REF_RE = re.compile(r"'?([^'\[\]]+)'?\[[^\]]+\]")


def _read_csv(path: str) -> pd.DataFrame:
    if not os.path.isfile(path):
        return pd.DataFrame()
    try:
        return pd.read_csv(path, sep=";", encoding="utf-8").fillna("")
    except Exception:
        return pd.DataFrame()


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _boolish(value: Any) -> bool:
    return _text(value).lower() in {"true", "1", "yes", "sim"}


def _tables_from_relationship_value(value: str) -> set[str]:
    return {match.strip() for match in TABLE_REF_RE.findall(value or "") if match.strip()}


def _relationship_tables(row: Dict[str, Any]) -> set[str]:
    tables = set()
    for key in ("from", "to", "relationship"):
        tables.update(_tables_from_relationship_value(_text(row.get(key))))
    return tables


def _measure_table_usage(measures: pd.DataFrame, table_names: set[str]) -> Counter:
    usage: Counter = Counter()
    if measures.empty:
        return usage
    for _, row in measures.iterrows():
        expression = _text(row.get("expression") or row.get("Expression"))
        used_tables = {
            table
            for table in table_names
            if table and (
                f"{table}[" in expression
                or f"'{table}'[" in expression
                or table in _tables_from_relationship_value(expression)
            )
        }
        for table in used_tables:
            usage[table] += 1
    return usage


def _classify_source(query: str, source_type: str = "") -> str:
    """
    Classifica a “fonte” da tabela para o resumo de análise.
    Partições DAX / tabelas calculadas não são Power Query: rotulamos como "DAX".
    """
    st = _text(source_type).lower()
    if st in {"dax", "calculated", "calculated table"}:
        return "DAX"
    if st == "internal":
        return "Interna"

    text = f"{query} {source_type}".lower()
    table_reference = re.search(r"\blet\s+(?:source|fonte)\s*=\s*(#?\"[^\"]+\"|'[^']+'|[a-z_][\w]*)\s*(?:,|\bin\b)", text)

    if "sql.database" in text or "sqlserver" in text or "postgresql.database" in text or "mysql.database" in text or "oracle.database" in text:
        return "SQL"
    if "excel.workbook" in text or ".xlsx" in text or ".xls" in text:
        return "Excel"

    # M / PQ: caches e tabelas materializadas internamente
    if (
        "table.fromrows" in text
        or "binary.decompress" in text
        or "serialized.text" in text
        or table_reference
    ):
        return "Interna"

    # Expressão típica de tabela calculada / partição DAX (sem começar como script M "let ...")
    qstrip = _text(query)
    # Não forçar DAX quando a partição já foi identificada como script M válido (evita falso positivo em strings).
    if qstrip and st != "m" and not re.match(r"^\s*let\s+", qstrip, re.I):
        qt = qstrip.lower()
        if (
            re.search(r"\bevaluate\b", qt)
            or re.search(r"\bdefine\b", qt)
            or (re.search(r"^\s*var\s", qt, re.M) and re.search(r"\breturn\b", qt, re.M))
            or "summarizecolumns(" in qt
            or "summarize(" in qt
            or "selectcolumns(" in qt
            or "addcolumns(" in qt
            or "datatable(" in qt
            or "calendar(" in qt
        ):
            return "DAX"

    if "web.contents" in text or "odata.feed" in text or "json.document" in text or "api" in text:
        return "API"

    return "Outro"


def _step_separator_index(text: str) -> int:
    depth = 0
    quote = ""
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            if char == quote:
                if quote == '"' and index + 1 < len(text) and text[index + 1] == '"':
                    index += 2
                    continue
                quote = ""
            index += 1
            continue

        if char in {'"', "'"}:
            quote = char
            index += 1
            continue
        if char in "([{":
            depth += 1
            index += 1
            continue
        if char in ")]}":
            depth = max(0, depth - 1)
            index += 1
            continue
        if char != "," or depth != 0:
            index += 1
            continue

        rest = text[index + 1 :].lstrip()
        if rest.startswith('#"') or re.match(r"[A-Za-z_][\w\s]*=", rest):
            return index
        index += 1
    return -1


def _matching_paren_index(text: str, open_index: int) -> int:
    depth = 0
    quote = ""
    index = open_index
    while index < len(text):
        char = text[index]
        if quote:
            if char == quote:
                if quote == '"' and index + 1 < len(text) and text[index + 1] == '"':
                    index += 2
                    continue
                quote = ""
            index += 1
            continue
        if char in {'"', "'"}:
            quote = char
            index += 1
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return -1


def _split_top_level_args(text: str) -> list[str]:
    args = []
    start = 0
    depth = 0
    quote = ""
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            if char == quote:
                if quote == '"' and index + 1 < len(text) and text[index + 1] == '"':
                    index += 2
                    continue
                quote = ""
            index += 1
            continue
        if char in {'"', "'"}:
            quote = char
            index += 1
            continue
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth = max(0, depth - 1)
        elif char == "," and depth == 0:
            args.append(text[start:index].strip())
            start = index + 1
        index += 1
    tail = text[start:].strip()
    if tail:
        args.append(tail)
    return args


def _compact_source_step(step: str) -> str:
    text = re.sub(r"^\s*let\s+", "", step.strip(), flags=re.IGNORECASE)
    functions = [
        ("Sql.Database", 2),
        ("PostgreSQL.Database", 2),
        ("MySQL.Database", 2),
        ("Oracle.Database", 2),
        ("Excel.Workbook", 1),
        ("Json.Document", 1),
        ("Web.Contents", 1),
        ("OData.Feed", 1),
    ]
    lowered = text.lower()

    if "table.fromrows" in lowered:
        prefix = text[: lowered.index("table.fromrows")]
        return f"{prefix}Table.FromRows(...)".strip()

    for function_name, arg_limit in functions:
        function_index = lowered.find(function_name.lower())
        if function_index < 0:
            continue
        open_index = text.find("(", function_index)
        if open_index < 0:
            continue
        close_index = _matching_paren_index(text, open_index)
        if close_index < 0:
            continue
        args = _split_top_level_args(text[open_index + 1 : close_index])
        compact_args = ", ".join(args[:arg_limit])
        return f"{text[:function_index]}{function_name}({compact_args})".strip()

    return text


def _source_summary(query: str, source_type: str = "") -> str:
    text = _text(query)
    if not text:
        return _text(source_type)
    lines = [line.strip() for line in text.replace("\r", "\n").split("\n") if line.strip()]
    if not lines:
        return _text(source_type)
    if len(lines) > 1:
        first = lines[1] if lines[0].lower() == "let" else lines[0]
        return _compact_source_step(first.rstrip(",").strip())

    index = _step_separator_index(lines[0])
    if index > 0:
        return _compact_source_step(lines[0][:index].strip())
    return _compact_source_step(lines[0])


def build_dataset_summary(dataset_name: str, directory: str) -> Dict[str, Any]:
    columns = _read_csv(os.path.join(directory, "columns.csv"))
    measures = _read_csv(os.path.join(directory, "measures.csv"))
    relationships = _read_csv(os.path.join(directory, "relationships.csv"))
    partitions = _read_csv(os.path.join(directory, "partitions.csv"))

    table_names = set()
    if "tableName" in columns.columns:
        table_names.update(_text(value) for value in columns["tableName"].tolist() if _text(value))
    if "tableName" in partitions.columns:
        table_names.update(_text(value) for value in partitions["tableName"].tolist() if _text(value))

    columns_by_table = Counter()
    data_types = Counter()
    table_descriptions: Dict[str, str] = {}
    if not columns.empty and "tableName" in columns.columns:
        for _, row in columns.iterrows():
            table = _text(row.get("tableName"))
            if not table:
                continue
            columns_by_table[table] += 1
            data_type = _text(row.get("type") or row.get("format") or "Sem tipo")
            data_types[data_type or "Sem tipo"] += 1
            description = _text(row.get("tableDescription"))
            if description and table not in table_descriptions:
                table_descriptions[table] = description

    relationships_by_table = Counter()
    inactive_relationships = 0
    bidirectional_relationships = 0
    if not relationships.empty:
        for _, row in relationships.iterrows():
            record = row.to_dict()
            if not _boolish(record.get("isActive", "True")):
                inactive_relationships += 1
            if _boolish(record.get("isBidirectional")):
                bidirectional_relationships += 1
            for table in _relationship_tables(record):
                relationships_by_table[table] += 1
                table_names.add(table)

    sources_by_table = defaultdict(list)
    source_types_by_table = defaultdict(set)
    sources_by_type = Counter()
    distinct_sources = set()
    if not partitions.empty:
        for _, row in partitions.iterrows():
            table = _text(row.get("tableName"))
            if not table:
                continue
            source = _text(row.get("queryDefinition") or row.get("description") or row.get("type"))
            source_summary = _source_summary(source, _text(row.get("type")))
            origin = _classify_source(source, _text(row.get("type")))
            if not source_summary:
                source_summary = origin
            if source_summary:
                sources_by_table[table].append(source_summary)
            source_types_by_table[table].add(origin)
            sources_by_type[origin] += 1
            if source_summary:
                distinct_sources.add((origin, source_summary))

    measures_using_table = _measure_table_usage(measures, table_names)
    largest_columns = columns_by_table.most_common(1)
    largest_relationships = relationships_by_table.most_common(1)

    table_rows = []
    for table in sorted(table_names, key=str.lower):
        table_rows.append(
            {
                "name": table,
                "origin": " / ".join(sorted(source_types_by_table.get(table, []))) or "Sem origem",
                "originDetails": " | ".join(sources_by_table.get(table, [])),
                "description": table_descriptions.get(table, ""),
                "columns": columns_by_table.get(table, 0),
                "relationships": relationships_by_table.get(table, 0),
                "measuresUsingTable": measures_using_table.get(table, 0),
            }
        )

    return {
        "dataset": dataset_name,
        "totals": {
            "tables": len(table_names),
            "columns": int(sum(columns_by_table.values())),
            "measures": int(len(measures.index)) if not measures.empty else 0,
            "relationships": int(len(relationships.index)) if not relationships.empty else 0,
            "sources": len(distinct_sources),
            "inactiveRelationships": inactive_relationships,
            "bidirectionalRelationships": bidirectional_relationships,
        },
        "largestColumnTable": {
            "name": largest_columns[0][0],
            "columns": largest_columns[0][1],
        } if largest_columns else {"name": "", "columns": 0},
        "largestRelationshipTable": {
            "name": largest_relationships[0][0],
            "relationships": largest_relationships[0][1],
        } if largest_relationships else {"name": "", "relationships": 0},
        "dataTypes": dict(sorted(data_types.items())),
        "sourcesByType": dict(sorted(sources_by_type.items())),
        "sources": [
            {
                "tableName": table,
                "source": " | ".join(values),
                "origin": " / ".join(sorted(source_types_by_table.get(table, []))) or "Sem origem",
            }
            for table, values in sorted(sources_by_table.items())
        ],
        "tables": table_rows,
    }
