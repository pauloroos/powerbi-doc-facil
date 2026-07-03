import shutil
import os
import sys
import requests
import json
import tempfile
from PIL import Image
import subprocess
import time
import psutil
import pandas as pd
from docx.shared import Inches  # Import necessário para ajustar o tamanho da imagem
from docx.shared import Pt, Cm
from datetime import datetime
from pathlib import Path
import re
from docx.enum.section import WD_SECTION_START
from docx.enum.text import WD_LINE_SPACING, WD_PARAGRAPH_ALIGNMENT

from core.helpers import *
from core.ai_description import gerar_descricao_ia
from core.diagram_generator import *
from core.extraction_engines import (
    EXTRACTION_ENGINE_AUTO,
    EXTRACTION_ENGINE_PBIP,
    EXTRACTION_ENGINE_PBIXRAY,
    PbipExtractionEngine,
    PbixrayExtractionEngine,
    normalize_extraction_engine,
)
from core.pbip_discovery import NoProjectSourcesError, ProjectSource, discover_project_sources_or_raise
from core.docx_generator import create_project_documentation, has_report_artifacts, has_semantic_artifacts
from core.dax_measure_graph import save_measure_graph
from core.localization import (
    get_doc_translations,
    get_error_message,
    normalize_documentation_languages_list,
    normalize_language,
)
from core.docx_theme import (
    COLOR_HEADING,
    COLOR_TEXT,
    HEADER_LOGO_MAX_HEIGHT,
    PT_COVER_MODEL,
    PT_COVER_TITLE,
    TABLE_WIDTH_FRAC,
    add_cover_accent_paragraph,
    apply_table_style,
    configure_cover_page_without_header,
    link_section_header_to_previous,
    open_documentation_document,
    scale_col_widths,
    section_content_height_cm,
    section_content_width_cm,
    set_section_landscape,
    set_section_margins,
    setup_footer_datetime_and_page,
)


def _safe_output_name(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*]+', "_", name).strip(" .")
    return cleaned or "PBIX"


def _ai_text_failed(text: str) -> bool:
    """Detecta se a string retornada por um provedor de IA representa falha.

    Provedores em `core.ai_providers` retornam mensagens prefixadas com ``[ERRO]``
    (ASCII) quando ocorre erro ou configuração ausente, sem levantar exceção.
    Mantemos detecção do prefixo emoji legado por compatibilidade. String vazia
    conta como falha para acionar o fallback.
    """
    if not text:
        return True
    stripped = text.lstrip()
    if not stripped:
        return True
    if stripped.startswith("[ERRO]"):
        return True
    if stripped[0] == "\u274C":
        return True
    return stripped[0] == "?"


def _build_output_plan(pasta_pbix, pbix_files_names, default_output_dir="", timestamp=None):
    timestamp = timestamp or datetime.now().strftime("%Y%m%d_%H%M%S")
    if not default_output_dir:
        resultado_dir = os.path.join(pasta_pbix, "Resultado")
        return {
            "root_result_path": resultado_dir,
            "datasets": {name: resultado_dir for name in pbix_files_names},
            "dataset_result_paths": {name: resultado_dir for name in pbix_files_names},
        }

    root = normalize_path(default_output_dir)
    return {
        "root_result_path": root,
        "datasets": {
            name: os.path.join(root, f"{_safe_output_name(name)}_{timestamp}")
            for name in pbix_files_names
        },
        "dataset_result_paths": {
            name: os.path.join(root, f"{_safe_output_name(name)}_{timestamp}")
            for name in pbix_files_names
        },
    }


