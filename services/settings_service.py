"""
Vardiya Desktop — Uygulama Ayarları Servisi
JSON dosyası üzerinden yerel ayar yönetimi.
"""
import json
import os
import hashlib
from config import DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD


class SettingsService:
    """Uygulama ayarlarını JSON dosyasında saklar."""

    _SETTINGS_FILE = os.path.join(os.path.expanduser("~"), ".vardiya_desktop_settings.json")

    _DEFAULTS = {
        "script_url": "",
        "company_name": "",
        "admin_username": DEFAULT_ADMIN_USERNAME,
        "admin_password_hash": "",
        "remember_me": False,
        "window_width": 1280,
        "window_height": 800,
    }

    def __init__(self):
        self._data = dict(self._DEFAULTS)
        self._load()
        # İlk çalıştırmada varsayılan admin şifresini hash'le
        if not self._data.get("admin_password_hash"):
            self._data["admin_password_hash"] = self._hash(DEFAULT_ADMIN_PASSWORD)
            self._save()

    def _load(self):
        try:
            if os.path.exists(self._SETTINGS_FILE):
                with open(self._SETTINGS_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                self._data.update(saved)
        except Exception:
            pass

    def _save(self):
        try:
            with open(self._SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    @staticmethod
    def _hash(password: str) -> str:
        return hashlib.sha256(password.encode("utf-8")).hexdigest()

    # ---- Script URL ----
    @property
    def script_url(self) -> str:
        return self._data.get("script_url", "")

    @script_url.setter
    def script_url(self, value: str):
        self._data["script_url"] = value
        self._save()

    # ---- Şirket Adı ----
    @property
    def company_name(self) -> str:
        return self._data.get("company_name", "")

    @company_name.setter
    def company_name(self, value: str):
        self._data["company_name"] = value
        self._save()

    # ---- Admin ----
    @property
    def admin_username(self) -> str:
        return self._data.get("admin_username", DEFAULT_ADMIN_USERNAME)

    def verify_admin(self, username: str, password: str) -> bool:
        return (
            username == self.admin_username
            and self._hash(password) == self._data.get("admin_password_hash", "")
        )

    def set_admin_credentials(self, username: str, password: str):
        self._data["admin_username"] = username
        self._data["admin_password_hash"] = self._hash(password)
        self._save()

    # ---- Beni Hatırla ----
    def get_remember_me(self) -> bool:
        return self._data.get("remember_me", False)

    def set_remember_me(self, value: bool):
        self._data["remember_me"] = value
        self._save()

    @property
    def saved_password(self) -> str:
        return self._data.get("saved_password", "")

    @saved_password.setter
    def saved_password(self, value: str):
        self._data["saved_password"] = value
        self._save()

    # ---- Pencere Boyutu ----
    def get_window_size(self) -> tuple:
        return self._data.get("window_width", 1280), self._data.get("window_height", 800)

    def set_window_size(self, width: int, height: int):
        self._data["window_width"] = width
        self._data["window_height"] = height
        self._save()

    # ---- Genel Anahtar-Değer (AutoSync vb. için) ----
    def get_setting(self, key: str, default=None):
        return self._data.get(key, default)

    def set_setting(self, key: str, value):
        self._data[key] = value
        self._save()
