import unittest
import os
import tempfile
from unittest.mock import patch

import pandas as pd


class DiagramGeneratorTest(unittest.TestCase):
    def test_extrair_tabela_coluna_ignores_empty_and_nan_values(self):
        from core.diagram_generator import extrair_tabela_coluna

        self.assertEqual(extrair_tabela_coluna(None), (None, None))
        self.assertEqual(extrair_tabela_coluna(""), (None, None))
        self.assertEqual(extrair_tabela_coluna(float("nan")), (None, None))

    def test_graph_bool_treats_false_strings_as_false(self):
        from core.diagram_generator import graph_bool

        self.assertFalse(graph_bool("False"))
        self.assertFalse(graph_bool(""))
        self.assertFalse(graph_bool(0))
        self.assertTrue(graph_bool("True"))
        self.assertTrue(graph_bool(True))

    def test_gerar_diagrama_ignores_incomplete_relationship_rows(self):
        from core.diagram_generator import gerar_diagrama

        with tempfile.TemporaryDirectory() as tmp:
            csv_path = os.path.join(tmp, "relationships.csv")
            pd.DataFrame(
                [
                    {
                        "from": float("nan"),
                        "fromCardinality": "",
                        "to": "'Calendario'[Data]",
                        "toCardinality": "1",
                        "isActive": True,
                        "isBidirectional": False,
                        "relationship": "",
                    }
                ]
            ).to_csv(csv_path, sep=";", index=False)

            with patch("core.diagram_generator.Digraph.render") as render:
                render.side_effect = lambda path, cleanup=True: path
                image_path = gerar_diagrama(csv_path, "Modelo Teste", tmp)

        self.assertTrue(image_path.endswith("Modelo Teste - DIAGRAMA.png"))


if __name__ == "__main__":
    unittest.main()
