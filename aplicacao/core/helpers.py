
import os
import json
import sys
import shutil
import glob
import requests
import tempfile
from pathlib import Path

try:
    import winreg
except ImportError:
    winreg = None  # type: ignore
from docx.shared import Pt, RGBColor
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from core.extraction_engines import normalize_extraction_engine

# Nome do ficheiro de configuração (caminho absoluto via get_config_file_path()).
CONFIG_FILE = "config.json"
USER_DATA_DIR_NAME = "PowerBI-Doc-Facil"

_legacy_migration_done = False

# Variáveis para os links (edite aqui com seus dados)
LINKEDIN_URL = "https://www.linkedin.com/in/pauloroosf/"
GITHUB_URL = "https://github.com/pauloroos"
EMAIL_URL = "mailto:pauloroosf@hotmail.com"
SITE_URL = "https://pauloroosf.dev"

# Definir caminho da logo (Substitua pelo caminho correto da sua imagem)
logo_url = "URL_LOGO"

# Valores padrão básicos (sem caminhos fixos de DAX/SSAS).
VALORES_PADRAO = {
    "cmd": "",
    "ssas_dll": "",
    "pbi_desktop": "",
    "logo_path": "",
    "graphviz_bin": "",
    "default_extraction_engine": "pbixray",
    "default_output_dir": "",
}

PROVAVEIS_CMD = [
    r"C:\Program Files\DAX Studio\dscmd.exe",
    r"C:\Program Files (x86)\DAX Studio\dscmd.exe",
]

PROVAVEIS_SSAS = [
    r"C:\Program Files\DAX Studio\bin\Microsoft.AnalysisServices.dll",
    r"C:\Program Files (x86)\DAX Studio\bin\Microsoft.AnalysisServices.dll",
]

# URLs dos ícones sociais
ICON_URLS = {
    "LinkedIn": "https://cdn-icons-png.flaticon.com/512/145/145807.png",
    "GitHub": "https://cdn-icons-png.flaticon.com/512/2111/2111432.png",  # Ícone branco do GitHub
    "E-mail": "https://cdn-icons-png.flaticon.com/512/552/552486.png",  # Ícone de email genérico
    "Site": "https://cdn-icons-png.flaticon.com/512/3178/3178285.png"  # Ícone branco para sites
}


# Traduções para o português
titulos_pt = {
    "Columns": "Colunas",
    "Partitions": "Partições",
    "Relationships": "Relacionamentos",
    "Measures": "Medidas",
    "Calculation Groups": "Grupos de Cálculo",
    "Parameters": "Parâmetros"
}
headers_pt = {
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
}


def get_user_data_dir() -> str:
    """
    Diretório persistente para config.json, providers, web_auth e base SQLite.

    - Empacotado (PyInstaller): %LOCALAPPDATA%\\PowerBI-Doc-Facil (Windows).
    - Desenvolvimento: pasta `aplicacao/` do repositório.
    """
    global _legacy_migration_done
    if getattr(sys, "frozen", False):
        if sys.platform == "win32":
            base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or os.path.expanduser("~")
        else:
            base = os.path.join(os.path.expanduser("~"), ".local", "share")
        path = os.path.join(base, USER_DATA_DIR_NAME)
    else:
        path = os.path.dirname(os.path.dirname(__file__))
    os.makedirs(path, exist_ok=True)
    if not _legacy_migration_done:
        _migrate_legacy_user_files(path)
        _legacy_migration_done = True
    return path


def _migrate_legacy_user_files(user_dir: str) -> None:
    """Copia ficheiros antigos do diretório do .exe (instalação legada) para o diretório de dados."""
    if not getattr(sys, "frozen", False):
        return
    names = ("config.json", "providers.json", "web_auth.json", "doc_facil.db")
    exe_dir = os.path.dirname(sys.executable)
    for name in names:
        dest = os.path.join(user_dir, name)
        if os.path.isfile(dest):
            continue
        src = os.path.join(exe_dir, name)
        if os.path.isfile(src):
            try:
                shutil.copy2(src, dest)
            except OSError:
                pass


