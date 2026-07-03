"""
Persistência local (SQLite) do histórico de gerações para o dashboard da tela inicial.
"""
import json
import os
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple

from core.helpers import get_user_data_dir
from core.extraction_engines import normalize_extraction_engine
from core.localization import DEFAULT_LANGUAGE, normalize_language, detect_system_language

DB_FILENAME = "doc_facil.db"


def _db_path() -> str:
    """Caminho do SQLite no diretório de dados do utilizador (LOCALAPPDATA em build empacotado)."""
    return os.path.join(get_user_data_dir(), DB_FILENAME)


def _get_conn() -> sqlite3.Connection:
    path = _db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Cria as tabelas se não existirem."""
    conn = _get_conn()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS generation_runs (
                id TEXT PRIMARY KEY,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                folder TEXT NOT NULL,
                result_path TEXT,
                use_ai INTEGER NOT NULL,
                provider_config_id TEXT,
                provider_name TEXT,
                provider_type TEXT,
                extraction_engine TEXT NOT NULL DEFAULT 'pbixray',
                status TEXT NOT NULL,
                error_message TEXT,
                datasets_count INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS generation_run_datasets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                dataset_name TEXT NOT NULL,
                num_tables INTEGER NOT NULL DEFAULT 0,
                num_columns INTEGER NOT NULL DEFAULT 0,
                num_measures INTEGER NOT NULL DEFAULT 0,
                num_relationships INTEGER NOT NULL DEFAULT 0,
                num_calculation_groups INTEGER NOT NULL DEFAULT 0,
                num_parameters INTEGER NOT NULL DEFAULT 0,
                result_path TEXT,
                extraction_seconds REAL,
                ai_seconds REAL,
                doc_seconds REAL,
                duration_seconds REAL,
                FOREIGN KEY (run_id) REFERENCES generation_runs(id)
            );

            CREATE INDEX IF NOT EXISTS idx_runs_started_at ON generation_runs(started_at);
            CREATE INDEX IF NOT EXISTS idx_runs_status ON generation_runs(status);
            CREATE INDEX IF NOT EXISTS idx_run_datasets_run_id ON generation_run_datasets(run_id);

            CREATE TABLE IF NOT EXISTS app_settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)
        # Migração: adicionar provider_type se a tabela já existir sem a coluna
        try:
            conn.execute("ALTER TABLE generation_runs ADD COLUMN provider_type TEXT")
            conn.commit()
        except sqlite3.OperationalError:
            pass  # coluna já existe
        try:
            conn.execute("ALTER TABLE generation_runs ADD COLUMN extraction_engine TEXT NOT NULL DEFAULT 'pbixray'")
            conn.commit()
        except sqlite3.OperationalError:
            pass  # coluna já existe
        try:
            conn.execute("ALTER TABLE generation_run_datasets ADD COLUMN result_path TEXT")
            conn.commit()
        except sqlite3.OperationalError:
            pass  # coluna já existe
        for timing_col in ("extraction_seconds", "ai_seconds", "doc_seconds", "duration_seconds"):
            try:
                conn.execute(f"ALTER TABLE generation_run_datasets ADD COLUMN {timing_col} REAL")
                conn.commit()
            except sqlite3.OperationalError:
                pass  # coluna já existe
        try:
            conn.execute("ALTER TABLE generation_run_datasets ADD COLUMN source_type TEXT")
            conn.commit()
        except sqlite3.OperationalError:
            pass
        conn.commit()
    finally:
        conn.close()

# Rótulos amigáveis para provider_type (gráfico da Home só lista tipos com execuções > 0)
def get_app_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    init_db()
    conn = _get_conn()
    try:
        cur = conn.execute("SELECT value FROM app_settings WHERE key = ?", (key,))
        row = cur.fetchone()
        if row is None:
            return default
        return row[0]
    finally:
        conn.close()


def set_app_setting(key: str, value: str) -> None:
    init_db()
    conn = _get_conn()
    try:
        conn.execute(
            """
            INSERT INTO app_settings (key, value)
            VALUES (?, ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (key, value),
        )
        conn.commit()
    finally:
        conn.close()


def get_ui_language() -> str:
    saved = get_app_setting("ui_language")
    if saved is not None and str(saved).strip():
        return normalize_language(saved)
    return detect_system_language()


def set_ui_language(language: str) -> str:
    normalized = normalize_language(language)
    set_app_setting("ui_language", normalized)
    return normalized

