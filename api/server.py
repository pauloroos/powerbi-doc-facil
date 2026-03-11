"""
API local do PowerBI Doc Builder Pro.
Expõe configuração, processamento e status para o frontend PyWebView.
"""
import json
import os
import sys
import threading
import uuid
from pathlib import Path

# Garantir que o diretório raiz do projeto esteja no path
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, List

from core.helpers import carregar_config, salvar_config, get_base_path

app = FastAPI(title="PowerBI Doc Builder Pro API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Estado do processamento (em memória; um job por vez)
processing_state = {
    "running": False,
    "job_id": None,
    "message": "",
    "error": None,
    "result_path": None,
}

CONFIG_FILE = "config.json"
WEB_AUTH_FILE = "web_auth.json"


# --- Schemas ---
class ConfigUpdate(BaseModel):
    cmd: Optional[str] = None
    ssas_dll: Optional[str] = None
    pbi_desktop: Optional[str] = None
    api_key: Optional[str] = None


class ProcessRequest(BaseModel):
    folder: str
    use_ai: bool = True
    provider_config_id: Optional[str] = None
    extra_prompt: Optional[str] = None


class ProviderConfig(BaseModel):
    id: Optional[str] = None
    provider_type: str  # google | openai | claude | openrouter | local
    name: str
    is_default: bool = False
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    model_id: Optional[str] = None
    default_prompt: Optional[str] = None


# --- Config ---
@app.get("/api/config")
def get_config():
    try:
        config = carregar_config()
        return {
            "cmd": config.get("cmd", ""),
            "ssas_dll": config.get("ssas_dll", ""),
            "pbi_desktop": config.get("pbi_desktop", ""),
            "api_key": config.get("api_key", ""),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/config")
def put_config(body: ConfigUpdate):
    try:
        config = carregar_config()
        if body.cmd is not None:
            config["cmd"] = body.cmd
        if body.ssas_dll is not None:
            config["ssas_dll"] = body.ssas_dll
        if body.pbi_desktop is not None:
            config["pbi_desktop"] = body.pbi_desktop
        if body.api_key is not None:
            config["api_key"] = body.api_key
        salvar_config(config)
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Dependencies check ---
@app.get("/api/dependencies")
def check_dependencies():
    config = carregar_config()
    result = []
    # Power BI Desktop
    pbi = config.get("pbi_desktop", "")
    result.append({
        "name": "Power BI Desktop",
        "path": pbi,
        "found": os.path.isfile(pbi) if pbi else False,
        "url": "https://powerbi.microsoft.com/pt-br/desktop/",
    })
    # DAX Studio
    dax = config.get("cmd", "")
    result.append({
        "name": "DAX Studio",
        "path": dax,
        "found": os.path.isfile(dax) if dax else False,
        "url": "https://daxstudio.org/",
    })
    # Graphviz (dot no PATH)
    import shutil
    graphviz_ok = shutil.which("dot") is not None
    result.append({
        "name": "Graphviz",
        "path": "dot (PATH)",
        "found": graphviz_ok,
        "url": "https://graphviz.org/download/",
    })
    return {"dependencies": result}


# --- Process (async) ---
def run_process(
    folder: str,
    use_ai: bool,
    job_id: str,
    provider_config_id: Optional[str] = None,
    extra_prompt: Optional[str] = None,
):
    global processing_state
    try:
        from core.pbi_extractor import processar_pbix
        processing_state["message"] = "Processando..."
        processar_pbix(
            folder,
            use_ai=use_ai,
            provider_config_id=provider_config_id,
            extra_prompt=extra_prompt,
        )
        resultado_dir = os.path.join(folder, "Resultado")
        processing_state["running"] = False
        processing_state["message"] = "Concluído"
        processing_state["error"] = None
        processing_state["result_path"] = resultado_dir
    except Exception as e:
        processing_state["running"] = False
        processing_state["message"] = "Erro"
        processing_state["error"] = str(e)
        processing_state["result_path"] = None


@app.post("/api/process")
def start_process(body: ProcessRequest, background_tasks: BackgroundTasks):
    global processing_state
    if processing_state["running"]:
        raise HTTPException(status_code=409, detail="Já existe um processamento em andamento.")
    if not body.folder or not os.path.isdir(body.folder):
        raise HTTPException(status_code=400, detail="Pasta inválida.")
    job_id = str(uuid.uuid4())
    processing_state["running"] = True
    processing_state["job_id"] = job_id
    processing_state["message"] = "Iniciando..."
    processing_state["error"] = None
    processing_state["result_path"] = None
    background_tasks.add_task(
        run_process,
        body.folder,
        body.use_ai,
        job_id,
        body.provider_config_id,
        body.extra_prompt,
    )
    return {"job_id": job_id, "message": "Processamento iniciado."}


# --- Web auth (token e URL da API web para recursos pagos) ---
def _load_web_auth():
    path = os.path.join(os.getcwd(), WEB_AUTH_FILE)
    if not os.path.exists(path):
        return {"web_api_url": "", "token": ""}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"web_api_url": "", "token": ""}


def _save_web_auth(data: dict):
    path = os.path.join(os.getcwd(), WEB_AUTH_FILE)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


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


# --- Providers (IA) ---
@app.get("/api/providers")
def get_providers():
    try:
        from core.config_providers import load_providers
        return {"providers": load_providers()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/providers")
def put_providers(body: dict):
    """Body: { "providers": [ { id?, provider_type, name, is_default, api_key?, base_url?, model_id?, default_prompt? }, ... ] }"""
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


# --- Static (frontend build)
dist_path = ROOT / "frontend" / "dist"
if dist_path.exists():
    app.mount("/", StaticFiles(directory=str(dist_path), html=True), name="frontend")


def run_server(port: int = 8765):
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    run_server()