# Função para processar arquivos PBIX e projetos PBIP
def processar_projetos(pasta_pbix, use_ai=True, provider_config_id=None, extra_prompt=None, language="pt-BR", documentation_languages=None, extraction_engine=None, ai_context_mode="sample"):
    # Normaliza o caminho (evita barras mistas em pastas OneDrive/Windows)
    pasta_pbix = normalize_path(pasta_pbix)
    if documentation_languages is None:
        documentation_languages = [normalize_language(language)]
    else:
        documentation_languages = normalize_documentation_languages_list(documentation_languages)
    if not documentation_languages:
        documentation_languages = [normalize_language(language)]
    fallback_lang = documentation_languages[0]
    # Path Power BI Files
    pbix_folder = pasta_pbix
    
    # Carregar arquivo config e Atribuindo às variáveis
    ensure_embedded_dependency_paths()
    config = carregar_config()
    selected_engine = normalize_extraction_engine(extraction_engine or config.get("default_extraction_engine"))
    cmd = config.get("cmd", "")
    ssas_dll = config.get("ssas_dll", "")
    pbi_desktop = config.get("pbi_desktop", "")
    logo_path = config.get("logo_path", "")
    default_output_dir = normalize_path(config.get("default_output_dir", ""))
    dax_workdir = os.path.dirname(cmd) if cmd else None

    if selected_engine not in (EXTRACTION_ENGINE_PBIXRAY, EXTRACTION_ENGINE_AUTO, EXTRACTION_ENGINE_PBIP):
        if not cmd or not os.path.isfile(cmd):
            raise RuntimeError(get_error_message("config_dax_missing", fallback_lang))

        if not pbi_desktop or not os.path.isfile(pbi_desktop):
            raise RuntimeError(get_error_message("config_pbi_missing", fallback_lang))

    try:
        discovered_sources: list[ProjectSource] = discover_project_sources_or_raise(pbix_folder)
    except NoProjectSourcesError as exc:
        raise RuntimeError(get_error_message("no_project_sources", fallback_lang)) from exc

    dataset_names = [source.display_name for source in discovered_sources]
    sources_by_name = {source.display_name: source for source in discovered_sources}
    pbix_files_names = dataset_names
    output_plan = _build_output_plan(pasta_pbix, pbix_files_names, default_output_dir)
    resultado_dir = output_plan["root_result_path"]
    os.makedirs(resultado_dir, exist_ok=True)
    for dataset_result_dir in output_plan["datasets"].values():
        os.makedirs(dataset_result_dir, exist_ok=True)

    # Cronometragem por dataset (extração / IA / doc, em segundos)
    dataset_timings: dict = {
        name: {"extraction_seconds": 0.0, "ai_seconds": 0.0, "doc_seconds": 0.0}
        for name in pbix_files_names
    }
    run_started_monotonic = time.monotonic()

    # DAX Query 
    dax_query = """
    DEFINE

    // Source Tables
    VAR __tables = INFO.TABLES()
    VAR __columns = INFO.COLUMNS()
    VAR __measures = INFO.MEASURES()
    VAR __formats = INFO.FORMATSTRINGDEFINITIONS()
    VAR __relationships = INFO.RELATIONSHIPS()
    VAR __calculationGroups = INFO.CALCULATIONGROUPS()
    VAR __calculationItems = INFO.CALCULATIONITEMS()
    VAR __dependencies = INFO.CALCDEPENDENCY()
    VAR __partitions = INFO.PARTITIONS()
    VAR __parametersquery = INFO.EXPRESSIONS()


    // Measures
    VAR __measuresPre = 
        ADDCOLUMNS(
                __measures,
                "Table",
            VAR TableID = [TableID] RETURN
                MAXX(FILTER(__tables, [ID] = TableID), [Name]),
                "Format",
            VAR MeasureID = [ID] RETURN
                MAXX(FILTER(__formats, [ObjectID] = MeasureID), [Expression])
        )

    VAR __measuresResult =
    SELECTCOLUMNS(
        __measuresPre,
        "tableName", [Table],
        "name", [Name],
        "expression", [Expression],
        "format", [FormatString],
        "isHidden", [IsHidden],
        "description", [Description],
        "type",
        SWITCH(
            [DataType],
            2, "String",
            6, "Whole Number",
            8, "Double",
            9, "Datetime",
            10, "Currency",
            11, "Boolean"
        ),
        "displayFolder", [DisplayFolder]
    ) 

    // Columns
    VAR __columnsPre =
    ADDCOLUMNS(
        FILTER(
            __columns,
            NOT CONTAINSSTRING([ExplicitName], "RowNumber")
        ),
        "TableName",
        VAR TableID = [TableID] RETURN
        MAXX(FILTER(__tables, [ID] = TableID), [Name]),
        "TableDescription",
        VAR TableID2 = [TableID] RETURN
        MAXX(FILTER(__tables, [ID] = TableID2), [Description])
    )

    VAR __columnsResult =
    SELECTCOLUMNS(
        __columnsPre,
        "tableName", [TableName],
        "tableDescription", [TableDescription],
        "name", COALESCE([ExplicitName], [InferredName]),
        "column", 
            "'" & [TableName] & "'" & 
            "[" & COALESCE([ExplicitName], [InferredName]) & "]",
        "sortedBy",
            VAR OrderID = [SortByColumnID] RETURN
            MAXX(
                FILTER(__columnsPre, [ID] = OrderID), 
                "'" & [TableName] & "'" & 
            "[" & COALESCE([ExplicitName], [InferredName]) & "]"),
        "format", COALESCE([FormatString], "String"),
        "displayFolder", [DisplayFolder],
        "isHidden", [IsHidden],
        "expression", [Expression]
    )

    // Relationships
    VAR relationshipsPre =
    ADDCOLUMNS(
        __relationships,
        "FromTable",
            VAR FromTable = [FromTableID] RETURN
            MAXX(FILTER(__columnsPre, [TableID] = FromTable), [TableName]),
        "ToTable",
            VAR ToTable = [ToTableID] RETURN
            MAXX(FILTER(__columnsPre, [TableID] = ToTable), [TableName]),
        "FromColumn",
            VAR FromColumn = [FromColumnID] RETURN
            MAXX(
                FILTER( __columnsPre, [ID] = FromColumn ),
                COALESCE( [ExplicitName], [InferredName] )),
        "ToColumn",
        VAR ToColumn = [ToColumnID]
        RETURN
            MAXX(
            FILTER( __columnsPre, [ID] = ToColumn ),
            COALESCE( [ExplicitName], [InferredName] )
            )
    )

    VAR __relationshipsResult =
    SELECTCOLUMNS(
        relationshipsPre,
        "from", "'" & [FromTable] & "'" & "[" & [FromColumn] & "]",
        "fromCardinality", IF([FromCardinality] = 2, "*", [FromCardinality]),
        "to",	"'" & [ToTable] & "'" & "[" & [ToColumn] & "]",
        "toCardinality", IF( [ToCardinality] = 2, "*", [ToCardinality]),
        "isActive", [IsActive],
        "isBidirectional", IF([CrossFilteringBehavior] = 2, "True", "False"),
        "relationship",
            VAR fromConcat = "'" & [FromTable] & "'" & "[" & [FromColumn] & "]"
            VAR toConcat = "'" & [ToTable] & "'" & "[" & [ToColumn] & "]"
            VAR fromCardinality = IF([FromCardinality] = 2, "✱", "1️⃣")
            VAR toCardinality = IF([ToCardinality] = 2, "✱", "1️⃣")
            VAR arrow = IF([CrossFilteringBehavior] = 2, "◀--▶", "◀--")
            RETURN
                fromConcat & " ( " & fromCardinality & " " & arrow & " " & toCardinality & " ) " & toConcat
    )

    // Calculation Groups
    VAR __calculationItemsPre =
    ADDCOLUMNS(
        ADDCOLUMNS(
        __calculationItems,
        "TableID",
            VAR CalculationGroup_ID = [CalculationGroupID] RETURN
            MAXX(FILTER(__calculationGroups, [ID] = CalculationGroup_ID), [TableID]),
        "Precedence",
            VAR CalculationGroup_ID = [CalculationGroupID] RETURN
            MAXX(FILTER(__calculationGroups, [ID] = CalculationGroup_ID), [Precedence])
        ),
        "CalculationGroup",
            VAR Table_ID = [TableID] RETURN
            MAXX(FILTER(__tables, [ID] = Table_ID), [Name]),
        "Format",
            VAR Format_ID = [FormatStringDefinitionID] RETURN
            MAXX(FILTER(__formats, [ID] = Format_ID), [Expression]),
        "CalculationGroupColumn",
            VAR Table_ID = [TableID]
            VAR Coluna_ID = MINX(FILTER(__columns, [TableID] = Table_ID), [ID])
            RETURN
                MAXX(
                    FILTER( __columns, [ID] = Coluna_ID ),
                    COALESCE( [ExplicitName], [InferredName] )
                ),
        "OrdinalColumn",
            VAR Table_ID = [TableID]
            VAR Coluna_ID = MAXX(FILTER(__columns, [TableID] = Table_ID), [ID])
            RETURN
                MAXX(
                    FILTER( __columns, [ID] = Coluna_ID ),
                    COALESCE( [ExplicitName], [InferredName] )
                )
    )

    VAR __calculationGroupsResult =
    SELECTCOLUMNS(
        __calculationItemsPre,
        "calculationGroup", [CalculationGroup],
        "precedence", [Precedence],
        "calculationItem", [Name],
        "expression", [Expression],
        "format", [Format],
        "ordinal", [Ordinal],
        "calculationGroupColumn", [CalculationGroupColumn],
        "ordinalColumn", [OrdinalColumn]
    )

    VAR __parametersResult =
    SELECTCOLUMNS(
        SUMMARIZE(
            FILTER(
                __dependencies,
                [REFERENCED_OBJECT_TYPE] = "M_EXPRESSION" && 
                CONTAINSSTRING( [REFERENCED_EXPRESSION], "IsParameterQuery" )
            ),
            [REFERENCED_OBJECT],
            [REFERENCED_EXPRESSION]
        ),
        "name", [REFERENCED_OBJECT],
        "expression", [REFERENCED_EXPRESSION],
        "description", MAXX(FILTER(__parametersquery, [Name] = [REFERENCED_OBJECT]), [Description])
    )


    // Queries M or DAX
    VAR __partitionsResult =
    SELECTCOLUMNS(
        __partitions,
        "tableName", 
        IF(
            NOT(ISBLANK([Name])) && LEN([Name]) > 37,
            LEFT([Name], LEN([Name]) - 37),
            [Name]
        ),
        "description", [Description],
        "queryDefinition", [QueryDefinition],
        "modifiedTime", [ModifiedTime],
        "refreshedTime", [RefreshedTime],
        "type", SWITCH( [Type], 4, "M", 2, "DAX", 7, "Internal" )
    )

    // Output
    EVALUATE __measuresResult ORDER BY [tableName] ASC, [name] ASC
    EVALUATE __columnsResult ORDER BY [tableName] ASC, [name] ASC
    EVALUATE __relationshipsResult ORDER BY [relationship] ASC
    EVALUATE __calculationGroupsResult ORDER BY [precedence] ASC, [ordinal] ASC
    EVALUATE __parametersResult 
    EVALUATE __partitionsResult ORDER BY [tableName] ASC 
    """

    def get_info_pro_datasets(cmd, dax_query, ssas_dll, pbi_desktop):
        """
        Carrega a DLL de Analysis Services diretamente do caminho informado
        em ssas_dll, usando System.Reflection.Assembly.LoadFrom, em vez de
        depender da resolução automática do pythonnet por nome de assembly.
        """
        if not ssas_dll or not os.path.isfile(ssas_dll):
            raise RuntimeError(
                f"Caminho inválido para Microsoft.AnalysisServices.dll: {ssas_dll!r}. "
                "Verifique a tela de Configurações e aponte para a DLL correta do DAX Studio."
            )

        try:
            ssas_dir = os.path.dirname(ssas_dll)
            if ssas_dir:
                current_path = os.environ.get("PATH", "")
                if ssas_dir not in current_path:
                    os.environ["PATH"] = ssas_dir + os.pathsep + current_path
                if ssas_dir not in sys.path:
                    sys.path.append(ssas_dir)

            portable_bin_dir = get_portable_daxstudio_bin_dir()
            if portable_bin_dir and portable_bin_dir not in sys.path:
                sys.path.append(portable_bin_dir)

            import clr

            clr.AddReference(ssas_dll)
            from System.Reflection import Assembly  # type: ignore

            Assembly.LoadFrom(ssas_dll)
        except Exception as e:
            raise RuntimeError(
                f"Falha ao carregar a DLL Microsoft.AnalysisServices a partir de '{ssas_dll}': {e}"
            )
        from Microsoft.AnalysisServices import Server  # type: ignore

        query = dax_query

        # Wait for Power BI Open
        def wait_for_powerbi_to_open(timeout=60, check_interval=5):
            """
            Waits for Power BI Desktop to open and start the Analysis Services server.

            timeout: Maximum wait time in seconds.
            check_interval: Interval between checks in seconds.
            """
            elapsed_time = 0
            while elapsed_time < timeout:
                server_name = get_powerbi_port()
                if server_name != "No instance of Power BI Desktop found.":
                    print(f"Power BI Desktop started! Server found at: {server_name}")
                    return server_name
                print(f"Waiting for Power BI Desktop to open... ({elapsed_time}s)")
                time.sleep(check_interval)
                elapsed_time += check_interval

            print("Timeout reached. Power BI Desktop did not start correctly.")
            return None

        def get_powerbi_port():
            # Search the process msmdsrv.exe (Analysis Services Power BI)
            for proc in psutil.process_iter(attrs=['pid', 'name']):
                if proc.info['name'] == "msmdsrv.exe":
                    pid = proc.info['pid']
                    
                    # Run netstat to capture active conections
                    result = subprocess.run(["netstat", "-ano"], capture_output=True, text=True)
                    connections = result.stdout.splitlines()
                    
                    # Filter corresponding line to PID of msmdsrv.exe
                    for line in connections:
                        if str(pid) in line and "LISTENING" in line:
                            match = re.search(r':(\d+)', line)
                            if match:
                                return f"localhost:{match.group(1)}"
            
            return "No instance of Power BI Desktop found."

        # Function to get the database ID
        def get_ssas_database_id(server_name):
            
            server = Server()
            try:
                server.Connect(f"Data Source={server_name}")
                # Assuming there is only one active database
                if server.Databases.Count > 0:
                    db_id = server.Databases[0].ID
                    return db_id
                else:
                    return None
            finally:
                server.Disconnect()

        def wait_for_model_ready(cmd_exe, server_addr, database_id, output_dir, timeout=90, interval=5):
            """
            Aguarda o modelo semântico estar pronto (com pelo menos uma tabela) antes de rodar as consultas.
            Evita o erro: 'Consultas DAX Evaluate funcionam apenas em bancos de dados que tenham pelo menos uma tabela.'
            """
            import tempfile
            probe_query = "EVALUATE ROW(\"ok\", 1)"
            probe_path = os.path.join(output_dir, "_probe.csv")
            elapsed = 0
            while elapsed < timeout:
                try:
                    result = subprocess.run(
                        [cmd_exe, "csv", probe_path, "-s", server_addr, "-d", database_id, "-q", probe_query],
                        capture_output=True,
                        text=True,
                        timeout=30,
                        cwd=dax_workdir,
                    )
                    if result.returncode == 0:
                        if os.path.exists(probe_path):
                            try:
                                os.remove(probe_path)
                            except OSError:
                                pass
                        print("Modelo semântico pronto para consulta.")
                        return True
                except (subprocess.TimeoutExpired, FileNotFoundError):
                    pass
                except Exception:
                    pass
                print(f"Aguardando modelo carregar... ({elapsed}s)")
                time.sleep(interval)
                elapsed += interval
            print("Timeout: modelo não ficou pronto a tempo. O .pbix pode estar vazio ou demorar para carregar.")
            return False

        def wait_for_powerbi_to_close(timeout=30, check_interval=2):
            """
            Waits for Power BI Desktop to close completely.
            """
            elapsed_time = 0
            while elapsed_time < timeout:
                if "PBIDesktop.exe" not in (p.name() for p in psutil.process_iter()):
                    print("Power BI Desktop closed successfully.")
                    return True
                print(f"Waiting for Power BI Desktop to close... ({elapsed_time}s)")
                time.sleep(check_interval)
                elapsed_time += check_interval
            print("Timeout waiting for Power BI Desktop to close.")
            return False

        def _record_dax_extraction(name: str, started_monotonic: float) -> None:
            elapsed = max(0.0, time.monotonic() - started_monotonic)
            bucket = dataset_timings.setdefault(
                name,
                {"extraction_seconds": 0.0, "ai_seconds": 0.0, "doc_seconds": 0.0},
            )
            bucket["extraction_seconds"] = bucket.get("extraction_seconds", 0.0) + elapsed

        # Iterate through each workspace
        for pbix_file_name in pbix_files_names:
            extraction_t0 = time.monotonic()
            print(f"Processing: {pbix_file_name}.pbix")
            pbix_path = os.path.abspath(f"{pbix_folder}/{pbix_file_name}.pbix")

            # Execute
            if not os.path.exists(pbix_path):
                print(f"Error: The file {pbix_file_name}.pbix was not found.")
            else:
                try:
                    subprocess.Popen([pbi_desktop, pbix_path])
                    print(f"Power BI Desktop opened the file {pbix_file_name}.pbix.")
                except Exception as e:
                    print(f"Error opening Power BI Desktop: {e}")

            # Get Power BI Desktop Server
            server_name = wait_for_powerbi_to_open()

            if not server_name:
                print("Failed to start Power BI. Retrying...")
                time.sleep(5)
                server_name = wait_for_powerbi_to_open()

            if server_name:
                print(f"Server: {server_name}")
                database_id = None
                for wait_attempt in range(12):  # até ~60s (12 x 5s)
                    database_id = get_ssas_database_id(server_name=server_name)
                    if database_id:
                        print(f"Database: {database_id}")
                        break
                    if wait_attempt == 0:
                        print("No database found. Aguardando modelo carregar...")
                    time.sleep(5)
                if not database_id:
                    print("Error: Unable to retrieve database ID. O modelo pode demorar para abrir ou o .pbix pode não ter modelo de dados.")
                    subprocess.run(["taskkill", "/F", "/IM", "PBIDesktop.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    time.sleep(2)
                    _record_dax_extraction(pbix_file_name, extraction_t0)
                    continue  # Skip this, try next
            else:
                print("No server found. Skipping this report.")
                _record_dax_extraction(pbix_file_name, extraction_t0)
                continue

            # Dax Studio Variables
            server = server_name
            database = database_id

            # Output path
            output_dir = os.path.join(resultado_dir, "Arquivos", pbix_file_name)
            os.makedirs(output_dir, exist_ok=True)  # Garante que a pasta do dataset será criada
            output_path = os.path.join(output_dir, "extract.csv")

            # Aguardar o modelo semântico estar pronto (evita "pelo menos uma tabela")
            if not wait_for_model_ready(cmd, server, database, output_dir, timeout=90, interval=5):
                print(f"Pulando {pbix_file_name}.pbix: modelo não carregou a tempo ou está vazio.")
                subprocess.run(["taskkill", "/F", "/IM", "PBIDesktop.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                time.sleep(2)
                _record_dax_extraction(pbix_file_name, extraction_t0)
                continue

            # Clean up any existing extract files before execution
            for old_name in ["extract.csv", "extract_2.csv", "extract_3.csv",
                            "extract_4.csv", "extract_5.csv", "extract_6.csv"]:
                old_path = os.path.join(output_dir, old_name)
                if os.path.exists(old_path):
                    os.remove(old_path)
                    print(f"    Removed existing source file: {old_name}")

            max_retries = 3
            retry_delay = 5
            retry_delay_model_not_ready = 15  # quando o erro for "pelo menos uma tabela"

            extraction_ok = False
            for attempt in range(max_retries):
                result = subprocess.run(
                    [cmd, "csv", output_path, "-s", server, "-d", database, "-q", query],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    cwd=dax_workdir,
                )
                if result.returncode == 0:
                    extraction_ok = True
                    break
                stderr = (result.stderr or "") + (result.stdout or "")
                is_model_not_ready = "pelo menos uma tabela" in stderr or "at least one table" in stderr.lower()
                print(f"Error executing dscmd. Attempt {attempt + 1} of {max_retries}")
                if is_model_not_ready:
                    print("  (modelo ainda não pronto para consulta DAX)")
                if attempt < max_retries - 1:
                    delay = retry_delay_model_not_ready if is_model_not_ready else retry_delay
                    print(f"  Retrying in {delay}s...")
                    time.sleep(delay)
                else:
                    print("Persistent failure executing dscmd. Skipping this report.")

            if not extraction_ok:
                subprocess.run(["taskkill", "/F", "/IM", "PBIDesktop.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                print("Power BI Desktop was closed.")
                time.sleep(5)
                wait_for_powerbi_to_close()
                _record_dax_extraction(pbix_file_name, extraction_t0)
                continue

            # Close Power BI Desktop
            subprocess.run(["taskkill", "/F", "/IM", "PBIDesktop.exe"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print("Power BI Desktop was closed.")
            
            
            # Remaping the extracted files
            rename_map = {
                "extract.csv": "measures.csv",
                "extract_2.csv": "columns.csv",
                "extract_3.csv": "relationships.csv",
                "extract_4.csv": "calculation_groups.csv",
                "extract_5.csv": "parameters.csv",
                "extract_6.csv": "partitions.csv"
            }

            # Rename files
            for old_name, new_name in rename_map.items():
                old_path = os.path.join(output_dir, old_name)
                new_path = os.path.join(output_dir, new_name)

                # Check if old file exists
                if os.path.exists(old_path):
                    # If new file already exists, remove it first
                    if os.path.exists(new_path):
                        os.remove(new_path)
                        print(f"    Removed existing file: {new_name}")
                
                    os.rename(old_path, new_path)
                    print(f"    Renamed: {old_name} -> {new_name}")
                else:
                    print(f"    File not found: {old_name}")

            extraction_seconds_dataset = max(0.0, time.monotonic() - extraction_t0)
            report = {
                "engine": "daxstudio",
                "status": "success",
                "dataset": pbix_file_name,
                "pbix_file": f"{pbix_file_name}.pbix",
                "generated_at": datetime.utcnow().isoformat() + "Z",
                "extraction_seconds": round(extraction_seconds_dataset, 3),
            }
            with open(os.path.join(output_dir, "extraction_report.json"), "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2, ensure_ascii=False)
            bucket = dataset_timings.setdefault(
                pbix_file_name,
                {"extraction_seconds": 0.0, "ai_seconds": 0.0, "doc_seconds": 0.0},
            )
            bucket["extraction_seconds"] = bucket.get("extraction_seconds", 0.0) + extraction_seconds_dataset

            # Wait for the process to actually terminate before opening the next file
            time.sleep(5)
            wait_for_powerbi_to_close()


        print("Processing completed all pbix files in local folder.")

    dataset_ai_status: dict = {}
    documentation_files: dict = {}

    def create_documentation():
        for dataset_name in pbix_files_names:
            dataset_result_dir = output_plan["datasets"].get(dataset_name, resultado_dir)
            directory = os.path.join(dataset_result_dir, "Arquivos", dataset_name)
            if not has_semantic_artifacts(directory) and not has_report_artifacts(directory):
                print(f"Pulando documentação para {dataset_name}: extração não gerou artefatos utilizáveis.")
                continue
            doc_t0 = time.monotonic()
            ai_before = (dataset_timings.get(dataset_name) or {}).get("ai_seconds", 0.0)
            imagem_diagrama_path = None
            if has_semantic_artifacts(directory):
                try:
                    save_measure_graph(dataset_name, directory)
                except Exception as e:
                    print(f"Aviso: não foi possível gerar o grafo de medidas para {dataset_name}: {e}")
                caminho_csv = os.path.join(directory, "relationships.csv")
                pasta_documentacao = os.path.join(dataset_result_dir, "Documentacao")
                os.makedirs(pasta_documentacao, exist_ok=True)
                imagem_diagrama_path = gerar_diagrama(
                    path_csv=caminho_csv,
                    nome_base=dataset_name,
                    pasta_documentacao=pasta_documentacao,
                )
            print(f"Processing report {dataset_name}")
            for doc_lang in documentation_languages:
                create_project_documentation(
                    dataset_name=dataset_name,
                    doc_lang=doc_lang,
                    directory=directory,
                    dataset_result_dir=dataset_result_dir,
                    imagem_diagrama_path=imagem_diagrama_path,
                    logo_path=logo_path,
                    use_ai=use_ai,
                    provider_config_id=provider_config_id,
                    extra_prompt=extra_prompt,
                    ai_context_mode=ai_context_mode,
                    ai_text_failed=_ai_text_failed,
                    dataset_timings=dataset_timings,
                    dataset_ai_status=dataset_ai_status,
                    generated_paths=documentation_files,
                )
            doc_elapsed_total = max(0.0, time.monotonic() - doc_t0)
            ai_during = (dataset_timings.get(dataset_name) or {}).get("ai_seconds", 0.0) - ai_before
            doc_only = max(0.0, doc_elapsed_total - max(0.0, ai_during))
            bucket = dataset_timings.setdefault(
                dataset_name,
                {"extraction_seconds": 0.0, "ai_seconds": 0.0, "doc_seconds": 0.0},
            )
            bucket["doc_seconds"] = bucket.get("doc_seconds", 0.0) + doc_only

        print("All docx and html files were generated!")

    pbix_sources = [source for source in discovered_sources if source.source_type == "pbix"]
    pbip_sources = [source for source in discovered_sources if source.source_type == "pbip"]
    if selected_engine in (EXTRACTION_ENGINE_PBIXRAY, EXTRACTION_ENGINE_AUTO) and pbix_sources:
        PbixrayExtractionEngine().extract(
            pbix_folder,
            resultado_dir,
            language=fallback_lang,
            result_dirs_by_dataset=output_plan["datasets"],
            dataset_timings=dataset_timings,
        )
    elif selected_engine != EXTRACTION_ENGINE_PBIXRAY and pbix_sources:
        get_info_pro_datasets(cmd, dax_query, ssas_dll, pbi_desktop)
    if pbip_sources:
        PbipExtractionEngine().extract(
            pbip_sources,
            resultado_dir,
            language=fallback_lang,
            result_dirs_by_dataset=output_plan["datasets"],
            dataset_timings=dataset_timings,
        )
    create_documentation()

    # Calcula duration_seconds = extraction + ai + doc por dataset
    for dataset_name in pbix_files_names:
        bucket = dataset_timings.setdefault(
            dataset_name,
            {"extraction_seconds": 0.0, "ai_seconds": 0.0, "doc_seconds": 0.0},
        )
        bucket["duration_seconds"] = (
            bucket.get("extraction_seconds", 0.0)
            + bucket.get("ai_seconds", 0.0)
            + bucket.get("doc_seconds", 0.0)
        )
    run_duration_seconds = max(0.0, time.monotonic() - run_started_monotonic)

    def _rollup_ai_statuses(status_values: list[str]) -> str:
        if not use_ai:
            return "skipped"
        statuses = set(status_values)
        if statuses == {"ok"}:
            return "ok"
        if "ok" in statuses and "failed" in statuses:
            return "partial"
        if statuses == {"failed"}:
            return "failed"
        if "ok" in statuses:
            return "ok"
        if "failed" in statuses:
            return "failed"
        return "skipped"

    default_lang_ai = {"ai_status": "skipped", "ai_failure_reason": None}
    ai_summary: dict = {}
    for name in pbix_files_names:
        raw_by_lang = dataset_ai_status.get(name) or {}
        lang_map = {
            lg: dict(raw_by_lang.get(lg) or default_lang_ai)
            for lg in documentation_languages
        }
        ai_summary[name] = {"languages": lang_map}

    all_lang_statuses: list[str] = []
    for name in pbix_files_names:
        for lg in documentation_languages:
            all_lang_statuses.append(ai_summary[name]["languages"][lg].get("ai_status", "skipped"))
    aggregate_ai_status = _rollup_ai_statuses(all_lang_statuses)

    # Arredondar timings para 3 casas para serializar de forma estável
    rounded_timings = {
        name: {key: round(float(value), 3) for key, value in (timings or {}).items()}
        for name, timings in dataset_timings.items()
    }

    # Salvar metadados da execução (para envio à versão / auditoria)
    metadata = {
        "timestamp": datetime.now().isoformat(),
        "use_ai": use_ai,
        "provider_config_id": provider_config_id,
        "datasets": list(pbix_files_names),
        "sources": [
            {
                "display_name": source.display_name,
                "source_type": source.source_type,
                "root_path": source.root_path,
                "report_dir": source.report_dir,
                "semantic_model_dir": source.semantic_model_dir,
            }
            for source in discovered_sources
        ],
        "root_result_path": resultado_dir,
        "dataset_result_paths": output_plan["dataset_result_paths"],
        "extraction_engine": selected_engine,
        "documentation_path": os.path.join(resultado_dir, "Documentacao"),
        "documentation_files": documentation_files,
        "arquivos_path": os.path.join(resultado_dir, "Arquivos"),
        "documentation_languages": list(documentation_languages),
        "ai_status": aggregate_ai_status,
        "ai_status_by_dataset": ai_summary,
        "dataset_timings": rounded_timings,
        "run_duration_seconds": round(run_duration_seconds, 3),
    }
    meta_path = os.path.join(resultado_dir, "metadata_run.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    for dataset_name, dataset_result_dir in output_plan["datasets"].items():
        if dataset_result_dir == resultado_dir:
            continue
        dataset_meta = dict(metadata)
        dataset_meta["datasets"] = [dataset_name]
        dataset_meta["documentation_path"] = os.path.join(dataset_result_dir, "Documentacao")
        dataset_meta["arquivos_path"] = os.path.join(dataset_result_dir, "Arquivos")
        per_entry = ai_summary.get(dataset_name) or {"languages": {}}
        per_flat = [
            (per_entry.get("languages") or {}).get(lg, default_lang_ai).get("ai_status", "skipped")
            for lg in documentation_languages
        ]
        dataset_meta["ai_status"] = _rollup_ai_statuses(per_flat)
        dataset_meta["ai_status_by_dataset"] = {dataset_name: per_entry}
        per_timings = rounded_timings.get(dataset_name)
        if per_timings is not None:
            dataset_meta["dataset_timings"] = {dataset_name: per_timings}
        with open(os.path.join(dataset_result_dir, "metadata_run.json"), "w", encoding="utf-8") as f:
            json.dump(dataset_meta, f, indent=2, ensure_ascii=False)
    return metadata


def processar_pbix(*args, **kwargs):
    """Alias legado — preferir processar_projetos."""
    return processar_projetos(*args, **kwargs)