PROVIDER_TYPE_LABELS = {
    "google": "Google",
    "openai": "OpenAI",
    "claude": "Claude",
    "openrouter": "OpenRouter",
    "local": "Local",
    "cursor": "Cursor",
}


def _provider_type_label(provider_type: Optional[str]) -> str:
    if not provider_type:
        return "Local"
    return PROVIDER_TYPE_LABELS.get(provider_type.lower(), provider_type.capitalize())


def _coerce_optional_float(value: Any) -> Optional[float]:
    """Converte valores em float quando possível, devolvendo None para vazios/NaN."""
    if value is None:
        return None
    if isinstance(value, str):
        if not value.strip():
            return None
        try:
            value = float(value)
        except ValueError:
            return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    if result != result:  # NaN
        return None
    return result


def _recent_run_file_label(
    folder: Optional[str],
    dataset_names_raw: Optional[str],
    datasets_count: int,
    source_types_raw: Optional[str] = None,
) -> str:
    dataset_names = [name.strip() for name in (dataset_names_raw or "").split("||") if name and name.strip()]
    source_types = [token.strip() for token in (source_types_raw or "").split("||") if token and token.strip()]
    if dataset_names:
        primary_ext = (source_types[0] if source_types else "pbix").lower()
        if primary_ext not in {"pbix", "pbip"}:
            primary_ext = "pbix"
        if len(dataset_names) == 1:
            return f"{dataset_names[0]}.{primary_ext}"
        unique_types = {((source_types[idx] if idx < len(source_types) else "pbix") or "pbix").lower() for idx in range(len(dataset_names))}
        suffix_ext = "pbip" if unique_types == {"pbip"} else ("pbix" if unique_types == {"pbix"} else "pbip")
        return f"{dataset_names[0]}.{suffix_ext} +{len(dataset_names) - 1}"

    folder_name = os.path.basename((folder or "").rstrip("\\/"))
    if folder_name:
        if datasets_count > 1:
            return f"{folder_name} (+{datasets_count - 1})"
        return folder_name

    return "—"


# Mesma ordenação/consulta usada pela Home e pela lista paginada de Análises
_SQL_SUCCESSFUL_RUN_DETAIL = """
    SELECT
        r.id,
        r.started_at,
        r.finished_at,
        CASE
            WHEN r.finished_at IS NOT NULL AND r.started_at IS NOT NULL
            THEN (julianday(r.finished_at) - julianday(r.started_at)) * 86400.0
            ELSE NULL
        END AS run_duration_seconds,
        r.datasets_count,
        r.use_ai,
        r.provider_type,
        COALESCE(r.extraction_engine, 'pbixray') AS extraction_engine,
        r.result_path,
        r.folder,
        (
            SELECT GROUP_CONCAT(d.dataset_name, '||')
            FROM generation_run_datasets d
            WHERE d.run_id = r.id
            ORDER BY d.id
        ) AS dataset_names,
        (
            SELECT GROUP_CONCAT(COALESCE(d.result_path, r.result_path, ''), '||')
            FROM generation_run_datasets d
            WHERE d.run_id = r.id
            ORDER BY d.id
        ) AS dataset_result_paths,
        (
            SELECT GROUP_CONCAT(COALESCE(CAST(d.duration_seconds AS TEXT), ''), '||')
            FROM generation_run_datasets d
            WHERE d.run_id = r.id
            ORDER BY d.id
        ) AS dataset_durations,
        (
            SELECT GROUP_CONCAT(COALESCE(CAST(d.extraction_seconds AS TEXT), ''), '||')
            FROM generation_run_datasets d
            WHERE d.run_id = r.id
            ORDER BY d.id
        ) AS dataset_extraction_seconds,
        (
            SELECT GROUP_CONCAT(COALESCE(CAST(d.ai_seconds AS TEXT), ''), '||')
            FROM generation_run_datasets d
            WHERE d.run_id = r.id
            ORDER BY d.id
        ) AS dataset_ai_seconds,
        (
            SELECT GROUP_CONCAT(COALESCE(CAST(d.doc_seconds AS TEXT), ''), '||')
            FROM generation_run_datasets d
            WHERE d.run_id = r.id
            ORDER BY d.id
        ) AS dataset_doc_seconds,
        (
            SELECT GROUP_CONCAT(COALESCE(d.source_type, 'pbix'), '||')
            FROM generation_run_datasets d
            WHERE d.run_id = r.id
            ORDER BY d.id
        ) AS dataset_source_types
    FROM generation_runs r
    WHERE r.status = 'success'
    ORDER BY r.started_at DESC
"""


