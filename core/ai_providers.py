"""
Provedores de IA unificados para geração de descrição do modelo.
Suporta: Google (Gemini), OpenAI, Claude, OpenRouter, LLM local (API compatível com OpenAI).
"""
import os
from typing import Optional
import pandas as pd

# Caminho padrão para CSVs (usado para montar o prompt base)
def _read_csv_safe(path: str, sep: str = ";"):
    if not os.path.exists(path):
        return None
    try:
        return pd.read_csv(path, sep=sep, encoding="utf-8")
    except Exception:
        return None


def _build_base_prompt(pasta_arquivos: str, default_prompt: Optional[str] = None, extra_prompt: Optional[str] = None) -> str:
    """Monta o texto base do prompt a partir dos CSVs e opcionais default_prompt e extra_prompt."""
    df_columns = _read_csv_safe(os.path.join(pasta_arquivos, "columns.csv"))
    df_measures = _read_csv_safe(os.path.join(pasta_arquivos, "measures.csv"))
    df_relationships = _read_csv_safe(os.path.join(pasta_arquivos, "relationships.csv"))
    if df_columns is None or df_measures is None or df_relationships is None:
        return ""

    tables_preview = df_columns[["tableName", "name"]].drop_duplicates().head(20).to_string(index=False) if "tableName" in df_columns.columns and "name" in df_columns.columns else ""
    measures_preview = df_measures[["name", "expression"]].head(10).to_string(index=False) if "name" in df_measures.columns and "expression" in df_measures.columns else ""
    rel_preview = df_relationships[["relationship"]].head(10).to_string(index=False) if "relationship" in df_relationships.columns else ""

    base = default_prompt or """Você é um especialista em BI. Abaixo estão informações extraídas de um modelo Power BI.

Tabelas e Colunas:
{tables}

Medidas:
{measures}

Relacionamentos:
{relationships}

Com base nesses dados, gere uma descrição clara do propósito do dashboard, com insights que ele pode fornecer e temas principais.
No propósito, inclua informações mais relevantes do tema identificado sobre as tabelas e colunas, medidas e relacionamentos entre as tabelas.
Não é necessário sugerir visualizações específicas ou melhorias, apenas descreva o que o usuário pode esperar encontrar no dashboard."""

    prompt = base.format(
        tables=tables_preview,
        measures=measures_preview,
        relationships=rel_preview,
    )
    if extra_prompt and extra_prompt.strip():
        prompt = prompt.rstrip() + "\n\nInstruções adicionais do usuário:\n" + extra_prompt.strip()
    return prompt


def generate(pasta_arquivos: str, config: dict, extra_prompt: Optional[str] = None) -> str:
    """
    Gera descrição com IA usando a config do provedor.
    config: dict com keys provider_type, api_key ou base_url, model_id, default_prompt (opcional).
    """
    provider_type = (config.get("provider_type") or "google").lower()
    default_prompt = config.get("default_prompt") or ""
    prompt = _build_base_prompt(pasta_arquivos, default_prompt=default_prompt or None, extra_prompt=extra_prompt)
    if not prompt:
        return "❌ Arquivos CSV não encontrados. Descrição não gerada."

    if provider_type == "google":
        return _generate_google(config, prompt)
    if provider_type == "openai":
        return _generate_openai(config, prompt)
    if provider_type == "claude":
        return _generate_claude(config, prompt)
    if provider_type == "openrouter":
        return _generate_openrouter(config, prompt)
    if provider_type == "local":
        return _generate_local(config, prompt)
    return f"❌ Provedor não suportado: {provider_type}"


def _generate_google(config: dict, prompt: str) -> str:
    api_key = config.get("api_key") or ""
    if not api_key:
        return "❌ API Key do Gemini não configurada."
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model_id = config.get("model_id") or "gemini-1.5-flash"
        model = genai.GenerativeModel(model_id)
        response = model.generate_content(prompt)
        return response.text or ""
    except Exception as e:
        return f"❌ Erro ao gerar texto com Gemini: {str(e)}"


def _generate_openai(config: dict, prompt: str) -> str:
    api_key = config.get("api_key") or ""
    if not api_key:
        return "❌ API Key da OpenAI não configurada."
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
        return "❌ Instale o pacote openai: pip install openai"
    except Exception as e:
        return f"❌ Erro OpenAI: {str(e)}"


def _generate_claude(config: dict, prompt: str) -> str:
    api_key = config.get("api_key") or ""
    if not api_key:
        return "❌ API Key da Anthropic não configurada."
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
        return "❌ Instale o pacote anthropic: pip install anthropic"
    except Exception as e:
        return f"❌ Erro Claude: {str(e)}"


def _generate_openrouter(config: dict, prompt: str) -> str:
    api_key = config.get("api_key") or ""
    model_id = config.get("model_id") or "openai/gpt-4o-mini"
    if not api_key:
        return "❌ API Key do OpenRouter não configurada."
    try:
        from openai import OpenAI
        client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)
        response = client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
        )
        return (response.choices[0].message.content or "").strip()
    except ImportError:
        return "❌ Instale o pacote openai: pip install openai"
    except Exception as e:
        return f"❌ Erro OpenRouter: {str(e)}"


def _generate_local(config: dict, prompt: str) -> str:
    base_url = (config.get("base_url") or "").rstrip("/")
    if not base_url:
        return "❌ URL base do LLM local não configurada (ex.: http://localhost:11434/v1 para Ollama)."
    model_id = config.get("model_id") or ""
    if not model_id:
        return "❌ model_id do LLM local não configurado."
    try:
        from openai import OpenAI
        client = OpenAI(base_url=base_url, api_key=config.get("api_key") or "ollama")
        response = client.chat.completions.create(
            model=model_id,
            messages=[{"role": "user", "content": prompt}],
        )
        return (response.choices[0].message.content or "").strip()
    except ImportError:
        return "❌ Instale o pacote openai: pip install openai"
    except Exception as e:
        return f"❌ Erro LLM local: {str(e)}"
