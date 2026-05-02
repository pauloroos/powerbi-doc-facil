"""
Tema visual e utilitários OOXML para documentação Word gerada automaticamente.

Exportação alternativa (não implementada): PDF com layout tipo web — WeasyPrint ou
headless Chromium (Playwright/puppeteer) exigem dependências pesadas no instalador
Windows; Pandoc (HTML/MD → DOCX) precisa do binário no PATH; DOCX → PDF fiel via
automação COM do Word requer Microsoft Office instalado.
"""
from __future__ import annotations

import os
from datetime import datetime

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_LINE_SPACING, WD_PARAGRAPH_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Inches, Pt, RGBColor

# --- Tipografia (Segoe UI alinhada ao ecossistema Windows / produto) ---
DOC_FONT = "Segoe UI"
PT_BODY = 11
PT_H1 = 20
PT_H2 = 15
PT_H3 = 13
PT_TABLE_HEADER = 10
PT_TABLE_BODY = 9
PT_CAPTION = 9
PT_FOOTER = 8
PT_COVER_TITLE = 26
PT_COVER_MODEL = 18

# Paleta: azul-acinzentado corporativo + neutros
COLOR_TEXT = RGBColor(0x2C, 0x33, 0x40)
COLOR_HEADING = RGBColor(0x1E, 0x29, 0x3B)
COLOR_HEADER_BG = RGBColor(0x3D, 0x4F, 0x6D)
COLOR_HEADER_TEXT = RGBColor(0xFF, 0xFF, 0xFF)
COLOR_ROW_ALT = RGBColor(0xF4, 0xF6, 0xF9)
COLOR_ACCENT = RGBColor(0x4A, 0x67, 0xA1)

# Tuplas para sombras OOXML (w:fill)
TUPLE_HEADER_BG = (0x3D, 0x4F, 0x6D)
TUPLE_ROW_ALT = (0xF4, 0xF6, 0xF9)
TUPLE_ACCENT = (0x4A, 0x67, 0xA1)
TUPLE_BORDER = (0xC8, 0xD0, 0xDC)

MARGIN_TOP_CM = 2.0
MARGIN_BOTTOM_CM = 2.0
# Margens laterais mais estreitas para ganhar largura útil (retrato e paisagem).
MARGIN_SIDE_CM = 1.15

# Logo no cabeçalho: altura máxima (largura proporcional) para não inflar o header.
HEADER_LOGO_MAX_HEIGHT = Cm(0.75)

# Largura útil das tabelas em paisagem como fração da área (evita estourar a página).
TABLE_WIDTH_FRAC = 0.97


def _hex_rgb(rgb: tuple[int, int, int]) -> str:
    return "".join(f"{c:02X}" for c in rgb)


def configure_document_styles(doc: Document) -> None:
    """Ajusta Normal e Heading 1–3 para leitura longa e hierarquia consistente."""
    normal = doc.styles["Normal"]
    normal.font.name = DOC_FONT
    normal.font.size = Pt(PT_BODY)
    normal.font.color.rgb = COLOR_TEXT
    nf = normal.paragraph_format
    nf.space_after = Pt(4)
    nf.space_before = Pt(0)
    nf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    nf.line_spacing = 1.05
    nf.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY

    for quote_name in ("Intense Quote", "Quote"):
        try:
            q = doc.styles[quote_name]
            q.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
        except KeyError:
            pass

    levels = [
        ("Heading 1", PT_H1, Pt(18), Pt(10)),
        ("Heading 2", PT_H2, Pt(10), Pt(6)),
        ("Heading 3", PT_H3, Pt(8), Pt(4)),
    ]
    for name, size, before, after in levels:
        st = doc.styles[name]
        st.font.name = DOC_FONT
        st.font.color.rgb = COLOR_HEADING
        st.font.bold = True
        st.font.size = Pt(size)
        st.paragraph_format.space_before = before
        st.paragraph_format.space_after = after
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.LEFT

    for lst in ("List Bullet", "List Number"):
        try:
            lp = doc.styles[lst]
            lp.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
        except KeyError:
            pass


