import os
import shutil
import tempfile
import unittest


FIXTURE_ARTIFACTS = os.path.join(
    os.path.dirname(__file__),
    "fixtures",
    "pbip_minimal",
    "Resultado",
    "Arquivos",
    "SampleProject",
)
FIXTURE_ROOT = os.path.join(os.path.dirname(__file__), "fixtures", "pbip_minimal")


class HtmlReportGeneratorTest(unittest.TestCase):
    def test_generates_html_from_fixture_artifacts(self):
        from core.html_report_generator import create_project_html_report
        from core.localization import get_doc_translations

        self.assertTrue(os.path.isdir(FIXTURE_ARTIFACTS), FIXTURE_ARTIFACTS)

        with tempfile.TemporaryDirectory() as tmp:
            dataset_result_dir = os.path.join(tmp, "Resultado")
            doc_i18n = get_doc_translations("pt-BR")
            html_path = create_project_html_report(
                dataset_name="SampleProject",
                doc_lang="pt-BR",
                directory=FIXTURE_ARTIFACTS,
                dataset_result_dir=dataset_result_dir,
                imagem_diagrama_path=None,
                doc_i18n=doc_i18n,
                has_semantic=True,
                has_report=True,
                overview_text="## Propósito do dashboard\nTexto de teste.",
                ai_status="ok",
            )

            self.assertTrue(os.path.isfile(html_path), html_path)
            with open(html_path, "r", encoding="utf-8") as handle:
                content = handle.read()

            self.assertIn("SampleProject", content)
            self.assertIn('id="overview"', content)
            self.assertIn('id="measures"', content)
            self.assertIn('id="report-visuals"', content)
            self.assertIn('id="report-bookmarks"', content)
            self.assertIn("global-search", content)
            self.assertIn("Texto de teste.", content)
            self.assertIn("sidebar-toggle", content)
            self.assertIn("diagram-lightbox", content)
            self.assertIn('class="topbar"', content)
            self.assertIn('class="doc-hero"', content)
            self.assertIn('class="about-panel"', content)
            self.assertIn('class="section-header"', content)
            self.assertIn("grid-template-columns: var(--sidebar-w)", content)
            self.assertIn(".app-shell.sidebar-collapsed .app-body", content)
            self.assertIn("grid-template-columns: 0 minmax(0, 1fr)", content)
            self.assertNotIn("margin-left: var(--sidebar-w)", content)
            self.assertIn("pbi-doc-sidebar-collapsed", content)

    def test_hides_bookmarks_nav_when_no_bookmark_data(self):
        from core.html_report_generator import create_project_html_report
        from core.localization import get_doc_translations

        with tempfile.TemporaryDirectory() as tmp:
            artifacts = os.path.join(tmp, "artifacts")
            shutil.copytree(FIXTURE_ARTIFACTS, artifacts)
            bookmarks_path = os.path.join(artifacts, "bookmarks.csv")
            os.remove(bookmarks_path)

            summary_path = os.path.join(artifacts, "report_summary.json")
            with open(summary_path, "r", encoding="utf-8") as handle:
                summary_text = handle.read()
            summary_text = summary_text.replace('"bookmarkCount": 1', '"bookmarkCount": 0')
            with open(summary_path, "w", encoding="utf-8") as handle:
                handle.write(summary_text)

            doc_i18n = get_doc_translations("pt-BR")
            html_path = create_project_html_report(
                dataset_name="SampleProject",
                doc_lang="pt-BR",
                directory=artifacts,
                dataset_result_dir=os.path.join(tmp, "Resultado"),
                imagem_diagrama_path=None,
                doc_i18n=doc_i18n,
                has_semantic=True,
                has_report=True,
                overview_text=None,
            )

            with open(html_path, "r", encoding="utf-8") as handle:
                content = handle.read()

            self.assertNotIn('href="#report-bookmarks"', content)
            self.assertNotIn('id="report-bookmarks"', content)
            self.assertNotIn(doc_i18n["report_bookmarks_section_numbered"], content)

    def test_includes_logo_when_configured(self):
        from core.html_report_generator import create_project_html_report
        from core.localization import get_doc_translations

        with tempfile.TemporaryDirectory() as tmp:
            logo_path = os.path.join(tmp, "custom-logo.png")
            with open(logo_path, "wb") as handle:
                handle.write(
                    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
                    b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
                    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
                    b"\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
                )

            doc_i18n = get_doc_translations("pt-BR")
            html_path = create_project_html_report(
                dataset_name="SampleProject",
                doc_lang="pt-BR",
                directory=FIXTURE_ARTIFACTS,
                dataset_result_dir=os.path.join(tmp, "Resultado"),
                imagem_diagrama_path=None,
                logo_path=logo_path,
                doc_i18n=doc_i18n,
                has_semantic=True,
                has_report=False,
                overview_text=None,
            )

            with open(html_path, "r", encoding="utf-8") as handle:
                content = handle.read()

            self.assertIn('class="header-logo"', content)
            self.assertNotIn('class="cover-logo"', content)
            self.assertIn("data:image/png;base64,", content)

    def test_diagram_fullscreen_markup_when_diagram_present(self):
        from core.html_report_generator import create_project_html_report
        from core.localization import get_doc_translations

        with tempfile.TemporaryDirectory() as tmp:
            diagram_path = os.path.join(tmp, "diagram.png")
            with open(diagram_path, "wb") as handle:
                handle.write(
                    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01"
                    b"\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89"
                    b"\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01"
                    b"\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
                )

            doc_i18n = get_doc_translations("pt-BR")
            html_path = create_project_html_report(
                dataset_name="SampleProject",
                doc_lang="pt-BR",
                directory=FIXTURE_ARTIFACTS,
                dataset_result_dir=os.path.join(tmp, "Resultado"),
                imagem_diagrama_path=diagram_path,
                doc_i18n=doc_i18n,
                has_semantic=True,
                has_report=False,
                overview_text=None,
            )

            with open(html_path, "r", encoding="utf-8") as handle:
                content = handle.read()

            self.assertIn('class="diagram-img"', content)
            self.assertIn("data-diagram-fullscreen", content)
            self.assertIn('id="diagram-lightbox"', content)
            self.assertIn("diagram-lightbox-close", content)

    def test_processar_projetos_generates_docx_and_html(self):
        from core.pbi_extractor import processar_projetos

        result_dir = os.path.join(FIXTURE_ROOT, "Resultado")
        if os.path.isdir(result_dir):
            shutil.rmtree(result_dir, ignore_errors=True)

        metadata = processar_projetos(
            FIXTURE_ROOT,
            use_ai=False,
            extraction_engine="auto",
            documentation_languages=["pt-BR"],
        )

        docx_path = os.path.join(result_dir, "Documentacao", "SampleProject.pt-BR.docx")
        html_path = os.path.join(result_dir, "Documentacao", "SampleProject.pt-BR.html")

        self.assertTrue(os.path.isfile(docx_path), docx_path)
        self.assertTrue(os.path.isfile(html_path), html_path)

        files_meta = (metadata.get("documentation_files") or {}).get("SampleProject", {}).get("languages", {})
        self.assertEqual(files_meta.get("pt-BR", {}).get("docx"), docx_path)
        self.assertEqual(files_meta.get("pt-BR", {}).get("html"), html_path)


if __name__ == "__main__":
    unittest.main()
