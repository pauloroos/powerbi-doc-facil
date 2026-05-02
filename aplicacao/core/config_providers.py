"""
Persistência das configurações de provedores de IA (providers.json).
"""
import os
import json
import base64
from typing import List, Optional, Any
import win32crypt

from core.helpers import get_user_data_dir

PROVIDERS_FILE = "providers.json"
ENCRYPTED_FORMAT = "dpapi-v1"


def _path():
    return os.path.join(get_user_data_dir(), PROVIDERS_FILE)


def _encrypt_payload(raw: str) -> str:
    encrypted = win32crypt.CryptProtectData(raw.encode("utf-8"), "providers", None, None, None, 0)
    return base64.b64encode(encrypted).decode("ascii")


def _decrypt_payload(payload: str) -> str:
    encrypted = base64.b64decode(payload.encode("ascii"))
    decrypted = win32crypt.CryptUnprotectData(encrypted, None, None, None, 0)[1]
    return decrypted.decode("utf-8")


def _write_encrypted(path: str, providers: List[dict]) -> None:
    raw = json.dumps(providers, indent=2, ensure_ascii=False)
    envelope = {
        "format": ENCRYPTED_FORMAT,
        "payload": _encrypt_payload(raw),
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(envelope, f, indent=2, ensure_ascii=False)


def load_providers() -> List[dict]:
    path = _path()
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                providers = _normalize_providers(data)
                _write_encrypted(path, providers)
                return providers
            if isinstance(data, dict) and data.get("format") == ENCRYPTED_FORMAT and isinstance(data.get("payload"), str):
                decrypted = _decrypt_payload(data["payload"])
                providers = json.loads(decrypted)
                return _normalize_providers(providers) if isinstance(providers, list) else []
            return []
    except Exception:
        return []


def _normalize_providers(providers: List[dict]) -> List[dict]:
    normalized = []
    for provider in providers:
        item = dict(provider)
        if (item.get("provider_type") or "").lower() == "cursor":
            continue
        item["enabled"] = bool(item.get("enabled", True))
        if not item["enabled"]:
            item["is_default"] = False
        normalized.append(item)
    return normalized


def save_providers(providers: List[dict]) -> None:
    path = _path()
    _write_encrypted(path, _normalize_providers(providers))


def get_default_config_id() -> Optional[str]:
    providers = load_providers()
    for p in providers:
        if p.get("enabled", True) and p.get("is_default"):
            return p.get("id")
    return None


def get_config_by_id(config_id: str) -> Optional[dict]:
    for p in load_providers():
        if p.get("enabled", True) and p.get("id") == config_id:
            return p
    return None
