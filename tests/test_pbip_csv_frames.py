import os
import unittest


FIXTURE_PBIP = os.path.join(os.path.dirname(__file__), "fixtures", "pbip_minimal", "SampleProject.pbip")


class PbipCsvFramesTest(unittest.TestCase):
    def test_build_pbip_csv_frames_matches_csv_columns(self):
        from core.extraction_engines import CSV_COLUMNS, build_pbip_csv_frames

        frames, report = build_pbip_csv_frames(FIXTURE_PBIP)
        self.assertEqual(set(frames.keys()), set(CSV_COLUMNS.keys()))
        self.assertEqual(report["engine"], "pbip")
        self.assertEqual(report["status"], "success")
        for name, frame in frames.items():
            self.assertEqual(list(frame.columns), CSV_COLUMNS[name])

        measures = frames["measures.csv"]
        self.assertFalse(measures.empty)
        self.assertIn("Receita", set(measures["name"]))

        relationships = frames["relationships.csv"]
        self.assertFalse(relationships.empty)
        self.assertIn("'Vendas'[ID]", set(relationships["from"]))

    def test_build_pbip_csv_frames_from_model_dict(self):
        from core.extraction_engines import build_pbip_csv_frames

        model = {
            "tables": [
                {
                    "name": "Vendas",
                    "columns": [{"name": "Valor", "dataType": "double", "expression": ""}],
                    "measures": [{"name": "Total", "expression": "SUM(Vendas[Valor])"}],
                    "partitions": [{"name": "Vendas", "type": "m", "expression": "let x=1 in x"}],
                }
            ],
            "relationships": [
                {
                    "fromTable": "Vendas",
                    "fromColumn": "ID",
                    "toTable": "Dim",
                    "toColumn": "ID",
                    "fromCardinalitySymbol": "*",
                    "toCardinalitySymbol": "1",
                    "isActive": True,
                    "crossFilteringBehavior": "single",
                }
            ],
            "expressions": [{"name": "Param", "expression": "\"x\"", "description": "Teste"}],
        }
        frames, report = build_pbip_csv_frames(model)
        self.assertEqual(report["status"], "success")
        self.assertEqual(frames["measures.csv"].iloc[0]["name"], "Total")
        self.assertEqual(frames["parameters.csv"].iloc[0]["name"], "Param")


if __name__ == "__main__":
    unittest.main()
