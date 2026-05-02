import os
import tempfile
import unittest

import pandas as pd


class AiContextModesTest(unittest.TestCase):
    def _write_csvs(self, directory: str) -> None:
        pd.DataFrame(
            [
                {"tableName": "Vendas", "name": f"Coluna{i}", "type": "String" if i % 2 else "Int64"}
                for i in range(1, 31)
            ]
        ).to_csv(os.path.join(directory, "columns.csv"), sep=";", index=False, encoding="utf-8")
        pd.DataFrame(
            [
                {"tableName": "Medidas", "name": f"Medida{i}", "expression": f"SUM(Vendas[Coluna{i}])"}
                for i in range(1, 16)
            ]
        ).to_csv(os.path.join(directory, "measures.csv"), sep=";", index=False, encoding="utf-8")
        pd.DataFrame(
            [{"relationship": f"'Fato'[Id{i}] -> 'Dim'[Id{i}]", "from": "Fato", "to": "Dim"} for i in range(1, 14)]
        ).to_csv(os.path.join(directory, "relationships.csv"), sep=";", index=False, encoding="utf-8")
        pd.DataFrame(
            [{"tableName": "Vendas", "queryDefinition": "let Fonte = Sql.Database(\"srv\", \"db\") in Fonte", "type": "M"}]
        ).to_csv(os.path.join(directory, "partitions.csv"), sep=";", index=False, encoding="utf-8")
        pd.DataFrame(
            [{"name": "Servidor", "expression": "\"srv\"", "description": "Servidor SQL"}]
        ).to_csv(os.path.join(directory, "parameters.csv"), sep=";", index=False, encoding="utf-8")

    def test_sample_context_limits_rows_but_includes_sources_and_parameters(self):
        from core.ai_providers import _build_base_prompt

        with tempfile.TemporaryDirectory() as tmp:
            self._write_csvs(tmp)
            prompt = _build_base_prompt(
                tmp,
                default_prompt="{tables}\n{measures}\n{relationships}\n{sources}\n{parameters}",
                context_mode="sample",
            )

        self.assertIn("Coluna20", prompt)
        self.assertNotIn("Coluna21", prompt)
        self.assertIn("Medida10", prompt)
        self.assertNotIn("Medida11", prompt)
        self.assertIn("Sql.Database", prompt)
        self.assertIn("Servidor", prompt)

    def test_full_context_includes_all_available_rows(self):
        from core.ai_providers import _build_base_prompt

        with tempfile.TemporaryDirectory() as tmp:
            self._write_csvs(tmp)
            prompt = _build_base_prompt(
                tmp,
                default_prompt="{tables}\n{measures}\n{relationships}",
                context_mode="full",
            )

        self.assertIn("Coluna30", prompt)
        self.assertIn("Medida15", prompt)
        self.assertIn("Id13", prompt)


if __name__ == "__main__":
    unittest.main()
