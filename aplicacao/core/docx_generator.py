"""Geração de documentação Word (modelo semântico + relatório PBIR)."""
from __future__ import annotations

import json
import os
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

import pandas as pd
from PIL import Image
from docx.enum.section import WD_SECTION_START
from docx.enum.text import WD_LINE_SPACING, WD_PARAGRAPH_ALIGNMENT
from docx.shared import Cm, Inches, Pt

from core.ai_description import gerar_descricao_ia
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
from core.helpers import add_texto_formatado, get_base_path, normalize_path
from core.html_report_generator import create_project_html_report
from core.localization import get_doc_translations, get_error_message


def has_semantic_artifacts(directory: str) -> bool:
    return os.path.isfile(os.path.join(directory, "relationships.csv"))


def has_report_artifacts(directory: str) -> bool:
    return os.path.isfile(os.path.join(directory, "report_summary.json"))


def resolve_doc_title(doc_i18n: dict, has_semantic: bool, has_report: bool) -> str:
    if has_semantic and has_report:
        return doc_i18n.get("title_full", doc_i18n["title"])
    if has_report and not has_semantic:
        return doc_i18n.get("title_report_only", doc_i18n.get("title_full", doc_i18n["title"]))
    return doc_i18n["title"]


def resolve_cover_subtitle(doc_i18n: dict, has_semantic: bool, has_report: bool) -> str:
    if has_semantic and has_report:
        return doc_i18n.get("cover_subtitle_full", doc_i18n["cover_subtitle"])
    if has_report and not has_semantic:
        return doc_i18n.get("cover_subtitle_report", doc_i18n.get("cover_subtitle_full", doc_i18n["cover_subtitle"]))
    return doc_i18n["cover_subtitle"]


def build_about_items(doc_i18n: dict, has_semantic: bool, has_report: bool) -> List[tuple[str, str]]:
    items: List[tuple[str, str]] = []
    if has_semantic:
        items.extend(
            [
                ("overview_section_numbered", "overview_section_description"),
                ("diagram_section_numbered", "diagram_section_description"),
                ("columns_section_numbered", "columns_section_description"),
                ("measures_section_numbered", "measures_section_description"),
                ("relationships_section_numbered", "relationships_section_description"),
                ("partitions_section_numbered", "partitions_section_description"),
                ("parameters_section_numbered", "parameters_section_description"),
            ]
        )
    if has_report:
        items.extend(
            [
                ("report_overview_section_numbered", "report_overview_section_description"),
                ("report_pages_section_numbered", "report_pages_section_description"),
                ("report_visuals_section_numbered", "report_visuals_section_description"),
                ("report_bookmarks_section_numbered", "report_bookmarks_section_description"),
            ]
        )
    return items


def _add_about_item(doc, doc_i18n: dict, label_key: str, desc_key: str, last: bool = False) -> None:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(3)
    pf.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    pf.line_spacing = 1.05
    pf.keep_with_next = not last
    pf.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
    lead = p.add_run(f"{doc_i18n[label_key]} \u2014 ")
    lead.bold = True
    lead.font.size = Pt(10)
    body_run = p.add_run(doc_i18n[desc_key])
    body_run.font.size = Pt(10)


