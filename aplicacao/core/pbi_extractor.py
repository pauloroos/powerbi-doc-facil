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
import clr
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
    EXTRACTION_ENGINE_PBIXRAY,
    PbixrayExtractionEngine,
    normalize_extraction_engine,
)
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


# Função para processar arquivos PBIX
def processar_pbix(pasta_pbix, use_ai=True, provider_config_id=None, extra_prompt=None, language="pt-BR", documentation_languages=None, extraction_engine=None, ai_context_mode="sample"):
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

    if selected_engine != EXTRACTION_ENGINE_PBIXRAY:
        if not cmd or not os.path.isfile(cmd):
            raise RuntimeError(get_error_message("config_dax_missing", fallback_lang))

        if not pbi_desktop or not os.path.isfile(pbi_desktop):
            raise RuntimeError(get_error_message("config_pbi_missing", fallback_lang))

    pbix_files_names = [os.path.splitext(f)[0] for f in os.listdir(pbix_folder) if f.endswith('.pbix')]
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

    def create_documentation():
        def create_semantic_model_doc(dataset_name, doc_lang, imagem_diagrama_path):
            doc_i18n = get_doc_translations(doc_lang)
            dataset_result_dir = output_plan["datasets"].get(dataset_name, resultado_dir)
            output_dir = os.path.join(dataset_result_dir, "Arquivos", dataset_name)
            directory = output_dir
            doc = open_documentation_document()
            generated_at = datetime.now()

            # Criar cabeçalho
            section = doc.sections[0]
            header = section.header
            header_table = header.add_table(rows=1, cols=2, width=Inches(6))
            hdr_cells = header_table.rows[0].cells
            
            # Usa a logo configurada pelo usuário; se não existir, tenta a logo padrão.
            configured_logo_path = normalize_path(logo_path) if logo_path else ""
            default_logo_path = os.path.join(get_base_path(), "assets", "report-default-logo.png")
            logo_to_use = configured_logo_path if configured_logo_path and os.path.exists(configured_logo_path) else default_logo_path
            
            # Inserir a logo na célula da esquerda
            if os.path.exists(logo_to_use):  # Verifica se a logo existe antes de inserir
                # Limpar o conteúdo da célula antes de adicionar a imagem
                hdr_cells[0]._element.clear_content()
                
                # Adicionar a imagem na célula
                paragraph = hdr_cells[0].add_paragraph()
                run = paragraph.add_run()
                run.add_picture(logo_to_use, height=HEADER_LOGO_MAX_HEIGHT)
                

            # Inserir o título na célula da direita (linha 1) + nome do modelo (linha 2)
            hdr_title_p = hdr_cells[1].paragraphs[0]
            hdr_title_p.text = ""
            hdr_title_p.alignment = WD_PARAGRAPH_ALIGNMENT.RIGHT
            hdr_title_p.paragraph_format.space_before = Pt(0)
            hdr_title_p.paragraph_format.space_after = Pt(0)
            ht_run = hdr_title_p.add_run(doc_i18n["title"])
            ht_run.bold = True
            ht_run.font.color.rgb = COLOR_HEADING
            ht_run.font.size = Pt(10)

            hdr_model_p = hdr_cells[1].add_paragraph()
            hdr_model_p.alignment = WD_PARAGRAPH_ALIGNMENT.RIGHT
            hdr_model_p.paragraph_format.space_before = Pt(0)
            hdr_model_p.paragraph_format.space_after = Pt(0)
            hm_run = hdr_model_p.add_run(dataset_name)
            hm_run.bold = True
            hm_run.font.color.rgb = COLOR_HEADING
            hm_run.font.size = Pt(9)

            # Ajustar a largura das células para evitar sobreposição
            hdr_cells[0].width = Inches(2)  # Largura da célula da logo
            hdr_cells[1].width = Inches(6)  # Largura da célula do título
            
            
            # Margens editoriais e rodapé com data + número da página
            for sec in doc.sections:
                set_section_margins(sec)
                setup_footer_datetime_and_page(sec, doc_i18n, generated_at)

            # Capa: primeira página da seção retrato fica sem cabeçalho nem rodapé
            configure_cover_page_without_header(section)

            modelo_nome = dataset_name

            # Capa
            add_cover_accent_paragraph(doc)

            # Logo centralizada acima do título (se disponível) — capa de respeito.
            if os.path.exists(logo_to_use):
                cover_logo_p = doc.add_paragraph()
                cover_logo_p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
                cover_logo_p.paragraph_format.space_before = Pt(24)
                cover_logo_p.paragraph_format.space_after = Pt(18)
                cover_logo_run = cover_logo_p.add_run()
                try:
                    cover_logo_run.add_picture(logo_to_use, height=Cm(3.0))
                except Exception as logo_err:
                    print(f"Aviso: não foi possível inserir a logo na capa: {logo_err}")

            sp = doc.add_paragraph()
            sp.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            sp.paragraph_format.space_before = Pt(12)
            tr = sp.add_run(f"{doc_i18n['title']}\n")
            tr.bold = True
            tr.font.size = Pt(PT_COVER_TITLE)
            tr.font.color.rgb = COLOR_HEADING

            sub = doc.add_paragraph()
            sub.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            sr = sub.add_run(doc_i18n["cover_subtitle"])
            sr.font.size = Pt(11)
            sr.font.color.rgb = COLOR_TEXT

            mp = doc.add_paragraph()
            mp.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            mp.paragraph_format.space_before = Pt(12)
            mr = mp.add_run(modelo_nome)
            mr.font.size = Pt(PT_COVER_MODEL)
            mr.bold = True
            mr.font.color.rgb = COLOR_HEADING

            dp = doc.add_paragraph()
            dp.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            dp.paragraph_format.space_before = Pt(24)
            dr = dp.add_run(
                doc_i18n["cover_generated_on"].format(date=generated_at.strftime("%Y-%m-%d"))
            )
            dr.font.size = Pt(10)
            dr.font.color.rgb = COLOR_TEXT

            doc.add_page_break()

            # Criar a seção "Sobre esta Documentação" (formato compacto p/ caber em 1 página)
            doc.add_heading(doc_i18n["about_title"], level=1)

            intro_p = doc.add_paragraph(doc_i18n["about_intro"])
            intro_p.paragraph_format.space_after = Pt(6)

            def _add_about_item(label: str, description: str, last: bool = False) -> None:
                p = doc.add_paragraph()
                pf = p.paragraph_format
                pf.space_before = Pt(0)
                pf.space_after = Pt(3)
                pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
                pf.line_spacing = 1.05
                pf.keep_with_next = not last
                pf.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
                lead = p.add_run(f"{label} \u2014 ")
                lead.bold = True
                lead.font.size = Pt(10)
                body_run = p.add_run(description)
                body_run.font.size = Pt(10)

            about_items = [
                ("overview_section_numbered", "overview_section_description"),
                ("diagram_section_numbered", "diagram_section_description"),
                ("columns_section_numbered", "columns_section_description"),
                ("measures_section_numbered", "measures_section_description"),
                ("relationships_section_numbered", "relationships_section_description"),
                ("partitions_section_numbered", "partitions_section_description"),
                ("parameters_section_numbered", "parameters_section_description"),
            ]
            for idx, (label_key, desc_key) in enumerate(about_items):
                _add_about_item(
                    doc_i18n[label_key],
                    doc_i18n[desc_key],
                    last=(idx == len(about_items) - 1),
                )

            # Quebra de página após a explicação (Sobre cabe em uma única página)
            doc.add_page_break()
            
            # Overview
            doc.add_heading(doc_i18n["overview_title"], level=2)
            doc.add_paragraph(doc_i18n["semantic_model_label"].format(dataset=dataset_name))
            doc.add_paragraph(doc_i18n["overview_summary"])
            
            # 🔹 Gerar a descrição via IA (ou apenas metadados)
            ai_status = "skipped"
            ai_failure_reason: str | None = None
            if use_ai:
                ai_result: str = ""
                ai_t0 = time.monotonic()
                try:
                    from core import config_providers
                    from core import ai_providers
                    cfg_id = provider_config_id or config_providers.get_default_config_id()
                    config = config_providers.get_config_by_id(cfg_id) if cfg_id else None
                    if config:
                        ai_result = ai_providers.generate(directory, config, extra_prompt, language=doc_lang, context_mode=ai_context_mode)
                    else:
                        ai_result = gerar_descricao_ia(directory, language=doc_lang)
                except Exception as e:
                    ai_result = get_error_message("ai_generation_error", doc_lang, error=e)
                ai_elapsed = max(0.0, time.monotonic() - ai_t0)
                bucket = dataset_timings.setdefault(
                    dataset_name,
                    {"extraction_seconds": 0.0, "ai_seconds": 0.0, "doc_seconds": 0.0},
                )
                bucket["ai_seconds"] = bucket.get("ai_seconds", 0.0) + ai_elapsed

                if _ai_text_failed(ai_result):
                    ai_status = "failed"
                    ai_failure_reason = (ai_result or "").strip() or get_error_message("description_unavailable", doc_lang)
                    descricao_ia = get_error_message("metadata_only", doc_lang)
                    print(f"[IA] Falha ao gerar descrição para {dataset_name}: {ai_failure_reason}. Usando relatório padrão (apenas metadados).")
                else:
                    ai_status = "ok"
                    descricao_ia = ai_result
            else:
                descricao_ia = get_error_message("metadata_only", doc_lang)

            by_lang = dataset_ai_status.setdefault(dataset_name, {})
            by_lang[doc_lang] = {
                "ai_status": ai_status,
                "ai_failure_reason": ai_failure_reason,
            }

            # 🔹 Adicionar ao documento.
            # Quando a IA respondeu com sucesso, ela já entrega os 5 cabeçalhos
            # (## Propósito do dashboard, ## Temas principais, ## Insights obtidos,
            # ## Estrutura de Dados, ## Conclusão / Resumo) que o parser converte em
            # Heading 3 reais — não precisamos do "Intense Quote" anterior, que
            # competia visualmente com esses subtítulos. Em fallback (IA desligada
            # ou com erro) mantemos o destaque para diferenciar do conteúdo gerado.
            if ai_status == "ok":
                add_texto_formatado(doc, descricao_ia)
            else:
                doc.add_paragraph(descricao_ia, style="Intense Quote")
            
            # Seção em paisagem: diagrama e tabelas (mais largura útil)
            sec_land = doc.add_section(WD_SECTION_START.NEW_PAGE)
            set_section_landscape(sec_land)
            set_section_margins(sec_land)
            setup_footer_datetime_and_page(sec_land, doc_i18n, generated_at)
            link_section_header_to_previous(sec_land)

            landscape_table_w = section_content_width_cm(sec_land) * TABLE_WIDTH_FRAC

            doc.add_heading(doc_i18n["diagram_title"], level=1)

            imagem_diagrama = imagem_diagrama_path

            # 🔹 Insere a imagem respeitando a área útil da seção em paisagem
            if imagem_diagrama and os.path.exists(imagem_diagrama):
                img = Image.open(imagem_diagrama)
                w_px, h_px = img.size
                dpi = 96  # padrão comum
                w_cm = w_px / dpi * 2.54
                h_cm = h_px / dpi * 2.54

                max_w = max(4.0, section_content_width_cm(sec_land) * 0.92)
                max_h = max(4.0, section_content_height_cm(sec_land) * 0.68)
                escala = min(max_w / w_cm, max_h / h_cm)

                largura_final = w_cm * escala
                altura_final = h_cm * escala

                paragrafo = doc.add_paragraph()
                paragrafo.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
                run = paragrafo.add_run()
                run.add_picture(imagem_diagrama, width=Cm(largura_final), height=Cm(altura_final))

                cap = doc.add_paragraph()
                cap.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
                cr = cap.add_run(doc_i18n["figure_diagram_caption"])
                cr.font.size = Pt(9)
                cr.font.italic = True
                cr.font.color.rgb = COLOR_TEXT

            # Load csv files
            file_paths = {
                "Calculation Groups": os.path.join(directory, "calculation_groups.csv"),
                "Columns": os.path.join(directory, "columns.csv"),
                "Measures": os.path.join(directory, "measures.csv"),
                "Parameters": os.path.join(directory, "parameters.csv"),
                "Partitions": os.path.join(directory, "partitions.csv"),
                "Relationships": os.path.join(directory, "relationships.csv"),
            }
            
            dataframes = {name: pd.read_csv(path, encoding="utf-8", delimiter=";") for name, path in file_paths.items() if os.path.exists(path)}

            # Nan to ""
            for key in dataframes:
                dataframes[key] = dataframes[key].fillna("")

            # Add sections
            sections = {
                "Columns": ["Columns", ["Table", "Table Description", "Column", "Sorted By", "Format", "Expression"], ["tableName","tableDescription","name","sortedBy","format","expression"]],
                "Partitions": ["Partitions", ["Table", "Type", "Query"], ["tableName", "type", "queryDefinition"]],
                "Relationships": ["Relationships", ["Relationship", "isActive", "isBidirectional"], ["relationship", "isActive", "isBidirectional"]],
                "Measures": ["Measures", ["Name", "Expression", "Description", "Format"], ["name", "expression", "description", "format"]],
                "Calculation Groups": ["Calculation Groups", ["Group", "Item", "Expression", "Ordinal", "Format"], ["calculationGroup", "calculationItem", "expression", "ordinal", "format"]],
                "Parameters": ["Parameters", ["Name", "Description", "Expression"], ["name","description","expression"]],
            }
            
            for key, (title, headers, columns) in sections.items():
                if key not in dataframes or dataframes[key].empty:
                    continue
                
                if key in dataframes:      
                    doc.add_page_break()  # Adiciona uma quebra de p?gina antes de cada se??o
                    titulo_formatado = doc_i18n["sections"].get(title, title)
                    doc.add_heading(titulo_formatado, level=2)
                    table = doc.add_table(rows=1, cols=len(headers))
                    table.autofit = False
                    # Set column widths
                    
                    if key == "Partitions":
                        col_widths = scale_col_widths([6, 2, 12], landscape_table_w)
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]

                    elif key == "Relationships":
                        col_widths = scale_col_widths([15, 2, 3], landscape_table_w)
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]

                    elif key == "Measures":
                        col_widths = scale_col_widths([3, 11, 3, 3], landscape_table_w)
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]

                    elif key == "Calculation Groups":
                        col_widths = scale_col_widths([2, 2, 13, 1, 2], landscape_table_w)
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]

                    elif key == "Parameters":
                        col_widths = scale_col_widths([3, 6, 11], landscape_table_w)
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]
                        
                    if key == "Columns":
                        # Agrupar as colunas por tabela
                        df_columns = dataframes[key]
                        tables = [
                            table for table in df_columns["tableName"].unique()
                            if not (table.startswith("DateTableTemplate") or table.startswith("LocalDateTable"))
                        ] # Obtém os nomes das tabelas únicas

                        table_label = doc_i18n["headers"].get("Table", "Tabela")
                        for table_name in tables:
                            doc.add_heading(f"{table_label}: {table_name}", level=3)
                            
                            # Obter a descrição da tabela antes de criar a tabela
                            table_description = df_columns[df_columns["tableName"] == table_name]["tableDescription"].iloc[0] if "tableDescription" in df_columns.columns else ""
                            
                            # Adiciona a linha de descri??o antes da tabela
                            descricao_paragrafo = doc.add_paragraph()
                            descricao_paragrafo.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
                            descricao_paragrafo.add_run(doc_i18n["table_description_label"]).bold = True # Adiciona negrito
                            descricao_paragrafo.add_run(table_description)  # Concatenar a descri??o
                                
                            table = doc.add_table(rows=1, cols=len(headers) - 2)  # Criar tabela sem a coluna "tableName" e "tableDescription"
                            table.autofit = False
                            
                            col_widths = scale_col_widths([6, 3, 3, 8], landscape_table_w)
                            for i, column in enumerate(table.columns):
                                column.width = col_widths[i]
                            
                            # Definir cabe?alhos
                            hdr_cells = table.rows[0].cells
                            for i, header in enumerate(headers[2:]):  # Ignorando "Table" no cabe?alho
                                nome_formatado = doc_i18n["headers"].get(header, header)
                                hdr_cells[i].text = nome_formatado
                                hdr_cells[i].width = col_widths[i]
                                hdr_cells[i]._tc.width = col_widths[i]

                            # Adicionar as colunas correspondentes a essa tabela
                            for _, row in df_columns[df_columns["tableName"] == table_name].iterrows():
                                row_cells = table.add_row().cells
                                for i, col in enumerate(columns[2:]):  # Ignorando "tableName" nos dados
                                    if i < len(row_cells):
                                        row_cells[i].text = str(row[col]) if col in row else ""
                                        row_cells[i].width = col_widths[i]  # 🔹 Também aplica nas células da linha
                                        row_cells[i]._tc.width = col_widths[i]

                            apply_table_style(table)  # Aplicar estilo na tabela

                    else:                      
                        # Adicionar cabe?alhos
                        hdr_cells = table.rows[0].cells
                        for i, header in enumerate(headers):
                            nome_formatado = doc_i18n["headers"].get(header, header)
                            hdr_cells[i].text = nome_formatado
                            hdr_cells[i].width = col_widths[i]
                            hdr_cells[i]._tc.width = col_widths[i]

                        for _, row in dataframes[key].iterrows():
                            row_cells = table.add_row().cells
                            for i, col in enumerate(columns):
                                if i < len(row_cells):
                                    row_cells[i].text = str(row[col]) if col in row else ""
                                    row_cells[i].width = col_widths[i]  # 🔹 Também aplica nas células da linha
                                    row_cells[i]._tc.width = col_widths[i]

                        apply_table_style(table)       
            
            # Ensure the directory exists
            dir_path = os.path.join(dataset_result_dir, "Documentacao")
            os.makedirs(dir_path, exist_ok=True)  # Cria a pasta de documentação
            
            file_path = f"{dir_path}/{dataset_name}.{doc_lang}.docx"
            doc.save(file_path)
            print(f"File {file_path} saved.")

        required_csv = "relationships.csv"
        for pbix_file_name in pbix_files_names:
            dataset_result_dir = output_plan["datasets"].get(pbix_file_name, resultado_dir)
            directory = os.path.join(dataset_result_dir, "Arquivos", pbix_file_name)
            if not os.path.exists(os.path.join(directory, required_csv)):
                print(f"Pulando documentação para {pbix_file_name}: extração não foi concluída (falta {required_csv}).")
                continue
            doc_t0 = time.monotonic()
            ai_before = (dataset_timings.get(pbix_file_name) or {}).get("ai_seconds", 0.0)
            try:
                save_measure_graph(pbix_file_name, directory)
            except Exception as e:
                print(f"Aviso: não foi possível gerar o grafo de medidas para {pbix_file_name}: {e}")
            caminho_csv = os.path.join(directory, "relationships.csv")
            pasta_documentacao = os.path.join(dataset_result_dir, "Documentacao")
            os.makedirs(pasta_documentacao, exist_ok=True)
            imagem_diagrama_path = gerar_diagrama(
                path_csv=caminho_csv,
                nome_base=pbix_file_name,
                pasta_documentacao=pasta_documentacao,
            )
            print(f"Processing report {pbix_file_name}")
            for doc_lang in documentation_languages:
                create_semantic_model_doc(
                    dataset_name=pbix_file_name,
                    doc_lang=doc_lang,
                    imagem_diagrama_path=imagem_diagrama_path,
                )
            doc_elapsed_total = max(0.0, time.monotonic() - doc_t0)
            ai_during = (dataset_timings.get(pbix_file_name) or {}).get("ai_seconds", 0.0) - ai_before
            doc_only = max(0.0, doc_elapsed_total - max(0.0, ai_during))
            bucket = dataset_timings.setdefault(
                pbix_file_name,
                {"extraction_seconds": 0.0, "ai_seconds": 0.0, "doc_seconds": 0.0},
            )
            bucket["doc_seconds"] = bucket.get("doc_seconds", 0.0) + doc_only

        print("All docx files were generated!")

    # Exec
    if selected_engine == EXTRACTION_ENGINE_PBIXRAY:
        PbixrayExtractionEngine().extract(
            pbix_folder,
            resultado_dir,
            language=fallback_lang,
            result_dirs_by_dataset=output_plan["datasets"],
            dataset_timings=dataset_timings,
        )
    else:
        get_info_pro_datasets(cmd, dax_query, ssas_dll, pbi_desktop)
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
        "root_result_path": resultado_dir,
        "dataset_result_paths": output_plan["dataset_result_paths"],
        "extraction_engine": selected_engine,
        "documentation_path": os.path.join(resultado_dir, "Documentacao"),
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
