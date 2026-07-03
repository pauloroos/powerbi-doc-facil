"""
Unified AI providers for semantic model description generation.
Supports: Google, OpenAI, Claude, OpenRouter, NVIDIA NIM e LLM local (OpenAI-compatible).
"""
import json
import os
import urllib.request
from typing import Optional

import pandas as pd

from core.localization import get_ai_template, get_error_message, normalize_language

AI_CONTEXT_SAMPLE = "sample"
AI_CONTEXT_FULL = "full"


def _read_csv_safe(path: str, sep: str = ";"):
    if not os.path.exists(path):
        return None
    try:
        return pd.read_csv(path, sep=sep, encoding="utf-8")
    except Exception:
        return None


def _normalize_context_mode(value: Optional[str]) -> str:
    normalized = (value or AI_CONTEXT_SAMPLE).strip().lower()
    return AI_CONTEXT_FULL if normalized == AI_CONTEXT_FULL else AI_CONTEXT_SAMPLE


def _frame_preview(frame, columns: list[str], limit: Optional[int]) -> str:
    if frame is None:
        return ""
    available = [column for column in columns if column in frame.columns]
    if not available:
        return ""
    data = frame[available].drop_duplicates()
    if limit is not None:
        data = data.head(limit)
    return data.fillna("").to_string(index=False)


def get_default_template(language: str = "pt-BR") -> str:
    return get_ai_template(language)


def _build_base_prompt(
    pasta_arquivos: str,
    default_prompt: Optional[str] = None,
    extra_prompt: Optional[str] = None,
    language: str = "pt-BR",
    context_mode: str = AI_CONTEXT_SAMPLE,
) -> str:
    df_columns = _read_csv_safe(os.path.join(pasta_arquivos, "columns.csv"))
    df_measures = _read_csv_safe(os.path.join(pasta_arquivos, "measures.csv"))
    df_relationships = _read_csv_safe(os.path.join(pasta_arquivos, "relationships.csv"))
    df_partitions = _read_csv_safe(os.path.join(pasta_arquivos, "partitions.csv"))
    df_parameters = _read_csv_safe(os.path.join(pasta_arquivos, "parameters.csv"))
    report_summary_text = ""
    report_summary_path = os.path.join(pasta_arquivos, "report_summary.json")
    if os.path.isfile(report_summary_path):
        try:
            with open(report_summary_path, "r", encoding="utf-8") as handle:
                report_summary_text = json.dumps(json.load(handle), ensure_ascii=False, indent=2)
        except Exception:
            report_summary_text = ""
    df_visuals = _read_csv_safe(os.path.join(pasta_arquivos, "visuals.csv"))

    has_semantic = df_columns is not None and df_measures is not None and df_relationships is not None
    has_report = bool(report_summary_text) or df_visuals is not None
    if not has_semantic and not has_report:
        return ""

    mode = _normalize_context_mode(context_mode)
    limit = None if mode == AI_CONTEXT_FULL else {
        "tables": 20,
        "measures": 10,
        "relationships": 10,
        "sources": 8,
        "parameters": 10,
        "visuals": 12,
    }

    tables_preview = _frame_preview(
        df_columns,
        ["tableName", "tableDescription", "name", "type", "expression"],
        None if limit is None else limit["tables"],
    ) if df_columns is not None else ""
    measures_preview = _frame_preview(
        df_measures,
        ["tableName", "name", "expression", "description", "format"],
        None if limit is None else limit["measures"],
    ) if df_measures is not None else ""
    rel_preview = _frame_preview(
        df_relationships,
        ["relationship", "from", "fromCardinality", "to", "toCardinality", "isActive", "isBidirectional"],
        None if limit is None else limit["relationships"],
    ) if df_relationships is not None else ""
    sources_preview = _frame_preview(
        df_partitions,
        ["tableName", "description", "queryDefinition", "type"],
        None if limit is None else limit["sources"],
    ) if df_partitions is not None else ""
    parameters_preview = _frame_preview(
        df_parameters,
        ["name", "expression", "description"],
        None if limit is None else limit["parameters"],
    ) if df_parameters is not None else ""
    visuals_preview = _frame_preview(
        df_visuals,
        ["page", "visual", "visualType", "title", "bindings"],
        None if limit is None else limit["visuals"],
    ) if df_visuals is not None else ""

    base = default_prompt or get_default_template(language)
    report_block = ""
    if report_summary_text or visuals_preview:
        report_block = (
            "\n\nRelatório (PBIR):\n"
            f"{report_summary_text}\n\n"
            f"Visuais (amostra):\n{visuals_preview}\n"
        )
    prompt = base.format(
        tables=tables_preview,
        measures=measures_preview,
        relationships=rel_preview,
        sources=sources_preview,
        parameters=parameters_preview,
        context_mode=mode,
        extra_instructions=(extra_prompt or "").strip(),
    )
    return prompt + report_block


