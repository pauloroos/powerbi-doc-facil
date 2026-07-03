"""
Localization helpers for the desktop app and generated documentation.
"""
from __future__ import annotations

import locale
import os
import sys
from copy import deepcopy
from typing import Any, Dict, Iterable, List, Sequence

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


def normalize_detected_locale(tag: str | None) -> str:
    """
    Maps OS/browser locale identifiers to pt-BR, en ou es.
    Strings não reconhecidas caem em ``en`` (não pt-BR) para alinhar à detecção do sistema.
    """
    if not tag or not str(tag).strip():
        return "en"
    normalized = str(tag).strip().replace("_", "-")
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
    if lowered in aliases:
        return aliases[lowered]
    base = lowered.split("-")[0] if "-" in lowered else lowered
    if base == "pt" or lowered.startswith("pt"):
        return "pt-BR"
    if base == "en" or lowered.startswith("en"):
        return "en"
    if base == "es" or lowered.startswith("es"):
        return "es"
    return "en"


def _windows_user_default_locale_name() -> str | None:
    if sys.platform != "win32":
        return None
    try:
        import ctypes

        buf = ctypes.create_unicode_buffer(85)
        if ctypes.windll.kernel32.GetUserDefaultLocaleName(buf, len(buf)) > 0:
            s = (buf.value or "").strip("\x00").strip()
            return s or None
    except Exception:
        pass
    return None


def _iter_os_locale_string_candidates() -> Iterable[str]:
    w = _windows_user_default_locale_name()
    if w:
        yield w
    seen = False
    for env in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        v = os.environ.get(env)
        if not v or not str(v).strip():
            continue
        piece = str(v).split(":")[0].split(".")[0].strip()
        if piece:
            yield piece
            seen = True
            break
    if not seen:
        try:
            pair = locale.getdefaultlocale()
            if pair and pair[0]:
                yield pair[0]
        except Exception:
            pass


def detect_system_language() -> str:
    """Idioma do ambiente atual mapeado para um valor suportado (fallback ``en``)."""
    for raw in _iter_os_locale_string_candidates():
        if raw:
            return normalize_detected_locale(raw)
    return "en"