def get_config_file_path() -> str:
    return os.path.join(get_user_data_dir(), CONFIG_FILE)


def get_web_auth_path() -> str:
    return os.path.join(get_user_data_dir(), "web_auth.json")


def get_hub_sync_queue_path() -> str:
    return os.path.join(get_user_data_dir(), "hub_sync_queue.json")


def _find_pbidesktop_from_registry() -> str:
    """Tenta obter o caminho do instalador clássico via registo de desinstalação (Windows)."""
    if sys.platform != "win32" or not winreg:
        return ""
    uninstall_roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    for hive, subpath in uninstall_roots:
        try:
            with winreg.OpenKey(hive, subpath) as key:
                i = 0
                while True:
                    try:
                        sk = winreg.EnumKey(key, i)
                    except OSError:
                        break
                    i += 1
                    try:
                        with winreg.OpenKey(key, sk) as sub:
                            try:
                                disp = winreg.QueryValueEx(sub, "DisplayName")[0]
                            except OSError:
                                continue
                            if not isinstance(disp, str) or "Power BI Desktop" not in disp:
                                continue
                            for vn in ("InstallLocation", "DisplayIcon"):
                                try:
                                    raw = winreg.QueryValueEx(sub, vn)[0]
                                except OSError:
                                    continue
                                if not raw or not isinstance(raw, str):
                                    continue
                                candidate = raw.split(",")[0].strip().strip('"')
                                if candidate.lower().endswith("pbidesktop.exe") and os.path.isfile(candidate):
                                    return candidate
                                if os.path.isdir(candidate):
                                    exe = os.path.join(candidate, "bin", "PBIDesktop.exe")
                                    if os.path.isfile(exe):
                                        return exe
                                    exe2 = os.path.join(candidate, "PBIDesktop.exe")
                                    if os.path.isfile(exe2):
                                        return exe2
                    except OSError:
                        continue
        except OSError:
            continue
    return ""


def _autodetect_pbi_desktop() -> str:
    """Ordem: instalador MSI típico, registo, Microsoft Store (ficheiro mais recente)."""
    fixed = r"C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe"
    if os.path.isfile(fixed):
        return fixed
    reg_path = _find_pbidesktop_from_registry()
    if reg_path:
        return reg_path
    pattern = r"C:\Program Files\WindowsApps\Microsoft.MicrosoftPowerBIDesktop_*\bin\PBIDesktop.exe"
    matches = [m for m in glob.glob(pattern) if os.path.isfile(m)]
    if matches:
        return max(matches, key=lambda p: os.path.getmtime(p))
    return ""


def _find_first_existing_path(candidates):
    for path in candidates:
        if "*" in path:
            matches = [m for m in glob.glob(path) if os.path.isfile(m)]
            if not matches:
                continue
            matches.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            return matches[0]
        elif os.path.isfile(path):
            return path
    return ""


def _build_detected_defaults():
    config = VALORES_PADRAO.copy()
    config["cmd"] = _find_first_existing_path(PROVAVEIS_CMD)
    config["ssas_dll"] = _find_first_existing_path(PROVAVEIS_SSAS)
    config["pbi_desktop"] = _autodetect_pbi_desktop()
    return config


def _merge_defaults(data):
    merged = VALORES_PADRAO.copy()
    if isinstance(data, dict):
        for key in VALORES_PADRAO:
            if key not in data:
                continue
            value = data.get(key, "")
            if key == "default_extraction_engine":
                merged[key] = normalize_extraction_engine(value if isinstance(value, str) else None)
            else:
                merged[key] = value if isinstance(value, str) else ""
    merged["default_extraction_engine"] = normalize_extraction_engine(merged.get("default_extraction_engine"))
    return merged