def generate(
    pasta_arquivos: str,
    config: dict,
    extra_prompt: Optional[str] = None,
    language: str = "pt-BR",
    context_mode: str = AI_CONTEXT_SAMPLE,
) -> str:
    provider_type = (config.get("provider_type") or "google").lower()
    language = normalize_language(language)
    default_prompt = config.get("default_prompt") or ""
    prompt = _build_base_prompt(
        pasta_arquivos,
        default_prompt=default_prompt or None,
        extra_prompt=extra_prompt,
        language=language,
        context_mode=context_mode,
    )
    if not prompt:
        return get_error_message("csv_missing", language)

    if provider_type == "google":
        return _generate_google(config, prompt, language)
    if provider_type == "openai":
        return _generate_openai(config, prompt, language)
    if provider_type == "claude":
        return _generate_claude(config, prompt, language)
    if provider_type == "openrouter":
        return _generate_openrouter(config, prompt, language)
    if provider_type == "nvidia":
        return _generate_nvidia(config, prompt, language)
    if provider_type == "local":
        return _generate_local(config, prompt, language)
    return get_error_message("provider_unsupported", language, provider_type=provider_type)


def _generate_google(config: dict, prompt: str, language: str) -> str:
    api_key = config.get("api_key") or ""
    if not api_key:
        return get_error_message("api_key_missing_google", language)
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        model_id = config.get("model_id") or "gemini-1.5-flash"
        response = client.models.generate_content(model=model_id, contents=prompt)
        return (response.text or "").strip()
    except ImportError:
        return get_error_message("google_import_missing", language)
    except Exception as e:
        return get_error_message("google_generate_error", language, error=str(e))


def _generate_openai(config: dict, prompt: str, language: str) -> str:
    api_key = config.get("api_key") or ""
    if not api_key:
        return get_error_message("api_key_missing_openai", language)
    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        model_id = config.get("model_id") or "gpt-4o-mini"
        response = client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
        )
        return (response.choices[0].message.content or "").strip()
    except ImportError:
        return get_error_message("openai_import_missing", language)
    except Exception as e:
        return get_error_message("openai_generate_error", language, error=str(e))


def _generate_claude(config: dict, prompt: str, language: str) -> str:
    api_key = config.get("api_key") or ""
    if not api_key:
        return get_error_message("api_key_missing_claude", language)
    try:
        from anthropic import Anthropic

        client = Anthropic(api_key=api_key)
        model_id = config.get("model_id") or "claude-3-haiku-20240307"
        msg = client.messages.create(
            model=model_id,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return (msg.content[0].text if msg.content else "").strip()
    except ImportError:
        return get_error_message("claude_import_missing", language)
    except Exception as e:
        return get_error_message("claude_generate_error", language, error=str(e))


NVIDIA_API_BASE = "https://integrate.api.nvidia.com/v1"


def _generate_nvidia(config: dict, prompt: str, language: str) -> str:
    api_key = config.get("api_key") or ""
    model_id = config.get("model_id") or "meta/llama-3.1-8b-instruct"
    if not api_key:
        return get_error_message("api_key_missing_nvidia", language)
    try:
        from openai import OpenAI

        client = OpenAI(base_url=NVIDIA_API_BASE, api_key=api_key)
        response = client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
        )
        return (response.choices[0].message.content or "").strip()
    except ImportError:
        return get_error_message("openai_import_missing", language)
    except Exception as e:
        return get_error_message("nvidia_generate_error", language, error=str(e))