def append_report_sections(doc, directory: str, doc_i18n: dict, landscape_table_w: float) -> None:
    summary_path = os.path.join(directory, "report_summary.json")
    if not os.path.isfile(summary_path):
        return

    with open(summary_path, "r", encoding="utf-8") as handle:
        summary = json.load(handle)

    doc.add_page_break()
    doc.add_heading(doc_i18n.get("report_overview_title", "Relatório"), level=1)
    overview = doc.add_paragraph()
    overview.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
    overview.add_run(
        doc_i18n.get("report_overview_body", "").format(
            name=summary.get("reportName", ""),
            pages=summary.get("pageCount", 0),
            visuals=summary.get("visualCount", 0),
            bookmarks=summary.get("bookmarkCount", 0),
            connection=summary.get("connectionType", ""),
            theme=summary.get("theme", ""),
        )
    )

    pages_csv = os.path.join(directory, "pages.csv")
    if os.path.isfile(pages_csv):
        pages_df = pd.read_csv(pages_csv, encoding="utf-8", delimiter=";").fillna("")
        if not pages_df.empty:
            doc.add_page_break()
            doc.add_heading(doc_i18n.get("report_pages_title", "Páginas"), level=2)
            headers = ["order", "displayName", "visualCount", "filters"]
            table = doc.add_table(rows=1, cols=len(headers))
            table.autofit = False
            col_widths = scale_col_widths([2, 6, 3, 8], landscape_table_w)
            hdr_cells = table.rows[0].cells
            for idx, header in enumerate(headers):
                hdr_cells[idx].text = doc_i18n.get("report_headers", {}).get(header, header)
                hdr_cells[idx].width = col_widths[idx]
            for _, row in pages_df.iterrows():
                row_cells = table.add_row().cells
                for idx, header in enumerate(headers):
                    row_cells[idx].text = str(row.get(header, ""))
                    row_cells[idx].width = col_widths[idx]
            apply_table_style(table)

    visuals_csv = os.path.join(directory, "visuals.csv")
    if os.path.isfile(visuals_csv):
        visuals_df = pd.read_csv(visuals_csv, encoding="utf-8", delimiter=";").fillna("")
        if not visuals_df.empty:
            doc.add_page_break()
            doc.add_heading(doc_i18n.get("report_visuals_title", "Visuais"), level=2)
            headers = ["page", "visual", "visualType", "title", "bindings", "width", "height"]
            table = doc.add_table(rows=1, cols=len(headers))
            table.autofit = False
            col_widths = scale_col_widths([3, 3, 3, 4, 8, 2, 2], landscape_table_w)
            hdr_cells = table.rows[0].cells
            for idx, header in enumerate(headers):
                hdr_cells[idx].text = doc_i18n.get("report_headers", {}).get(header, header)
                hdr_cells[idx].width = col_widths[idx]
            for _, row in visuals_df.iterrows():
                row_cells = table.add_row().cells
                for idx, header in enumerate(headers):
                    cell = row_cells[idx]
                    cell.text = str(row.get(header, ""))
                    cell.width = col_widths[idx]
                    if cell.paragraphs:
                        cell.paragraphs[0].paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.LEFT
            apply_table_style(table)

    bookmarks_csv = os.path.join(directory, "bookmarks.csv")
    if os.path.isfile(bookmarks_csv):
        bookmarks_df = pd.read_csv(bookmarks_csv, encoding="utf-8", delimiter=";").fillna("")
        if not bookmarks_df.empty:
            doc.add_page_break()
            doc.add_heading(doc_i18n.get("report_bookmarks_title", "Bookmarks"), level=2)
            headers = ["displayName", "name", "group", "state"]
            table = doc.add_table(rows=1, cols=len(headers))
            table.autofit = False
            col_widths = scale_col_widths([4, 4, 4, 3], landscape_table_w)
            hdr_cells = table.rows[0].cells
            for idx, header in enumerate(headers):
                hdr_cells[idx].text = doc_i18n.get("report_headers", {}).get(header, header)
                hdr_cells[idx].width = col_widths[idx]
            for _, row in bookmarks_df.iterrows():
                row_cells = table.add_row().cells
                for idx, header in enumerate(headers):
                    row_cells[idx].text = str(row.get(header, ""))
                    row_cells[idx].width = col_widths[idx]
            apply_table_style(table)


