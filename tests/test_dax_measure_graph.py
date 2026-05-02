import unittest


class DaxMeasureGraphTest(unittest.TestCase):
    def test_build_measure_graph_payload_classifies_dependencies_and_depth(self):
        from core.dax_measure_graph import build_measure_graph_payload

        measures = [
            {
                "name": "Receita",
                "tableName": "Medidas",
                "expression": "SUM(Vendas[Valor])",
                "description": "",
                "format": "Currency",
            },
            {
                "name": "Margem",
                "tableName": "Medidas",
                "expression": "DIVIDE([Lucro], [Receita])",
                "description": "",
                "format": "0.00%",
            },
            {
                "name": "Lucro",
                "tableName": "Medidas",
                "expression": "[Receita] - [Custo]",
                "description": "",
                "format": "Currency",
            },
            {
                "name": "Custo",
                "tableName": "Medidas",
                "expression": "SUM(Vendas[Custo])",
                "description": "",
                "format": "Currency",
            },
            {
                "name": "Ticket Medio",
                "tableName": "Medidas",
                "expression": "DIVIDE([Receita], [Pedidos])",
                "description": "",
                "format": "Currency",
            },
            {
                "name": "Pedidos",
                "tableName": "Medidas",
                "expression": "COUNTROWS(Vendas)",
                "description": "",
                "format": "0",
            },
        ]

        payload = build_measure_graph_payload("modelo.pbix", measures)
        by_name = {m["name"]: m for m in payload["measures"]}

        self.assertEqual(payload["total_measures"], 6)
        self.assertEqual(by_name["Receita"]["classification"], "base")
        self.assertEqual(by_name["Margem"]["classification"], "top_level")
        self.assertEqual(by_name["Lucro"]["classification"], "derived")
        self.assertEqual(by_name["Margem"]["dependency_depth"], 2)
        self.assertEqual(by_name["Lucro"]["dependencies"], ["Custo", "Receita"])
        self.assertEqual(sorted(by_name["Receita"]["used_by"]), ["Lucro", "Margem", "Ticket Medio"])
        self.assertEqual(payload["summary"]["top_level"], 2)


if __name__ == "__main__":
    unittest.main()