def _row_field(row: Any, key: str, default: Any = None) -> Any:
    """Lê um campo opcional de uma sqlite3.Row sem disparar IndexError."""
    try:
        keys = row.keys()  # type: ignore[attr-defined]
    except Exception:
        keys = []
    if key in keys:
        return row[key]
    return default


def _parse_optional_float_list(raw: Optional[str]) -> List[Optional[float]]:
    if raw is None:
        return []
    out: List[Optional[float]] = []
    for token in raw.split("||"):
        token = token.strip()
        if not token:
            out.append(None)
            continue
        try:
            out.append(float(token))
        except ValueError:
            out.append(None)
    return out


def dashboard_run_row_to_dict(row: Any) -> Dict[str, Any]:
    """Monta o dict de uma linha SQLite (dashboard / análise), antes do enriquecimento com disco."""
    dataset_names = [name for name in (row["dataset_names"] or "").split("||") if name]
    result_paths = [path for path in (row["dataset_result_paths"] or "").split("||")]
    result_path_fallback = row["result_path"] or ""
    durations = _parse_optional_float_list(_row_field(row, "dataset_durations"))
    extraction_durations = _parse_optional_float_list(_row_field(row, "dataset_extraction_seconds"))
    ai_durations = _parse_optional_float_list(_row_field(row, "dataset_ai_seconds"))
    doc_durations = _parse_optional_float_list(_row_field(row, "dataset_doc_seconds"))
    datasets: List[Dict[str, Any]] = []
    for idx, name in enumerate(dataset_names):
        result_path = (
            result_paths[idx]
            if idx < len(result_paths) and result_paths[idx]
            else result_path_fallback
        )
        item: Dict[str, Any] = {
            "name": name,
            "resultPath": result_path,
            "durationSeconds": durations[idx] if idx < len(durations) else None,
            "extractionSeconds": extraction_durations[idx] if idx < len(extraction_durations) else None,
            "aiSeconds": ai_durations[idx] if idx < len(ai_durations) else None,
            "docSeconds": doc_durations[idx] if idx < len(doc_durations) else None,
        }
        datasets.append(item)
    started_at = row["started_at"]
    finished_at = _row_field(row, "finished_at")
    run_duration_seconds = _coerce_optional_float(_row_field(row, "run_duration_seconds"))
    use_ai_val = row["use_ai"]
    datasets_count = row["datasets_count"] or 0
    return {
        "runId": row["id"],
        "startedAt": started_at,
        "finishedAt": finished_at,
        "runDurationSeconds": run_duration_seconds,
        "datasetsCount": datasets_count,
        "useAi": bool(use_ai_val),
        "providerTypeLabel": "Sem IA" if not use_ai_val else _provider_type_label(row["provider_type"]),
        "extractionEngine": normalize_extraction_engine(row["extraction_engine"]),
        "resultPath": result_path_fallback,
        "fileLabel": _recent_run_file_label(
            row["folder"],
            row["dataset_names"],
            datasets_count,
            _row_field(row, "dataset_source_types"),
        ),
        "datasets": datasets,
    }


def count_success_generation_runs() -> int:
    init_db()
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT COUNT(*) FROM generation_runs WHERE status = 'success'"
        ).fetchone()
        return int(row[0] or 0) if row else 0
    finally:
        conn.close()


def fetch_dashboard_runs_sql_page(offset: int, limit: int) -> List[Dict[str, Any]]:
    """Página direta pelo SQLite (offset = linhas a pular desde o mais recente)."""
    if limit <= 0:
        return []
    init_db()
    conn = _get_conn()
    try:
        cur = conn.execute(
            _SQL_SUCCESSFUL_RUN_DETAIL + "\nLIMIT ? OFFSET ?",
            (limit, max(0, offset)),
        )
        return [dashboard_run_row_to_dict(r) for r in cur.fetchall()]
    finally:
        conn.close()


def clear_all_runs() -> None:
    """Remove todos os registros de execuções (para testar do zero). Mantém o esquema."""
    init_db()
    conn = _get_conn()
    try:
        conn.execute("DELETE FROM generation_run_datasets")
        conn.execute("DELETE FROM generation_runs")
        conn.commit()
    finally:
        conn.close()


