import os

import pandas as pd

from core.helpers import carregar_config
from core.localization import get_ai_template, get_error_message, normalize_language


def gerar_descricao_ia(pasta_arquivos: str, language: str = "pt-BR") -> str:
    language = normalize_language(language)
    config = carregar_config()
    api_key = config.get("api_key", "")

    if not api_key:
        return get_error_message("api_key_missing_google", language)

    try:
        from google import genai

        client = genai.Client(api_key=api_key)
    except ImportError:
        return get_error_message("google_import_missing", language)
    except Exception as e:
        return get_error_message("google_generate_error", language, error=str(e))

    try:
        df_columns = pd.read_csv(os.path.join(pasta_arquivos, "columns.csv"), sep=";")
        df_measures = pd.read_csv(os.path.join(pasta_arquivos, "measures.csv"), sep=";")
        df_relationships = pd.read_csv(os.path.join(pasta_arquivos, "relationships.csv"), sep=";")
    except FileNotFoundError:
        return get_error_message("csv_missing", language)

    prompt = get_ai_template(language).format(
        tables=df_columns[["tableName", "name"]].drop_duplicates().head(20).to_string(index=False),
        measures=df_measures[["name", "expression"]].head(10).to_string(index=False),
        relationships=df_relationships[["relationship"]].head(10).to_string(index=False),
        extra_instructions="",
    )

    try:
        response = client.models.generate_content(
            model="gemini-1.5-flash",
            contents=prompt,
        )
        return (response.text or "").strip()
    except Exception as e:
        return get_error_message("google_generate_error", language, error=str(e))