def normalize_documentation_languages_list(langs: Sequence[str | None]) -> List[str]:
    """Normaliza, remove duplicatas e preserva ordem."""
    seen: set[str] = set()
    out: List[str] = []
    for item in langs:
        if item is None or not str(item).strip():
            continue
        norm = normalize_language(str(item))
        if norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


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
            "no_project_sources": "Nenhum arquivo .pbix ou projeto Power BI (.pbip) foi encontrado na pasta selecionada.",
            "description_unavailable": "Descrição não disponível. Verifique a configuração do provedor de IA em Configurações.",
            "metadata_only": "Documentação apenas com metadados extraídos. Descrição por IA desativada.",
            "ai_generation_error": "Erro ao gerar descrição com IA: {error}",
            "api_key_missing_google": "[ERRO] API Key do Gemini não configurada.",
            "api_key_missing_openai": "[ERRO] API Key da OpenAI não configurada.",
            "api_key_missing_claude": "[ERRO] API Key da Anthropic não configurada.",
            "api_key_missing_openrouter": "[ERRO] API Key do OpenRouter não configurada.",
            "api_key_missing_nvidia": "[ERRO] API Key da NVIDIA não configurada.",
            "base_url_missing_local": "[ERRO] URL base do LLM local não configurada (ex.: http://localhost:11434/v1 para Ollama).",
            "model_id_missing_local": "[ERRO] model_id do LLM local não configurado.",
            "csv_missing": "[ERRO] Arquivos CSV não encontrados. Descrição não gerada.",
            "provider_unsupported": "[ERRO] Provedor não suportado: {provider_type}",
            "google_import_missing": "[ERRO] Instale o pacote google-genai: pip install google-genai",
            "openai_import_missing": "[ERRO] Instale o pacote openai: pip install openai",
            "claude_import_missing": "[ERRO] Instale o pacote anthropic: pip install anthropic",
            "google_generate_error": "[ERRO] Erro ao gerar texto com Gemini: {error}",
            "openai_generate_error": "[ERRO] Erro OpenAI: {error}",
            "claude_generate_error": "[ERRO] Erro Claude: {error}",
            "openrouter_generate_error": "[ERRO] Erro OpenRouter: {error}",
            "nvidia_generate_error": "[ERRO] Erro NVIDIA: {error}",
            "local_generate_error": "[ERRO] Erro LLM local: {error}",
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
                "Você é um especialista em Business Intelligence. Abaixo estão informações extraídas de um modelo Power BI.\n\n"
                "Tabelas e Colunas:\n{tables}\n\n"
                "Medidas:\n{measures}\n\n"
                "Relacionamentos:\n{relationships}\n\n"
                "Origens / Partições:\n{sources}\n\n"
                "Parâmetros:\n{parameters}\n\n"
                "REGRAS OBRIGATÓRIAS DE FORMATAÇÃO (siga à risca, sem exceção):\n"
                "- Responda em português do Brasil.\n"
                "- Use APENAS markdown simples: cabeçalhos com '## Título', listas com '* item', ênfase com '**negrito**'.\n"
                "- NÃO use cabeçalhos de nível 1 ('# '), tabelas markdown, blocos de código, HTML, emojis ou notas de rodapé.\n"
                "- Estruture a resposta NESTA ORDEM EXATA, sempre com os 5 cabeçalhos abaixo, mesmo que alguma seção seja curta.\n"
                "- Não acrescente, remova nem renomeie cabeçalhos. Não escreva texto antes do primeiro cabeçalho.\n"
                "- Baseie-se SOMENTE nas informações fornecidas; não invente tabelas, medidas ou relacionamentos que não apareçam acima.\n\n"
                "ESQUELETO OBRIGATÓRIO DA RESPOSTA:\n\n"
                "## Propósito do dashboard\n"
                "Explique de forma objetiva qual é a finalidade do modelo/dashboard, qual área de negócio ele atende e que tipo de decisão ele apoia. 1 a 2 parágrafos.\n\n"
                "## Temas principais no dashboard\n"
                "Liste os principais temas/assuntos cobertos pelo modelo (ex.: vendas, financeiro, operações, RH). Pode usar bullets com '* tema — breve descrição'.\n\n"
                "## Insights obtidos\n"
                "Descreva quais perguntas de negócio podem ser respondidas e quais insights o usuário pode esperar extrair. Pode usar bullets curtos.\n\n"
                "## Estrutura de Dados\n"
                "Resuma a estrutura técnica: tabelas-fato e dimensões mais relevantes, principais medidas DAX e os relacionamentos centrais que sustentam as análises. Mantenha em parágrafos.\n\n"
                "## Conclusão / Resumo\n"
                "Fechamento curto (1 parágrafo) reforçando o valor analítico do modelo e para quem ele é mais útil.\n\n"
                "Instruções adicionais do usuário (opcionais):\n{extra_instructions}\n"
            ),
            "custom_template_example": (
                "Você é um analista sênior de Business Intelligence especializado em Power BI.\n\n"
                "Tabelas e Colunas (amostra):\n{tables}\n\n"
                "Medidas (amostra):\n{measures}\n\n"
                "Relacionamentos (amostra):\n{relationships}\n\n"
                "Origens / Partições (amostra):\n{sources}\n\n"
                "Parâmetros (amostra):\n{parameters}\n\n"
                "REGRAS OBRIGATÓRIAS:\n"
                "- Responda em português do Brasil.\n"
                "- Use SOMENTE markdown simples: '## Título', '* item', '**negrito**'. Sem '# ', sem tabelas, sem código, sem emojis.\n"
                "- Use EXATAMENTE os 5 cabeçalhos abaixo, nesta ordem, sem texto antes do primeiro cabeçalho.\n"
                "- Baseie-se SOMENTE nos dados fornecidos; não invente tabelas, medidas ou relacionamentos.\n\n"
                "## Propósito do dashboard\n"
                "<finalidade do modelo, em 1-2 parágrafos>\n\n"
                "## Temas principais no dashboard\n"
                "<bullets ou parágrafo curto com os temas>\n\n"
                "## Insights obtidos\n"
                "<perguntas de negócio respondidas e insights esperados>\n\n"
                "## Estrutura de Dados\n"
                "<tabelas-fato, dimensões, medidas-chave e relacionamentos centrais>\n\n"
                "## Conclusão / Resumo\n"
                "<fechamento curto reforçando o valor analítico>\n\n"
                "Instruções adicionais do usuário (opcionais):\n{extra_instructions}"
            ),
        },
        "doc": {
            "language_code": "pt-BR",
            "title": "Documentação Técnica do Modelo Semântico",
            "title_full": "Documentação Técnica Power BI",
            "title_report_only": "Documentação Técnica do Relatório Power BI",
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
            "report_overview_section_numbered": "8. Visão geral do relatório",
            "report_overview_section_description": "Resume o relatório PBIR: nome, tema, tipo de conexão com o modelo e contagens de páginas, visuais e bookmarks.",
            "report_pages_section_numbered": "9. Páginas",
            "report_pages_section_description": "Lista as páginas do relatório com ordem, nome de exibição, filtros resumidos e quantidade de visuais.",
            "report_visuals_section_numbered": "10. Visuais",
            "report_visuals_section_description": "Inventário técnico dos visuais por página: tipo, posição, título e campos/medidas vinculados.",
            "report_bookmarks_section_numbered": "11. Bookmarks",
            "report_bookmarks_section_description": "Lista bookmarks configurados no relatório, quando existirem.",
            "report_overview_title": "Relatório",
            "report_overview_body": "Relatório {name}: {pages} página(s), {visuals} visual(is), {bookmarks} bookmark(s). Conexão: {connection}. Tema: {theme}.",
            "report_pages_title": "Páginas do relatório",
            "report_visuals_title": "Visuais do relatório",
            "report_bookmarks_title": "Bookmarks",
            "report_remote_model_note": "Este projeto não possui modelo semântico local (live connection ou relatório isolado). A documentação abaixo cobre somente a camada de relatório.",
            "overview_title": "Overview",
            "semantic_model_label": "Modelo Semântico: {dataset}",
            "overview_summary": "Este documento descreve a estrutura do modelo semântico extraído, incluindo tabelas, colunas, relacionamentos, partições, medidas, grupos de cálculo e parâmetros.",
            "ai_description_label": "Descrição automática do modelo (gerada com IA):",
            "diagram_title": "Diagrama",
            "cover_subtitle": "Power BI · Modelo semântico",
            "cover_subtitle_full": "Power BI · Modelo semântico e relatório",
            "cover_subtitle_report": "Power BI · Relatório",
            "cover_generated_on": "Gerado em {date}",
            "footer_generated": "Documento gerado em: {datetime}",
            "footer_page_label": "Página ",
            "toc_title": "Sumário",
            "toc_update_hint": "Dica: no Microsoft Word, atualize os campos (clique direito no sumário ou tecla F9) para preencher o índice e a numeração.",
            "figure_diagram_caption": "Figura 1 — Diagrama do modelo relacional",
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
            "report_headers": {
                "order": "Ordem",
                "displayName": "Nome",
                "visualCount": "Visuais",
                "filters": "Filtros",
                "page": "Página",
                "visual": "Visual",
                "visualType": "Tipo",
                "title": "Título",
                "bindings": "Campos vinculados",
                "width": "Largura",
                "height": "Altura",
                "name": "Identificador",
                "group": "Grupo",
                "state": "Estado",
            },
            "html_search_placeholder": "Buscar medidas, colunas, visuais…",
            "html_nav_overview": "Overview",
            "html_nav_diagram": "Diagrama",
            "html_theme_toggle": "Alternar tema claro/escuro",
            "html_generated_footer": "Relatório HTML gerado em: {datetime}",
            "html_sidebar_toggle": "Alternar menu de navegação",
            "html_sidebar_collapse": "Recolher menu",
            "html_sidebar_expand": "Expandir menu",
            "html_logo_alt": "Logo da organização",
            "html_diagram_fullscreen": "Ver diagrama em tela cheia",
            "html_diagram_close": "Fechar visualização",
            "html_section_anchor": "Link para esta seção",
            "html_about_summary": "Sobre esta documentação",
            "html_nav_label": "Conteúdo",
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
            "no_project_sources": "No .pbix files or Power BI projects (.pbip) were found in the selected folder.",
            "description_unavailable": "Description unavailable. Check the AI provider configuration in Settings.",
            "metadata_only": "Documentation generated with extracted metadata only. AI description disabled.",
            "ai_generation_error": "Error generating AI description: {error}",
            "api_key_missing_google": "[ERRO] Gemini API key is not configured.",
            "api_key_missing_openai": "[ERRO] OpenAI API key is not configured.",
            "api_key_missing_claude": "[ERRO] Anthropic API key is not configured.",
            "api_key_missing_openrouter": "[ERRO] OpenRouter API key is not configured.",
            "api_key_missing_nvidia": "[ERRO] NVIDIA API key is not configured.",
            "base_url_missing_local": "[ERRO] Local LLM base URL is not configured (for example: http://localhost:11434/v1 for Ollama).",
            "model_id_missing_local": "[ERRO] Local LLM model_id is not configured.",
            "csv_missing": "[ERRO] CSV files were not found. Description was not generated.",
            "provider_unsupported": "[ERRO] Unsupported provider: {provider_type}",
            "google_import_missing": "[ERRO] Install the google-genai package: pip install google-genai",
            "openai_import_missing": "[ERRO] Install the openai package: pip install openai",
            "claude_import_missing": "[ERRO] Install the anthropic package: pip install anthropic",
            "google_generate_error": "[ERRO] Error generating text with Gemini: {error}",
            "openai_generate_error": "[ERRO] OpenAI error: {error}",
            "claude_generate_error": "[ERRO] Claude error: {error}",
            "openrouter_generate_error": "[ERRO] OpenRouter error: {error}",
            "nvidia_generate_error": "[ERRO] NVIDIA error: {error}",
            "local_generate_error": "[ERRO] Local LLM error: {error}",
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
                "You are a Business Intelligence specialist. Below is information extracted from a Power BI model.\n\n"
                "Tables and Columns:\n{tables}\n\n"
                "Measures:\n{measures}\n\n"
                "Relationships:\n{relationships}\n\n"
                "Sources / Partitions:\n{sources}\n\n"
                "Parameters:\n{parameters}\n\n"
                "MANDATORY FORMATTING RULES (follow strictly, no exceptions):\n"
                "- Reply in English.\n"
                "- Use ONLY simple markdown: headings as '## Title', lists as '* item', emphasis as '**bold**'.\n"
                "- DO NOT use level-1 headings ('# '), markdown tables, code blocks, HTML, emojis or footnotes.\n"
                "- Structure the response in THIS EXACT ORDER, always with the 5 headings below, even if a section is short.\n"
                "- Do not add, remove or rename headings. Do not write any text before the first heading.\n"
                "- Base your answer ONLY on the information provided; do not invent tables, measures or relationships.\n\n"
                "MANDATORY RESPONSE SKELETON:\n\n"
                "## Dashboard purpose\n"
                "Explain the model/dashboard purpose, the business area it serves and what kind of decisions it supports. 1 to 2 paragraphs.\n\n"
                "## Main themes\n"
                "List the main themes/subjects covered (e.g. sales, finance, operations, HR). Bullets allowed: '* theme — short description'.\n\n"
                "## Insights obtained\n"
                "Describe which business questions can be answered and which insights the user can expect. Short bullets allowed.\n\n"
                "## Data structure\n"
                "Summarize the technical structure: most relevant fact and dimension tables, key DAX measures and the central relationships. Use paragraphs.\n\n"
                "## Conclusion / Summary\n"
                "Short closing (1 paragraph) reinforcing the analytical value of the model and who benefits the most from it.\n\n"
                "Additional user instructions (optional):\n{extra_instructions}\n"
            ),
            "custom_template_example": (
                "You are a senior Business Intelligence analyst specialized in Power BI.\n\n"
                "Tables and Columns (sample):\n{tables}\n\n"
                "Measures (sample):\n{measures}\n\n"
                "Relationships (sample):\n{relationships}\n\n"
                "Sources / Partitions (sample):\n{sources}\n\n"
                "Parameters (sample):\n{parameters}\n\n"
                "MANDATORY RULES:\n"
                "- Reply in English.\n"
                "- Use ONLY simple markdown: '## Title', '* item', '**bold**'. No '# ', no tables, no code blocks, no emojis.\n"
                "- Use EXACTLY the 5 headings below, in this order, with no text before the first heading.\n"
                "- Base your answer ONLY on the data provided; do not invent tables, measures or relationships.\n\n"
                "## Dashboard purpose\n"
                "<model purpose, in 1-2 paragraphs>\n\n"
                "## Main themes\n"
                "<bullets or short paragraph listing the themes>\n\n"
                "## Insights obtained\n"
                "<business questions answered and expected insights>\n\n"
                "## Data structure\n"
                "<fact tables, dimensions, key measures and central relationships>\n\n"
                "## Conclusion / Summary\n"
                "<short closing reinforcing the analytical value>\n\n"
                "Additional user instructions (optional):\n{extra_instructions}"
            ),
        },
        "doc": {
            "language_code": "en",
            "title": "Semantic Model Technical Documentation",
            "title_full": "Power BI Technical Documentation",
            "title_report_only": "Power BI Report Technical Documentation",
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
            "report_overview_section_numbered": "8. Report overview",
            "report_overview_section_description": "Summarizes the PBIR report: name, theme, model connection type, and counts of pages, visuals, and bookmarks.",
            "report_pages_section_numbered": "9. Pages",
            "report_pages_section_description": "Lists report pages with order, display name, summarized filters, and visual count.",
            "report_visuals_section_numbered": "10. Visuals",
            "report_visuals_section_description": "Technical inventory of visuals by page: type, position, title, and bound fields/measures.",
            "report_bookmarks_section_numbered": "11. Bookmarks",
            "report_bookmarks_section_description": "Lists configured report bookmarks, when available.",
            "report_overview_title": "Report",
            "report_overview_body": "Report {name}: {pages} page(s), {visuals} visual(s), {bookmarks} bookmark(s). Connection: {connection}. Theme: {theme}.",
            "report_pages_title": "Report pages",
            "report_visuals_title": "Report visuals",
            "report_bookmarks_title": "Bookmarks",
            "report_remote_model_note": "This project has no local semantic model (live connection or report-only). The documentation below covers the report layer only.",
            "overview_title": "Overview",
            "semantic_model_label": "Semantic Model: {dataset}",
            "overview_summary": "This document describes the structure of the extracted semantic model, including tables, columns, relationships, partitions, measures, calculation groups, and parameters.",
            "ai_description_label": "Automatic model description (generated with AI):",
            "diagram_title": "Diagram",
            "cover_subtitle": "Power BI · Semantic model",
            "cover_subtitle_full": "Power BI · Semantic model and report",
            "cover_subtitle_report": "Power BI · Report",
            "cover_generated_on": "Generated on {date}",
            "footer_generated": "Document generated on: {datetime}",
            "footer_page_label": "Page ",
            "toc_title": "Contents",
            "toc_update_hint": "Tip: In Microsoft Word, update fields (right-click the table of contents or press F9) to refresh the TOC and page numbers.",
            "figure_diagram_caption": "Figure 1 — Relational model diagram",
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
            "report_headers": {
                "order": "Order",
                "displayName": "Name",
                "visualCount": "Visuals",
                "filters": "Filters",
                "page": "Page",
                "visual": "Visual",
                "visualType": "Type",
                "title": "Title",
                "bindings": "Bound fields",
                "width": "Width",
                "height": "Height",
                "name": "Identifier",
                "group": "Group",
                "state": "State",
            },
            "html_search_placeholder": "Search measures, columns, visuals…",
            "html_nav_overview": "Overview",
            "html_nav_diagram": "Diagram",
            "html_theme_toggle": "Toggle light/dark theme",
            "html_generated_footer": "HTML report generated on: {datetime}",
            "html_sidebar_toggle": "Toggle navigation menu",
            "html_sidebar_collapse": "Collapse menu",
            "html_sidebar_expand": "Expand menu",
            "html_logo_alt": "Organization logo",
            "html_diagram_fullscreen": "View diagram fullscreen",
            "html_diagram_close": "Close viewer",
            "html_section_anchor": "Link to this section",
            "html_about_summary": "About this documentation",
            "html_nav_label": "Contents",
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
            "no_project_sources": "No se encontraron archivos .pbix ni proyectos Power BI (.pbip) en la carpeta seleccionada.",
            "description_unavailable": "Descripción no disponible. Revise la configuración del proveedor de IA en Configuración.",
            "metadata_only": "Documentación generada solo con metadatos extraídos. La descripción por IA está desactivada.",
            "ai_generation_error": "Error al generar la descripción con IA: {error}",
            "api_key_missing_google": "[ERRO] La API Key de Gemini no está configurada.",
            "api_key_missing_openai": "[ERRO] La API Key de OpenAI no está configurada.",
            "api_key_missing_claude": "[ERRO] La API Key de Anthropic no está configurada.",
            "api_key_missing_openrouter": "[ERRO] La API Key de OpenRouter no está configurada.",
            "api_key_missing_nvidia": "[ERRO] La API Key de NVIDIA no está configurada.",
            "base_url_missing_local": "[ERRO] La URL base del LLM local no está configurada (por ejemplo: http://localhost:11434/v1 para Ollama).",
            "model_id_missing_local": "[ERRO] El model_id del LLM local no está configurado.",
            "csv_missing": "[ERRO] No se encontraron los archivos CSV. No se generó la descripción.",
            "provider_unsupported": "[ERRO] Proveedor no soportado: {provider_type}",
            "google_import_missing": "[ERRO] Instale el paquete google-genai: pip install google-genai",
            "openai_import_missing": "[ERRO] Instale el paquete openai: pip install openai",
            "claude_import_missing": "[ERRO] Instale el paquete anthropic: pip install anthropic",
            "google_generate_error": "[ERRO] Error al generar texto con Gemini: {error}",
            "openai_generate_error": "[ERRO] Error de OpenAI: {error}",
            "claude_generate_error": "[ERRO] Error de Claude: {error}",
            "openrouter_generate_error": "[ERRO] Error de OpenRouter: {error}",
            "nvidia_generate_error": "[ERRO] Error de NVIDIA: {error}",
            "local_generate_error": "[ERRO] Error del LLM local: {error}",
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
                "Eres un especialista en Business Intelligence. A continuación se muestra información extraída de un modelo de Power BI.\n\n"
                "Tablas y Columnas:\n{tables}\n\n"
                "Medidas:\n{measures}\n\n"
                "Relaciones:\n{relationships}\n\n"
                "Orígenes / Particiones:\n{sources}\n\n"
                "Parámetros:\n{parameters}\n\n"
                "REGLAS OBLIGATORIAS DE FORMATO (síguelas estrictamente, sin excepción):\n"
                "- Responde en español.\n"
                "- Usa SOLO markdown simple: títulos como '## Título', listas como '* item', énfasis como '**negrita**'.\n"
                "- NO uses títulos de nivel 1 ('# '), tablas markdown, bloques de código, HTML, emojis ni notas al pie.\n"
                "- Estructura la respuesta EN ESTE ORDEN EXACTO, siempre con los 5 títulos a continuación, aunque alguna sección sea breve.\n"
                "- No agregues, elimines ni renombres títulos. No escribas texto antes del primer título.\n"
                "- Básate SOLO en la información provista; no inventes tablas, medidas ni relaciones que no aparezcan arriba.\n\n"
                "ESQUEMA OBLIGATORIO DE LA RESPUESTA:\n\n"
                "## Propósito del dashboard\n"
                "Explica de forma objetiva la finalidad del modelo/dashboard, qué área de negocio atiende y qué decisiones apoya. 1 a 2 párrafos.\n\n"
                "## Temas principales\n"
                "Lista los principales temas cubiertos (p. ej. ventas, financiero, operaciones, RR. HH.). Puedes usar bullets: '* tema — descripción breve'.\n\n"
                "## Insights obtenidos\n"
                "Describe qué preguntas de negocio se pueden responder y qué insights puede esperar el usuario. Bullets cortos permitidos.\n\n"
                "## Estructura de datos\n"
                "Resume la estructura técnica: tablas de hechos y dimensiones más relevantes, medidas DAX clave y las relaciones centrales. Usa párrafos.\n\n"
                "## Conclusión / Resumen\n"
                "Cierre breve (1 párrafo) reforzando el valor analítico del modelo y para quién es más útil.\n\n"
                "Instrucciones adicionales del usuario (opcionales):\n{extra_instructions}\n"
            ),
            "custom_template_example": (
                "Eres un analista senior de Business Intelligence especializado en Power BI.\n\n"
                "Tablas y Columnas (muestra):\n{tables}\n\n"
                "Medidas (muestra):\n{measures}\n\n"
                "Relaciones (muestra):\n{relationships}\n\n"
                "Orígenes / Particiones (muestra):\n{sources}\n\n"
                "Parámetros (muestra):\n{parameters}\n\n"
                "REGLAS OBLIGATORIAS:\n"
                "- Responde en español.\n"
                "- Usa SOLO markdown simple: '## Título', '* item', '**negrita**'. Sin '# ', sin tablas, sin código, sin emojis.\n"
                "- Usa EXACTAMENTE los 5 títulos a continuación, en este orden, sin texto antes del primer título.\n"
                "- Básate SOLO en los datos provistos; no inventes tablas, medidas ni relaciones.\n\n"
                "## Propósito del dashboard\n"
                "<finalidad del modelo, en 1-2 párrafos>\n\n"
                "## Temas principales\n"
                "<bullets o párrafo corto con los temas>\n\n"
                "## Insights obtenidos\n"
                "<preguntas de negocio respondidas e insights esperados>\n\n"
                "## Estructura de datos\n"
                "<tablas de hechos, dimensiones, medidas clave y relaciones centrales>\n\n"
                "## Conclusión / Resumen\n"
                "<cierre breve reforzando el valor analítico>\n\n"
                "Instrucciones adicionales del usuario (opcionales):\n{extra_instructions}"
            ),
        },
        "doc": {
            "language_code": "es",
            "title": "Documentación Técnica del Modelo Semántico",
            "title_full": "Documentación Técnica Power BI",
            "title_report_only": "Documentación Técnica del Informe Power BI",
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
            "report_overview_section_numbered": "8. Visión general del informe",
            "report_overview_section_description": "Resume el informe PBIR: nombre, tema, tipo de conexión con el modelo y recuentos de páginas, visuales y bookmarks.",
            "report_pages_section_numbered": "9. Páginas",
            "report_pages_section_description": "Enumera las páginas del informe con orden, nombre de visualización, filtros resumidos y cantidad de visuales.",
            "report_visuals_section_numbered": "10. Visuales",
            "report_visuals_section_description": "Inventario técnico de visuales por página: tipo, posición, título y campos/medidas vinculados.",
            "report_bookmarks_section_numbered": "11. Bookmarks",
            "report_bookmarks_section_description": "Enumera los bookmarks configurados en el informe, cuando existan.",
            "report_overview_title": "Informe",
            "report_overview_body": "Informe {name}: {pages} página(s), {visuals} visual(es), {bookmarks} bookmark(s). Conexión: {connection}. Tema: {theme}.",
            "report_pages_title": "Páginas del informe",
            "report_visuals_title": "Visuales del informe",
            "report_bookmarks_title": "Bookmarks",
            "report_remote_model_note": "Este proyecto no tiene modelo semántico local (live connection o informe aislado). La documentación siguiente cubre solo la capa de informe.",
            "overview_title": "Resumen",
            "semantic_model_label": "Modelo Semántico: {dataset}",
            "overview_summary": "Este documento describe la estructura del modelo semántico extraído, incluidas tablas, columnas, relaciones, particiones, medidas, grupos de cálculo y parámetros.",
            "ai_description_label": "Descripción automática del modelo (generada con IA):",
            "diagram_title": "Diagrama",
            "cover_subtitle": "Power BI · Modelo semántico",
            "cover_subtitle_full": "Power BI · Modelo semántico e informe",
            "cover_subtitle_report": "Power BI · Informe",
            "cover_generated_on": "Generado el {date}",
            "footer_generated": "Documento generado el: {datetime}",
            "footer_page_label": "Página ",
            "toc_title": "Índice",
            "toc_update_hint": "Consejo: en Microsoft Word, actualice los campos (clic derecho en el índice o F9) para ver el índice y la numeración.",
            "figure_diagram_caption": "Figura 1 — Diagrama del modelo relacional",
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
            "report_headers": {
                "order": "Orden",
                "displayName": "Nombre",
                "visualCount": "Visuales",
                "filters": "Filtros",
                "page": "Página",
                "visual": "Visual",
                "visualType": "Tipo",
                "title": "Título",
                "bindings": "Campos vinculados",
                "width": "Ancho",
                "height": "Alto",
                "name": "Identificador",
                "group": "Grupo",
                "state": "Estado",
            },
            "html_search_placeholder": "Buscar medidas, columnas, visuales…",
            "html_nav_overview": "Resumen",
            "html_nav_diagram": "Diagrama",
            "html_theme_toggle": "Alternar tema claro/oscuro",
            "html_generated_footer": "Informe HTML generado el: {datetime}",
            "html_sidebar_toggle": "Alternar menú de navegación",
            "html_sidebar_collapse": "Contraer menú",
            "html_sidebar_expand": "Expandir menú",
            "html_logo_alt": "Logo de la organización",
            "html_diagram_fullscreen": "Ver diagrama en pantalla completa",
            "html_diagram_close": "Cerrar visualización",
            "html_section_anchor": "Enlace a esta sección",
            "html_about_summary": "Sobre esta documentación",
            "html_nav_label": "Contenido",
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
