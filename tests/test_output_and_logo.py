import os
import tempfile
import unittest
from unittest.mock import patch


class OutputAndLogoTest(unittest.TestCase):
    def test_build_output_plan_uses_resultado_when_no_default_export_dir(self):
        from core.pbi_extractor import _build_output_plan

        plan = _build_output_plan(r"C:\PBIX", ["Modelo"], "")

        self.assertEqual(plan["root_result_path"], os.path.join(r"C:\PBIX", "Resultado"))
        self.assertEqual(plan["datasets"]["Modelo"], os.path.join(r"C:\PBIX", "Resultado"))

    def test_build_output_plan_creates_one_timestamped_folder_per_pbix_when_default_export_dir_exists(self):
        from core.pbi_extractor import _build_output_plan

        plan = _build_output_plan(r"C:\PBIX", ["Financeiro", "Vendas"], r"D:\Export", timestamp="20260430_101112")

        self.assertEqual(plan["root_result_path"], r"D:\Export")
        self.assertEqual(plan["datasets"]["Financeiro"], os.path.join(r"D:\Export", "Financeiro_20260430_101112"))
        self.assertEqual(plan["datasets"]["Vendas"], os.path.join(r"D:\Export", "Vendas_20260430_101112"))

    def test_copy_report_logo_stores_file_in_user_data_dir(self):
        from api.server import copy_report_logo

        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "marca.png")
            with open(source, "wb") as f:
                f.write(b"png")

            with patch("api.server.get_user_data_dir", return_value=tmp):
                copied = copy_report_logo(source)

            self.assertTrue(os.path.isfile(copied))
            self.assertEqual(os.path.dirname(copied), os.path.join(tmp, "report-assets"))
            self.assertEqual(os.path.basename(copied), "report-logo.png")


if __name__ == "__main__":
    unittest.main()