def insert_run(
    run_id: str,
    folder: str,
    use_ai: bool,
    provider_config_id: Optional[str] = None,
    provider_name: Optional[str] = None,
    provider_type: Optional[str] = None,
    extraction_engine: Optional[str] = None,
) -> None:
    """Registra o início de uma execução."""
    init_db()
    started_at = datetime.utcnow().isoformat() + "Z"
    engine = normalize_extraction_engine(extraction_engine)
    conn = _get_conn()
    try:
        conn.execute(
            """
            INSERT INTO generation_runs
            (id, started_at, folder, result_path, use_ai, provider_config_id, provider_name, provider_type, extraction_engine, status, error_message, datasets_count)
            VALUES (?, ?, ?, NULL, ?, ?, ?, ?, ?, 'running', NULL, 0)
            """,
            (run_id, started_at, folder, 1 if use_ai else 0, provider_config_id, provider_name, provider_type or None, engine),
        )
        conn.commit()
    except sqlite3.OperationalError:
        # Tabela antiga sem provider_type: inserir sem a coluna
        conn.rollback()
        conn.execute(
            """
            INSERT INTO generation_runs
            (id, started_at, folder, result_path, use_ai, provider_config_id, provider_name, status, error_message, datasets_count)
            VALUES (?, ?, ?, NULL, ?, ?, ?, 'running', NULL, 0)
            """,
            (run_id, started_at, folder, 1 if use_ai else 0, provider_config_id, provider_name),
        )
        conn.commit()
    finally:
        conn.close()


def update_run_success(
    run_id: str,
    result_path: str,
    datasets_count: int,
    datasets_summary: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Atualiza a execução como sucesso e opcionalmente insere contagens por dataset."""
    finished_at = datetime.utcnow().isoformat() + "Z"
    conn = _get_conn()
    try:
        conn.execute(
            """
            UPDATE generation_runs
            SET finished_at = ?, result_path = ?, status = 'success', error_message = NULL, datasets_count = ?
            WHERE id = ?
            """,
            (finished_at, result_path, datasets_count, run_id),
        )
        if datasets_summary:
            for ds in datasets_summary:
                conn.execute(
                    """
                    INSERT INTO generation_run_datasets
                    (run_id, dataset_name, num_tables, num_columns, num_measures, num_relationships, num_calculation_groups, num_parameters, result_path, extraction_seconds, ai_seconds, doc_seconds, duration_seconds, source_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        run_id,
                        ds.get("dataset_name", ""),
                        ds.get("num_tables", 0),
                        ds.get("num_columns", 0),
                        ds.get("num_measures", 0),
                        ds.get("num_relationships", 0),
                        ds.get("num_calculation_groups", 0),
                        ds.get("num_parameters", 0),
                        ds.get("result_path") or result_path,
                        _coerce_optional_float(ds.get("extraction_seconds")),
                        _coerce_optional_float(ds.get("ai_seconds")),
                        _coerce_optional_float(ds.get("doc_seconds")),
                        _coerce_optional_float(ds.get("duration_seconds")),
                        (ds.get("source_type") or "pbix"),
                    ),
                )
        conn.commit()
    finally:
        conn.close()


def update_run_error(run_id: str, error_message: str) -> None:
    """Atualiza a execução como erro."""
    finished_at = datetime.utcnow().isoformat() + "Z"
    conn = _get_conn()
    try:
        conn.execute(
            """
            UPDATE generation_runs
            SET finished_at = ?, status = 'error', error_message = ?
            WHERE id = ?
            """,
            (finished_at, error_message, run_id),
        )
        conn.commit()
    finally:
        conn.close()


def _count_csv_lines(path: str) -> int:
    """Conta linhas de um CSV (excluindo cabeçalho). Retorna 0 se arquivo não existir."""
    if not os.path.isfile(path):
        return 0
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = sum(1 for _ in f)
        return max(0, lines - 1) if lines else 0
    except Exception:
        return 0


def _count_tables_from_columns_csv(path: str) -> int:
    """Conta tabelas distintas em columns.csv (excl. DateTableTemplate/LocalDateTable)."""
    if not os.path.isfile(path):
        return 0
    try:
        import pandas as pd
        df = pd.read_csv(path, encoding="utf-8", delimiter=";", nrows=0)
        if "tableName" not in df.columns:
            return 0
        df = pd.read_csv(path, encoding="utf-8", delimiter=";", usecols=["tableName"])
        tables = df["tableName"].dropna().unique()
        return sum(
            1 for t in tables
            if not (str(t).startswith("DateTableTemplate") or str(t).startswith("LocalDateTable"))
        )
    except Exception:
        return 0


