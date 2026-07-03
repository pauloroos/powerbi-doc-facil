import os
import shutil
import unittest


FIXTURE_ROOT = os.path.join(os.path.dirname(__file__), "fixtures", "pbip_minimal")


class ProcessPbipE2eTest(unittest.TestCase):
    def test_processar_projetos_pbip_fixture_generates_docx(self):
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
        self.assertIn("SampleProject", metadata.get("datasets") or [])

        docx_path = os.path.join(
            result_dir,
            "Documentacao",
            "SampleProject.pt-BR.docx",
        )
        html_path = os.path.join(
            result_dir,
            "Documentacao",
            "SampleProject.pt-BR.html",
        )
        self.assertTrue(os.path.isfile(docx_path), f"Docx não gerado: {docx_path}")
        self.assertTrue(os.path.isfile(html_path), f"HTML não gerado: {html_path}")

    def test_nested_folder_discovers_pbip_project(self):
        import tempfile
        from core.pbip_discovery import discover_project_sources_or_raise

        with tempfile.TemporaryDirectory() as tmp:
            nested = os.path.join(tmp, "ClienteA")
            shutil.copytree(FIXTURE_ROOT, nested)
            sources = discover_project_sources_or_raise(tmp)
            self.assertEqual(len(sources), 1)
            self.assertEqual(sources[0].source_type, "pbip")
            self.assertEqual(sources[0].display_name, "SampleProject")


if __name__ == "__main__":
    unittest.main()
