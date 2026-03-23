"""
API local do Power BI Doc Facil.
Expoe configuracao, processamento e preferencias para o frontend desktop.
"""
import json
import os
import sys
import uuid
from pathlib import Path
from typing import Optional

from fastapi import BackgroundTasks, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# Garantir que o diretorio raiz do projeto esteja no path
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from core import generation_history
from core.ai_providers import get_default_template
from core.helpers import (
    carregar_config,
    carregar_config_bruto,
    ensure_embedded_dependency_paths,
    get_portable_graphviz_bin,
    get_web_auth_path,
    normalize_path,
    resolve_dependency_paths,
    salvar_config,
)
from core.localization import (
    SUPPORTED_LANGUAGES,
    get_error_message,
    get_process_message,
    normalize_language,
)

app = FastAPI(title="Power BI Doc Facil API", version="1.0.0")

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


class ProcessRequest(BaseModel):
    folder: str
    use_ai: bool = True
    provider_config_id: Optional[str] = None
    extra_prompt: Optional[str] = None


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
        salvar_config(config)
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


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


@app.get("/api/dependencies")
def check_dependencies():
    resolved = resolve_dependency_paths(carregar_config_bruto())
    result = []
    import shutil

    ensure_embedded_dependency_paths()

    pbi = resolved.get("pbi_desktop", "")
    result.append(
        {
            "name": "Power BI Desktop",
            "config_key": "pbi_desktop",
            "path": pbi,
            "found": os.path.isfile(pbi) if pbi else False,
            "url": "https://powerbi.microsoft.com/desktop/",
        }
    )

    dax = resolved.get("cmd", "")
    result.append(
        {
            "name": "DAX Studio",
            "config_key": "cmd",
            "path": dax,
            "found": os.path.isfile(dax) if dax else False,
            "url": "https://daxstudio.org/",
        }
    )

    ssas = resolved.get("ssas_dll", "")
    result.append(
        {
            "name": "Analysis Services DLL",
            "config_key": "ssas_dll",
            "path": ssas,
            "found": os.path.isfile(ssas) if ssas else False,
            "url": "https://daxstudio.org/",
        }
    )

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
    return {"dependencies": result}


def run_process(
    folder: str,
    use_ai: bool,
    job_id: str,
    provider_config_id: Optional[str] = None,
    extra_prompt: Optional[str] = None,
    language: Optional[str] = None,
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

        from core.pbi_extractor import processar_pbix

        processing_state["message"] = get_process_message("running", language)
        processar_pbix(
            folder,
            use_ai=use_ai,
            provider_config_id=provider_config_id,
            extra_prompt=extra_prompt,
            language=language,
        )
        resultado_dir = os.path.join(folder, "Resultado")
        processing_state["running"] = False
        processing_state["message"] = get_process_message("done", language)
        processing_state["error"] = None
        processing_state["result_path"] = resultado_dir

        datasets_count = 0
        datasets_summary = None
        try:
            datasets_count, datasets_summary = generation_history.compute_datasets_summary(resultado_dir)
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


@app.post("/api/providers/list-models")
def post_providers_list_models(body: ListModelsRequest):
    try:
        from core.ai_providers import list_models

        models = list_models(
            body.provider_type,
            api_key=body.api_key,
            base_url=body.base_url,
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
            if not item.get("id"):
                item["id"] = str(uuid.uuid4())
            if not item.get("provider_type"):
                item["provider_type"] = "google"
            if "use_custom_template" not in item:
                item["use_custom_template"] = False
            out.append(item)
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
    uvicorn.run(app, host="127.0.0.1", port=resolved_port, log_level="warning")


if __name__ == "__main__":
    run_server()
