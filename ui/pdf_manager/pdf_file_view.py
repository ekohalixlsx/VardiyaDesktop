"""
Vardiya Desktop — Dilekçe PDF Dosya Yönetimi Ekranı
Google Drive'daki Dilekceler_PDF klasöründeki PDF'leri listeler,
açar, yazdırır ve (çoklu) siler.
"""
import os
import sys
import tempfile
import subprocess
from typing import Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QFrame, QApplication, QCheckBox, QAbstractItemView
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from api.sheets_service import SheetsService
from api.models import DriveFolder, DrivePdf
from ui.styles.theme import *


class DataLoaderThread(QThread):
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, func, *args):
        super().__init__()
        self.func = func
        self.args = args

    def run(self):
        try:
            self.finished.emit(self.func(*self.args))
        except Exception as e:
            self.error.emit(str(e))


class PdfFileView(QWidget):
    """Google Drive dilekçe PDF yönetimi ekranı."""

    def __init__(self, sheets_service: SheetsService, parent=None):
        super().__init__(parent)
        self.service = sheets_service
        self.folders: list[DriveFolder] = []
        self.pdfs: list[DrivePdf] = []
        self._thread = None
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # --- SOL PANEL (Personel klasörleri) ---
        left_panel = QFrame()
        left_panel.setFixedWidth(250)
        left_panel.setStyleSheet(f"""
            QFrame {{
                background-color: {CARD_BACKGROUND};
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(12, 16, 12, 12)
        left_layout.setSpacing(8)

        lbl_folders = QLabel("👤  Personel Klasörleri")
        lbl_folders.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        left_layout.addWidget(lbl_folders)

        self.list_folders = QListWidget()
        self.list_folders.setStyleSheet(f"""
            QListWidget {{
                background: transparent;
                border: none;
                outline: none;
            }}
            QListWidget::item {{
                padding: 10px 12px;
                border-radius: 8px;
                margin: 2px 0;
                font-size: 13px;
            }}
            QListWidget::item:selected {{
                background-color: rgba(38, 198, 218, 0.15);
                color: {ACCENT};
                font-weight: bold;
            }}
            QListWidget::item:hover:!selected {{
                background-color: {BACKGROUND};
            }}
        """)
        self.list_folders.currentRowChanged.connect(self._on_folder_selected)
        left_layout.addWidget(self.list_folders, 1)

        btn_reload = QPushButton("🔄  Klasörleri Yenile")
        btn_reload.setObjectName("btn_secondary")
        btn_reload.setFont(QFont("Segoe UI", 11))
        btn_reload.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_reload.clicked.connect(self.load_folders)
        left_layout.addWidget(btn_reload)

        layout.addWidget(left_panel)

        # --- SAĞ PANEL (PDF listesi) ---
        right_panel = QFrame()
        right_panel.setStyleSheet(f"""
            QFrame {{
                background-color: {CARD_BACKGROUND};
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}
        """)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(16, 16, 16, 16)
        right_layout.setSpacing(12)

        # Başlık ve araç çubuğu
        toolbar = QHBoxLayout()

        self.lbl_folder_name = QLabel("Bir klasör seçin")
        self.lbl_folder_name.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        toolbar.addWidget(self.lbl_folder_name)
        toolbar.addStretch()

        self.btn_select_all = QPushButton("☑ Tümünü Seç")
        self.btn_select_all.setObjectName("btn_secondary")
        self.btn_select_all.setFont(QFont("Segoe UI", 11))
        self.btn_select_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_select_all.clicked.connect(self._select_all)
        toolbar.addWidget(self.btn_select_all)

        self.btn_delete_selected = QPushButton("🗑️ Seçilenleri Sil")
        self.btn_delete_selected.setObjectName("btn_danger")
        self.btn_delete_selected.setFont(QFont("Segoe UI", 11))
        self.btn_delete_selected.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete_selected.clicked.connect(self._on_delete_selected)
        toolbar.addWidget(self.btn_delete_selected)

        right_layout.addLayout(toolbar)

        # PDF tablosu
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["☐", "Dosya Adı", "Tarih", "Aç", "Yazdır"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(0, 36)
        self.table.setColumnWidth(3, 60)
        self.table.setColumnWidth(4, 70)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(True)
        self.table.setAlternatingRowColors(True)
        self.table.setStyleSheet(f"QTableWidget {{ alternate-background-color: {BACKGROUND}; }}")
        right_layout.addWidget(self.table, 1)

        self.lbl_status = QLabel("")
        self.lbl_status.setFont(QFont("Segoe UI", 11))
        self.lbl_status.setStyleSheet(f"color: {TEXT_SECONDARY};")
        self.lbl_status.setWordWrap(True)
        right_layout.addWidget(self.lbl_status)

        layout.addWidget(right_panel, 1)

    # ==========================================
    # Veri Yükleme
    # ==========================================

    def load_folders(self):
        self.lbl_status.setText("⏳ Klasörler yükleniyor...")
        self._thread = DataLoaderThread(self.service.get_dilekce_folders)
        self._thread.finished.connect(self._on_folders_loaded)
        self._thread.error.connect(self._on_error)
        self._thread.start()

    def _on_folders_loaded(self, folders: list):
        self.folders = folders
        self.list_folders.clear()
        for folder in folders:
            item = QListWidgetItem(f"📁  {folder.name}")
            item.setData(Qt.ItemDataRole.UserRole, folder)
            self.list_folders.addItem(item)
        self.lbl_status.setText(f"✅ {len(folders)} personel klasörü bulundu")

    def _on_folder_selected(self, index):
        if index < 0:
            return
        item = self.list_folders.item(index)
        folder: DriveFolder = item.data(Qt.ItemDataRole.UserRole)
        self.lbl_folder_name.setText(f"📁  {folder.name}")
        self.lbl_status.setText(f"⏳ PDF'ler yükleniyor...")
        self._thread = DataLoaderThread(self.service.get_dilekce_pdfs, folder.folder_id)
        self._thread.finished.connect(self._on_pdfs_loaded)
        self._thread.error.connect(self._on_error)
        self._thread.start()

    def _on_pdfs_loaded(self, pdfs: list):
        self.pdfs = pdfs
        self.table.setRowCount(0)

        for pdf in pdfs:
            row = self.table.rowCount()
            self.table.insertRow(row)

            # Checkbox
            chk = QCheckBox()
            chk_widget = QWidget()
            chk_layout = QHBoxLayout(chk_widget)
            chk_layout.addWidget(chk)
            chk_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
            chk_layout.setContentsMargins(0, 0, 0, 0)
            self.table.setCellWidget(row, 0, chk_widget)

            # Dosya adı
            name_item = QTableWidgetItem(pdf.name)
            name_item.setData(Qt.ItemDataRole.UserRole, pdf)
            self.table.setItem(row, 1, name_item)

            # Tarih
            date_item = QTableWidgetItem(pdf.date)
            self.table.setItem(row, 2, date_item)

            # Aç butonu
            btn_open = QPushButton("📄 Aç")
            btn_open.setObjectName("btn_accent")
            btn_open.setFixedHeight(28)
            btn_open.setFont(QFont("Segoe UI", 10))
            btn_open.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_open.clicked.connect(lambda checked, p=pdf: self._open_pdf(p))
            self.table.setCellWidget(row, 3, btn_open)

            # Yazdır butonu
            btn_print = QPushButton("🖨️")
            btn_print.setObjectName("btn_secondary")
            btn_print.setFixedHeight(28)
            btn_print.setFont(QFont("Segoe UI", 10))
            btn_print.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_print.clicked.connect(lambda checked, p=pdf: self._print_pdf(p))
            self.table.setCellWidget(row, 4, btn_print)

        self.table.verticalHeader().setDefaultSectionSize(36)
        self.lbl_status.setText(f"✅ {len(pdfs)} PDF bulundu")

    # ==========================================
    # PDF İşlemleri
    # ==========================================

    def _download_pdf_to_temp(self, pdf: DrivePdf) -> Optional[str]:
        """PDF'i Drive'dan indirir, temp dosyaya yazar ve path döndürür."""
        self.lbl_status.setText(f"⏳ İndiriliyor: {pdf.name}...")
        QApplication.processEvents()
        try:
            pdf_bytes = self.service.get_dilekce_pdf_content(pdf.file_id)
            if not pdf_bytes:
                return None
            tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
            tmp.write(pdf_bytes)
            tmp.close()
            return tmp.name
        except Exception as e:
            self.lbl_status.setText(f"❌ İndirme hatası: {e}")
            return None

    def _open_pdf(self, pdf: DrivePdf):
        path = self._download_pdf_to_temp(pdf)
        if not path:
            return
        try:
            if sys.platform == "win32":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.call(["open", path])
            else:
                subprocess.call(["xdg-open", path])
            self.lbl_status.setText(f"✅ Açıldı: {pdf.name}")
        except Exception as e:
            self.lbl_status.setText(f"❌ {e}")

    def _print_pdf(self, pdf: DrivePdf):
        path = self._download_pdf_to_temp(pdf)
        if not path:
            return
        try:
            if sys.platform == "win32":
                # Windows'ta ShellExecute ile doğrudan yazdır
                import ctypes
                ctypes.windll.shell32.ShellExecuteW(None, "print", path, None, None, 0)
            elif sys.platform == "darwin":
                subprocess.call(["lpr", path])
            else:
                subprocess.call(["lpr", path])
            self.lbl_status.setText(f"✅ Yazdırma kuyruğuna eklendi: {pdf.name}")
        except Exception as e:
            self.lbl_status.setText(f"❌ Yazdırma hatası: {e}")

    # ==========================================
    # Çoklu Seçim ve Silme
    # ==========================================

    def _select_all(self):
        """Tüm satırlardaki checkbox'ları işaretle/kaldır."""
        # Durum: eğer hepsi seçiliyse, tümünü kaldır; değilse tümünü seç
        all_checked = True
        for row in range(self.table.rowCount()):
            chk_widget = self.table.cellWidget(row, 0)
            if chk_widget:
                chk = chk_widget.findChild(QCheckBox)
                if chk and not chk.isChecked():
                    all_checked = False
                    break

        new_state = not all_checked
        for row in range(self.table.rowCount()):
            chk_widget = self.table.cellWidget(row, 0)
            if chk_widget:
                chk = chk_widget.findChild(QCheckBox)
                if chk:
                    chk.setChecked(new_state)

    def _get_checked_pdfs(self) -> list:
        selected = []
        for row in range(self.table.rowCount()):
            chk_widget = self.table.cellWidget(row, 0)
            if chk_widget:
                chk = chk_widget.findChild(QCheckBox)
                if chk and chk.isChecked():
                    name_item = self.table.item(row, 1)
                    if name_item:
                        selected.append(name_item.data(Qt.ItemDataRole.UserRole))
        return selected

    def _on_delete_selected(self):
        selected = self._get_checked_pdfs()
        if not selected:
            QMessageBox.warning(self, "Uyarı", "Silmek için en az bir PDF seçin.")
            return

        names = "\n".join(f"• {p.name}" for p in selected[:5])
        if len(selected) > 5:
            names += f"\n… ve {len(selected) - 5} dosya daha"

        result = QMessageBox.question(
            self, "PDF Sil",
            f"{len(selected)} PDF dosyası çöp kutusuna taşınacak:\n\n{names}\n\nOnaylıyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if result != QMessageBox.StandardButton.Yes:
            return

        self.lbl_status.setText(f"⏳ {len(selected)} PDF siliniyor...")
        QApplication.processEvents()

        errors = []
        for pdf in selected:
            try:
                self.service.delete_dilekce_pdf(pdf.file_id)
            except Exception as e:
                errors.append(f"{pdf.name}: {e}")

        if errors:
            QMessageBox.warning(self, "Kısmi Hata", "Bazı dosyalar silinemedi:\n" + "\n".join(errors))
        else:
            self.lbl_status.setText(f"✅ {len(selected)} PDF silindi")

        # Listeyi yenile
        if self.list_folders.currentRow() >= 0:
            self._on_folder_selected(self.list_folders.currentRow())

    def _on_error(self, message: str):
        # Drive izin hatası için özel mesaj
        if "DriveApp" in message or "drive" in message.lower() or "izin" in message.lower():
            detailed = (
                "❌ Google Drive Erişim Hatası\n\n"
                "Google Apps Script'in Drive izinleri eksik.\n\n"
                "Çözüm:\n"
                "1. Google Apps Script editörünü açın\n"
                "2. Sol menüden 'Proje Ayarları' (⚙️) seçin\n"
                "3. 'OAuth İzin Kapsamları' bölümünde şu izinlerin ekli olduğundan emin olun:\n"
                "   • https://www.googleapis.com/auth/drive\n"
                "   • https://www.googleapis.com/auth/drive.readonly\n"
                "4. Script'i yeniden yayımlayın (Deploy → New deployment)\n"
                "5. Yeni URL'yi Ayarlar → Veri Tabanı Ayarları'ndan güncelleyin"
            )
            self.lbl_status.setText(detailed)
        else:
            self.lbl_status.setText(f"❌ Hata: {message}")



