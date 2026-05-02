import unittest
from unittest.mock import patch


class ProvidersEnabledTest(unittest.TestCase):
    def test_default_provider_ignores_disabled_entries(self):
        from core.config_providers import get_default_config_id

        with patch(
            "core.config_providers.load_providers",
            return_value=[
                {"id": "disabled-default", "is_default": True, "enabled": False},
                {"id": "active-default", "is_default": True, "enabled": True},
            ],
        ):
            self.assertEqual(get_default_config_id(), "active-default")

    def test_get_config_by_id_rejects_disabled_provider(self):
        from core.config_providers import get_config_by_id

        with patch(
            "core.config_providers.load_providers",
            return_value=[
                {"id": "disabled", "name": "Desligado", "enabled": False},
                {"id": "active", "name": "Ativo", "enabled": True},
            ],
        ):
            self.assertIsNone(get_config_by_id("disabled"))
            self.assertEqual(get_config_by_id("active")["name"], "Ativo")


if __name__ == "__main__":
    unittest.main()