def compute_datasets_summary(
    result_path: str,
    dataset_timings: Optional[Dict[str, Dict[str, Any]]] = None,
) -> Tuple[int, List[Dict[str, Any]]]:
    """
    Lê result_path/Arquivos/ e metadata_run.json (ou listdir) e calcula contagens
    por dataset. Retorna (datasets_count, list[dict] com dataset_name e contagens).

    Quando ``dataset_timings`` é passado, anexa as durações por fase
    (extraction_seconds, ai_seconds, doc_seconds, duration_seconds) ao item.
    Caso contrário tenta ler de ``metadata_run.json`` (chave ``dataset_timings``).
    """
    arquivos_dir = os.path.join(result_path, "Arquivos")
    dataset_names = []
    dataset_result_paths: Dict[str, str] = {}
    meta_dataset_timings: Dict[str, Dict[str, Any]] = {}
    source_types_by_name: Dict[str, str] = {}
    meta_path = os.path.join(result_path, "metadata_run.json")
    if os.path.isfile(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            dataset_names = meta.get("datasets") or []
            raw_result_paths = meta.get("dataset_result_paths") or {}
            if isinstance(raw_result_paths, dict):
                dataset_result_paths = {
                    str(name): str(path)
                    for name, path in raw_result_paths.items()
                    if name and path
                }
            raw_timings = meta.get("dataset_timings") or {}
            if isinstance(raw_timings, dict):
                for name, timings in raw_timings.items():
                    if isinstance(timings, dict):
                        meta_dataset_timings[str(name)] = timings
            source_types_by_name: Dict[str, str] = {}
            for item in meta.get("sources") or []:
                if isinstance(item, dict) and item.get("display_name"):
                    source_types_by_name[str(item["display_name"])] = str(item.get("source_type") or "pbix")
        except Exception:
            pass
    if not dataset_names:
        if not os.path.isdir(arquivos_dir):
            return 0, []
        dataset_names = [
            d for d in os.listdir(arquivos_dir)
            if os.path.isdir(os.path.join(arquivos_dir, d))
        ]

    timings_lookup = dict(meta_dataset_timings)
    if dataset_timings:
        for name, timings in dataset_timings.items():
            if isinstance(timings, dict):
                timings_lookup[str(name)] = timings

    summary = []
    for name in dataset_names:
        dataset_result_path = dataset_result_paths.get(name, result_path)
        base = os.path.join(dataset_result_path, "Arquivos", name)
        if not os.path.isdir(base):
            base = os.path.join(arquivos_dir, name)
        num_columns = _count_csv_lines(os.path.join(base, "columns.csv"))
        num_measures = _count_csv_lines(os.path.join(base, "measures.csv"))
        num_relationships = _count_csv_lines(os.path.join(base, "relationships.csv"))
        num_calculation_groups = _count_csv_lines(os.path.join(base, "calculation_groups.csv"))
        num_parameters = _count_csv_lines(os.path.join(base, "parameters.csv"))
        num_tables = _count_tables_from_columns_csv(os.path.join(base, "columns.csv"))
        timings = timings_lookup.get(name) or {}
        extraction_seconds = _coerce_optional_float(timings.get("extraction_seconds"))
        ai_seconds = _coerce_optional_float(timings.get("ai_seconds"))
        doc_seconds = _coerce_optional_float(timings.get("doc_seconds"))
        duration_seconds = _coerce_optional_float(timings.get("duration_seconds"))
        if duration_seconds is None:
            partials = [v for v in (extraction_seconds, ai_seconds, doc_seconds) if v is not None]
            if partials:
                duration_seconds = sum(partials)
        summary.append({
            "dataset_name": name,
            "result_path": dataset_result_path,
            "source_type": source_types_by_name.get(name, "pbix"),
            "num_tables": num_tables,
            "num_columns": num_columns,
            "num_measures": num_measures,
            "num_relationships": num_relationships,
            "num_calculation_groups": num_calculation_groups,
            "num_parameters": num_parameters,
            "extraction_seconds": extraction_seconds,
            "ai_seconds": ai_seconds,
            "doc_seconds": doc_seconds,
            "duration_seconds": duration_seconds,
        })
    return len(summary), summary


def get_metrics() -> Dict[str, Any]:
    """
    Retorna métricas para o dashboard da Home no formato esperado pelo frontend:
    totalProjects, totalWithAi, totalWithoutAi, providers, byDay.
    Considera apenas runs com status 'success'.
    """
    init_db()
    conn = _get_conn()
    try:
        # Total de projetos (runs concluídos com sucesso)
        cur = conn.execute(
            "SELECT COUNT(*) AS n FROM generation_runs WHERE status = 'success'"
        )
        total_projects = cur.fetchone()[0]

        # Com IA / Sem IA
        cur = conn.execute(
            "SELECT use_ai, COUNT(*) AS n FROM generation_runs WHERE status = 'success' GROUP BY use_ai"
        )
        total_with_ai = 0
        total_without_ai = 0
        for row in cur:
            if row[0]:
                total_with_ai = row[1]
            else:
                total_without_ai = row[1]

        # Por tipo de provedor: só tipos usados pelo menos uma vez, ordenados por contagem desc.
        cur = conn.execute(
            """
            SELECT COALESCE(provider_type, 'local') AS pt, COUNT(*) AS n
            FROM generation_runs
            WHERE status = 'success' AND use_ai = 1
            GROUP BY COALESCE(provider_type, 'local')
            """
        )
        pairs: List[Tuple[str, int]] = []
        for row in cur:
            pt_raw = row[0] or "local"
            pt = str(pt_raw).lower()
            count = row[1] or 0
            if count > 0:
                pairs.append((pt, int(count)))
        pairs.sort(key=lambda item: (-item[1], _provider_type_label(item[0]).lower()))
        providers = [{"provider": _provider_type_label(pt), "count": n} for pt, n in pairs]

        # Por dia (date(started_at)), últimos registros
        cur = conn.execute(
            """
            SELECT date(started_at) AS d, COUNT(*) AS n
            FROM generation_runs
            WHERE status = 'success'
            GROUP BY date(started_at)
            ORDER BY d DESC
            LIMIT 31
            """
        )
        by_day_rows = cur.fetchall()
        by_day = [{"date": row[0], "total": row[1]} for row in reversed(by_day_rows)]

        # Total de documentações (soma de datasets_count = total de .pbix documentados)
        cur = conn.execute(
            "SELECT COALESCE(SUM(datasets_count), 0) FROM generation_runs WHERE status = 'success'"
        )
        total_datasets = cur.fetchone()[0] or 0

        # Percentual de projetos com IA (para gráfico de pizza)
        with_ai_percent = (
            round(100 * total_with_ai / total_projects) if total_projects else 0
        )

        # Últimas execuções: data/hora com fuso (UTC) e tipo de provedor
        cur = conn.execute(_SQL_SUCCESSFUL_RUN_DETAIL + "\nLIMIT 5 OFFSET 0")
        recent_runs = [dashboard_run_row_to_dict(r) for r in cur.fetchall()]

        # Totais agregados do modelo (tabelas, colunas, medidas, relacionamentos etc.)
        cur = conn.execute(
            """
            SELECT
                COALESCE(SUM(d.num_tables), 0),
                COALESCE(SUM(d.num_columns), 0),
                COALESCE(SUM(d.num_measures), 0),
                COALESCE(SUM(d.num_relationships), 0),
                COALESCE(SUM(d.num_calculation_groups), 0),
                COALESCE(SUM(d.num_parameters), 0)
            FROM generation_run_datasets d
            INNER JOIN generation_runs r ON d.run_id = r.id
            WHERE r.status = 'success'
            """
        )
        row = cur.fetchone()
        total_tables = row[0] or 0
        total_columns = row[1] or 0
        total_measures = row[2] or 0
        total_relationships = row[3] or 0
        total_calculation_groups = row[4] or 0
        total_parameters = row[5] or 0

        return {
            "totalProjects": total_projects,
            "totalWithAi": total_with_ai,
            "totalWithoutAi": total_without_ai,
            "totalDatasets": total_datasets,
            "withAiPercent": with_ai_percent,
            "totalTables": total_tables,
            "totalColumns": total_columns,
            "totalMeasures": total_measures,
            "totalRelationships": total_relationships,
            "totalCalculationGroups": total_calculation_groups,
            "totalParameters": total_parameters,
            "providers": providers,
            "byDay": by_day,
            "recentRuns": recent_runs,
        }
    finally:
        conn.close()
