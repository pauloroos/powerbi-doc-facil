"""
API local do Power BI Doc Facil.
Expoe configuracao, processamento e preferencias para o frontend desktop.
"""
import json
import os
import shutil
import sys
import uuid
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Garantir que o diretorio raiz do projeto esteja no path
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from core import generation_history
from core.ai_providers import get_default_template
from core.extraction_engines import normalize_extraction_engine
from core.dax_measure_graph import load_or_create_measure_graph
from core.analysis_summary import build_dataset_summary
from core.helpers import (
    carregar_config,
    carregar_config_bruto,
    ensure_embedded_dependency_paths,
    get_hub_sync_queue_path,
    get_portable_graphviz_bin,
    get_user_data_dir,
    get_web_auth_path,
    normalize_path,
    resolve_dependency_paths,
    salvar_config,
)
from core.localization import (
    SUPPORTED_LANGUAGES,
    get_error_message,
    get_process_message,
    normalize_documentation_languages_list,
    normalize_language,
)

def get_app_version(default: str = "0.0.0") -> str:
    package_path = ROOT / "frontend" / "package.json"
    try:
        with open(package_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        version = str(data.get("version", "")).strip()
        return version or default
    except Exception:
        return default


APP_VERSION = get_app_version()

PUBLIC_MANIFEST_URL = os.getenv(
    "PBDOC_PUBLIC_MANIFEST_URL",
    "https://raw.githubusercontent.com/pauloroos/powerbi-doc-facil-releases/main/manifest.json",
).strip()

app = FastAPI(title="Power BI Doc Facil API", version=APP_VERSION)

APP_NAME = "Power BI Doc Facil API"
SESSION_HEADER = "X-PBDOC-Session"
SESSION_TOKEN = os.getenv("PBDOC_API_TOKEN", "").strip()
INSTANCE_ID = os.getenv("PBDOC_API_INSTANCE_ID", "").strip() or str(uuid.uuid4())

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

processing_state = {
    "running": False,
    "job_id": None,
    "message": "",
    "error": None,
    "result_path": None,
}

@app.middleware("http")
async def require_session_token(request: Request, call_next):
    if request.url.path.startswith("/api/") and SESSION_TOKEN:
        provided = request.headers.get(SESSION_HEADER, "").strip()
        if provided != SESSION_TOKEN:
            return JSONResponse(status_code=401, content={"detail": "Unauthorized local API session."})
    return await call_next(request)


class ConfigUpdate(BaseModel):
    cmd: Optional[str] = None
    ssas_dll: Optional[str] = None
    pbi_desktop: Optional[str] = None
    logo_path: Optional[str] = None
    graphviz_bin: Optional[str] = None
    default_extraction_engine: Optional[str] = None
    default_output_dir: Optional[str] = None


class ProcessRequest(BaseModel):
    folder: str
    use_ai: bool = True
    provider_config_id: Optional[str] = None
    extra_prompt: Optional[str] = None
    extraction_engine: Optional[str] = None
    ai_context_mode: str = "sample"
    documentation_languages: Optional[list[str]] = None


class LogoUpdate(BaseModel):
    source_path: str


class UiLanguageUpdate(BaseModel):
    language: str


class ProviderConfig(BaseModel):
    id: Optional[str] = None
    provider_type: str
    name: str
    is_default: bool = False
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model_id: Optional[str] = None
    api_auth: Optional[str] = "bearer"
    default_prompt: Optional[str] = None
    use_custom_template: bool = False


@app.get("/api/health")
def get_health():
    return {
        "ok": True,
        "app": APP_NAME,
        "instance_id": INSTANCE_ID,
        "auth_required": bool(SESSION_TOKEN),
    }


@app.get("/api/config")
def get_config():
    try:
        config = carregar_config()
        return {
            "cmd": config.get("cmd", ""),
            "ssas_dll": config.get("ssas_dll", ""),
            "pbi_desktop": config.get("pbi_desktop", ""),
            "logo_path": config.get("logo_path", ""),
            "graphviz_bin": config.get("graphviz_bin", ""),
            "default_extraction_engine": config.get("default_extraction_engine", "pbixray"),
            "default_output_dir": config.get("default_output_dir", ""),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/config")
def put_config(body: ConfigUpdate):
    try:
        config = carregar_config_bruto()
        if body.cmd is not None:
            config["cmd"] = body.cmd
        if body.ssas_dll is not None:
            config["ssas_dll"] = body.ssas_dll
        if body.pbi_desktop is not None:
            config["pbi_desktop"] = body.pbi_desktop
        if body.logo_path is not None:
            config["logo_path"] = body.logo_path
        if body.graphviz_bin is not None:
            config["graphviz_bin"] = body.graphviz_bin
        if body.default_extraction_engine is not None:
            config["default_extraction_engine"] = normalize_extraction_engine(body.default_extraction_engine)
        if body.default_output_dir is not None:
            config["default_output_dir"] = normalize_path(body.default_output_dir) if body.default_output_dir else ""
        salvar_config(config)
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def copy_report_logo(source_path: str) -> str:
    source = normalize_path(source_path)
    if not source or not os.path.isfile(source):
        raise HTTPException(status_code=400, detail="Arquivo de logo não encontrado.")
    ext = os.path.splitext(source)[1].lower()
    if ext not in {".png", ".jpg", ".jpeg", ".bmp", ".gif"}:
        raise HTTPException(status_code=400, detail="Formato de logo não suportado.")
    assets_dir = os.path.join(get_user_data_dir(), "report-assets")
    os.makedirs(assets_dir, exist_ok=True)
    target_ext = ".jpg" if ext == ".jpeg" else ext
    target = os.path.join(assets_dir, f"report-logo{target_ext}")
    for old_name in os.listdir(assets_dir):
        if old_name.startswith("report-logo.") and os.path.join(assets_dir, old_name) != target:
            try:
                os.remove(os.path.join(assets_dir, old_name))
            except OSError:
                pass
    shutil.copy2(source, target)
    return target


@app.post("/api/config/logo")
def post_config_logo(body: LogoUpdate):
    try:
        logo_path = copy_report_logo(body.source_path)
        config = carregar_config_bruto()
        config["logo_path"] = logo_path
        salvar_config(config)
        return {"ok": True, "logo_path": logo_path}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/config/logo")
def delete_config_logo():
    try:
        config = carregar_config_bruto()
        config["logo_path"] = ""
        salvar_config(config)
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config/logo-preview")
def get_config_logo_preview():
    config = carregar_config()
    logo_path = config.get("logo_path", "")
    if not logo_path or not os.path.isfile(logo_path):
        raise HTTPException(status_code=404, detail="Logo não encontrada.")
    return FileResponse(logo_path)


@app.get("/api/settings/ui-language")
def get_ui_language():
    return {"language": generation_history.get_ui_language()}


@app.put("/api/settings/ui-language")
def put_ui_language(body: UiLanguageUpdate):
    normalized = normalize_language(body.language)
    if normalized not in SUPPORTED_LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unsupported language: {body.language}")
    saved = generation_history.set_ui_language(normalized)
    return {"ok": True, "language": saved}


def build_dependency_response() -> list:
    """Lista apenas dependências do fluxo padrão (extração pbixray + diagramas)."""
    resolved = resolve_dependency_paths(carregar_config_bruto())
    result = []

    ensure_embedded_dependency_paths()

    graphviz_bin = resolved.get("graphviz_bin") or get_portable_graphviz_bin()
    graphviz_ok = bool(graphviz_bin) or shutil.which("dot") is not None
    result.append(
        {
            "name": "Graphviz",
            "config_key": "graphviz_bin",
            "path": graphviz_bin or "dot (PATH)",
            "found": graphviz_ok,
            "url": "https://graphviz.org/download/",
        }
    )
    return result


@app.get("/api/dependencies")
def check_dependencies():
    return {"dependencies": build_dependency_response()}


def run_process(
    folder: str,
    use_ai: bool,
    job_id: str,
    provider_config_id: Optional[str] = None,
    extra_prompt: Optional[str] = None,
    language: Optional[str] = None,
    extraction_engine: Optional[str] = None,
    ai_context_mode: str = "sample",
    documentation_languages: Optional[list[str]] = None,
):
    global processing_state
    language = normalize_language(language)
    try:
        folder = normalize_path(folder.strip()) if folder else ""
        if not folder or not os.path.isdir(folder):
            invalid_folder_msg = get_error_message("invalid_folder", language)
            processing_state["running"] = False
            processing_state["message"] = get_process_message("error", language)
            processing_state["error"] = invalid_folder_msg
            processing_state["result_path"] = None
            try:
                generation_history.update_run_error(job_id, invalid_folder_msg)
            except Exception:
                pass
            return

        from core.pbi_extractor import processar_projetos

        processing_state["message"] = get_process_message("running", language)
        result_metadata = processar_projetos(
            folder,
            use_ai=use_ai,
            provider_config_id=provider_config_id,
            extra_prompt=extra_prompt,
            documentation_languages=documentation_languages,
            extraction_engine=extraction_engine,
            ai_context_mode=ai_context_mode,
        )
        resultado_dir = (result_metadata or {}).get("root_result_path") or (result_metadata or {}).get("result_path") or os.path.join(folder, "Resultado")
        processing_state["running"] = False
        processing_state["message"] = get_process_message("done", language)
        processing_state["error"] = None
        processing_state["result_path"] = resultado_dir

        datasets_count = 0
        datasets_summary = None
        dataset_timings = (result_metadata or {}).get("dataset_timings") if isinstance(result_metadata, dict) else None
        try:
            datasets_count, datasets_summary = generation_history.compute_datasets_summary(
                resultado_dir,
                dataset_timings=dataset_timings if isinstance(dataset_timings, dict) else None,
            )
        except Exception:
            pass
        try:
            generation_history.update_run_success(job_id, resultado_dir, datasets_count, datasets_summary)
        except Exception:
            pass
    except Exception as e:
        processing_state["running"] = False
        processing_state["message"] = get_process_message("error", language)
        processing_state["error"] = str(e)
        processing_state["result_path"] = None
        try:
            generation_history.update_run_error(job_id, str(e))
        except Exception:
            pass


@app.post("/api/process")
def start_process(body: ProcessRequest, background_tasks: BackgroundTasks):
    global processing_state
    language = generation_history.get_ui_language()
    if processing_state["running"]:
        raise HTTPException(status_code=409, detail=get_error_message("process_already_running", language))
    if not body.folder or not body.folder.strip():
        raise HTTPException(status_code=400, detail=get_error_message("invalid_process_folder", language))

    if body.documentation_languages is None:
        documentation_languages = normalize_documentation_languages_list([language])
    else:
        documentation_languages = normalize_documentation_languages_list(body.documentation_languages)
        if not documentation_languages:
            documentation_languages = normalize_documentation_languages_list([language])

    job_id = str(uuid.uuid4())
    provider_name = None
    provider_type = None
    if body.use_ai and body.provider_config_id:
        try:
            from core.config_providers import get_config_by_id

            cfg = get_config_by_id(body.provider_config_id)
            if cfg:
                provider_name = cfg.get("name")
                provider_type = cfg.get("provider_type", "local")
            else:
                raise HTTPException(status_code=400, detail="Provedor de IA não encontrado ou desabilitado.")
        except HTTPException:
            raise
        except Exception:
            pass
    try:
        generation_history.insert_run(
            job_id,
            folder=body.folder.strip(),
            use_ai=body.use_ai,
            provider_config_id=body.provider_config_id,
            provider_name=provider_name,
            provider_type=provider_type,
            extraction_engine=body.extraction_engine,
        )
    except Exception:
        pass

    processing_state["running"] = True
    processing_state["job_id"] = job_id
    processing_state["message"] = get_process_message("starting", language)
    processing_state["error"] = None
    processing_state["result_path"] = None

    background_tasks.add_task(
        run_process,
        body.folder.strip(),
        body.use_ai,
        job_id,
        body.provider_config_id,
        body.extra_prompt,
        language,
        body.extraction_engine,
        body.ai_context_mode,
        documentation_languages,
    )
    return {"job_id": job_id, "message": get_process_message("started", language)}


def _load_web_auth():
    path = get_web_auth_path()
    if not os.path.exists(path):
        return {"web_api_url": "", "token": ""}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"web_api_url": "", "token": ""}


def _save_web_auth(data: dict):
    path = get_web_auth_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


@app.get("/api/web_auth")
def get_web_auth():
    data = _load_web_auth()
    return {
        "web_api_url": data.get("web_api_url", ""),
        "has_token": bool(data.get("token")),
        "token": data.get("token", ""),
    }


@app.put("/api/web_auth")
def put_web_auth(body: dict):
    current = _load_web_auth()
    if "web_api_url" in body:
        current["web_api_url"] = body["web_api_url"] or ""
    if "token" in body:
        current["token"] = body["token"] or ""
    _save_web_auth(current)
    return {"ok": True}


@app.get("/api/public_manifest")
def get_public_manifest_proxy():
    import urllib.error
    import urllib.request

    try:
        request = urllib.request.Request(
            PUBLIC_MANIFEST_URL,
            headers={"Accept": "application/json", "User-Agent": "PowerBI-Doc-Facil-API"},
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            raise HTTPException(status_code=502, detail="Invalid public manifest")
        return payload
    except HTTPException:
        raise
    except urllib.error.HTTPError as exc:
        raise HTTPException(status_code=exc.code, detail="Public manifest not found") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def _load_hub_sync_queue() -> list:
    path = get_hub_sync_queue_path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_hub_sync_queue(jobs: list) -> None:
    path = get_hub_sync_queue_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(jobs, f, indent=2, ensure_ascii=False)


@app.get("/api/hub/config")
def get_hub_config():
    data = _load_web_auth()
    return {
        "web_api_url": data.get("web_api_url", ""),
        "has_token": bool(data.get("token")),
        "device_id": data.get("device_id", ""),
        "last_sync_at": data.get("last_sync_at"),
    }


@app.put("/api/hub/config")
def put_hub_config(body: dict):
    current = _load_web_auth()
    if "web_api_url" in body:
        current["web_api_url"] = body.get("web_api_url") or ""
    if "token" in body:
        current["token"] = body.get("token") or ""
    if "device_id" in body:
        current["device_id"] = body.get("device_id") or ""
    if "last_sync_at" in body:
        current["last_sync_at"] = body.get("last_sync_at")
    if not current.get("device_id"):
        current["device_id"] = str(uuid.uuid4())
    _save_web_auth(current)
    return {"ok": True}


@app.get("/api/hub/sync/queue")
def get_hub_sync_queue():
    return {"jobs": _load_hub_sync_queue()}


class HubSyncEnqueue(BaseModel):
    kind: str
    payload_path: str


@app.post("/api/hub/sync/queue")
def post_hub_sync_queue(body: HubSyncEnqueue):
    jobs = _load_hub_sync_queue()
    job = {
        "id": str(uuid.uuid4()),
        "kind": body.kind,
        "payload_path": body.payload_path,
        "status": "pending",
        "created_at": __import__("datetime").datetime.utcnow().isoformat() + "Z",
        "error": None,
    }
    jobs.append(job)
    _save_hub_sync_queue(jobs)
    return {"job": job}


@app.post("/api/hub/sync/run")
def post_hub_sync_run():
    return {
        "processed": 0,
        "message": "Hub sync is not implemented yet. Jobs remain queued locally.",
    }


@app.get("/api/providers")
def get_providers():
    try:
        from core.config_providers import load_providers

        return {"providers": load_providers()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/providers/default-template")
def get_providers_default_template():
    try:
        return {"template": get_default_template(generation_history.get_ui_language())}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


class ListModelsRequest(BaseModel):
    provider_type: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    api_auth: Optional[str] = None


@app.post("/api/providers/list-models")
def post_providers_list_models(body: ListModelsRequest):
    try:
        from core.ai_providers import list_models

        models = list_models(
            body.provider_type,
            api_key=body.api_key,
            base_url=body.base_url,
            api_auth=body.api_auth,
        )
        return {"models": models}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/providers")
def put_providers(body: dict):
    try:
        from core.config_providers import save_providers

        providers = body.get("providers", body) if isinstance(body, dict) else []
        if isinstance(providers, dict):
            providers = [providers]
        out = []
        for p in providers:
            item = dict(p)
            if (item.get("provider_type") or "").lower() == "cursor":
                continue
            if not item.get("id"):
                item["id"] = str(uuid.uuid4())
            if not item.get("provider_type"):
                item["provider_type"] = "google"
            if "use_custom_template" not in item:
                item["use_custom_template"] = False
            item["enabled"] = bool(item.get("enabled", True))
            if not item["enabled"]:
                item["is_default"] = False
            out.append(item)
        default_seen = False
        for item in out:
            if item.get("is_default") and item.get("enabled", True):
                if default_seen:
                    item["is_default"] = False
                default_seen = True
        save_providers(out)
        return {"ok": True, "providers": out}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/process/status")
def process_status():
    return {
        "running": processing_state["running"],
        "job_id": processing_state["job_id"],
        "message": processing_state["message"],
        "error": processing_state["error"],
        "result_path": processing_state["result_path"],
    }


@app.get("/api/metrics")
def get_metrics():
    try:
        return generation_history.get_metrics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def _safe_result_path(path: str) -> str:
    normalized = normalize_path(path)
    if not normalized or not os.path.isdir(normalized):
        raise HTTPException(status_code=404, detail="Pasta de resultado não encontrada.")
    return normalized


def _enrich_analysis_run_for_graph(run: dict) -> Optional[dict]:
    """Só mantém execuções com pelo menos um dataset com measures.csv no disco."""
    datasets = []
    for dataset in run.get("datasets") or []:
        dataset_name = dataset.get("name") or ""
        result_path = dataset.get("resultPath") or run.get("resultPath") or ""
        dataset_dir = os.path.join(result_path, "Arquivos", os.path.basename(dataset_name))
        if dataset_name and os.path.isdir(dataset_dir) and os.path.isfile(os.path.join(dataset_dir, "measures.csv")):
            preserved = {**dataset, "name": dataset_name, "resultPath": result_path}
            datasets.append(preserved)
    result_path = run.get("resultPath") or ""
    arquivos_dir = os.path.join(result_path, "Arquivos") if result_path and not datasets else ""
    if arquivos_dir and os.path.isdir(arquivos_dir):
        for dataset_name in sorted(os.listdir(arquivos_dir)):
            dataset_dir = os.path.join(arquivos_dir, dataset_name)
            if os.path.isdir(dataset_dir) and os.path.isfile(os.path.join(dataset_dir, "measures.csv")):
                datasets.append({"name": dataset_name, "resultPath": result_path})
    if not datasets:
        return None
    return {**run, "datasets": datasets}


@app.get("/api/analysis/runs")
def list_analysis_runs(
    offset: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
):
    """Lista execuções com grafo disponível (measures.csv), paginadas pelo histórico no SQLite."""
    try:
        cap = max(1, min(int(limit), 50))
        cur_off = max(0, int(offset))
        total_success = generation_history.count_success_generation_runs()
        out: list = []
        batches = 0
        fetch_batch_size = max(cap * 4, cap + 20)
        while len(out) < cap and batches < 32:
            chunk = generation_history.fetch_dashboard_runs_sql_page(cur_off, fetch_batch_size)
            batches += 1
            if not chunk:
                return {
                    "runs": out,
                    "next_offset": cur_off,
                    "total": total_success,
                    "has_more": False,
                }
            filled_cap = False
            for raw in chunk:
                cur_off += 1
                enriched = _enrich_analysis_run_for_graph(raw)
                if enriched:
                    out.append(enriched)
                if len(out) >= cap:
                    filled_cap = True
                    break
            if filled_cap:
                break
            if len(chunk) < fetch_batch_size:
                break
        has_more = cur_off < total_success
        return {
            "runs": out[:cap],
            "next_offset": cur_off,
            "total": total_success,
            "has_more": has_more,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analysis/measure-graph")
def get_measure_graph(result_path: str, dataset: str):
    result_dir = _safe_result_path(result_path)
    dataset_name = os.path.basename(dataset)
    dataset_dir = os.path.join(result_dir, "Arquivos", dataset_name)
    if not os.path.isdir(dataset_dir):
        raise HTTPException(status_code=404, detail="Dataset não encontrado na pasta de resultado.")
    try:
        return load_or_create_measure_graph(dataset_name, dataset_dir)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/analysis/dataset-summary")
def get_dataset_summary(result_path: str, dataset: str):
    result_dir = _safe_result_path(result_path)
    dataset_name = os.path.basename(dataset)
    dataset_dir = os.path.join(result_dir, "Arquivos", dataset_name)
    if not os.path.isdir(dataset_dir):
        raise HTTPException(status_code=404, detail="Dataset não encontrado na pasta de resultado.")
    try:
        return build_dataset_summary(dataset_name, dataset_dir)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


dist_path = ROOT / "frontend" / "dist"
if dist_path.exists():
    app.mount("/", StaticFiles(directory=str(dist_path), html=True), name="frontend")


def get_runtime_port(default: int = 8765) -> int:
    raw = os.getenv("PBDOC_API_PORT", "").strip()
    if raw:
        try:
            return int(raw)
        except ValueError:
            pass
    return default


def run_server(port: Optional[int] = None):
    import uvicorn

    resolved_port = port if port is not None else get_runtime_port()
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=resolved_port,
        log_level="warning",
        log_config=None,
        access_log=False,
    )


if __name__ == "__main__":
    run_server()
