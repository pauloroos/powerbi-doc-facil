import unittest
from unittest.mock import patch


class NormalizeDetectedLocaleTest(unittest.TestCase):
    def test_known_tags_map_to_supported(self):
        from core.localization import normalize_detected_locale

        self.assertEqual(normalize_detected_locale("pt-BR"), "pt-BR")
        self.assertEqual(normalize_detected_locale("pt_BR"), "pt-BR")
        self.assertEqual(normalize_detected_locale("en-US"), "en")
        self.assertEqual(normalize_detected_locale("es-ES"), "es")

    def test_unknown_fallback_english(self):
        from core.localization import normalize_detected_locale

        self.assertEqual(normalize_detected_locale("fr-FR"), "en")
        self.assertEqual(normalize_detected_locale("de"), "en")
        self.assertEqual(normalize_detected_locale(""), "en")


class NormalizeDocumentationLanguagesListTest(unittest.TestCase):
    def test_dedupe_preserves_order(self):
        from core.localization import normalize_documentation_languages_list

        self.assertEqual(
            normalize_documentation_languages_list(["en", "pt-BR", "en"]),
            ["en", "pt-BR"],
        )


class DetectSystemLanguageTest(unittest.TestCase):
    def test_uses_locale_candidate_chain(self):
        from core.localization import detect_system_language

        with patch("core.localization._iter_os_locale_string_candidates") as fake:
            fake.return_value = ["pt_PT"]
            self.assertEqual(detect_system_language(), "pt-BR")

    def test_fallback_en_when_iterator_empty(self):
        from core.localization import detect_system_language

        with patch("core.localization._iter_os_locale_string_candidates") as fake:
            fake.return_value = []
            self.assertEqual(detect_system_language(), "en")
