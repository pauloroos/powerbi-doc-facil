"""
Persistência das configurações de provedores de IA (providers.json).
"""
import os
import json
from typing import List, Optional, Any

PROVIDERS_FILE = "providers.json"


def _path():
    return os.path.join(os.getcwd(), PROVIDERS_FILE)


def load_providers() -> List[dict]:
    path = _path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_providers(providers: List[dict]) -> None:
    path = _path()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(providers, f, indent=2, ensure_ascii=False)


def get_default_config_id() -> Optional[str]:
    providers = load_providers()
    for p in providers:
        if p.get("is_default"):
            return p.get("id")
    return None


def get_config_by_id(config_id: str) -> Optional[dict]:
    for p in load_providers():
        if p.get("id") == config_id:
            return p
    return None