def set_section_margins(section) -> None:
    section.top_margin = Cm(MARGIN_TOP_CM)
    section.bottom_margin = Cm(MARGIN_BOTTOM_CM)
    section.left_margin = Cm(MARGIN_SIDE_CM)
    section.right_margin = Cm(MARGIN_SIDE_CM)


def set_section_landscape(section) -> None:
    """A4 em paisagem: troca orientação e dimensões da página da seção."""
    new_width, new_height = section.page_height, section.page_width
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = new_width
    section.page_height = new_height


def section_content_width_cm(section) -> float:
    """Largura útil entre margens (cm)."""
    return float(section.page_width.cm - section.left_margin.cm - section.right_margin.cm)


def section_content_height_cm(section) -> float:
    """Altura útil entre margens (cm)."""
    return float(section.page_height.cm - section.top_margin.cm - section.bottom_margin.cm)


def scale_col_widths(parts: list[float], total_cm: float) -> list[Cm]:
    """Escala larguras relativas para somar `total_cm` (evita tabela wider que a página)."""
    s = sum(parts) or 1.0
    return [Cm(p / s * total_cm) for p in parts]


def link_section_header_to_previous(section) -> None:
    """Repete o cabeçalho da seção anterior (logo + título)."""
    hdr = section.header
    if hasattr(hdr, "is_linked_to_previous"):
        hdr.is_linked_to_previous = True


def _clear_header_footer_content(part) -> None:
    """Esvazia parágrafos/tabelas de um header/footer mantendo um parágrafo vazio."""
    if part is None:
        return
    el = getattr(part, "_element", None)
    if el is None:
        return
    for child in list(el):
        tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
        if tag in ("p", "tbl"):
            el.remove(child)
    try:
        part.add_paragraph()
    except Exception:
        pass


def configure_cover_page_without_header(section) -> None:
    """Faz a primeira página da seção (capa) ficar sem cabeçalho nem rodapé.

    Usa o atributo ``w:titlePg`` no ``w:sectPr`` (different first page) e
    limpa o conteúdo de ``first_page_header``/``first_page_footer`` para que a
    capa fique livre. As demais páginas continuam usando o header/footer
    padrão da seção.
    """
    try:
        section.different_first_page_header_footer = True
    except AttributeError:
        sectPr = section._sectPr
        existing = sectPr.find(qn("w:titlePg"))
        if existing is None:
            title_pg = OxmlElement("w:titlePg")
            sectPr.append(title_pg)

    _clear_header_footer_content(getattr(section, "first_page_header", None))
    _clear_header_footer_content(getattr(section, "first_page_footer", None))


def clear_template_body(doc: Document) -> None:
    """Remove parágrafos/tabelas do corpo mantendo sectPr (documento base estilizado)."""
    body = doc.element.body
    for el in list(body):
        tag = el.tag.split("}")[-1] if "}" in el.tag else el.tag
        if tag in ("p", "tbl"):
            body.remove(el)


def get_documentation_template_path() -> str | None:
    from core.helpers import get_base_path

    path = os.path.join(get_base_path(), "assets", "documentation_template.docx")
    return path if os.path.isfile(path) else None


def open_documentation_document() -> Document:
    """Abre template estilizado se existir; caso contrário documento em branco."""
    tpl = get_documentation_template_path()
    if tpl:
        doc = Document(tpl)
        clear_template_body(doc)
    else:
        doc = Document()
    configure_document_styles(doc)
    return doc


def add_cover_accent_paragraph(doc: Document) -> None:
    """Faixa superior discreta com cor de marca."""
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(24)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    p.paragraph_format.line_spacing = Pt(14)
    pPr = p._element.get_or_add_pPr()
    shd = parse_xml(rf'<w:shd {nsdecls("w")} w:fill="{_hex_rgb(TUPLE_ACCENT)}" w:val="clear"/>')
    pPr.append(shd)
    run = p.add_run("\u00a0")
    run.font.size = Pt(8)


