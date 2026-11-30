import os
from kivy.storage.jsonstore import JsonStore

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
STORE_PATH = os.path.join(PROJECT_DIR, "vn_settings.json")

DEFAULTS = {
    "voice_enabled": True,
    "images_enabled": True,
    "text_enabled": True,
}


class VNSettingsStore:
    def __init__(self, path=STORE_PATH):
        self._store = JsonStore(path)
        if not self._store.exists("vn"):
            self._store.put("vn", **DEFAULTS)

    def get_all(self) -> dict:
        data = dict(DEFAULTS)
        if self._store.exists("vn"):
            saved = dict(self._store.get("vn"))
            for k in DEFAULTS:
                if k in saved:
                    data[k] = bool(saved[k])
        return data

    def get(self, key: str) -> bool:
        return self.get_all().get(key, DEFAULTS.get(key, True))

    def set(self, key: str, value: bool):
        cur = self.get_all()
        cur[key] = bool(value)
        self._store.put("vn", **cur)