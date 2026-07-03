import os
import tempfile
import unittest


FIXTURE_REPORT = os.path.join(
    os.path.dirname(__file__), "fixtures", "pbip_minimal", "SampleProject.Report"
)


class PbipReportParserTest(unittest.TestCase):
    def test_parse_pbir_report_outputs(self):
        from core.pbip_report_parser import parse_pbir_report

        with tempfile.TemporaryDirectory() as tmp:
            summary = parse_pbir_report(FIXTURE_REPORT, tmp)
            self.assertEqual(summary["pageCount"], 2)
            self.assertEqual(summary["visualCount"], 2)
            self.assertEqual(summary["bookmarkCount"], 1)
            self.assertEqual(summary["connectionType"], "byPath")
            for file_name in ("report_summary.json", "pages.csv", "visuals.csv", "bookmarks.csv"):
                self.assertTrue(os.path.isfile(os.path.join(tmp, file_name)))

    def test_visual_bindings_extracted(self):
        from core.pbip_report_parser import parse_pbir_report
        import pandas as pd

        with tempfile.TemporaryDirectory() as tmp:
            parse_pbir_report(FIXTURE_REPORT, tmp)
            visuals = pd.read_csv(os.path.join(tmp, "visuals.csv"), sep=";", encoding="utf-8")
            bindings = " ".join(visuals["bindings"].fillna("").astype(str))
            self.assertIn("Clientes[Nome]", bindings)
            self.assertIn("Vendas[Receita]", bindings)


if __name__ == "__main__":
    unittest.main()
