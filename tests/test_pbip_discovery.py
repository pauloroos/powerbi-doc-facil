import os
import tempfile
import unittest


FIXTURE_ROOT = os.path.join(os.path.dirname(__file__), "fixtures", "pbip_minimal")


class PbipDiscoveryTest(unittest.TestCase):
    def test_discover_pbip_root_mode(self):
        from core.pbip_discovery import discover_project_sources

        sources = discover_project_sources(FIXTURE_ROOT)
        self.assertEqual(len(sources), 1)
        source = sources[0]
        self.assertEqual(source.source_type, "pbip")
        self.assertEqual(source.display_name, "SampleProject")
        self.assertTrue(source.report_dir)
        self.assertTrue(source.semantic_model_dir)

    def test_discover_batch_mode_pbip_file(self):
        from core.pbip_discovery import discover_project_sources

        with tempfile.TemporaryDirectory() as tmp:
            pbip_path = os.path.join(tmp, "SampleProject.pbip")
            with open(pbip_path, "w", encoding="utf-8") as handle:
                handle.write(open(os.path.join(FIXTURE_ROOT, "SampleProject.pbip"), encoding="utf-8").read())
            for folder_name in ("SampleProject.Report", "SampleProject.SemanticModel"):
                src = os.path.join(FIXTURE_ROOT, folder_name)
                dst = os.path.join(tmp, folder_name)
                os.makedirs(dst, exist_ok=True)
                for root, _, files in os.walk(src):
                    rel = os.path.relpath(root, src)
                    target_root = os.path.join(dst, rel) if rel != "." else dst
                    os.makedirs(target_root, exist_ok=True)
                    for file_name in files:
                        with open(os.path.join(root, file_name), "rb") as rf, open(os.path.join(target_root, file_name), "wb") as wf:
                            wf.write(rf.read())

            sources = discover_project_sources(tmp)
            self.assertEqual(len(sources), 1)
            self.assertEqual(sources[0].source_type, "pbip")

    def test_discover_raises_when_empty(self):
        from core.pbip_discovery import NoProjectSourcesError, discover_project_sources_or_raise

        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(NoProjectSourcesError):
                discover_project_sources_or_raise(tmp)


if __name__ == "__main__":
    unittest.main()
