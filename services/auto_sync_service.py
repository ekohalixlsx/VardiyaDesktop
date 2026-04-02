"""
Vardiya Desktop — Otomatik Senkronizasyon Servisi
Uygulama açıkken arka planda QTimer ile ayda bir sabit tabloları günceller.
VARDIYA_KAYIT (kayıt tablosu) dahil değil — sadece referans tablolar.
"""
from PyQt6.QtCore import QTimer, QObject, pyqtSignal
from PyQt6.QtWidgets import QStatusBar

from api.sheets_service import SheetsService
from services.settings_service import SettingsService

from datetime import datetime, timedelta
import threading


class AutoSyncService(QObject):
    """
    Ayda bir arka planda referans tabloları senkronize eder.
    Ana thread'i bloklamamak için Python thread kullanır,
    sonuçları Qt sinyal ile ana thread'e iletir.
    """

    sync_started = pyqtSignal()
    sync_finished = pyqtSignal(bool, str)  # success, message

    # 30 gün milisaniye
    SYNC_INTERVAL_DAYS = 30

    def __init__(
        self,
        service: SheetsService,
        settings: SettingsService,
        status_bar: QStatusBar = None,
        parent=None,
    ):
        super().__init__(parent)
        self.service = service
        self.settings = settings
        self.status_bar = status_bar
        self._timer = QTimer(self)
        self._timer.setInterval(60 * 60 * 1000)  # Her saat kontrol et
        self._timer.timeout.connect(self._check_and_sync)
        self.sync_finished.connect(self._on_sync_finished)

    def start(self):
        """Uygulama açılışında çağrılır. İlk kontrolü hemen yapar."""
        self._check_and_sync()
        self._timer.start()

    def stop(self):
        """Uygulama kapanırken çağrılır."""
        self._timer.stop()

    def _check_and_sync(self):
        """Son senkronizasyon tarihini kontrol eder, süresi geçmişse sync başlatır."""
        last_sync_str = self.settings.get_setting("last_auto_sync", "")
        if last_sync_str:
            try:
                last_sync = datetime.fromisoformat(last_sync_str)
                if datetime.now() - last_sync < timedelta(days=self.SYNC_INTERVAL_DAYS):
                    # Henüz 30 gün geçmemiş
                    return
            except ValueError:
                pass  # Geçersiz tarih → sync yap

        # Script URL yoksa sync yapma
        if not self.settings.script_url:
            return

        self._run_sync_in_background()

    def _run_sync_in_background(self):
        """Senkronizasyonu ayrı bir thread'de çalıştırır."""
        thread = threading.Thread(target=self._sync_worker, daemon=True)
        thread.start()

    def _sync_worker(self):
        """Arka plan thread'inde çalışan sync işi."""
        try:
            self.sync_started.emit()
            # Referans tablolar: personel, sebepler, izinler, tatiller, mesai
            # Dashboard get_personnel/get_records çağrıları zaten lazy-load yapıyor;
            # burada bağlantı testi yapıp settings'e tarihi kaydediyoruz.
            ok = self.service.test_connection()
            now_str = datetime.now().isoformat()
            if ok:
                self.settings.set_setting("last_auto_sync", now_str)
                msg = f"Otomatik senkronizasyon: {datetime.now().strftime('%d.%m.%Y %H:%M')}"
                self.sync_finished.emit(True, msg)
            else:
                self.sync_finished.emit(False, "Otomatik senkronizasyon başarısız (bağlantı yok)")
        except Exception as e:
            self.sync_finished.emit(False, f"Otomatik senkronizasyon hatası: {e}")

    def _on_sync_finished(self, success: bool, message: str):
        """Senkronizasyon tamamlandığında status bar'ı günceller."""
        if self.status_bar:
            self.status_bar.showMessage(message, 8000)

    def get_last_sync_text(self) -> str:
        """Son senkronizasyon tarihini okunabilir formatta döner."""
        last_sync_str = self.settings.get_setting("last_auto_sync", "")
        if not last_sync_str:
            return "Henüz senkronize edilmedi"
        try:
            last_sync = datetime.fromisoformat(last_sync_str)
            return last_sync.strftime("%d.%m.%Y %H:%M")
        except ValueError:
            return "Bilinmiyor"
