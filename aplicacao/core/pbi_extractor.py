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
from docx import Document
from docx.shared import Inches  # Import necessário para ajustar o tamanho da imagem
from docx.shared import Pt, Cm
from docx.shared import RGBColor
from docx.oxml import parse_xml
from docx.oxml import OxmlElement, ns
from docx.oxml.ns import nsdecls
from datetime import datetime
from pathlib import Path
import re
from docx.shared import Cm
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT

from core.helpers import *
from core.ai_description import gerar_descricao_ia
from core.diagram_generator import *
from core.localization import get_doc_translations, get_error_message, normalize_language

# Função para processar arquivos PBIX
def processar_pbix(pasta_pbix, use_ai=True, provider_config_id=None, extra_prompt=None, language="pt-BR"):
    # Normaliza o caminho (evita barras mistas em pastas OneDrive/Windows)
    pasta_pbix = normalize_path(pasta_pbix)
    language = normalize_language(language)
    doc_i18n = get_doc_translations(language)
    # Path Power BI Files
    pbix_folder = pasta_pbix
    
    # Carregar arquivo config e Atribuindo às variáveis
    ensure_embedded_dependency_paths()
    config = carregar_config()
    cmd = config.get("cmd", "")
    ssas_dll = config.get("ssas_dll", "")
    pbi_desktop = config.get("pbi_desktop", "")
    logo_path = config.get("logo_path", "")
    dax_workdir = os.path.dirname(cmd) if cmd else None

    if not cmd or not os.path.isfile(cmd):
        raise RuntimeError(get_error_message("config_dax_missing", language))

    if not pbi_desktop or not os.path.isfile(pbi_desktop):
        raise RuntimeError(get_error_message("config_pbi_missing", language))

    # Create the folder "results" if it does not exist
    resultado_dir = os.path.join(pasta_pbix, "Resultado")
    os.makedirs(resultado_dir, exist_ok=True)  # Cria a pasta "Resultado" se não existir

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

        # Iterate through each workspace
        for pbix_file_name in pbix_files_names:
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
                    continue  # Skip this, try next
            else:
                print("No server found. Skipping this report.")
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

            
            # Wait for the process to actually terminate before opening the next file
            time.sleep(5)
            wait_for_powerbi_to_close()


        print("Processing completed all pbix files in local folder.")

    def create_documentation():
        def create_semantic_model_doc(dataset_name):
            output_dir = os.path.join(resultado_dir, "Arquivos", pbix_file_name)
            directory = os.path.join(resultado_dir, "Arquivos", dataset_name)
            doc = Document()
            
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
                run.add_picture(logo_to_use, width=Inches(1))  # Ajuste o tamanho conforme necessário
                

            # Inserir o título na célula da direita
            hdr_cells[1].paragraphs[0].add_run(doc_i18n["title"]).bold = True
            hdr_cells[1].paragraphs[0].alignment = 2  # Alinhar à direita (2 = RIGHT)

            # Ajustar a largura das células para evitar sobreposição
            hdr_cells[0].width = Inches(2)  # Largura da célula da logo
            hdr_cells[1].width = Inches(6)  # Largura da célula do título
            
            
            # Ajustar as margens do documento
            sections = doc.sections
            for section in sections:
                section.top_margin = Cm(0)
                section.bottom_margin = Cm(0)
                section.left_margin = Cm(1)
                section.right_margin = Cm(1)
                
                # Criar rodapé
                footer = section.footer
                footer_paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
                
                # Adicionar a data de geração do documento
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                footer_paragraph.text = f"Documento gerado em: {now}"
                footer_paragraph.alignment = 2
                footer_paragraph.style.font.size = Pt(6)

            # Custom Style
            style = doc.styles['Normal']
            style.font.name = 'Segoe UI'
            style.font.size = Pt(10)
            style.paragraph_format.space_after = Pt(2)
            
            # Ajustar tamanho da fonte dos títulos manualmente
            def set_heading_font_size(paragraph, font_size):
                """Modifica o tamanho da fonte de um título."""
                for run in paragraph.runs:
                    run.font.size = Pt(font_size)
                    
            # Main Title
            # doc.add_heading("Semantic Model Technical Documentation", level=1)
            # titulo = doc.add_heading("Documentação Técnica do Modelo Semantico", level=1)
            # set_heading_font_size(titulo, 16)  # Definir fonte 16 para o título principal
            
            # Criar a capa
            titulo_capa = doc.add_paragraph()
            titulo_capa.alignment = 1  # Centralizado
            titulo_run = titulo_capa.add_run(f"\n\n\n\n\n\n{doc_i18n['title']}\n\n")
            titulo_run.bold = True
            titulo_run.font.size = Pt(22)

            # Buscar o nome do modelo para exibir abaixo do título
            modelo_nome = dataset_name  # O nome do modelo é passado como parâmetro

            modelo_run = titulo_capa.add_run(f"{modelo_nome}")
            modelo_run.font.size = Pt(16)

            # Adicionar uma quebra de página após a capa
            doc.add_page_break()
            
            # Criar a se??o "Sobre esta Documenta??o"
            doc.add_heading(doc_i18n["about_title"], level=1)

            doc.add_paragraph(doc_i18n["about_intro"])

            doc.add_heading(doc_i18n["overview_section_numbered"], level=2)
            doc.add_paragraph(doc_i18n["overview_section_description"])

            doc.add_heading(doc_i18n["diagram_section_numbered"], level=2)
            doc.add_paragraph(doc_i18n["diagram_section_description"])

            doc.add_heading(doc_i18n["columns_section_numbered"], level=2)
            doc.add_paragraph(doc_i18n["columns_section_description"])

            doc.add_heading(doc_i18n["measures_section_numbered"], level=2)
            doc.add_paragraph(doc_i18n["measures_section_description"])

            doc.add_heading(doc_i18n["relationships_section_numbered"], level=2)
            doc.add_paragraph(doc_i18n["relationships_section_description"])

            doc.add_heading(doc_i18n["partitions_section_numbered"], level=2)
            doc.add_paragraph(doc_i18n["partitions_section_description"])

            doc.add_heading(doc_i18n["parameters_section_numbered"], level=2)
            doc.add_paragraph(doc_i18n["parameters_section_description"])
            
            
            # Adicionar uma quebra de página após a explicação
            doc.add_page_break()         
            
            # Overview
            subtitulo = doc.add_heading(doc_i18n["overview_title"], level=2)
            set_heading_font_size(subtitulo, 14)  # Definir fonte 14
            doc.add_paragraph(doc_i18n["semantic_model_label"].format(dataset=dataset_name))
            doc.add_paragraph(doc_i18n["overview_summary"])
            
            # 🔹 Gerar a descrição via IA (ou apenas metadados)
            if use_ai:
                try:
                    from core import config_providers
                    from core import ai_providers
                    cfg_id = provider_config_id or config_providers.get_default_config_id()
                    config = config_providers.get_config_by_id(cfg_id) if cfg_id else None
                    if config:
                        descricao_ia = ai_providers.generate(directory, config, extra_prompt, language=language)
                    else:
                        descricao_ia = gerar_descricao_ia(directory, language=language)
                except Exception as e:
                    descricao_ia = get_error_message("ai_generation_error", language, error=e)
                if descricao_ia.startswith("?"):
                    descricao_ia = get_error_message("description_unavailable", language)
            else:
                descricao_ia = get_error_message("metadata_only", language)

            # 🔹 Adicionar ao documento (como parágrafo separado)
            doc.add_paragraph(doc_i18n["ai_description_label"], style="Intense Quote")
            add_texto_formatado(doc, descricao_ia)
            # doc.add_paragraph(descricao_ia)            
            
            # 🔹 Adiciona uma nova página para o diagrama
            doc.add_page_break()
            doc.add_heading(doc_i18n["diagram_title"], level=1)

            # 🔹 Gera a imagem do diagrama
            caminho_csv = os.path.join(directory, "relationships.csv")
            pasta_documentacao = os.path.join(resultado_dir, "Documentacao")
            imagem_diagrama = gerar_diagrama(
                path_csv=caminho_csv,
                nome_base=dataset_name,
                pasta_documentacao=pasta_documentacao
            )

            # 🔹 Insere a imagem no documento com redimensionamento proporcional (máx 20x22 cm)
            if os.path.exists(imagem_diagrama):
                img = Image.open(imagem_diagrama)
                w_px, h_px = img.size
                dpi = 96  # padrão comum
                w_cm = w_px / dpi * 2.54
                h_cm = h_px / dpi * 2.54

                max_w = 20
                max_h = 22
                escala = min(max_w / w_cm, max_h / h_cm)

                largura_final = w_cm * escala
                altura_final = h_cm * escala

                paragrafo = doc.add_paragraph()
                paragrafo.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
                run = paragrafo.add_run()
                run.add_picture(imagem_diagrama, width=Cm(largura_final), height=Cm(altura_final))
                        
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

            # Apply style tables
            def apply_table_style(table):
                for i, row in enumerate(table.rows):
                    for cell in row.cells:
                        if cell.paragraphs:
                            if i == 0:
                                cell.paragraphs[0].runs[0].font.size = Pt(9)
                                cell.paragraphs[0].runs[0].font.bold = True
                                cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(225, 225, 225)
                            else:
                                cell.paragraphs[0].runs[0].font.size = Pt(8)
                            
                        if i == 0:
                            cell._element.get_or_add_tcPr().append(parse_xml(r'<w:shd {} w:fill="3E3E61"/>'.format(nsdecls('w'))))
                        elif i % 2 == 0:
                            cell._element.get_or_add_tcPr().append(parse_xml(r'<w:shd {} w:fill="F3F3F3"/>'.format(nsdecls('w'))))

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
                    subtitulo = doc.add_heading(titulo_formatado, level=2)
                    set_heading_font_size(subtitulo, 14)
                    table = doc.add_table(rows=1, cols=len(headers))
                    table.autofit = False
                    # Set column widths
                    
                    if key == "Partitions":
                        col_widths = [Cm(6), Cm(2), Cm(12)]  # Ajuste conforme necessário
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]
                        # table.columns[0].width = Cm(1)  # Table
                        # table.columns[1].width = Cm(1)  # Type
                        # table.columns[2].width = Cm(48)  # Query

                    elif key == "Relationships":
                        col_widths = [Cm(15), Cm(2), Cm(3)]  # Ajuste conforme necessário
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]
                        # table.columns[0].width = Cm(24)  # Relationship
                        # table.columns[1].width = Cm(1)  # isActive
                        # table.columns[2].width = Cm(1)  # isBidirectional

                    elif key == "Measures":
                        col_widths = [Cm(3), Cm(11), Cm(3), Cm(3)]  # Ajuste conforme necessário
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]
                        # table.columns[0].width = Cm(2)  # Name
                        # table.columns[1].width = Cm(36)  # Expression
                        # table.columns[2].width = Cm(36)  # Description
                        # table.columns[3].width = Cm(2)  # Format

                    elif key == "Calculation Groups":
                        col_widths = [Cm(2), Cm(2), Cm(13), Cm(1), Cm(2)]  # Ajuste conforme necessário
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]
                        # table.columns[0].width = Cm(2)  # Group
                        # table.columns[1].width = Cm(2)  # Item
                        # table.columns[2].width = Cm(36)  # Expression
                        # table.columns[3].width = Cm(1)  # Ordinal
                        # table.columns[4].width = Cm(2)  # Format

                    elif key == "Parameters":
                        col_widths = [Cm(3), Cm(6), Cm(11)]  # Ajuste conforme necessário
                        for i, column in enumerate(table.columns):
                            column.width = col_widths[i]
                        # table.columns[0].width = Cm(1)  # Name
                        # table.columns[1].width = Cm(3)  # Description
                        # table.columns[2].width = Cm(36)  # Expression
                        
                    if key == "Columns":
                        # Agrupar as colunas por tabela
                        df_columns = dataframes[key]
                        tables = [
                            table for table in df_columns["tableName"].unique()
                            if not (table.startswith("DateTableTemplate") or table.startswith("LocalDateTable"))
                        ] # Obtém os nomes das tabelas únicas

                        for table_name in tables:
                            titulo_tabela = doc.add_heading(table_name, level=3)  # Subtítulo para cada tabela
                            set_heading_font_size(titulo_tabela, 12)  # Definir fonte 11
                            
                            # Obter a descrição da tabela antes de criar a tabela
                            table_description = df_columns[df_columns["tableName"] == table_name]["tableDescription"].iloc[0] if "tableDescription" in df_columns.columns else ""
                            
                            # Adiciona a linha de descri??o antes da tabela
                            descricao_paragrafo = doc.add_paragraph()
                            descricao_paragrafo.add_run(doc_i18n["table_description_label"]).bold = True # Adiciona negrito
                            descricao_paragrafo.add_run(table_description)  # Concatenar a descri??o
                                
                            table = doc.add_table(rows=1, cols=len(headers) - 2)  # Criar tabela sem a coluna "tableName" e "tableDescription"
                            table.autofit = False
                            
                            # Ajustar largura das colunas de forma padronizada
                            col_widths = [Cm(6), Cm(3), Cm(3), Cm(8)]  # Ajuste conforme necess?rio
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
            dir_path = os.path.join(resultado_dir, "Documentacao")
            os.makedirs(dir_path, exist_ok=True)  # Cria a pasta de documentação
            
            file_path = f"{dir_path}/{dataset_name}.docx"
            doc.save(file_path)
            print(f"File {file_path} saved.")

        required_csv = "relationships.csv"
        for pbix_file_name in pbix_files_names:
            directory = os.path.join(resultado_dir, "Arquivos", pbix_file_name)
            if not os.path.exists(os.path.join(directory, required_csv)):
                print(f"Pulando documentação para {pbix_file_name}: extração não foi concluída (falta {required_csv}).")
                continue
            print(f"Processing report {pbix_file_name}")
            create_semantic_model_doc(dataset_name=pbix_file_name)

        print("All docx files were generated!")

    # Exec
    pbix_files_names = [os.path.splitext(f)[0] for f in os.listdir(pbix_folder) if f.endswith('.pbix')]
    get_info_pro_datasets(cmd, dax_query, ssas_dll, pbi_desktop)
    create_documentation()

    # Salvar metadados da execução (para envio à versão / auditoria)
    resultado_dir = os.path.join(pasta_pbix, "Resultado")
    metadata = {
        "timestamp": datetime.now().isoformat(),
        "use_ai": use_ai,
        "provider_config_id": provider_config_id,
        "datasets": list(pbix_files_names),
        "documentation_path": os.path.join(resultado_dir, "Documentacao"),
        "arquivos_path": os.path.join(resultado_dir, "Arquivos"),
    }
    meta_path = os.path.join(resultado_dir, "metadata_run.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
