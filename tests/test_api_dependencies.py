import unittest
from unittest.mock import patch


class ApiDependenciesTest(unittest.TestCase):
    def test_pbixray_dependencies_only_require_graphviz(self):
        from api.server import build_dependency_response

        with patch("api.server.resolve_dependency_paths") as resolve_paths, patch("api.server.ensure_embedded_dependency_paths"), patch("api.server.shutil.which") as which:
            resolve_paths.return_value = {
                "cmd": "",
                "ssas_dll": "",
                "pbi_desktop": "",
                "graphviz_bin": r"C:\Graphviz\bin",
            }
            which.return_value = None

            deps = build_dependency_response("pbixray")

        self.assertEqual([dep["name"] for dep in deps], ["Graphviz"])
        self.assertTrue(deps[0]["found"])

    def test_daxstudio_dependencies_include_powerbi_daxstudio_ssas_and_graphviz(self):
        from api.server import build_dependency_response

        with patch("api.server.resolve_dependency_paths") as resolve_paths, patch("api.server.ensure_embedded_dependency_paths"), patch("api.server.shutil.which") as which, patch("api.server.os.path.isfile") as is_file:
            resolve_paths.return_value = {
                "cmd": r"C:\DAX Studio\dscmd.exe",
                "ssas_dll": r"C:\DAX Studio\bin\Microsoft.AnalysisServices.dll",
                "pbi_desktop": r"C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe",
                "graphviz_bin": "",
            }
            is_file.return_value = True
            which.return_value = "dot"

            deps = build_dependency_response("daxstudio")

        self.assertEqual(
            [dep["name"] for dep in deps],
            ["Power BI Desktop", "DAX Studio", "Analysis Services DLL", "Graphviz"],
        )
        self.assertTrue(all(dep["found"] for dep in deps))


if __name__ == "__main__":
    unittest.main()
