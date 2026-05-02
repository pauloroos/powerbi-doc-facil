import unittest


class ConfigDefaultsTest(unittest.TestCase):
    def test_merge_defaults_uses_pbixray_as_product_default_and_preserves_output_dir(self):
        from core.helpers import _merge_defaults

        self.assertEqual(_merge_defaults({})["default_extraction_engine"], "pbixray")
        self.assertEqual(_merge_defaults({})["default_output_dir"], "")
        self.assertEqual(
            _merge_defaults({"default_extraction_engine": "pbixray"})["default_extraction_engine"],
            "pbixray",
        )
        self.assertEqual(
            _merge_defaults({"default_extraction_engine": "bad-value"})["default_extraction_engine"],
            "pbixray",
        )
        self.assertEqual(
            _merge_defaults({"default_output_dir": r"C:\Exports"})["default_output_dir"],
            r"C:\Exports",
        )


if __name__ == "__main__":
    unittest.main()
