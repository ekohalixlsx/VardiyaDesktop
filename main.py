"""
Vardiya Desktop — Uygulama Giriş Noktası
"""
import sys
import os

from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import Qt

from config import APP_NAME, APP_VERSION, SHEETS_SCRIPT_URL
from services.settings_service import SettingsService
from services.auto_sync_service import AutoSyncService
from api.sheets_service import SheetsService
from ui.login_dialog import LoginDialog
from ui.main_window import MainWindow
from ui.styles.theme import MAIN_STYLESHEET


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)

    # Stil
    app.setStyleSheet(MAIN_STYLESHEET)

    # İkon
    if getattr(sys, "frozen", False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))

    icon_path = os.path.join(base_path, "icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # Servisler
    settings = SettingsService()

    # Script URL — config.py'den ya da ayarlardan
    script_url = settings.script_url or SHEETS_SCRIPT_URL
    service = SheetsService(script_url=script_url)

    # Login dialog
    login_dlg = LoginDialog(settings)
    login_dlg.setStyleSheet(MAIN_STYLESHEET)

    if login_dlg.exec() != LoginDialog.DialogCode.Accepted:
        sys.exit(0)

    # Ana pencere
    window = MainWindow(settings=settings, service=service)

    # Otomatik arka plan senkronizasyonu (B5)
    auto_sync = AutoSyncService(
        service=service,
        settings=settings,
        status_bar=window.status_bar,
        parent=window,
    )
    auto_sync.start()

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