def add_page_number_field(paragraph) -> None:
    """Campo PAGE no rodapé."""
    run = paragraph.add_run()
    fld_char_b = OxmlElement("w:fldChar")
    fld_char_b.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_char_s = OxmlElement("w:fldChar")
    fld_char_s.set(qn("w:fldCharType"), "separate")
    t = OxmlElement("w:t")
    t.text = "1"
    fld_char_e = OxmlElement("w:fldChar")
    fld_char_e.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char_b)
    run._r.append(instr)
    run._r.append(fld_char_s)
    run._r.append(t)
    run._r.append(fld_char_e)


def _reset_footer_paragraph(footer) -> object:
    for p in list(footer.paragraphs):
        footer._element.remove(p._element)
    return footer.add_paragraph()


def setup_footer_datetime_and_page(section, doc_i18n: dict, generated_at: datetime) -> None:
    """Rodapé legível: data/hora de geração + número da página."""
    footer = section.footer
    fp = _reset_footer_paragraph(footer)
    fp.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    dt = generated_at.strftime("%Y-%m-%d %H:%M:%S")
    left = doc_i18n["footer_generated"].format(datetime=dt)
    run = fp.add_run(left)
    run.font.name = DOC_FONT
    run.font.size = Pt(PT_FOOTER)
    run.font.color.rgb = COLOR_TEXT
    sep = fp.add_run("  ·  ")
    sep.font.size = Pt(PT_FOOTER)
    sep.font.color.rgb = COLOR_TEXT
    prefix = doc_i18n.get("footer_page_label", "Página ")
    pr = fp.add_run(prefix)
    pr.font.size = Pt(PT_FOOTER)
    pr.font.color.rgb = COLOR_TEXT
    add_page_number_field(fp)


def set_table_borders(table) -> None:
    """Bordas leves em toda a tabela."""
    tbl = table._tbl
    tblPr = tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl.insert(0, tblPr)
    borders = OxmlElement("w:tblBorders")
    hex_b = _hex_rgb(TUPLE_BORDER)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "6")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), hex_b)
        borders.append(el)
    tblPr.append(borders)


def _ensure_first_run(cell):
    if not cell.paragraphs:
        cell.add_paragraph()
    p = cell.paragraphs[0]
    if not p.runs:
        p.add_run("")
    return p.runs[0]


def apply_table_style(table) -> None:
    """Cabeçalho escuro, zebra suave, tipografia legível e bordas."""
    set_table_borders(table)
    hdr_hex = _hex_rgb(TUPLE_HEADER_BG)
    alt_hex = _hex_rgb(TUPLE_ROW_ALT)
    for i, row in enumerate(table.rows):
        for cell in row.cells:
            run = _ensure_first_run(cell)
            tc_pr = cell._element.get_or_add_tcPr()
            if i == 0:
                run.font.size = Pt(PT_TABLE_HEADER)
                run.font.bold = True
                run.font.color.rgb = COLOR_HEADER_TEXT
                run.font.name = DOC_FONT
                shd = parse_xml(rf'<w:shd {nsdecls("w")} w:fill="{hdr_hex}" w:val="clear"/>')
                tc_pr.append(shd)
            else:
                run.font.size = Pt(PT_TABLE_BODY)
                run.font.bold = False
                run.font.color.rgb = COLOR_TEXT
                run.font.name = DOC_FONT
                if i % 2 == 0:
                    shd = parse_xml(rf'<w:shd {nsdecls("w")} w:fill="{alt_hex}" w:val="clear"/>')
                    tc_pr.append(shd)
            for para in cell.paragraphs:
                para.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.LEFT


def write_default_template_file(path: str | None = None) -> str:
    """
    Gera `documentation_template.docx` com margens e estilos base (sem conteúdo).
    Retorna o caminho do arquivo escrito.
    """
    aplicacao_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = path or os.path.join(aplicacao_dir, "assets", "documentation_template.docx")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc = Document()
    configure_document_styles(doc)
    for section in doc.sections:
        set_section_margins(section)
    doc.add_paragraph("")
    doc.save(out)
    return out


if __name__ == "__main__":
    p = write_default_template_file()
    print("Template escrito:", p)