def _generate_openrouter(config: dict, prompt: str, language: str) -> str:
    api_key = config.get("api_key") or ""
    model_id = config.get("model_id") or "openai/gpt-4o-mini"
    if not api_key:
        return get_error_message("api_key_missing_openrouter", language)
    try:
        from openai import OpenAI

        client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)
        response = client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
        )
        return (response.choices[0].message.content or "").strip()
    except ImportError:
        return get_error_message("openai_import_missing", language)
    except Exception as e:
        return get_error_message("openrouter_generate_error", language, error=str(e))


def _generate_local(config: dict, prompt: str, language: str) -> str:
    base_url = (config.get("base_url") or "").rstrip("/")
    if not base_url:
        return get_error_message("base_url_missing_local", language)
    model_id = config.get("model_id") or ""
    if not model_id:
        return get_error_message("model_id_missing_local", language)
    try:
        from openai import OpenAI

        client = OpenAI(base_url=base_url, api_key=config.get("api_key") or "ollama")
        response = client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
        )
        return (response.choices[0].message.content or "").strip()
    except ImportError:
        return get_error_message("openai_import_missing", language)
    except Exception as e:
        return get_error_message("local_generate_error", language, error=str(e))


def list_models(
    provider_type: str,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    api_auth: Optional[str] = None,
) -> list[dict]:
    provider_type = (provider_type or "google").lower()
    if provider_type == "google":
        return _list_models_google(api_key or "")
    if provider_type == "openai":
        return _list_models_openai(api_key or "")
    if provider_type == "claude":
        return _list_models_claude(api_key or "")
    if provider_type == "openrouter":
        return _list_models_openrouter(api_key or "")
    if provider_type == "nvidia":
        return _list_models_nvidia(api_key or "")
    if provider_type == "local":
        return _list_models_local(base_url or "")
    return []


def _list_models_google(api_key: str) -> list[dict]:
    if not api_key:
        return []
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        models = []
        for m in client.models.list():
            name = getattr(m, "name", None) or ""
            if name and "gemini" in name.lower():
                display = getattr(m, "display_name", None) or name
                models.append({"id": name, "name": display})
        return models[:50]
    except Exception:
        return []


def _list_models_openai(api_key: str) -> list[dict]:
    if not api_key:
        return []
    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        page = client.models.list()
        return [{"id": m.id, "name": m.id} for m in (page.data or []) if m.id][:50]
    except Exception:
        return []


def _list_models_claude(api_key: str) -> list[dict]:
    if not api_key:
        return []
    return [
        {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet"},
        {"id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku"},
        {"id": "claude-3-opus-20240229", "name": "Claude 3 Opus"},
        {"id": "claude-3-sonnet-20240229", "name": "Claude 3 Sonnet"},
        {"id": "claude-3-haiku-20240307", "name": "Claude 3 Haiku"},
    ]


def _list_models_nvidia(api_key: str) -> list[dict]:
    if not api_key:
        return []
    try:
        from openai import OpenAI

        client = OpenAI(base_url=NVIDIA_API_BASE, api_key=api_key)
        page = client.models.list()
        return [{"id": m.id, "name": m.id} for m in (page.data or []) if m.id][:80]
    except Exception:
        return []


def _list_models_openrouter(api_key: str) -> list[dict]:
    if not api_key:
        return []
    try:
        import urllib.request

        req = urllib.request.Request(
            "https://openrouter.ai/api/v1/models",
            headers={"Authorization": f"Bearer {api_key}"},
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            data = __import__("json").load(r)
        models = data.get("data", []) if isinstance(data, dict) else []
        return [{"id": m.get("id", ""), "name": m.get("name", m.get("id", ""))} for m in models if m.get("id")][:80]
    except Exception:
        return []


def _list_models_local(base_url: str) -> list[dict]:
    if not base_url:
        return []
    try:
        import urllib.request

        req = urllib.request.Request(f"{base_url.rstrip('/')}/api/tags")
        with urllib.request.urlopen(req, timeout=5) as r:
            data = __import__("json").load(r)
        models = data.get("models", []) if isinstance(data, dict) else []
        return [{"id": m.get("name", ""), "name": m.get("name", "")} for m in models if m.get("name")][:50]
    except Exception:
        return []
