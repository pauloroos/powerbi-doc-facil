import unittest

import pandas as pd


class FakePbixrayModel:
    @property
    def dax_measures(self):
        return pd.DataFrame(
            [
                {
                    "TableName": "Vendas",
                    "Name": "Receita",
                    "Expression": "SUM(Vendas[Valor])",
                    "DisplayFolder": "Financeiro",
                    "Description": "Receita total",
                }
            ]
        )

    @property
    def schema(self):
        return pd.DataFrame(
            [
                {"TableName": "Vendas", "ColumnName": "Valor", "PandasDataType": "float64"},
                {"TableName": "Calendario", "ColumnName": "Data", "PandasDataType": "datetime64[ns]"},
            ]
        )

    @property
    def dax_columns(self):
        return pd.DataFrame(
            [
                {
                    "TableName": "Calendario",
                    "ColumnName": "Ano",
                    "Expression": "YEAR(Calendario[Data])",
                }
            ]
        )

    @property
    def relationships(self):
        return pd.DataFrame(
            [
                {
                    "FromTableName": "Vendas",
                    "FromColumnName": "Data",
                    "ToTableName": "Calendario",
                    "ToColumnName": "Data",
                    "IsActive": True,
                    "Cardinality": "ManyToOne",
                    "CrossFilteringBehavior": "OneDirection",
                }
            ]
        )

    @property
    def power_query(self):
        return pd.DataFrame(
            [
                {
                    "TableName": "Vendas",
                    "Expression": "let Fonte = Sql.Database(\"srv\", \"db\") in Fonte",
                }
            ]
        )

    @property
    def m_parameters(self):
        return pd.DataFrame(
            [
                {
                    "ParameterName": "Servidor",
                    "Description": "Servidor SQL",
                    "Expression": "\"localhost\"",
                }
            ]
        )

    @property
    def dax_tables(self):
        return pd.DataFrame()


class FakePbixrayRelationshipsModel(FakePbixrayModel):
    @property
    def relationships(self):
        return pd.DataFrame(
            [
                {
                    "FromTableName": "Fato",
                    "FromColumnName": "DimId",
                    "ToTableName": "Dim",
                    "ToColumnName": "Id",
                    "IsActive": True,
                    "Cardinality": "M:1",
                    "CrossFilteringBehavior": "Single",
                },
                {
                    "FromTableName": "Dim",
                    "FromColumnName": "Id",
                    "ToTableName": "Fato",
                    "ToColumnName": "DimId",
                    "IsActive": True,
                    "Cardinality": "1:M",
                    "CrossFilteringBehavior": "Both",
                },
                {
                    "FromTableName": "BridgeA",
                    "FromColumnName": "Id",
                    "ToTableName": "BridgeB",
                    "ToColumnName": "Id",
                    "IsActive": False,
                    "Cardinality": "M:M",
                    "CrossFilteringBehavior": "Single",
                },
                {
                    "FromTableName": "DimA",
                    "FromColumnName": "Id",
                    "ToTableName": "DimB",
                    "ToColumnName": "Id",
                    "IsActive": True,
                    "Cardinality": "1:1",
                    "CrossFilteringBehavior": "Single",
                },
                {
                    "FromTableName": "Incompleto",
                    "FromColumnName": "",
                    "ToTableName": "Dim",
                    "ToColumnName": "Id",
                    "IsActive": True,
                    "Cardinality": "M:1",
                    "CrossFilteringBehavior": "Single",
                },
            ]
        )


class ExtractionEnginesTest(unittest.TestCase):
    def test_normalize_extraction_engine_defaults_invalid_values_to_pbixray(self):
        from core.extraction_engines import normalize_extraction_engine

        self.assertEqual(normalize_extraction_engine(None), "auto")
        self.assertEqual(normalize_extraction_engine(""), "auto")
        self.assertEqual(normalize_extraction_engine(" PBIXRAY "), "pbixray")
        self.assertEqual(normalize_extraction_engine("unknown"), "pbixray")
        self.assertEqual(normalize_extraction_engine("daxstudio"), "pbixray")
        self.assertEqual(normalize_extraction_engine(" AUTO "), "auto")
        self.assertEqual(normalize_extraction_engine("pbip"), "pbip")

    def test_build_pbixray_csv_frames_maps_required_doc_csvs(self):
        from core.extraction_engines import build_pbixray_csv_frames

        frames, report = build_pbixray_csv_frames(FakePbixrayModel())

        self.assertEqual(set(frames.keys()), {
            "measures.csv",
            "columns.csv",
            "relationships.csv",
            "calculation_groups.csv",
            "parameters.csv",
            "partitions.csv",
        })
        self.assertEqual(report["engine"], "pbixray")
        self.assertEqual(report["status"], "success")

        measure = frames["measures.csv"].iloc[0].to_dict()
        self.assertEqual(measure["tableName"], "Vendas")
        self.assertEqual(measure["name"], "Receita")
        self.assertEqual(measure["expression"], "SUM(Vendas[Valor])")
        self.assertEqual(measure["displayFolder"], "Financeiro")

        columns = frames["columns.csv"]
        self.assertIn("'Vendas'[Valor]", set(columns["column"]))
        self.assertIn("'Calendario'[Ano]", set(columns["column"]))
        ano = columns[columns["name"] == "Ano"].iloc[0].to_dict()
        self.assertEqual(ano["expression"], "YEAR(Calendario[Data])")

        relationship = frames["relationships.csv"].iloc[0].to_dict()
        self.assertEqual(relationship["from"], "'Vendas'[Data]")
        self.assertEqual(relationship["to"], "'Calendario'[Data]")
        self.assertEqual(relationship["fromCardinality"], "*")
        self.assertEqual(relationship["toCardinality"], "1")
        self.assertEqual(relationship["isBidirectional"], "False")

        partition = frames["partitions.csv"].iloc[0].to_dict()
        self.assertEqual(partition["tableName"], "Vendas")
        self.assertEqual(partition["type"], "M")

        parameter = frames["parameters.csv"].iloc[0].to_dict()
        self.assertEqual(parameter["name"], "Servidor")

    def test_build_pbixray_csv_frames_maps_real_cardinality_formats_and_reports_skipped_rows(self):
        from core.extraction_engines import build_pbixray_csv_frames

        frames, report = build_pbixray_csv_frames(FakePbixrayRelationshipsModel())

        relationships = frames["relationships.csv"]
        self.assertEqual(len(relationships), 4)
        self.assertEqual(report["relationships_skipped"], 1)

        cardinalities = list(zip(relationships["fromCardinality"], relationships["toCardinality"]))
        self.assertEqual(cardinalities, [("*", "1"), ("1", "*"), ("*", "*"), ("1", "1")])
        self.assertEqual(relationships.iloc[1]["isBidirectional"], "True")


if __name__ == "__main__":
    unittest.main()