def get_portable_daxstudio_dir() -> str:
    path = os.path.join(get_base_path(), "daxstudio-portable")
    return path if os.path.isdir(path) else ""


def get_portable_daxstudio_bin_dir() -> str:
    portable_dir = get_portable_daxstudio_dir()
    if not portable_dir:
        return ""
    path = os.path.join(portable_dir, "bin")
    return path if os.path.isdir(path) else ""


def get_portable_daxstudio_cmd() -> str:
    portable_dir = get_portable_daxstudio_dir()
    if not portable_dir:
        return ""
    path = os.path.join(portable_dir, "dscmd.exe")
    return path if os.path.isfile(path) else ""


def get_portable_ssas_dll() -> str:
    portable_bin_dir = get_portable_daxstudio_bin_dir()
    if not portable_bin_dir:
        return ""
    path = os.path.join(portable_bin_dir, "Microsoft.AnalysisServices.dll")
    return path if os.path.isfile(path) else ""


def get_portable_graphviz_bin() -> str:
    path = os.path.join(get_base_path(), "graphviz-portable", "bin")
    dot_path = os.path.join(path, "dot.exe")
    return path if os.path.isdir(path) and os.path.isfile(dot_path) else ""


def ensure_embedded_dependency_paths():
    current_path = os.environ.get("PATH", "")
    extra_paths = []

    dax_dir = get_portable_daxstudio_dir()
    dax_bin_dir = get_portable_daxstudio_bin_dir()

    # Por padrão usa o Graphviz portátil embutido;
    # se o usuário configurou manualmente um bin válido em config.json,
    # priorizamos esse caminho.
    graphviz_bin = get_portable_graphviz_bin()
    try:
        raw_cfg = carregar_config_bruto()
        cfg_bin = raw_cfg.get("graphviz_bin") or ""
        dot_path = os.path.join(cfg_bin, "dot.exe")
        if cfg_bin and os.path.isdir(cfg_bin) and os.path.isfile(dot_path):
            graphviz_bin = cfg_bin
    except Exception:
        pass

    if dax_dir and dax_dir not in current_path:
        extra_paths.append(dax_dir)
    if dax_bin_dir and dax_bin_dir not in current_path:
        extra_paths.append(dax_bin_dir)
    if graphviz_bin and graphviz_bin not in current_path:
        extra_paths.append(graphviz_bin)

    if extra_paths:
        os.environ["PATH"] = os.pathsep.join(extra_paths + [current_path]) if current_path else os.pathsep.join(extra_paths)

    return {
        "daxstudio_dir": dax_dir,
        "daxstudio_bin_dir": dax_bin_dir,
        "graphviz_bin": graphviz_bin,
    }


