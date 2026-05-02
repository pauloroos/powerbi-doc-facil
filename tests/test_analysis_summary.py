import os
import tempfile
import unittest

import pandas as pd


class AnalysisSummaryTest(unittest.TestCase):
    def test_build_dataset_summary_returns_indicators_and_table_rows(self):
        from core.analysis_summary import build_dataset_summary

        with tempfile.TemporaryDirectory() as tmp:
            pd.DataFrame(
                [
                    {"tableName": "Vendas", "name": "Valor", "type": "Decimal"},
                    {"tableName": "Vendas", "name": "ClienteId", "type": "Int64"},
                    {"tableName": "Clientes", "name": "ClienteId", "type": "Int64"},
                ]
            ).to_csv(os.path.join(tmp, "columns.csv"), sep=";", index=False, encoding="utf-8")
            pd.DataFrame(
                [
                    {"tableName": "Vendas", "name": "Receita", "expression": "SUM(Vendas[Valor])"},
                    {"tableName": "Medidas", "name": "Clientes", "expression": "COUNTROWS(Clientes)"},
                ]
            ).to_csv(os.path.join(tmp, "measures.csv"), sep=";", index=False, encoding="utf-8")
            pd.DataFrame(
                [
                    {"from": "'Vendas'[ClienteId]", "to": "'Clientes'[ClienteId]", "isActive": "True", "isBidirectional": "False"},
                    {"from": "'Clientes'[ClienteId]", "to": "'Vendas'[ClienteId]", "isActive": "False", "isBidirectional": "True"},
                ]
            ).to_csv(os.path.join(tmp, "relationships.csv"), sep=";", index=False, encoding="utf-8")
            pd.DataFrame(
                [{"tableName": "Vendas", "queryDefinition": "let Fonte = Sql.Database(\"srv\", \"db\") in Fonte"}]
            ).to_csv(os.path.join(tmp, "partitions.csv"), sep=";", index=False, encoding="utf-8")

            summary = build_dataset_summary("Modelo", tmp)

        self.assertEqual(summary["totals"]["tables"], 2)
        self.assertEqual(summary["totals"]["columns"], 3)
        self.assertEqual(summary["totals"]["measures"], 2)
        self.assertEqual(summary["totals"]["relationships"], 2)
        self.assertEqual(summary["totals"]["inactiveRelationships"], 1)
        self.assertEqual(summary["totals"]["bidirectionalRelationships"], 1)
        self.assertEqual(summary["largestColumnTable"]["name"], "Vendas")
        self.assertEqual(summary["dataTypes"]["Int64"], 2)
        self.assertEqual(summary["sources"][0]["tableName"], "Vendas")
        self.assertEqual(summary["sources"][0]["source"], 'Fonte = Sql.Database("srv", "db")')
        vendas = next(row for row in summary["tables"] if row["name"] == "Vendas")
        self.assertEqual(vendas["origin"], "SQL")
        self.assertEqual(vendas["originDetails"], 'Fonte = Sql.Database("srv", "db")')
        self.assertEqual(vendas["columns"], 2)
        self.assertEqual(vendas["measuresUsingTable"], 1)

    def test_build_dataset_summary_classifies_source_origins(self):
        from core.analysis_summary import build_dataset_summary

        with tempfile.TemporaryDirectory() as tmp:
            pd.DataFrame(
                [
                    {"tableName": "Vendas", "name": "Valor", "type": "Decimal"},
                    {"tableName": "Planilha", "name": "Id", "type": "Int64"},
                    {"tableName": "ApiPedidos", "name": "Id", "type": "Int64"},
                    {"tableName": "Calendario", "name": "Data", "type": "DateTime"},
                ]
            ).to_csv(os.path.join(tmp, "columns.csv"), sep=";", index=False, encoding="utf-8")
            pd.DataFrame([], columns=["tableName", "name", "expression"]).to_csv(
                os.path.join(tmp, "measures.csv"), sep=";", index=False, encoding="utf-8"
            )
            pd.DataFrame([], columns=["from", "to", "isActive", "isBidirectional"]).to_csv(
                os.path.join(tmp, "relationships.csv"), sep=";", index=False, encoding="utf-8"
            )
            pd.DataFrame(
                [
                    {"tableName": "Vendas", "queryDefinition": "let Fonte = Sql.Database(\"srv\", \"db\") in Fonte", "type": "M"},
                    {"tableName": "Planilha", "queryDefinition": "let Fonte = Excel.Workbook(File.Contents(\"c:/x.xlsx\")) in Fonte", "type": "M"},
                    {"tableName": "ApiPedidos", "queryDefinition": "let Fonte = Json.Document(Web.Contents(\"https://api.local/pedidos\")) in Fonte", "type": "M"},
                    {"tableName": "Calendario", "queryDefinition": "CALENDAR(DATE(2024,1,1), DATE(2024,12,31))", "type": "DAX"},
                ]
            ).to_csv(os.path.join(tmp, "partitions.csv"), sep=";", index=False, encoding="utf-8")

            summary = build_dataset_summary("Modelo", tmp)

        self.assertEqual(summary["sourcesByType"], {"API": 1, "DAX": 1, "Excel": 1, "SQL": 1})
        self.assertEqual(summary["totals"]["sources"], 4)
        origins = {row["name"]: row["origin"] for row in summary["tables"]}
        details = {row["name"]: row["originDetails"] for row in summary["tables"]}
        self.assertEqual(origins["Vendas"], "SQL")
        self.assertEqual(origins["Planilha"], "Excel")
        self.assertEqual(origins["ApiPedidos"], "API")
        self.assertEqual(origins["Calendario"], "DAX")
        self.assertEqual(details["Planilha"], 'Fonte = Excel.Workbook(File.Contents("c:/x.xlsx"))')
        self.assertEqual(details["ApiPedidos"], 'Fonte = Json.Document(Web.Contents("https://api.local/pedidos"))')

    def test_build_dataset_summary_uses_first_power_query_step_when_minified(self):
        from core.analysis_summary import build_dataset_summary

        query = (
            'let Source = Table.FromRows(Json.Document(Binary.Decompress(Binary.FromText("i44FAA==", '
            'BinaryEncoding.Base64), Compression.Deflate))), let_t = ((type nullable text) meta '
            '[Serialized.Text = true]) in type table [#"Coluna 1" = let_t], #"Changed Type" = '
            'Table.TransformColumnTypes(Source,{{"Coluna 1", type text}}) in #"Changed Type"'
        )

        with tempfile.TemporaryDirectory() as tmp:
            pd.DataFrame([{"tableName": "Checklist", "name": "Status", "type": "string"}]).to_csv(
                os.path.join(tmp, "columns.csv"), sep=";", index=False, encoding="utf-8"
            )
            pd.DataFrame([], columns=["tableName", "name", "expression"]).to_csv(
                os.path.join(tmp, "measures.csv"), sep=";", index=False, encoding="utf-8"
            )
            pd.DataFrame([], columns=["from", "to", "isActive", "isBidirectional"]).to_csv(
                os.path.join(tmp, "relationships.csv"), sep=";", index=False, encoding="utf-8"
            )
            pd.DataFrame([{"tableName": "Checklist", "queryDefinition": query, "type": "M"}]).to_csv(
                os.path.join(tmp, "partitions.csv"), sep=";", index=False, encoding="utf-8"
            )

            summary = build_dataset_summary("Modelo", tmp)

        details = summary["tables"][0]["originDetails"]
        self.assertEqual(details, "Source = Table.FromRows(...)")
        self.assertNotIn("let_t =", details)
        self.assertNotIn("#\"Changed Type\"", details)


if __name__ == "__main__":
    unittest.main()
