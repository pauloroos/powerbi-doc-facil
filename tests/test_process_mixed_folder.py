import os
import tempfile
import unittest


FIXTURE_ROOT = os.path.join(os.path.dirname(__file__), "fixtures", "pbip_minimal")


class ProcessMixedFolderTest(unittest.TestCase):
    def test_mixed_folder_discovers_pbix_and_pbip(self):
        from core.pbip_discovery import discover_project_sources

        with tempfile.TemporaryDirectory() as tmp:
            open(os.path.join(tmp, "LegacyModel.pbix"), "wb").close()
            pbip_path = os.path.join(tmp, "SampleProject.pbip")
            with open(os.path.join(FIXTURE_ROOT, "SampleProject.pbip"), encoding="utf-8") as src, open(pbip_path, "w", encoding="utf-8") as dst:
                dst.write(src.read())
            for folder_name in ("SampleProject.Report", "SampleProject.SemanticModel"):
                src_dir = os.path.join(FIXTURE_ROOT, folder_name)
                dst_dir = os.path.join(tmp, folder_name)
                os.makedirs(dst_dir, exist_ok=True)
                for root, _, files in os.walk(src_dir):
                    rel = os.path.relpath(root, src_dir)
                    target = os.path.join(dst_dir, rel) if rel != "." else dst_dir
                    os.makedirs(target, exist_ok=True)
                    for file_name in files:
                        with open(os.path.join(root, file_name), "rb") as rf, open(os.path.join(target, file_name), "wb") as wf:
                            wf.write(rf.read())

            sources = discover_project_sources(tmp)
            self.assertEqual(len(sources), 2)
            by_type = {source.source_type: source.display_name for source in sources}
            self.assertEqual(by_type["pbix"], "LegacyModel")
            self.assertEqual(by_type["pbip"], "SampleProject")


if __name__ == "__main__":
    unittest.main()