def resolve_dependency_paths(config=None):
    raw_config = _merge_defaults(config)

    portable_cmd = get_portable_daxstudio_cmd()
    portable_ssas = get_portable_ssas_dll()
    portable_graphviz_bin = get_portable_graphviz_bin()

    detected_defaults = _build_detected_defaults()

    cmd = portable_cmd
    if not cmd and os.path.isfile(raw_config["cmd"]):
        cmd = raw_config["cmd"]
    if not cmd:
        cmd = detected_defaults["cmd"]

    ssas_dll = portable_ssas
    if not ssas_dll and os.path.isfile(raw_config["ssas_dll"]):
        ssas_dll = raw_config["ssas_dll"]
    if not ssas_dll:
        ssas_dll = detected_defaults["ssas_dll"]

    pbi_desktop = raw_config["pbi_desktop"] if os.path.isfile(raw_config["pbi_desktop"]) else ""
    if not pbi_desktop:
        pbi_desktop = detected_defaults["pbi_desktop"]

    logo_path = raw_config["logo_path"]
    default_extraction_engine = normalize_extraction_engine(raw_config.get("default_extraction_engine"))
    default_output_dir = raw_config.get("default_output_dir", "")

    graphviz_bin = ""
    raw_graphviz_bin = raw_config.get("graphviz_bin") or ""
    if raw_graphviz_bin:
        dot_path = os.path.join(raw_graphviz_bin, "dot.exe")
        if os.path.isdir(raw_graphviz_bin) and os.path.isfile(dot_path):
            graphviz_bin = raw_graphviz_bin
    if not graphviz_bin:
        graphviz_bin = portable_graphviz_bin

    return {
        "cmd": cmd,
        "ssas_dll": ssas_dll,
        "pbi_desktop": pbi_desktop,
        "logo_path": logo_path,
        "graphviz_bin": graphviz_bin,
        "default_extraction_engine": default_extraction_engine,
        "default_output_dir": default_output_dir,
        "sources": {
            "cmd": "portable" if portable_cmd else ("config" if os.path.isfile(raw_config["cmd"]) else ("system" if detected_defaults["cmd"] else "")),
            "ssas_dll": "portable" if portable_ssas else ("config" if os.path.isfile(raw_config["ssas_dll"]) else ("system" if detected_defaults["ssas_dll"] else "")),
            "pbi_desktop": "config" if os.path.isfile(raw_config["pbi_desktop"]) else ("system" if detected_defaults["pbi_desktop"] else ""),
            "logo_path": "config" if logo_path else "",
            "graphviz_bin": "config"
            if graphviz_bin and graphviz_bin == raw_graphviz_bin
            else ("portable" if portable_graphviz_bin else ""),
        },
    }


def carregar_config_bruto():
    """
    Carrega o config.json salvo pelo usuário, preenchendo chaves ausentes.

    Se o arquivo não existir, cria um config inicial com autodetecção básica
    para manter a experiência da primeira execução.
    """
    path = get_config_file_path()
    if not os.path.exists(path):
        config = _build_detected_defaults()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4)
        return config.copy()

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return _merge_defaults(data)


# Carregar configuração do JSON
def carregar_config():
    """
    Retorna a configuração efetiva da aplicação.

    Prioridade de resolução:
    1. binários portáteis embutidos
    2. caminhos válidos salvos em config.json
    3. autodetecção de instalações padrão do Windows
    """
    config = resolve_dependency_paths(carregar_config_bruto())
    ensure_embedded_dependency_paths()
    return {
        "cmd": config["cmd"],
        "ssas_dll": config["ssas_dll"],
        "pbi_desktop": config["pbi_desktop"],
        "logo_path": config["logo_path"],
        "graphviz_bin": config["graphviz_bin"],
        "default_extraction_engine": config["default_extraction_engine"],
        "default_output_dir": config["default_output_dir"],
    }

# Salvar configuração no JSON
def salvar_config(config):
    path = get_config_file_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(_merge_defaults(config), file, indent=4)

# Formatar texto Gerador pela IA
def _strip_inline_markdown(texto: str) -> str:
    """Remove a marcação **negrito** mantendo só o conteúdo textual.

    Usado para cabeçalhos, onde o estilo do heading já dá o destaque visual
    e não queremos rastros literais de '**' no Word.
    """
    if not texto:
        return ""
    out = []
    i = 0
    while i < len(texto):
        if texto[i:i + 2] == "**":
            j = texto.find("**", i + 2)
            if j == -1:
                out.append(texto[i:])
                break
            out.append(texto[i + 2:j])
            i = j + 2
        else:
            out.append(texto[i])
            i += 1
    return "".join(out)


def _add_formatted_runs(paragraph, conteudo: str) -> None:
    """Adiciona runs em ``paragraph`` interpretando **negrito** no markdown."""
    i = 0
    while i < len(conteudo):
        if conteudo[i:i + 2] == "**":
            i += 2
            negrito_texto = ""
            while i < len(conteudo) and conteudo[i:i + 2] != "**":
                negrito_texto += conteudo[i]
                i += 1
            i += 2  # pular os ** finais
            run = paragraph.add_run(negrito_texto)
            run.bold = True
        else:
            paragraph.add_run(conteudo[i])
            i += 1


