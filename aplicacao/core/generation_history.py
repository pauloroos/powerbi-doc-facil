"""
Persistência local (SQLite) do histórico de gerações para o dashboard da tela inicial.
"""
import json
import os
import sqlite3
from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple

from core.helpers import get_user_data_dir
from core.localization import DEFAULT_LANGUAGE, normalize_language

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
        conn.commit()
    finally:
        conn.close()

# Rótulos amigáveis para provider_type — sempre estes 5 no gráfico: Google, OpenAI, Claude, OpenRouter, Local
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
    saved = get_app_setting("ui_language", DEFAULT_LANGUAGE)
    return normalize_language(saved)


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
}

# Ordem fixa para o gráfico "Execuções por tipo de provedor"
PROVIDER_TYPE_ORDER = ["google", "openai", "claude", "openrouter", "local"]


def _provider_type_label(provider_type: Optional[str]) -> str:
    if not provider_type:
        return "Local"
    return PROVIDER_TYPE_LABELS.get(provider_type.lower(), provider_type.capitalize())


def _recent_run_file_label(folder: Optional[str], dataset_names_raw: Optional[str], datasets_count: int) -> str:
    dataset_names = [name.strip() for name in (dataset_names_raw or "").split("||") if name and name.strip()]
    if dataset_names:
        if len(dataset_names) == 1:
            return f"{dataset_names[0]}.pbix"
        return f"{dataset_names[0]}.pbix +{len(dataset_names) - 1}"

    folder_name = os.path.basename((folder or "").rstrip("\\/"))
    if folder_name:
        if datasets_count > 1:
            return f"{folder_name} (+{datasets_count - 1})"
        return folder_name

    return "—"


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
) -> None:
    """Registra o início de uma execução."""
    init_db()
    started_at = datetime.utcnow().isoformat() + "Z"
    conn = _get_conn()
    try:
        conn.execute(
            """
            INSERT INTO generation_runs
            (id, started_at, folder, result_path, use_ai, provider_config_id, provider_name, provider_type, status, error_message, datasets_count)
            VALUES (?, ?, ?, NULL, ?, ?, ?, ?, 'running', NULL, 0)
            """,
            (run_id, started_at, folder, 1 if use_ai else 0, provider_config_id, provider_name, provider_type or None),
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
                    (run_id, dataset_name, num_tables, num_columns, num_measures, num_relationships, num_calculation_groups, num_parameters)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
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


def compute_datasets_summary(result_path: str) -> Tuple[int, List[Dict[str, Any]]]:
    """
    Lê result_path/Arquivos/ e metadata_run.json (ou listdir) e calcula contagens
    por dataset. Retorna (datasets_count, list[dict] com dataset_name e contagens).
    """
    arquivos_dir = os.path.join(result_path, "Arquivos")
    if not os.path.isdir(arquivos_dir):
        return 0, []

    dataset_names = []
    meta_path = os.path.join(result_path, "metadata_run.json")
    if os.path.isfile(meta_path):
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            dataset_names = meta.get("datasets") or []
        except Exception:
            pass
    if not dataset_names:
        dataset_names = [
            d for d in os.listdir(arquivos_dir)
            if os.path.isdir(os.path.join(arquivos_dir, d))
        ]

    summary = []
    for name in dataset_names:
        base = os.path.join(arquivos_dir, name)
        num_columns = _count_csv_lines(os.path.join(base, "columns.csv"))
        num_measures = _count_csv_lines(os.path.join(base, "measures.csv"))
        num_relationships = _count_csv_lines(os.path.join(base, "relationships.csv"))
        num_calculation_groups = _count_csv_lines(os.path.join(base, "calculation_groups.csv"))
        num_parameters = _count_csv_lines(os.path.join(base, "parameters.csv"))
        num_tables = _count_tables_from_columns_csv(os.path.join(base, "columns.csv"))
        summary.append({
            "dataset_name": name,
            "num_tables": num_tables,
            "num_columns": num_columns,
            "num_measures": num_measures,
            "num_relationships": num_relationships,
            "num_calculation_groups": num_calculation_groups,
            "num_parameters": num_parameters,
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

        # Por tipo de provedor: sempre os 5 (Google, OpenAI, Claude, OpenRouter, Local), com 0 se não usou
        cur = conn.execute(
            """
            SELECT COALESCE(provider_type, 'local') AS pt, COUNT(*) AS n
            FROM generation_runs
            WHERE status = 'success' AND use_ai = 1
            GROUP BY COALESCE(provider_type, 'local')
            """
        )
        count_by_type = {row[0].lower() if row[0] else "local": row[1] for row in cur}
        providers = [
            {"provider": _provider_type_label(pt), "count": count_by_type.get(pt, 0)}
            for pt in PROVIDER_TYPE_ORDER
        ]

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
        cur = conn.execute(
            """
            SELECT
                r.started_at,
                r.datasets_count,
                r.use_ai,
                r.provider_type,
                r.folder,
                (
                    SELECT GROUP_CONCAT(d.dataset_name, '||')
                    FROM generation_run_datasets d
                    WHERE d.run_id = r.id
                    ORDER BY d.id
                ) AS dataset_names
            FROM generation_runs r
            WHERE r.status = 'success'
            ORDER BY r.started_at DESC
            LIMIT 8
            """
        )
        recent_runs = [
            {
                "startedAt": row[0],
                "datasetsCount": row[1],
                "useAi": bool(row[2]),
                "providerTypeLabel": "Sem IA" if not row[2] else _provider_type_label(row[3]),
                "fileLabel": _recent_run_file_label(row[4], row[5], row[1] or 0),
            }
            for row in cur
        ]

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
