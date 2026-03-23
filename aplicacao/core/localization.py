"""
Localization helpers for the desktop app and generated documentation.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict

SUPPORTED_LANGUAGES = ("pt-BR", "en", "es")
DEFAULT_LANGUAGE = "pt-BR"


def normalize_language(language: str | None) -> str:
    if not language:
        return DEFAULT_LANGUAGE
    normalized = language.strip()
    if normalized in SUPPORTED_LANGUAGES:
        return normalized
    lowered = normalized.lower()
    aliases = {
        "pt": "pt-BR",
        "pt-br": "pt-BR",
        "en-us": "en",
        "en-gb": "en",
        "en": "en",
        "es-es": "es",
        "es-mx": "es",
        "es": "es",
    }
    return aliases.get(lowered, DEFAULT_LANGUAGE)


TRANSLATIONS: Dict[str, Dict[str, Any]] = {
    "pt-BR": {
        "errors": {
            "invalid_folder": "Pasta inválida ou inacessível.",
            "config_dax_missing": "DAX Studio CLI não encontrado. Verifique a pasta 'daxstudio-portable' ou ajuste o caminho em Configurações.",
            "config_pbi_missing": "Power BI Desktop não encontrado. Ajuste o caminho do PBIDesktop.exe em Configurações. Se instalou pela Microsoft Store, use \"Como encontrar\" ou selecione o ficheiro manualmente.",
            "config_ssas_invalid": "Caminho inválido para Microsoft.AnalysisServices.dll: {path}. Verifique a tela de Configurações e aponte para a DLL correta do DAX Studio.",
            "config_ssas_load_failed": "Falha ao carregar a DLL Microsoft.AnalysisServices a partir de '{path}': {error}",
            "process_already_running": "Já existe um processamento em andamento.",
            "invalid_process_folder": "Pasta inválida.",
            "description_unavailable": "Descrição não disponível. Verifique a configuração do provedor de IA em Configurações.",
            "metadata_only": "Documentação apenas com metadados extraídos. Descrição por IA desativada.",
            "ai_generation_error": "Erro ao gerar descrição com IA: {error}",
            "api_key_missing_google": "❌ API Key do Gemini não configurada.",
            "api_key_missing_openai": "❌ API Key da OpenAI não configurada.",
            "api_key_missing_claude": "❌ API Key da Anthropic não configurada.",
            "api_key_missing_openrouter": "❌ API Key do OpenRouter não configurada.",
            "base_url_missing_local": "❌ URL base do LLM local não configurada (ex.: http://localhost:11434/v1 para Ollama).",
            "model_id_missing_local": "❌ model_id do LLM local não configurado.",
            "csv_missing": "❌ Arquivos CSV não encontrados. Descrição não gerada.",
            "provider_unsupported": "❌ Provedor não suportado: {provider_type}",
            "google_import_missing": "❌ Instale o pacote google-genai: pip install google-genai",
            "openai_import_missing": "❌ Instale o pacote openai: pip install openai",
            "claude_import_missing": "❌ Instale o pacote anthropic: pip install anthropic",
            "google_generate_error": "❌ Erro ao gerar texto com Gemini: {error}",
            "openai_generate_error": "❌ Erro OpenAI: {error}",
            "claude_generate_error": "❌ Erro Claude: {error}",
            "openrouter_generate_error": "❌ Erro OpenRouter: {error}",
            "local_generate_error": "❌ Erro LLM local: {error}",
        },
        "process": {
            "starting": "Iniciando...",
            "running": "Processando...",
            "done": "Concluído",
            "started": "Processamento iniciado.",
            "error": "Erro",
        },
        "ai": {
            "default_template": (
                "Você é um especialista em BI. Abaixo estão informações extraídas de um modelo Power BI.\n\n"
                "Tabelas e Colunas:\n{tables}\n\n"
                "Medidas:\n{measures}\n\n"
                "Relacionamentos:\n{relationships}\n\n"
                "Com base nesses dados, gere uma descrição clara do propósito do dashboard, com insights que ele pode fornecer e temas principais.\n"
                "No propósito, inclua informações mais relevantes do tema identificado sobre as tabelas e colunas, medidas e relacionamentos entre as tabelas.\n"
                "Não é necessário sugerir visualizações específicas ou melhorias, apenas descreva o que o usuário pode esperar encontrar no dashboard.\n\n"
                "Instruções adicionais do usuário (opcionais):\n{extra_instructions}\n"
            ),
            "custom_template_example": (
                "Você é um analista sênior de Business Intelligence especializado em Power BI.\n\n"
                "Tabelas e Colunas (amostra):\n{tables}\n\n"
                "Medidas (amostra):\n{measures}\n\n"
                "Relacionamentos (amostra):\n{relationships}\n\n"
                "Com base SOMENTE nessas informações, gere uma descrição clara do propósito do modelo, em português e inglês,\n"
                "explicando que tipos de análise podem ser feitos, sem inventar tabelas ou medidas que não apareçam aqui.\n\n"
                "Instruções adicionais do usuário (opcionais):\n{extra_instructions}"
            ),
        },
        "doc": {
            "language_code": "pt-BR",
            "title": "Documentação Técnica do Modelo Semântico",
            "about_title": "Sobre esta Documentação",
            "about_intro": "Este documento tem como objetivo fornecer uma visão detalhada do modelo semântico extraído do Power BI. A seguir, cada seção deste documento é explicada:",
            "overview_section_numbered": "1. Overview",
            "overview_section_description": "A seção Overview fornece informações gerais sobre o modelo semântico, incluindo seu nome e uma breve descrição sobre sua finalidade. Caso esteja configurado corretamente, uma descrição via IA também será incluída.",
            "diagram_section_numbered": "2. Diagrama",
            "diagram_section_description": "A seção Diagrama apresenta uma visualização gráfica do modelo semântico no formato de diagrama relacional. Este diagrama destaca as conexões entre as tabelas, incluindo as cardinalidades e direções dos relacionamentos. Ele é especialmente útil para compreender a estrutura lógica do modelo e o fluxo de dados entre as tabelas.",
            "columns_section_numbered": "3. Colunas",
            "columns_section_description": "Nesta seção, cada tabela do modelo é apresentada com seu nome e, quando disponível, sua descrição. Para cada tabela, são listadas as colunas associadas, incluindo o nome da coluna, a coluna utilizada para ordenação (caso aplicável), o formato de exibição e informações sobre tipo de dado, formato e se a coluna está oculta ou não.",
            "measures_section_numbered": "4. Medidas",
            "measures_section_description": "A seção de Medidas contém todas as medidas DAX criadas no modelo. Cada medida inclui sua expressão, formato e descrição, se disponível.",
            "relationships_section_numbered": "5. Relacionamentos",
            "relationships_section_description": "Lista todos os relacionamentos entre as tabelas do modelo, indicando quais colunas estão relacionadas, a cardinalidade da relação e se ela está ativa ou não.",
            "partitions_section_numbered": "6. Partições",
            "partitions_section_description": "Esta seção detalha como cada tabela do modelo foi construída, listando o nome da tabela, a linguagem utilizada (M ou DAX) e a expressão completa usada para sua criação. Essa informação é essencial para entender a origem dos dados e o método de carregamento adotado no modelo.",
            "parameters_section_numbered": "7. Parâmetros",
            "parameters_section_description": "Lista os parâmetros do modelo, caso existam. Cada parâmetro é acompanhado de sua expressão DAX ou M e sua finalidade.",
            "overview_title": "Overview",
            "semantic_model_label": "Modelo Semântico: {dataset}",
            "overview_summary": "Este documento descreve a estrutura do modelo semântico extraído, incluindo tabelas, colunas, relacionamentos, partições, medidas, grupos de cálculo e parâmetros.",
            "ai_description_label": "Descrição automática do modelo (gerada com IA):",
            "diagram_title": "Diagrama",
            "table_description_label": "Descrição da Tabela: ",
            "sections": {
                "Columns": "Colunas",
                "Partitions": "Partições",
                "Relationships": "Relacionamentos",
                "Measures": "Medidas",
                "Calculation Groups": "Grupos de Cálculo",
                "Parameters": "Parâmetros",
            },
            "headers": {
                "Table": "Tabela",
                "Table Description": "Descrição da Tabela",
                "Column": "Coluna",
                "Sorted By": "Ordenado por",
                "Format": "Formato",
                "Expression": "Expressão",
                "Display Folder": "Pasta de Exibição",
                "Hidden": "Oculta",
                "Name": "Nome",
                "Description": "Descrição",
                "Relationship": "Relacionamento",
                "isActive": "Está Ativo",
                "isBidirectional": "Bidirecional",
                "Type": "Tipo",
                "Query": "Consulta",
                "Group": "Grupo",
                "Item": "Item",
                "Ordinal": "Ordem",
                "calculationGroup": "Grupo de Cálculo",
                "calculationItem": "Item de Cálculo",
                "ordinal": "Ordem",
                "calculationGroupColumn": "Coluna de Grupo",
                "ordinalColumn": "Coluna de Ordem",
            },
        },
    },
    "en": {
        "errors": {
            "invalid_folder": "Invalid or inaccessible folder.",
            "config_dax_missing": "DAX Studio CLI not found. Check the 'daxstudio-portable' folder or update the path in Settings.",
            "config_pbi_missing": "Power BI Desktop not found. Update the PBIDesktop.exe path in Settings. If you installed from the Microsoft Store, use \"How to find it\" or pick the file manually.",
            "config_ssas_invalid": "Invalid path for Microsoft.AnalysisServices.dll: {path}. Check Settings and point to the correct DAX Studio DLL.",
            "config_ssas_load_failed": "Failed to load Microsoft.AnalysisServices DLL from '{path}': {error}",
            "process_already_running": "A process is already running.",
            "invalid_process_folder": "Invalid folder.",
            "description_unavailable": "Description unavailable. Check the AI provider configuration in Settings.",
            "metadata_only": "Documentation generated with extracted metadata only. AI description disabled.",
            "ai_generation_error": "Error generating AI description: {error}",
            "api_key_missing_google": "❌ Gemini API key is not configured.",
            "api_key_missing_openai": "❌ OpenAI API key is not configured.",
            "api_key_missing_claude": "❌ Anthropic API key is not configured.",
            "api_key_missing_openrouter": "❌ OpenRouter API key is not configured.",
            "base_url_missing_local": "❌ Local LLM base URL is not configured (for example: http://localhost:11434/v1 for Ollama).",
            "model_id_missing_local": "❌ Local LLM model_id is not configured.",
            "csv_missing": "❌ CSV files were not found. Description was not generated.",
            "provider_unsupported": "❌ Unsupported provider: {provider_type}",
            "google_import_missing": "❌ Install the google-genai package: pip install google-genai",
            "openai_import_missing": "❌ Install the openai package: pip install openai",
            "claude_import_missing": "❌ Install the anthropic package: pip install anthropic",
            "google_generate_error": "❌ Error generating text with Gemini: {error}",
            "openai_generate_error": "❌ OpenAI error: {error}",
            "claude_generate_error": "❌ Claude error: {error}",
            "openrouter_generate_error": "❌ OpenRouter error: {error}",
            "local_generate_error": "❌ Local LLM error: {error}",
        },
        "process": {
            "starting": "Starting...",
            "running": "Processing...",
            "done": "Completed",
            "started": "Processing started.",
            "error": "Error",
        },
        "ai": {
            "default_template": (
                "You are a BI specialist. Below is information extracted from a Power BI model.\n\n"
                "Tables and Columns:\n{tables}\n\n"
                "Measures:\n{measures}\n\n"
                "Relationships:\n{relationships}\n\n"
                "Based on this data, generate a clear description of the dashboard purpose, including the insights it can provide and the main themes.\n"
                "In the purpose section, include the most relevant information identified from the tables and columns, measures, and relationships between the tables.\n"
                "There is no need to suggest specific visualizations or improvements; just describe what the user can expect to find in the dashboard.\n\n"
                "Additional user instructions (optional):\n{extra_instructions}\n"
            ),
            "custom_template_example": (
                "You are a senior Business Intelligence analyst specialized in Power BI.\n\n"
                "Tables and Columns (sample):\n{tables}\n\n"
                "Measures (sample):\n{measures}\n\n"
                "Relationships (sample):\n{relationships}\n\n"
                "Based ONLY on this information, generate a clear description of the model purpose in Portuguese and English,\n"
                "explaining what analyses can be performed without inventing tables or measures that are not listed here.\n\n"
                "Additional user instructions (optional):\n{extra_instructions}"
            ),
        },
        "doc": {
            "language_code": "en",
            "title": "Semantic Model Technical Documentation",
            "about_title": "About This Documentation",
            "about_intro": "This document provides a detailed view of the semantic model extracted from Power BI. The sections below explain each part of this document:",
            "overview_section_numbered": "1. Overview",
            "overview_section_description": "The Overview section provides general information about the semantic model, including its name and a brief description of its purpose. If configured correctly, an AI-generated description will also be included.",
            "diagram_section_numbered": "2. Diagram",
            "diagram_section_description": "The Diagram section presents a visual representation of the semantic model as a relational diagram. It highlights the connections between tables, including relationship cardinalities and directions. This is especially useful for understanding the logical structure of the model and the flow of data between tables.",
            "columns_section_numbered": "3. Columns",
            "columns_section_description": "In this section, each table in the model is presented with its name and, when available, its description. For each table, the associated columns are listed, including the column name, the column used for sorting (when applicable), display format, and details about data type, formatting, and whether the column is hidden.",
            "measures_section_numbered": "4. Measures",
            "measures_section_description": "The Measures section contains all DAX measures created in the model. Each measure includes its expression, format, and description when available.",
            "relationships_section_numbered": "5. Relationships",
            "relationships_section_description": "Lists all relationships between model tables, indicating which columns are related, the relationship cardinality, and whether the relationship is active.",
            "partitions_section_numbered": "6. Partitions",
            "partitions_section_description": "This section details how each table in the model was built, listing the table name, the language used (M or DAX), and the full expression used to create it. This information is essential to understand the data origin and the loading approach used in the model.",
            "parameters_section_numbered": "7. Parameters",
            "parameters_section_description": "Lists the model parameters, when they exist. Each parameter is accompanied by its DAX or M expression and its purpose.",
            "overview_title": "Overview",
            "semantic_model_label": "Semantic Model: {dataset}",
            "overview_summary": "This document describes the structure of the extracted semantic model, including tables, columns, relationships, partitions, measures, calculation groups, and parameters.",
            "ai_description_label": "Automatic model description (generated with AI):",
            "diagram_title": "Diagram",
            "table_description_label": "Table Description: ",
            "sections": {
                "Columns": "Columns",
                "Partitions": "Partitions",
                "Relationships": "Relationships",
                "Measures": "Measures",
                "Calculation Groups": "Calculation Groups",
                "Parameters": "Parameters",
            },
            "headers": {
                "Table": "Table",
                "Table Description": "Table Description",
                "Column": "Column",
                "Sorted By": "Sorted By",
                "Format": "Format",
                "Expression": "Expression",
                "Display Folder": "Display Folder",
                "Hidden": "Hidden",
                "Name": "Name",
                "Description": "Description",
                "Relationship": "Relationship",
                "isActive": "Is Active",
                "isBidirectional": "Bidirectional",
                "Type": "Type",
                "Query": "Query",
                "Group": "Group",
                "Item": "Item",
                "Ordinal": "Ordinal",
                "calculationGroup": "Calculation Group",
                "calculationItem": "Calculation Item",
                "ordinal": "Ordinal",
                "calculationGroupColumn": "Calculation Group Column",
                "ordinalColumn": "Ordinal Column",
            },
        },
    },
    "es": {
        "errors": {
            "invalid_folder": "Carpeta inválida o inaccesible.",
            "config_dax_missing": "No se encontró DAX Studio CLI. Verifique la carpeta 'daxstudio-portable' o ajuste la ruta en Configuración.",
            "config_pbi_missing": "No se encontró Power BI Desktop. Ajuste la ruta de PBIDesktop.exe en Configuración. Si instaló desde Microsoft Store, use \"Cómo encontrarlo\" o elija el archivo manualmente.",
            "config_ssas_invalid": "Ruta inválida para Microsoft.AnalysisServices.dll: {path}. Revise Configuración y apunte a la DLL correcta de DAX Studio.",
            "config_ssas_load_failed": "No se pudo cargar la DLL Microsoft.AnalysisServices desde '{path}': {error}",
            "process_already_running": "Ya hay un procesamiento en curso.",
            "invalid_process_folder": "Carpeta inválida.",
            "description_unavailable": "Descripción no disponible. Revise la configuración del proveedor de IA en Configuración.",
            "metadata_only": "Documentación generada solo con metadatos extraídos. La descripción por IA está desactivada.",
            "ai_generation_error": "Error al generar la descripción con IA: {error}",
            "api_key_missing_google": "❌ La API Key de Gemini no está configurada.",
            "api_key_missing_openai": "❌ La API Key de OpenAI no está configurada.",
            "api_key_missing_claude": "❌ La API Key de Anthropic no está configurada.",
            "api_key_missing_openrouter": "❌ La API Key de OpenRouter no está configurada.",
            "base_url_missing_local": "❌ La URL base del LLM local no está configurada (por ejemplo: http://localhost:11434/v1 para Ollama).",
            "model_id_missing_local": "❌ El model_id del LLM local no está configurado.",
            "csv_missing": "❌ No se encontraron los archivos CSV. No se generó la descripción.",
            "provider_unsupported": "❌ Proveedor no soportado: {provider_type}",
            "google_import_missing": "❌ Instale el paquete google-genai: pip install google-genai",
            "openai_import_missing": "❌ Instale el paquete openai: pip install openai",
            "claude_import_missing": "❌ Instale el paquete anthropic: pip install anthropic",
            "google_generate_error": "❌ Error al generar texto con Gemini: {error}",
            "openai_generate_error": "❌ Error de OpenAI: {error}",
            "claude_generate_error": "❌ Error de Claude: {error}",
            "openrouter_generate_error": "❌ Error de OpenRouter: {error}",
            "local_generate_error": "❌ Error del LLM local: {error}",
        },
        "process": {
            "starting": "Iniciando...",
            "running": "Procesando...",
            "done": "Completado",
            "started": "Procesamiento iniciado.",
            "error": "Error",
        },
        "ai": {
            "default_template": (
                "Eres un especialista en BI. A continuación se muestra información extraída de un modelo de Power BI.\n\n"
                "Tablas y Columnas:\n{tables}\n\n"
                "Medidas:\n{measures}\n\n"
                "Relaciones:\n{relationships}\n\n"
                "Con base en estos datos, genera una descripción clara del propósito del dashboard, con los insights que puede ofrecer y los temas principales.\n"
                "En la descripción del propósito, incluye la información más relevante identificada en las tablas y columnas, medidas y relaciones entre las tablas.\n"
                "No es necesario sugerir visualizaciones específicas ni mejoras; solo describe lo que el usuario puede esperar encontrar en el dashboard.\n\n"
                "Instrucciones adicionales del usuario (opcionales):\n{extra_instructions}\n"
            ),
            "custom_template_example": (
                "Eres un analista senior de Business Intelligence especializado en Power BI.\n\n"
                "Tablas y Columnas (muestra):\n{tables}\n\n"
                "Medidas (muestra):\n{measures}\n\n"
                "Relaciones (muestra):\n{relationships}\n\n"
                "Con base SOLO en esta información, genera una descripción clara del propósito del modelo en portugués e inglés,\n"
                "explicando qué tipos de análisis se pueden realizar, sin inventar tablas ni medidas que no aparezcan aquí.\n\n"
                "Instrucciones adicionales del usuario (opcionales):\n{extra_instructions}"
            ),
        },
        "doc": {
            "language_code": "es",
            "title": "Documentación Técnica del Modelo Semántico",
            "about_title": "Sobre Esta Documentación",
            "about_intro": "Este documento tiene como objetivo proporcionar una visión detallada del modelo semántico extraído de Power BI. A continuación se explica cada sección del documento:",
            "overview_section_numbered": "1. Resumen",
            "overview_section_description": "La sección Resumen proporciona información general sobre el modelo semántico, incluyendo su nombre y una breve descripción de su finalidad. Si está configurado correctamente, también se incluirá una descripción generada por IA.",
            "diagram_section_numbered": "2. Diagrama",
            "diagram_section_description": "La sección Diagrama presenta una visualización gráfica del modelo semántico en formato de diagrama relacional. Este diagrama destaca las conexiones entre las tablas, incluidas las cardinalidades y direcciones de las relaciones. Es especialmente útil para comprender la estructura lógica del modelo y el flujo de datos entre las tablas.",
            "columns_section_numbered": "3. Columnas",
            "columns_section_description": "En esta sección, cada tabla del modelo se presenta con su nombre y, cuando está disponible, su descripción. Para cada tabla, se enumeran las columnas asociadas, incluido el nombre de la columna, la columna utilizada para ordenar (cuando corresponda), el formato de visualización y la información sobre tipo de dato, formato y si la columna está oculta o no.",
            "measures_section_numbered": "4. Medidas",
            "measures_section_description": "La sección de Medidas contiene todas las medidas DAX creadas en el modelo. Cada medida incluye su expresión, formato y descripción, cuando está disponible.",
            "relationships_section_numbered": "5. Relaciones",
            "relationships_section_description": "Enumera todas las relaciones entre las tablas del modelo, indicando qué columnas están relacionadas, la cardinalidad de la relación y si está activa o no.",
            "partitions_section_numbered": "6. Particiones",
            "partitions_section_description": "Esta sección detalla cómo se construyó cada tabla del modelo, indicando el nombre de la tabla, el lenguaje utilizado (M o DAX) y la expresión completa usada para crearla. Esta información es esencial para comprender el origen de los datos y el método de carga adoptado en el modelo.",
            "parameters_section_numbered": "7. Parámetros",
            "parameters_section_description": "Enumera los parámetros del modelo, si existen. Cada parámetro está acompañado por su expresión DAX o M y su finalidad.",
            "overview_title": "Resumen",
            "semantic_model_label": "Modelo Semántico: {dataset}",
            "overview_summary": "Este documento describe la estructura del modelo semántico extraído, incluidas tablas, columnas, relaciones, particiones, medidas, grupos de cálculo y parámetros.",
            "ai_description_label": "Descripción automática del modelo (generada con IA):",
            "diagram_title": "Diagrama",
            "table_description_label": "Descripción de la Tabla: ",
            "sections": {
                "Columns": "Columnas",
                "Partitions": "Particiones",
                "Relationships": "Relaciones",
                "Measures": "Medidas",
                "Calculation Groups": "Grupos de Cálculo",
                "Parameters": "Parámetros",
            },
            "headers": {
                "Table": "Tabla",
                "Table Description": "Descripción de la Tabla",
                "Column": "Columna",
                "Sorted By": "Ordenado Por",
                "Format": "Formato",
                "Expression": "Expresión",
                "Display Folder": "Carpeta de Visualización",
                "Hidden": "Oculta",
                "Name": "Nombre",
                "Description": "Descripción",
                "Relationship": "Relación",
                "isActive": "Está Activa",
                "isBidirectional": "Bidireccional",
                "Type": "Tipo",
                "Query": "Consulta",
                "Group": "Grupo",
                "Item": "Elemento",
                "Ordinal": "Orden",
                "calculationGroup": "Grupo de Cálculo",
                "calculationItem": "Elemento de Cálculo",
                "ordinal": "Orden",
                "calculationGroupColumn": "Columna del Grupo",
                "ordinalColumn": "Columna de Orden",
            },
        },
    },
}


def get_language_bundle(language: str | None = None) -> Dict[str, Any]:
    lang = normalize_language(language)
    return deepcopy(TRANSLATIONS.get(lang, TRANSLATIONS[DEFAULT_LANGUAGE]))


def get_doc_translations(language: str | None = None) -> Dict[str, Any]:
    return get_language_bundle(language)["doc"]


def get_error_message(key: str, language: str | None = None, **kwargs: Any) -> str:
    bundle = get_language_bundle(language)
    template = bundle["errors"].get(key) or TRANSLATIONS[DEFAULT_LANGUAGE]["errors"].get(key, key)
    return template.format(**kwargs)


def get_process_message(key: str, language: str | None = None, **kwargs: Any) -> str:
    bundle = get_language_bundle(language)
    template = bundle["process"].get(key) or TRANSLATIONS[DEFAULT_LANGUAGE]["process"].get(key, key)
    return template.format(**kwargs)


def get_ai_template(language: str | None = None) -> str:
    return get_language_bundle(language)["ai"]["default_template"]


def get_custom_template_example(language: str | None = None) -> str:
    return get_language_bundle(language)["ai"]["custom_template_example"]
