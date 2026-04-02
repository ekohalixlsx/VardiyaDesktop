"""
Vardiya Desktop — Dashboard Ekranı
Personel bazlı istatistikler, çalışma grafikleri ve PDF rapor oluşturma.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QFrame, QSizePolicy, QApplication, QMessageBox, QFileDialog, QScrollArea
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

from api.models import Personnel, VardiyaRecord
from api.sheets_service import SheetsService
from services.settings_service import SettingsService
from services.pdf_service import PdfReportService
from ui.styles.theme import *
from ui.dashboard.stat_cards import StatCard
from ui.dashboard.charts import VardiyaChart, group_by_day, group_by_month

from datetime import datetime
from collections import defaultdict


class DataWorker(QThread):
    finished = pyqtSignal(list, list)  # personnel, records
    error = pyqtSignal(str)

    def __init__(self, service: SheetsService):
        super().__init__()
        self.service = service

    def run(self):
        try:
            personnel = self.service.get_personnel()
            records = self.service.get_records()
            self.finished.emit(personnel, records)
        except Exception as e:
            self.error.emit(str(e))


def _parse_toplam_minutes(toplam: str) -> int:
    """'Xs Yd' formatını dakikaya çevirir."""
    if not toplam:
        return 0
    hours, minutes = 0, 0
    parts = toplam.lower().replace("s", "s ").split()
    for part in parts:
        if "s" in part:
            try: hours = int(part.replace("s", ""))
            except: pass
        elif "d" in part:
            try: minutes = int(part.replace("d", ""))
            except: pass
    return hours * 60 + minutes


class DashboardView(QWidget):
    """Yönetici dashboard ekranı."""

    def __init__(self, sheets_service: SheetsService,
                 settings_service: SettingsService, parent=None):
        super().__init__(parent)
        self.service = sheets_service
        self.settings = settings_service
        self.pdf_service = PdfReportService()

        self.personnel: list[Personnel] = []
        self.all_records: list[VardiyaRecord] = []
        self.filtered_records: list[VardiyaRecord] = []
        self.selected_personnel: Personnel = None
        self.current_view = 0  # 0: Günlük, 1: Aylık

        self._worker = None
        self._setup_ui()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background-color: transparent; border: none; }")

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # ---- ÜST BAR ----
        top_bar = QHBoxLayout()
        top_bar.setSpacing(12)

        self.lbl_title = QLabel("Yönetici Paneli")
        self.lbl_title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        self.lbl_title.setStyleSheet(f"color: {TEXT_PRIMARY};")
        top_bar.addWidget(self.lbl_title)
        top_bar.addStretch()

        self.cmb_personnel = QComboBox()
        self.cmb_personnel.setFont(QFont("Segoe UI", 12))
        self.cmb_personnel.setFixedWidth(260)
        self.cmb_personnel.setFixedHeight(38)
        self.cmb_personnel.currentIndexChanged.connect(self._on_personnel_changed)
        top_bar.addWidget(self.cmb_personnel)

        self.cmb_view = QComboBox()
        self.cmb_view.setFont(QFont("Segoe UI", 12))
        self.cmb_view.setFixedWidth(130)
        self.cmb_view.setFixedHeight(38)
        self.cmb_view.addItems(["Günlük (Son 33)", "Aylık Özet"])
        self.cmb_view.currentIndexChanged.connect(self._on_view_changed)
        top_bar.addWidget(self.cmb_view)

        self.btn_pdf = QPushButton("📄 PDF Rapor")
        self.btn_pdf.setObjectName("btn_accent")
        self.btn_pdf.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.btn_pdf.setFixedHeight(38)
        self.btn_pdf.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pdf.clicked.connect(self._generate_pdf)
        top_bar.addWidget(self.btn_pdf)

        self.btn_refresh = QPushButton("🔄 Yenile")
        self.btn_refresh.setObjectName("btn_secondary")
        self.btn_refresh.setFont(QFont("Segoe UI", 11))
        self.btn_refresh.setFixedHeight(38)
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self.load_data)
        top_bar.addWidget(self.btn_refresh)

        layout.addLayout(top_bar)

        # Durum mesajı
        self.lbl_status = QLabel("")
        self.lbl_status.setFont(QFont("Segoe UI", 11))
        self.lbl_status.setStyleSheet(f"color: {TEXT_SECONDARY};")
        layout.addWidget(self.lbl_status)

        # ---- İSTATİSTİK KARTLARI ----
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(16)

        self.card_toplam = StatCard("Toplam Çalışma", "0s", "Bu dönem", GRADIENT_TEAL)
        self.card_kayit = StatCard("Kayıt Sayısı", "0", "Giriş/çıkış kaydı", GRADIENT_AMBER)
        self.card_ortalama = StatCard("Günlük Ortalama", "0s", "Çalışma süres", GRADIENT_PURPLE)

        cards_layout.addWidget(self.card_toplam)
        cards_layout.addWidget(self.card_kayit)
        cards_layout.addWidget(self.card_ortalama)
        layout.addLayout(cards_layout)

        # ---- GRAFİK ----
        chart_container = QFrame()
        chart_container.setStyleSheet(f"""
            QFrame {{
                background-color: {CARD_BACKGROUND};
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}
        """)
        chart_layout = QVBoxLayout(chart_container)
        chart_layout.setContentsMargins(16, 16, 16, 16)

        self.lbl_chart_title = QLabel("Çalışma Verisi")
        self.lbl_chart_title.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        chart_layout.addWidget(self.lbl_chart_title)

        self.chart = VardiyaChart(self)
        self.chart.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.chart.setMinimumHeight(320)
        chart_layout.addWidget(self.chart, 1)

        layout.addWidget(chart_container, 1)

        scroll.setWidget(content)
        main_layout.addWidget(scroll)

    # ==========================================
    # Veri Yükleme
    # ==========================================

    def load_data(self):
        self.lbl_status.setText("⏳ Veriler yükleniyor...")
        self.setEnabled(False)
        self._worker = DataWorker(self.service)
        self._worker.finished.connect(self._on_data_loaded)
        self._worker.error.connect(self._on_data_error)
        self._worker.start()

    def _on_data_loaded(self, personnel, records):
        self.personnel = personnel
        self.all_records = records

        self.cmb_personnel.blockSignals(True)
        self.cmb_personnel.clear()
        self.cmb_personnel.addItem("Tüm Personel", None)
        for p in personnel:
            self.cmb_personnel.addItem(f"{p.ad_soyad} ({p.bolum_adi})", p)
        self.cmb_personnel.blockSignals(False)

        self.lbl_status.setText(f"✅ Hazır. {len(records)} vardiya kaydı yüklendi.")
        self.setEnabled(True)
        self._refresh_ui()

    def _on_data_error(self, err):
        self.lbl_status.setText(f"❌ {err}")
        self.setEnabled(True)

    # ==========================================
    # UI Güncelleme
    # ==========================================

    def _on_personnel_changed(self, index):
        self.selected_personnel = self.cmb_personnel.itemData(index)
        self._refresh_ui()

    def _on_view_changed(self, index):
        self.current_view = index
        self._refresh_ui()

    def _refresh_ui(self):
        if self.selected_personnel:
            self.filtered_records = [
                r for r in self.all_records
                if r.personel_id == self.selected_personnel.personel_id
            ]
        else:
            self.filtered_records = self.all_records

        # Toplam çalışma (dakika)
        total_min = sum(_parse_toplam_minutes(r.toplam_calisma) for r in self.filtered_records)
        total_h = total_min // 60
        total_m = total_min % 60

        kayit_count = len(self.filtered_records)
        avg_min = total_min // kayit_count if kayit_count > 0 else 0
        avg_h = avg_min // 60
        avg_m = avg_min % 60

        self.card_toplam.update_values(f"{total_h}s {total_m}d", "Bu dönem toplam")
        self.card_kayit.update_values(str(kayit_count), "Giriş/çıkış kaydı")
        self.card_ortalama.update_values(f"{avg_h}s {avg_m}d", "Kayıt başına ort.")

        # Grafik
        if self.current_view == 0:
            groups = group_by_day(self.filtered_records, 33)
            self.lbl_chart_title.setText("Son 33 Günlük Çalışma (saat)")
        else:
            groups = group_by_month(self.filtered_records)
            self.lbl_chart_title.setText("Aylık Çalışma Özeti (saat)")

        self.chart.update_chart(groups, "saat")

    # ==========================================
    # PDF Rapor
    # ==========================================

    def _generate_pdf(self):
        if not self.selected_personnel:
            QMessageBox.information(self, "PDF Rapor",
                "PDF rapor için listeden belirli bir personel seçin.")
            return
        if not self.filtered_records:
            QMessageBox.information(self, "PDF Rapor",
                "Seçili personel için kayıt bulunamadı.")
            return

        import os
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        name_part = self.selected_personnel.ad_soyad.replace(" ", "_")
        from datetime import datetime
        date_part = datetime.now().strftime("%Y%m")
        default_path = os.path.join(desktop, f"Vardiya_Rapor_{name_part}_{date_part}.pdf")

        save_path, _ = QFileDialog.getSaveFileName(
            self, "PDF Kaydet", default_path, "PDF Dosyaları (*.pdf)"
        )
        if not save_path:
            return

        self.lbl_status.setText("⏳ PDF oluşturuluyor...")
        QApplication.processEvents()

        generated = self.pdf_service.generate_monthly_report(
            personnel=self.selected_personnel,
            records=self.filtered_records,
            company_name=self.settings.company_name,
            output_path=save_path,
        )

        if generated and os.path.exists(generated):
            self.lbl_status.setText(f"✅ PDF kaydedildi: {save_path}")
            ret = QMessageBox.question(
                self, "Başarılı",
                "Rapor oluşturuldu. Şimdi açmak ister misiniz?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ret == QMessageBox.StandardButton.Yes:
                self.pdf_service.open_pdf(save_path)
        else:
            self.lbl_status.setText("❌ PDF oluşturulamadı")
            QMessageBox.critical(self, "Hata", "PDF oluşturulurken hata oluştu.")