def create_project_documentation(
    *,
    dataset_name: str,
    doc_lang: str,
    directory: str,
    dataset_result_dir: str,
    imagem_diagrama_path: Optional[str],
    logo_path: str,
    use_ai: bool,
    provider_config_id: Optional[str],
    extra_prompt: Optional[str],
    ai_context_mode: str,
    ai_text_failed: Callable[[str], bool],
    dataset_timings: dict,
    dataset_ai_status: dict,
    generated_paths: Optional[dict] = None,
) -> None:
    doc_i18n = get_doc_translations(doc_lang)
    has_semantic = has_semantic_artifacts(directory)
    has_report = has_report_artifacts(directory)
    doc = open_documentation_document()
    generated_at = datetime.now()

    section = doc.sections[0]
    header = section.header
    header_table = header.add_table(rows=1, cols=2, width=Inches(6))
    hdr_cells = header_table.rows[0].cells

    configured_logo_path = normalize_path(logo_path) if logo_path else ""
    default_logo_path = os.path.join(get_base_path(), "assets", "report-default-logo.png")
    logo_to_use = configured_logo_path if configured_logo_path and os.path.exists(configured_logo_path) else default_logo_path

    if os.path.exists(logo_to_use):
        hdr_cells[0]._element.clear_content()
        paragraph = hdr_cells[0].add_paragraph()
        run = paragraph.add_run()
        run.add_picture(logo_to_use, height=HEADER_LOGO_MAX_HEIGHT)

    doc_title = resolve_doc_title(doc_i18n, has_semantic, has_report)
    hdr_title_p = hdr_cells[1].paragraphs[0]
    hdr_title_p.text = ""
    hdr_title_p.alignment = WD_PARAGRAPH_ALIGNMENT.RIGHT
    ht_run = hdr_title_p.add_run(doc_title)
    ht_run.bold = True
    ht_run.font.color.rgb = COLOR_HEADING
    ht_run.font.size = Pt(10)

    hdr_model_p = hdr_cells[1].add_paragraph()
    hdr_model_p.alignment = WD_PARAGRAPH_ALIGNMENT.RIGHT
    hm_run = hdr_model_p.add_run(dataset_name)
    hm_run.bold = True
    hm_run.font.color.rgb = COLOR_HEADING
    hm_run.font.size = Pt(9)

    hdr_cells[0].width = Inches(2)
    hdr_cells[1].width = Inches(6)

    for sec in doc.sections:
        set_section_margins(sec)
        setup_footer_datetime_and_page(sec, doc_i18n, generated_at)

    configure_cover_page_without_header(section)
    add_cover_accent_paragraph(doc)

    if os.path.exists(logo_to_use):
        cover_logo_p = doc.add_paragraph()
        cover_logo_p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        cover_logo_run = cover_logo_p.add_run()
        try:
            cover_logo_run.add_picture(logo_to_use, height=Cm(3.0))
        except Exception:
            pass

    sp = doc.add_paragraph()
    sp.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    tr = sp.add_run(f"{doc_title}\n")
    tr.bold = True
    tr.font.size = Pt(PT_COVER_TITLE)
    tr.font.color.rgb = COLOR_HEADING

    sub = doc.add_paragraph()
    sub.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    sr = sub.add_run(resolve_cover_subtitle(doc_i18n, has_semantic, has_report))
    sr.font.size = Pt(11)
    sr.font.color.rgb = COLOR_TEXT

    mp = doc.add_paragraph()
    mp.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    mr = mp.add_run(dataset_name)
    mr.font.size = Pt(PT_COVER_MODEL)
    mr.bold = True
    mr.font.color.rgb = COLOR_HEADING

    dp = doc.add_paragraph()
    dp.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    dr = dp.add_run(doc_i18n["cover_generated_on"].format(date=generated_at.strftime("%Y-%m-%d")))
    dr.font.size = Pt(10)

    doc.add_page_break()
    doc.add_heading(doc_i18n["about_title"], level=1)
    intro_p = doc.add_paragraph(doc_i18n["about_intro"])
    intro_p.paragraph_format.space_after = Pt(6)

    about_items = build_about_items(doc_i18n, has_semantic, has_report)
    for idx, (label_key, desc_key) in enumerate(about_items):
        _add_about_item(doc, doc_i18n, label_key, desc_key, last=(idx == len(about_items) - 1))

    doc.add_page_break()

    descricao_ia: Optional[str] = None
    ai_status = "skipped"

    if has_semantic:
        doc.add_heading(doc_i18n["overview_title"], level=2)
        doc.add_paragraph(doc_i18n["semantic_model_label"].format(dataset=dataset_name))
        doc.add_paragraph(doc_i18n["overview_summary"])

        ai_status = "skipped"
        ai_failure_reason: str | None = None
        if use_ai:
            ai_result = ""
            ai_t0 = __import__("time").monotonic()
            try:
                from core import ai_providers, config_providers

                cfg_id = provider_config_id or config_providers.get_default_config_id()
                config = config_providers.get_config_by_id(cfg_id) if cfg_id else None
                if config:
                    ai_result = ai_providers.generate(
                        directory, config, extra_prompt, language=doc_lang, context_mode=ai_context_mode
                    )
                else:
                    ai_result = gerar_descricao_ia(directory, language=doc_lang)
            except Exception as exc:
                ai_result = get_error_message("ai_generation_error", doc_lang, error=exc)
            ai_elapsed = max(0.0, __import__("time").monotonic() - ai_t0)
            bucket = dataset_timings.setdefault(dataset_name, {"extraction_seconds": 0.0, "ai_seconds": 0.0, "doc_seconds": 0.0})
            bucket["ai_seconds"] = bucket.get("ai_seconds", 0.0) + ai_elapsed

            if ai_text_failed(ai_result):
                ai_status = "failed"
                ai_failure_reason = (ai_result or "").strip() or get_error_message("description_unavailable", doc_lang)
                descricao_ia = get_error_message("metadata_only", doc_lang)
            else:
                ai_status = "ok"
                descricao_ia = ai_result
        else:
            descricao_ia = get_error_message("metadata_only", doc_lang)

        by_lang = dataset_ai_status.setdefault(dataset_name, {})
        by_lang[doc_lang] = {"ai_status": ai_status, "ai_failure_reason": ai_failure_reason}

        if ai_status == "ok":
            add_texto_formatado(doc, descricao_ia)
        else:
            doc.add_paragraph(descricao_ia, style="Intense Quote")

        sec_land = doc.add_section(WD_SECTION_START.NEW_PAGE)
        set_section_landscape(sec_land)
        set_section_margins(sec_land)
        setup_footer_datetime_and_page(sec_land, doc_i18n, generated_at)
        link_section_header_to_previous(sec_land)
        landscape_table_w = section_content_width_cm(sec_land) * TABLE_WIDTH_FRAC

        doc.add_heading(doc_i18n["diagram_title"], level=1)
        if imagem_diagrama_path and os.path.exists(imagem_diagrama_path):
            img = Image.open(imagem_diagrama_path)
            w_px, h_px = img.size
            dpi = 96
            w_cm = w_px / dpi * 2.54
            h_cm = h_px / dpi * 2.54
            max_w = max(4.0, section_content_width_cm(sec_land) * 0.92)
            max_h = max(4.0, section_content_height_cm(sec_land) * 0.68)
            escala = min(max_w / w_cm, max_h / h_cm)
            paragrafo = doc.add_paragraph()
            paragrafo.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
            run = paragrafo.add_run()
            run.add_picture(imagem_diagrama_path, width=Cm(w_cm * escala), height=Cm(h_cm * escala))

        file_paths = {
            "Calculation Groups": os.path.join(directory, "calculation_groups.csv"),
            "Columns": os.path.join(directory, "columns.csv"),
            "Measures": os.path.join(directory, "measures.csv"),
            "Parameters": os.path.join(directory, "parameters.csv"),
            "Partitions": os.path.join(directory, "partitions.csv"),
            "Relationships": os.path.join(directory, "relationships.csv"),
        }
        dataframes = {
            name: pd.read_csv(path, encoding="utf-8", delimiter=";").fillna("")
            for name, path in file_paths.items()
            if os.path.exists(path)
        }

        sections = {
            "Columns": ["Columns", ["Table", "Table Description", "Column", "Sorted By", "Format", "Expression"], ["tableName", "tableDescription", "name", "sortedBy", "format", "expression"]],
            "Partitions": ["Partitions", ["Table", "Type", "Query"], ["tableName", "type", "queryDefinition"]],
            "Relationships": ["Relationships", ["Relationship", "isActive", "isBidirectional"], ["relationship", "isActive", "isBidirectional"]],
            "Measures": ["Measures", ["Name", "Expression", "Description", "Format"], ["name", "expression", "description", "format"]],
            "Calculation Groups": ["Calculation Groups", ["Group", "Item", "Expression", "Ordinal", "Format"], ["calculationGroup", "calculationItem", "expression", "ordinal", "format"]],
            "Parameters": ["Parameters", ["Name", "Description", "Expression"], ["name", "description", "expression"]],
        }

        for key, (title, headers, columns) in sections.items():
            if key not in dataframes or dataframes[key].empty:
                continue
            doc.add_page_break()
            doc.add_heading(doc_i18n["sections"].get(title, title), level=2)
            table = doc.add_table(rows=1, cols=len(headers))
            table.autofit = False
            if key == "Partitions":
                col_widths = scale_col_widths([6, 2, 12], landscape_table_w)
            elif key == "Relationships":
                col_widths = scale_col_widths([15, 2, 3], landscape_table_w)
            elif key == "Measures":
                col_widths = scale_col_widths([3, 11, 3, 3], landscape_table_w)
            elif key == "Calculation Groups":
                col_widths = scale_col_widths([2, 2, 13, 1, 2], landscape_table_w)
            elif key == "Parameters":
                col_widths = scale_col_widths([3, 6, 11], landscape_table_w)
            else:
                col_widths = scale_col_widths([6, 3, 3, 8], landscape_table_w)

            if key == "Columns":
                df_columns = dataframes[key]
                tables = [
                    table_name
                    for table_name in df_columns["tableName"].unique()
                    if not (str(table_name).startswith("DateTableTemplate") or str(table_name).startswith("LocalDateTable"))
                ]
                table_label = doc_i18n["headers"].get("Table", "Tabela")
                for table_name in tables:
                    doc.add_heading(f"{table_label}: {table_name}", level=3)
                    table_description = (
                        df_columns[df_columns["tableName"] == table_name]["tableDescription"].iloc[0]
                        if "tableDescription" in df_columns.columns
                        else ""
                    )
                    descricao_paragrafo = doc.add_paragraph()
                    descricao_paragrafo.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
                    descricao_paragrafo.add_run(doc_i18n["table_description_label"]).bold = True
                    descricao_paragrafo.add_run(str(table_description))
                    table = doc.add_table(rows=1, cols=len(headers) - 2)
                    table.autofit = False
                    col_widths = scale_col_widths([6, 3, 3, 8], landscape_table_w)
                    hdr_cells = table.rows[0].cells
                    for i, header in enumerate(headers[2:]):
                        hdr_cells[i].text = doc_i18n["headers"].get(header, header)
                    for _, row in df_columns[df_columns["tableName"] == table_name].iterrows():
                        row_cells = table.add_row().cells
                        for i, col in enumerate(columns[2:]):
                            if i < len(row_cells):
                                row_cells[i].text = str(row[col]) if col in row else ""
                    apply_table_style(table)
            else:
                hdr_cells = table.rows[0].cells
                for i, header in enumerate(headers):
                    hdr_cells[i].text = doc_i18n["headers"].get(header, header)
                for _, row in dataframes[key].iterrows():
                    row_cells = table.add_row().cells
                    for i, col in enumerate(columns):
                        if i < len(row_cells):
                            row_cells[i].text = str(row[col]) if col in row else ""
                apply_table_style(table)

        append_report_sections(doc, directory, doc_i18n, landscape_table_w)
    elif has_report:
        sec_land = doc.add_section(WD_SECTION_START.NEW_PAGE)
        set_section_landscape(sec_land)
        set_section_margins(sec_land)
        setup_footer_datetime_and_page(sec_land, doc_i18n, generated_at)
        link_section_header_to_previous(sec_land)
        landscape_table_w = section_content_width_cm(sec_land) * TABLE_WIDTH_FRAC
        remote_note = doc.add_paragraph(doc_i18n.get("report_remote_model_note", ""))
        remote_note.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
        append_report_sections(doc, directory, doc_i18n, landscape_table_w)

    dir_path = os.path.join(dataset_result_dir, "Documentacao")
    os.makedirs(dir_path, exist_ok=True)
    file_path = os.path.join(dir_path, f"{dataset_name}.{doc_lang}.docx")
    doc.save(file_path)

    html_path = create_project_html_report(
        dataset_name=dataset_name,
        doc_lang=doc_lang,
        directory=directory,
        dataset_result_dir=dataset_result_dir,
        imagem_diagrama_path=imagem_diagrama_path,
        logo_path=logo_path,
        doc_i18n=doc_i18n,
        has_semantic=has_semantic,
        has_report=has_report,
        overview_text=descricao_ia,
        ai_status=ai_status,
        generated_at=generated_at,
    )

    if generated_paths is not None:
        lang_bucket = generated_paths.setdefault(dataset_name, {}).setdefault("languages", {})
        lang_bucket[doc_lang] = {"docx": file_path, "html": html_path}
