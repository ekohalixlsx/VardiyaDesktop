"""
Vardiya Desktop — Ana Pencere
Sidebar navigasyon + stacked sayfa sistemi.
"""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QStackedWidget,
    QFrame, QSizePolicy, QStatusBar, QDialog, QLineEdit,
    QPushButton, QFormLayout, QMessageBox, QApplication, QInputDialog
)
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont, QIcon, QCloseEvent, QScreen

from api.sheets_service import SheetsService
from services.settings_service import SettingsService
from config import APP_NAME, APP_VERSION

from ui.styles.theme import (
    MAIN_STYLESHEET, PRIMARY, ACCENT, TEXT_ON_PRIMARY, TEXT_SECONDARY,
    CARD_BACKGROUND, BACKGROUND, BORDER
)
from ui.dashboard.dashboard_view import DashboardView
from ui.table_manager.table_view import TableView
from ui.pdf_manager.pdf_file_view import PdfFileView

import sys
import os


class MainWindow(QMainWindow):
    """Ana uygulama penceresi."""

    PAGES = [
        ("📊", "Dashboard",   0),
        ("📋", "Tablolar",    1),
        ("📄", "Dilekçeler",  2),
        ("⚙️", "Ayarlar",     3),
    ]

    def __init__(self, settings: SettingsService, service: SheetsService):
        super().__init__()
        self.settings = settings
        self.service = service
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION}")

        if getattr(sys, "frozen", False):
            base_path = sys._MEIPASS
        else:
            base_path = os.path.dirname(os.path.abspath(__file__) + "/..")

        icon_path = os.path.join(os.path.dirname(base_path), "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        # ---- Responsive pencere boyutu (B4) ----
        screen_geo = QApplication.primaryScreen().availableGeometry()
        screen_w, screen_h = screen_geo.width(), screen_geo.height()
        saved_w, saved_h = settings.get_window_size()
        # Kayıtlı boyut küçükse ekranın %80'ini kullan
        win_w = max(1024, min(saved_w, int(screen_w * 0.80)))
        win_h = max(640,  min(saved_h, int(screen_h * 0.80)))
        self.resize(win_w, win_h)
        self.setMinimumSize(1024, 640)

        self.setStyleSheet(MAIN_STYLESHEET)
        self._setup_ui()
        self._init_data()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ---- SIDEBAR ----
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        # Dar ekranlarda sidebar daha dar (B4)
        sidebar_w = 180 if self.width() < 1280 else 230
        sidebar.setFixedWidth(sidebar_w)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)

        # Logo bölgesi
        logo_widget = QWidget()
        logo_widget.setFixedHeight(80)
        logo_widget.setStyleSheet(f"background-color: {PRIMARY};")
        logo_layout = QVBoxLayout(logo_widget)
        logo_layout.setContentsMargins(16, 12, 16, 12)
        logo_layout.setSpacing(0)

        self.lbl_app_name = QLabel(f"🏭 {APP_NAME}")
        self.lbl_app_name.setObjectName("sidebar_title")
        self.lbl_app_name.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        self.lbl_app_name.setWordWrap(False)
        self.lbl_app_name.setStyleSheet(f"color: {TEXT_ON_PRIMARY}; font-size: 15px; font-weight: bold; padding: 4px 0px;")
        logo_layout.addWidget(self.lbl_app_name)

        self.lbl_company = QLabel(self.settings.company_name or "—")
        self.lbl_company.setObjectName("sidebar_subtitle")
        self.lbl_company.setFont(QFont("Segoe UI", 11))
        logo_layout.addWidget(self.lbl_company)

        sidebar_layout.addWidget(logo_widget)

        # Ayraç
        sep = QFrame()
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background-color: rgba(255,255,255,0.07);")
        sidebar_layout.addWidget(sep)

        # Navigasyon listesi
        self.nav_list = QListWidget()
        self.nav_list.setObjectName("sidebar_list")
        self.nav_list.setFont(QFont("Segoe UI", 13))
        self.nav_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for icon, name, _ in self.PAGES:
            item = QListWidgetItem(f"  {icon}  {name}")
            item.setSizeHint(QSize(sidebar_w, 48))
            self.nav_list.addItem(item)
        self.nav_list.setCurrentRow(0)
        self.nav_list.currentRowChanged.connect(self._on_nav_changed)
        sidebar_layout.addWidget(self.nav_list, 1)

        # Alt bilgi
        sidebar_layout.addStretch()
        ver_lbl = QLabel(f"v{APP_VERSION}")
        ver_lbl.setFont(QFont("Segoe UI", 10))
        ver_lbl.setStyleSheet("color: rgba(255,255,255,0.25); padding: 10px 16px;")
        sidebar_layout.addWidget(ver_lbl)

        root_layout.addWidget(sidebar)

        # ---- İÇERİK ALANI ----
        content_area = QWidget()
        content_layout = QVBoxLayout(content_area)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # Üst bar
        header_bar = QFrame()
        header_bar.setObjectName("header_bar")
        header_bar.setFixedHeight(56)
        header_layout = QHBoxLayout(header_bar)
        header_layout.setContentsMargins(0, 0, 16, 0)

        self.lbl_page_title = QLabel("Dashboard")
        self.lbl_page_title.setObjectName("header_title")
        self.lbl_page_title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        header_layout.addWidget(self.lbl_page_title, 1)

        self.lbl_conn = QLabel("⏳ Bağlanıyor...")
        self.lbl_conn.setObjectName("connection_label")
        self.lbl_conn.setFont(QFont("Segoe UI", 11))
        self.lbl_conn.setStyleSheet(f"color: {TEXT_SECONDARY};")
        header_layout.addWidget(self.lbl_conn)

        content_layout.addWidget(header_bar)

        # Stacked sayfalar
        self.stacked = QStackedWidget()

        self.page_dashboard = DashboardView(self.service, self.settings, self)
        self.page_tables = TableView(self.service, self)
        self.page_pdfs = PdfFileView(self.service, self)
        self.page_settings = self._build_settings_page()

        self.stacked.addWidget(self.page_dashboard)
        self.stacked.addWidget(self.page_tables)
        self.stacked.addWidget(self.page_pdfs)
        self.stacked.addWidget(self.page_settings)

        content_layout.addWidget(self.stacked, 1)

        # Status bar
        self.status_bar = QStatusBar()
        self.status_bar.showMessage("Hazır")
        self.setStatusBar(self.status_bar)

        root_layout.addWidget(content_area, 1)

    def _build_settings_page(self) -> QWidget:
        """Ayarlar sayfası."""
        page = QWidget()
        page.setStyleSheet(f"background-color: {BACKGROUND};")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(40, 30, 40, 30)
        outer.setSpacing(20)

        title = QLabel("⚙️  Uygulama Ayarları")
        title.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        outer.addWidget(title)

        # ---- Veri Tabanı Ayarları Butonu (Script URL'yi açar) ----
        btn_advanced = QPushButton("🔒  Veri Tabanı Ayarları (Admin Şifresi Gerekir)")
        btn_advanced.setObjectName("btn_warning")
        btn_advanced.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        btn_advanced.setFixedHeight(42)
        btn_advanced.setStyleSheet("QPushButton { color: white; background-color: #FFA726; border-radius: 8px; padding: 8px 16px; font-weight: bold; } QPushButton:hover { background-color: #FB8C00; }")
        btn_advanced.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_advanced.clicked.connect(self._unlock_advanced_settings)
        outer.addWidget(btn_advanced)

        # ---- Script URL kartı (varsayılan gizli) ----
        self.card_url = self._settings_card("🌐  API Bağlantısı (Apps Script URL)")
        form1 = QFormLayout()
        form1.setSpacing(10)

        self.txt_url = QLineEdit(self.settings.script_url)
        self.txt_url.setPlaceholderText("https://script.google.com/macros/s/.../exec")
        self.txt_url.setFixedHeight(38)
        form1.addRow("Script URL:", self.txt_url)

        btn_save_url = QPushButton("💾  Kaydet & Bağlan")
        btn_save_url.setObjectName("btn_accent")
        btn_save_url.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        btn_save_url.setFixedHeight(38)
        btn_save_url.setStyleSheet("QPushButton { color: white; background-color: #26C6DA; border-radius: 8px; padding: 8px 16px; font-weight: bold; } QPushButton:hover { background-color: #00ACC1; }")
        btn_save_url.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save_url.clicked.connect(self._save_url)
        form1.addRow("", btn_save_url)

        self.card_url.layout().addLayout(form1)
        self.card_url.setVisible(False)  # Varsayılan gizli
        outer.addWidget(self.card_url)

        # Şirket adı kartı
        card2 = self._settings_card("🏢  Şirket Bilgileri")
        form2 = QFormLayout()
        form2.setSpacing(10)

        self.txt_company = QLineEdit(self.settings.company_name)
        self.txt_company.setPlaceholderText("Şirket adı (PDF raporlarda görünür)")
        self.txt_company.setFixedHeight(38)
        form2.addRow("Şirket Adı:", self.txt_company)

        btn_save_company = QPushButton("💾  Kaydet")
        btn_save_company.setObjectName("btn_accent")
        btn_save_company.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        btn_save_company.setFixedHeight(38)
        btn_save_company.setStyleSheet("QPushButton { color: white; background-color: #26C6DA; border-radius: 8px; padding: 8px 16px; font-weight: bold; } QPushButton:hover { background-color: #00ACC1; }")
        btn_save_company.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save_company.clicked.connect(self._save_company)
        form2.addRow("", btn_save_company)

        card2.layout().addLayout(form2)
        outer.addWidget(card2)

        # Şifre değiştirme kartı
        card3 = self._settings_card("🔑  Admin Şifre Değiştir")
        form3 = QFormLayout()
        form3.setSpacing(10)
        form3.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

        lbl_username = QLabel("Kullanıcı Adı:")
        lbl_username.setFont(QFont("Segoe UI", 12))
        lbl_username.setMinimumWidth(130)
        self.txt_new_username = QLineEdit(self.settings.admin_username)
        self.txt_new_username.setFixedHeight(38)
        form3.addRow(lbl_username, self.txt_new_username)

        lbl_newpass = QLabel("Yeni Şifre:")
        lbl_newpass.setFont(QFont("Segoe UI", 12))
        lbl_newpass.setMinimumWidth(130)
        self.txt_new_pass = QLineEdit()
        self.txt_new_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_new_pass.setPlaceholderText("Yeni şifre")
        self.txt_new_pass.setFixedHeight(38)
        form3.addRow(lbl_newpass, self.txt_new_pass)

        lbl_repeat = QLabel("Tekrar:")
        lbl_repeat.setFont(QFont("Segoe UI", 12))
        lbl_repeat.setMinimumWidth(130)
        self.txt_new_pass2 = QLineEdit()
        self.txt_new_pass2.setEchoMode(QLineEdit.EchoMode.Password)
        self.txt_new_pass2.setPlaceholderText("Yeni şifre (tekrar)")
        self.txt_new_pass2.setFixedHeight(38)
        form3.addRow(lbl_repeat, self.txt_new_pass2)

        btn_change_pass = QPushButton("🔑  Şifreyi Değiştir")
        btn_change_pass.setObjectName("btn_warning")
        btn_change_pass.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        btn_change_pass.setFixedHeight(38)
        btn_change_pass.setStyleSheet("QPushButton { color: white; background-color: #FFA726; border-radius: 8px; padding: 8px 16px; font-weight: bold; } QPushButton:hover { background-color: #FB8C00; }")
        btn_change_pass.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_change_pass.clicked.connect(self._change_password)
        form3.addRow("", btn_change_pass)

        card3.layout().addLayout(form3)
        outer.addWidget(card3)
        outer.addStretch()

        return page

    def _settings_card(self, title: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {CARD_BACKGROUND};
                border: 1px solid {BORDER};
                border-radius: 12px;
                padding: 8px;
            }}
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(12)
        lbl = QLabel(title)
        lbl.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        card_layout.addWidget(lbl)
        return card

    # ==========================================
    # Navigasyon
    # ==========================================

    def _on_nav_changed(self, index):
        if index < 0:
            return
        _, page_name, page_index = self.PAGES[index]
        self.lbl_page_title.setText(page_name)
        self.stacked.setCurrentIndex(page_index)

        # İlk açılışta veri yükle
        if page_index == 0 and not self.page_dashboard.all_records:
            self.page_dashboard.load_data()
        elif page_index == 1 and self.page_tables.list_sheets.count() == 0:
            self.page_tables.load_sheet_names()
        elif page_index == 2 and self.page_pdfs.list_folders.count() == 0:
            self.page_pdfs.load_folders()

    def _init_data(self):
        """İlk yükleme: bağlantı testi + dashboard verisi."""
        if self.settings.script_url:
            try:
                ok = self.service.test_connection()
                self.lbl_conn.setText("✅ API bağlı" if ok else "❌ API bağlanamadı")
            except Exception:
                self.lbl_conn.setText("❌ Bağlantı hatası")
        else:
            self.lbl_conn.setText("⚠️ URL ayarlanmadı (Ayarlar)")

        if self.settings.script_url:
            self.page_dashboard.load_data()

    # ==========================================
    # Ayarlar İşlemleri
    # ==========================================

    def _unlock_advanced_settings(self):
        """Admin şifresi ile İleri Ayarlar kartını açar."""
        password, ok = QInputDialog.getText(
            self, "İleri Ayarlar",
            "Admin şifresini girin:",
            QLineEdit.EchoMode.Password
        )
        if not ok:
            return
        username = self.settings.admin_username
        if self.settings.verify_admin(username, password):
            self.card_url.setVisible(True)
            QMessageBox.information(self, "Erişim Sağlandı", "İleri Ayarlar kilidi açıldı.")
        else:
            QMessageBox.warning(self, "Yetkisiz Erişim", "❌ Şifre hatalı. Erişim reddedildi.")

    def _save_url(self):
        url = self.txt_url.text().strip()
        if not url:
            QMessageBox.warning(self, "Uyarı", "URL boş bırakılamaz")
            return
        self.settings.script_url = url
        self.service.script_url = url
        QApplication.processEvents()
        try:
            ok = self.service.test_connection()
            if ok:
                self.lbl_conn.setText("✅ API bağlı")
                QMessageBox.information(self, "Başarılı", "API bağlantısı başarılı!\nURL kaydedildi.")
                self.page_dashboard.load_data()
            else:
                self.lbl_conn.setText("❌ Bağlanamadı")
                QMessageBox.warning(self, "Bağlantı Hatası", "Script URL geçerli değil veya API yanıt vermiyor.")
        except Exception as e:
            self.lbl_conn.setText("❌ Hata")
            QMessageBox.critical(self, "Hata", str(e))

    def _save_company(self):
        name = self.txt_company.text().strip()
        self.settings.company_name = name
        self.lbl_company.setText(name or "—")
        QMessageBox.information(self, "Kaydedildi", f"Şirket adı kaydedildi: {name or '(Boş)'}")

    def _change_password(self):
        new_user = self.txt_new_username.text().strip()
        new_pass = self.txt_new_pass.text()
        new_pass2 = self.txt_new_pass2.text()

        if not new_user or not new_pass:
            QMessageBox.warning(self, "Uyarı", "Kullanıcı adı ve şifre boş olamaz.")
            return
        if new_pass != new_pass2:
            QMessageBox.warning(self, "Uyarı", "Şifreler eşleşmiyor!")
            return

        self.settings.set_admin_credentials(new_user, new_pass)
        self.txt_new_pass.clear()
        self.txt_new_pass2.clear()
        QMessageBox.information(self, "Başarılı", "Admin kimlik bilgileri güncellendi.")

    def closeEvent(self, event: QCloseEvent):
        self.settings.set_window_size(self.width(), self.height())
        super().closeEvent(event)