def add_texto_formatado(doc, texto):
    """Renderiza texto markdown gerado pela IA como blocos do Word.

    Suporta:
      - ``# Título``    → Heading 2
      - ``## Título``   → Heading 3 (padrão das 5 seções do Overview)
      - ``### Título``  → Heading 4
      - ``* item`` ou ``- item`` → bullet
      - ``**negrito**`` dentro do conteúdo
      - demais linhas → parágrafo justificado
    """
    if not texto:
        return

    texto = texto.replace("`", "'")  # Substituir crase por aspas simples

    linhas = texto.splitlines()
    for linha in linhas:
        linha = linha.strip()
        if not linha:
            continue

        # Cabeçalhos markdown viram headings reais do Word.
        # Verificar do mais específico (###) para o mais genérico (#)
        # para evitar que '## ' bata na regra de '# '.
        if linha.startswith("### "):
            doc.add_heading(_strip_inline_markdown(linha[4:].strip()), level=4)
            continue
        if linha.startswith("## "):
            doc.add_heading(_strip_inline_markdown(linha[3:].strip()), level=3)
            continue
        if linha.startswith("# "):
            doc.add_heading(_strip_inline_markdown(linha[2:].strip()), level=2)
            continue

        if linha.startswith("* ") or linha.startswith("- "):
            item = doc.add_paragraph(style="List Bullet")
            conteudo = linha[2:]
        else:
            item = doc.add_paragraph()
            conteudo = linha

        item.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
        _add_formatted_runs(item, conteudo)

# Dowload do logo
def download_logo(url):
    response = requests.get(url, stream=True)
    if response.status_code == 200:
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        with open(temp_file.name, "wb") as f:
            for chunk in response.iter_content(1024):
                f.write(chunk)
        return temp_file.name
    return None

# Normalizar caminho (evita erro em pastas OneDrive com barras mistas / e \)
def normalize_path(path: str) -> str:
    """Normaliza um caminho para o formato do SO, com separadores consistentes."""
    if not path or not path.strip():
        return path
    try:
        return str(Path(path).resolve())
    except (OSError, RuntimeError):
        return str(Path(path).normpath())


# Obter caminho base
def get_base_path() -> str:
    """
    Retorna o diretório base da aplicação.

    - Em modo empacotado (PyInstaller), usa sys._MEIPASS (raiz dos dados),
      que é onde colocamos pastas como `daxstudio-portable` e
      `graphviz-portable`.
    - Em modo desenvolvimento, parte do diretório deste arquivo
      (`aplicacao/core/helpers.py`) e sobe um nível para chegar em
      `aplicacao/`, onde também ficam essas pastas.
    """
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(sys.executable)
        if any(
            os.path.isdir(os.path.join(exe_dir, folder))
            for folder in ("daxstudio-portable", "graphviz-portable", "assets")
        ):
            return exe_dir
        return sys._MEIPASS
    # helpers.py fica em aplicacao/core → sobe para aplicacao/
    return os.path.dirname(os.path.dirname(__file__))

# Função para centralizar a janela
def centralizar_janela(janela, largura, altura):
    """Centraliza a janela no meio da tela."""
    janela.update_idletasks()  # Atualiza a geometria da janela
    w_screen = janela.winfo_screenwidth()
    h_screen = janela.winfo_screenheight()
    x = (w_screen - largura) // 2
    y = (h_screen - altura) // 2
    janela.geometry(f"{largura}x{altura}+{x}+{y}")  # Largura x Altura + X + Y


def set_heading_font_size(paragraph, font_size):
    for run in paragraph.runs:
        run.font.size = Pt(font_size)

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
