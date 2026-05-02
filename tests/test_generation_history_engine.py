import tempfile
import unittest
from unittest.mock import patch


def _seed_run_with_timings(run_id, dataset_name="Modelo", **timing_overrides):
    from core import generation_history

    timings = {
        "extraction_seconds": 1.5,
        "ai_seconds": 12.25,
        "doc_seconds": 2.0,
        "duration_seconds": 15.75,
    }
    timings.update(timing_overrides)
    generation_history.insert_run(
        run_id,
        folder=r"C:\PBIX\Projeto",
        use_ai=True,
        extraction_engine="pbixray",
    )
    generation_history.update_run_success(
        run_id,
        result_path=r"C:\Saida\Projeto",
        datasets_count=1,
        datasets_summary=[
            {
                "dataset_name": dataset_name,
                "result_path": r"C:\Saida\Projeto",
                "num_tables": 1,
                "num_columns": 2,
                "num_measures": 3,
                "num_relationships": 4,
                **timings,
            }
        ],
    )


class GenerationHistoryEngineTest(unittest.TestCase):
    def test_insert_run_persists_normalized_extraction_engine(self):
        from core import generation_history

        with tempfile.TemporaryDirectory() as tmp, patch("core.generation_history.get_user_data_dir", return_value=tmp):
            generation_history.insert_run(
                "run-1",
                folder=r"C:\PBIX",
                use_ai=False,
                extraction_engine="PBIXRAY",
            )

            conn = generation_history._get_conn()
            try:
                row = conn.execute("SELECT extraction_engine FROM generation_runs WHERE id = ?", ("run-1",)).fetchone()
            finally:
                conn.close()

        self.assertEqual(row["extraction_engine"], "pbixray")

    def test_recent_runs_include_run_id_and_dataset_result_paths_limited_to_five(self):
        from core import generation_history

        with tempfile.TemporaryDirectory() as tmp, patch("core.generation_history.get_user_data_dir", return_value=tmp):
            for index in range(6):
                run_id = f"run-{index}"
                generation_history.insert_run(
                    run_id,
                    folder=rf"C:\PBIX\Projeto{index}",
                    use_ai=False,
                    extraction_engine="pbixray",
                )
                generation_history.update_run_success(
                    run_id,
                    result_path=rf"C:\Saida\Projeto{index}",
                    datasets_count=1,
                    datasets_summary=[
                        {
                            "dataset_name": f"Modelo{index}",
                            "result_path": rf"C:\Saida\Projeto{index}",
                            "num_tables": 1,
                            "num_columns": 2,
                            "num_measures": 3,
                            "num_relationships": 4,
                        }
                    ],
                )

            metrics = generation_history.get_metrics()

        self.assertEqual(len(metrics["recentRuns"]), 5)
        self.assertEqual(metrics["recentRuns"][0]["runId"], "run-5")
        self.assertEqual(metrics["recentRuns"][0]["datasets"][0]["name"], "Modelo5")
        self.assertEqual(metrics["recentRuns"][0]["datasets"][0]["resultPath"], r"C:\Saida\Projeto5")

    def test_update_run_success_persists_phase_timings(self):
        from core import generation_history

        with tempfile.TemporaryDirectory() as tmp, patch("core.generation_history.get_user_data_dir", return_value=tmp):
            _seed_run_with_timings("run-timings")

            conn = generation_history._get_conn()
            try:
                row = conn.execute(
                    """
                    SELECT extraction_seconds, ai_seconds, doc_seconds, duration_seconds
                    FROM generation_run_datasets
                    WHERE run_id = ?
                    """,
                    ("run-timings",),
                ).fetchone()
            finally:
                conn.close()

        self.assertAlmostEqual(row["extraction_seconds"], 1.5)
        self.assertAlmostEqual(row["ai_seconds"], 12.25)
        self.assertAlmostEqual(row["doc_seconds"], 2.0)
        self.assertAlmostEqual(row["duration_seconds"], 15.75)

    def test_recent_runs_expose_run_and_dataset_durations(self):
        from core import generation_history

        with tempfile.TemporaryDirectory() as tmp, patch("core.generation_history.get_user_data_dir", return_value=tmp):
            _seed_run_with_timings("run-with-timings", dataset_name="ModeloA")

            metrics = generation_history.get_metrics()

        run = metrics["recentRuns"][0]
        self.assertEqual(run["runId"], "run-with-timings")
        self.assertIsNotNone(run["runDurationSeconds"])
        self.assertGreaterEqual(float(run["runDurationSeconds"]), 0.0)
        dataset = run["datasets"][0]
        self.assertEqual(dataset["name"], "ModeloA")
        self.assertAlmostEqual(dataset["durationSeconds"], 15.75)
        self.assertAlmostEqual(dataset["extractionSeconds"], 1.5)
        self.assertAlmostEqual(dataset["aiSeconds"], 12.25)
        self.assertAlmostEqual(dataset["docSeconds"], 2.0)

    def test_recent_runs_handle_legacy_runs_without_timings(self):
        """Execuções antigas (sem timings persistidos) devem retornar None nos campos."""
        from core import generation_history

        with tempfile.TemporaryDirectory() as tmp, patch("core.generation_history.get_user_data_dir", return_value=tmp):
            generation_history.insert_run(
                "run-legacy",
                folder=r"C:\PBIX\Legacy",
                use_ai=False,
                extraction_engine="pbixray",
            )
            generation_history.update_run_success(
                "run-legacy",
                result_path=r"C:\Saida\Legacy",
                datasets_count=1,
                datasets_summary=[
                    {
                        "dataset_name": "ModeloLegacy",
                        "result_path": r"C:\Saida\Legacy",
                        "num_tables": 1,
                        "num_columns": 2,
                        "num_measures": 3,
                        "num_relationships": 4,
                    }
                ],
            )

            metrics = generation_history.get_metrics()

        run = metrics["recentRuns"][0]
        self.assertEqual(run["runId"], "run-legacy")
        dataset = run["datasets"][0]
        self.assertIsNone(dataset["durationSeconds"])
        self.assertIsNone(dataset["extractionSeconds"])
        self.assertIsNone(dataset["aiSeconds"])
        self.assertIsNone(dataset["docSeconds"])

    def test_compute_datasets_summary_uses_provided_timings(self):
        from core import generation_history

        with tempfile.TemporaryDirectory() as tmp:
            import os

            arquivos_dir = os.path.join(tmp, "Arquivos", "ModeloX")
            os.makedirs(arquivos_dir, exist_ok=True)
            # cabeçalho mínimo para que _count_csv_lines retorne 0
            for csv_name in ("columns.csv", "measures.csv", "relationships.csv"):
                with open(os.path.join(arquivos_dir, csv_name), "w", encoding="utf-8") as f:
                    f.write("dummy\n")

            count, summary = generation_history.compute_datasets_summary(
                tmp,
                dataset_timings={
                    "ModeloX": {
                        "extraction_seconds": 4.0,
                        "ai_seconds": 6.0,
                        "doc_seconds": 0.5,
                    }
                },
            )

        self.assertEqual(count, 1)
        item = summary[0]
        self.assertEqual(item["dataset_name"], "ModeloX")
        self.assertAlmostEqual(item["extraction_seconds"], 4.0)
        self.assertAlmostEqual(item["ai_seconds"], 6.0)
        self.assertAlmostEqual(item["doc_seconds"], 0.5)
        # duração foi inferida como soma das fases
        self.assertAlmostEqual(item["duration_seconds"], 10.5)

    def test_get_metrics_providers_only_nonzero_sorted_by_count_then_label(self):
        """Gráfico na Home: só tipos usados e ordenação desc (empate por rótulo)."""
        from core import generation_history

        def _finish(run_id):
            generation_history.update_run_success(
                run_id,
                result_path=r"C:\Out",
                datasets_count=1,
                datasets_summary=[
                    {
                        "dataset_name": "M",
                        "result_path": r"C:\Out",
                        "num_tables": 1,
                        "num_columns": 2,
                        "num_measures": 3,
                        "num_relationships": 4,
                    }
                ],
            )

        with tempfile.TemporaryDirectory() as tmp, patch("core.generation_history.get_user_data_dir", return_value=tmp):
            generation_history.insert_run("r1", folder=r"C:\P1", use_ai=True, extraction_engine="pbixray", provider_type="google")
            _finish("r1")
            generation_history.insert_run("r2", folder=r"C:\P2", use_ai=True, extraction_engine="pbixray", provider_type="google")
            _finish("r2")
            generation_history.insert_run("r3", folder=r"C:\P3", use_ai=True, extraction_engine="pbixray", provider_type="openai")
            _finish("r3")
            generation_history.insert_run("r4", folder=r"C:\P4", use_ai=True, extraction_engine="pbixray", provider_type="openai")
            _finish("r4")
            generation_history.insert_run("r5", folder=r"C:\P5", use_ai=True, extraction_engine="pbixray", provider_type="openai")
            _finish("r5")

            metrics = generation_history.get_metrics()
            prov = metrics.get("providers", [])

        self.assertEqual([(p["provider"], p["count"]) for p in prov], [
            ("OpenAI", 3),
            ("Google", 2),
        ])


if __name__ == "__main__":
    unittest.main()
