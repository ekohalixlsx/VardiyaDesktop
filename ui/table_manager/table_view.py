"""
Vardiya Desktop — Tablo Yönetim Ekranı
VARDIYA_KAYIT, PERSONEL, SEBEP, IZINLER, RESMI_TATILLER, HAFTA_TATILI ve diğer tabloların CRUD yönetimi.
Excel'e aktarım özelliği VARDIYA_KAYIT tablosunda aktif olur.
"""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QLineEdit, QFrame, QApplication, QFileDialog
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QColor

from api.sheets_service import SheetsService
from api.models import SheetData
from ui.styles.theme import *
from ui.table_manager.row_editor import RowEditorDialog


# Tablo ikonu eşleştirme
SHEET_ICONS = {
    "PERSONEL": "👥", "VARDIYA_KAYIT": "📝", "SEBEP": "❓",
    "IZINLER": "🏖️", "RESMI_TATILLER": "📅", "HAFTA_TATILI": "☀️",
    "MESAI": "⏰", "MOLA": "☕", "ADMINS": "🔑", "IZIN_KAYIT": "📋",
}


class DataLoaderThread(QThread):
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, func, *args):
        super().__init__()
        self.func = func
        self.args = args

    def run(self):
        try:
            result = self.func(*self.args)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class NumericTableWidgetItem(QTableWidgetItem):
    def __lt__(self, other):
        try:
            t1 = self.text().replace(",", ".").strip()
            t2 = other.text().replace(",", ".").strip()
            if not t1: return False
            if not t2: return True
            return float(t1) < float(t2)
        except (ValueError, TypeError, AttributeError):
            return super().__lt__(other)


class TableView(QWidget):
    """Tablo yönetimi ana ekranı."""

    def __init__(self, sheets_service: SheetsService, parent=None):
        super().__init__(parent)
        self.service = sheets_service
        self.current_sheet = None
        self.current_data: SheetData = None
        self._thread = None
        self.filter_inputs = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)

        # --- SOL PANEL ---
        left_panel = QFrame()
        left_panel.setFixedWidth(220)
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

        lbl_tables = QLabel("📋  Tablolar")
        lbl_tables.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        left_layout.addWidget(lbl_tables)

        self.list_sheets = QListWidget()
        self.list_sheets.setObjectName("sheet_list")
        self.list_sheets.setStyleSheet(f"""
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
                color: {TEXT_PRIMARY};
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
        self.list_sheets.currentRowChanged.connect(self._on_sheet_selected)
        left_layout.addWidget(self.list_sheets, 1)

        btn_refresh_sheets = QPushButton("🔄  Yenile")
        btn_refresh_sheets.setObjectName("btn_secondary")
        btn_refresh_sheets.setFont(QFont("Segoe UI", 11))
        btn_refresh_sheets.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_refresh_sheets.clicked.connect(self.load_sheet_names)
        left_layout.addWidget(btn_refresh_sheets)

        layout.addWidget(left_panel)

        # --- SAĞ PANEL ---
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

        # Toolbar — iki satıra böl
        toolbar_top = QHBoxLayout()
        toolbar_top.setSpacing(8)

        self.lbl_sheet_name = QLabel("")
        self.lbl_sheet_name.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        toolbar_top.addWidget(self.lbl_sheet_name)
        toolbar_top.addStretch()

        self.txt_search = QLineEdit()
        self.txt_search.setPlaceholderText("🔍  Ara...")
        self.txt_search.setFont(QFont("Segoe UI", 11))
        self.txt_search.setFixedWidth(200)
        self.txt_search.setFixedHeight(34)
        self.txt_search.textChanged.connect(self._apply_filters)
        toolbar_top.addWidget(self.txt_search)

        right_layout.addLayout(toolbar_top)

        # Buton satırı
        toolbar_btns = QHBoxLayout()
        toolbar_btns.setSpacing(8)
        toolbar_btns.addStretch()

        self.btn_add = QPushButton("➕ Ekle")
        self.btn_add.setObjectName("btn_accent")
        self.btn_add.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        self.btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_add.clicked.connect(self._on_add_row)
        toolbar_btns.addWidget(self.btn_add)

        self.btn_edit = QPushButton("✏️ Düzenle")
        self.btn_edit.setObjectName("btn_secondary")
        self.btn_edit.setFont(QFont("Segoe UI", 11))
        self.btn_edit.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_edit.clicked.connect(self._on_edit_row)
        toolbar_btns.addWidget(self.btn_edit)

        self.btn_delete = QPushButton("🗑️ Sil")
        self.btn_delete.setObjectName("btn_danger")
        self.btn_delete.setFont(QFont("Segoe UI", 11))
        self.btn_delete.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_delete.clicked.connect(self._on_delete_row)
        toolbar_btns.addWidget(self.btn_delete)

        # Excel butonu — başlangıçta gizli
        self.btn_excel = QPushButton("📥 Excel'e Aktar")
        self.btn_excel.setObjectName("btn_success")
        self.btn_excel.setFont(QFont("Segoe UI", 11))
        self.btn_excel.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_excel.clicked.connect(self._on_export_excel)
        self.btn_excel.setVisible(False)
        toolbar_btns.addWidget(self.btn_excel)

        self.btn_refresh = QPushButton("🔄 Yenile")
        self.btn_refresh.setObjectName("btn_secondary")
        self.btn_refresh.setFont(QFont("Segoe UI", 11))
        self.btn_refresh.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_refresh.clicked.connect(self._refresh_current)
        toolbar_btns.addWidget(self.btn_refresh)

        right_layout.addLayout(toolbar_btns)

        # Sütun filtreleri
        self.filter_container = QWidget()
        self.filter_layout = QHBoxLayout(self.filter_container)
        self.filter_layout.setContentsMargins(0, 0, 0, 0)
        self.filter_layout.setSpacing(1)
        right_layout.addWidget(self.filter_container)

        # Tablo
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setDefaultSectionSize(36)
        self.table.setStyleSheet(f"QTableWidget {{ alternate-background-color: {BACKGROUND}; }}")
        right_layout.addWidget(self.table, 1)

        self.lbl_status = QLabel("")
        self.lbl_status.setFont(QFont("Segoe UI", 11))
        self.lbl_status.setStyleSheet(f"color: {TEXT_SECONDARY};")
        right_layout.addWidget(self.lbl_status)

        layout.addWidget(right_panel, 1)

    # ==========================================
    # Veri Yükleme
    # ==========================================

    def load_sheet_names(self):
        self.lbl_status.setText("⏳ Tablolar yükleniyor...")
        self._thread = DataLoaderThread(self.service.get_sheet_names)
        self._thread.finished.connect(self._on_sheet_names_loaded)
        self._thread.error.connect(self._on_error)
        self._thread.start()

    def _on_sheet_names_loaded(self, names):
        self.list_sheets.clear()
        for name in names:
            icon = SHEET_ICONS.get(name, "📄")
            item = QListWidgetItem(f"{icon}  {name}")
            item.setData(Qt.ItemDataRole.UserRole, name)
            self.list_sheets.addItem(item)
        self.lbl_status.setText(f"✅ {len(names)} tablo yüklendi")

    def _on_sheet_selected(self, index):
        if index < 0:
            return
        item = self.list_sheets.item(index)
        sheet_name = item.data(Qt.ItemDataRole.UserRole)
        self.current_sheet = sheet_name
        self.lbl_sheet_name.setText(f"📊  {sheet_name}")
        # Excel butonu sadece VARDIYA_KAYIT'ta görünür
        self.btn_excel.setVisible(sheet_name == "VARDIYA_KAYIT")
        self._load_sheet_data(sheet_name)

    def _load_sheet_data(self, sheet_name: str):
        self.lbl_status.setText(f"⏳ {sheet_name} verisi yükleniyor...")
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        self.table.setColumnCount(0)
        while self.filter_layout.count():
            item = self.filter_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.filter_inputs.clear()
        self._thread = DataLoaderThread(self.service.get_sheet_data, sheet_name)
        self._thread.finished.connect(self._on_sheet_data_loaded)
        self._thread.error.connect(self._on_error)
        self._thread.start()

    def _on_sheet_data_loaded(self, data: SheetData):
        self.current_data = data
        headers = [h for h in data.headers if h != "_rowIndex"]

        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)

        header = self.table.horizontalHeader()
        for i in range(len(headers)):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        if headers:
            header.setSectionResizeMode(len(headers) - 1, QHeaderView.ResizeMode.Stretch)

        # HAFTA_TATILI tablosu için checkbox gösterimi
        is_hafta_tatili = self.current_sheet == "HAFTA_TATILI"
        secim_col_idx = headers.index("secim") if "secim" in headers else -1

        self.table.setRowCount(len(data.rows))
        for row_idx, row in enumerate(data.rows):
            for col_idx, h in enumerate(headers):
                val = row.get(h, "")

                # HAFTA_TATILI secim sütununu checkbox ile göster
                if is_hafta_tatili and col_idx == secim_col_idx:
                    from PyQt6.QtWidgets import QCheckBox, QWidget as QW, QHBoxLayout as QHL
                    chk = QCheckBox()
                    str_val = str(val).upper().strip()
                    chk.setChecked(str_val in ("TRUE", "☑", "1"))
                    chk.setEnabled(False)  # salt okunur
                    chk_widget = QW()
                    chk_layout = QHL(chk_widget)
                    chk_layout.addWidget(chk)
                    chk_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    chk_layout.setContentsMargins(0, 0, 0, 0)
                    self.table.setCellWidget(row_idx, col_idx, chk_widget)
                    # Boş item da ekle (filtreleme için)
                    item = QTableWidgetItem(str(val) if val is not None else "")
                    self.table.setItem(row_idx, col_idx, item)
                    continue

                item = NumericTableWidgetItem(str(val) if val is not None else "")
                if isinstance(val, (int, float)):
                    item.setData(Qt.ItemDataRole.EditRole, val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
                self.table.setItem(row_idx, col_idx, item)

        # Sütun filtre satırı
        for i, h in enumerate(headers):
            le = QLineEdit()
            le.setPlaceholderText(f" {h}...")
            le.setFixedHeight(28)
            le.setStyleSheet(f"font-size: 11px; border: 1px solid {BORDER}; border-radius: 4px; padding: 2px 4px; background: {BACKGROUND};")
            le.textChanged.connect(self._apply_filters)
            self.filter_inputs.append(le)
            self.filter_layout.addWidget(le)

        header.sectionResized.connect(self._on_section_resized)
        self.table.setSortingEnabled(True)
        self.lbl_status.setText(f"✅ {len(data.rows)} satır · {self.current_sheet}")

    def _refresh_current(self):
        if self.current_sheet:
            self._load_sheet_data(self.current_sheet)

    # ==========================================
    # Filtreleme
    # ==========================================

    def _on_section_resized(self, logical, old_size, new_size):
        if logical < len(self.filter_inputs):
            self.filter_inputs[logical].setFixedWidth(new_size)

    def _apply_filters(self):
        filters = [le.text().strip().lower() for le in self.filter_inputs]
        global_search = self.txt_search.text().strip().lower()
        for row in range(self.table.rowCount()):
            match = True
            for col, f in enumerate(filters):
                if f:
                    item = self.table.item(row, col)
                    if not item or f not in item.text().lower():
                        match = False
                        break
            if match and global_search:
                gm = False
                for col in range(self.table.columnCount()):
                    it = self.table.item(row, col)
                    if it and global_search in it.text().lower():
                        gm = True
                        break
                match = gm
            self.table.setRowHidden(row, not match)

    # ==========================================
    # CRUD
    # ==========================================

    def _on_add_row(self):
        if not self.current_sheet or not self.current_data:
            return
        headers = [h for h in self.current_data.headers if h != "_rowIndex"]
        dlg = RowEditorDialog(headers, parent=self)
        if dlg.exec() and dlg.result_data is not None:
            self.lbl_status.setText("⏳ Satır ekleniyor...")
            QApplication.processEvents()
            try:
                self.service.add_sheet_row(self.current_sheet, dlg.result_data)
                self._refresh_current()
            except Exception as e:
                QMessageBox.critical(self, "Hata", f"Satır eklenemedi:\n{e}")

    def _on_edit_row(self):
        if not self.current_sheet or not self.current_data:
            return
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Uyarı", "Düzenlemek istediğiniz satırı seçin.")
            return
        row = self.current_data.rows[selected]
        row_index = row.get("_rowIndex", selected + 2)
        headers = [h for h in self.current_data.headers if h != "_rowIndex"]
        dlg = RowEditorDialog(headers, row_data=row, parent=self)
        if dlg.exec() and dlg.result_data is not None:
            self.lbl_status.setText("⏳ Güncelleniyor...")
            QApplication.processEvents()
            try:
                self.service.update_sheet_row(self.current_sheet, row_index, dlg.result_data)
                self._refresh_current()
            except Exception as e:
                QMessageBox.critical(self, "Hata", f"Güncellenemedi:\n{e}")

    def _on_delete_row(self):
        if not self.current_sheet or not self.current_data:
            return
        selected = self.table.currentRow()
        if selected < 0:
            QMessageBox.warning(self, "Uyarı", "Silmek istediğiniz satırı seçin.")
            return
        row = self.current_data.rows[selected]
        row_index = row.get("_rowIndex", selected + 2)
        headers = [h for h in self.current_data.headers if h != "_rowIndex"]
        preview = " | ".join(str(row.get(h, "")) for h in headers[:3])
        result = QMessageBox.question(
            self, "Satır Sil",
            f"Bu satır silinecek:\n\n{preview}\n\nOnaylıyor musunuz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if result == QMessageBox.StandardButton.Yes:
            self.lbl_status.setText("⏳ Siliniyor...")
            QApplication.processEvents()
            try:
                self.service.delete_sheet_row(self.current_sheet, row_index)
                self._refresh_current()
            except Exception as e:
                QMessageBox.critical(self, "Hata", f"Silinemedi:\n{e}")

    # ==========================================
    # Excel Aktarımı
    # ==========================================

    def _on_export_excel(self):
        if not self.current_data:
            return
        import os
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        default_path = os.path.join(desktop, "VARDIYA_KAYIT.xlsx")
        save_path, _ = QFileDialog.getSaveFileName(
            self, "Excel Dosyası Kaydet", default_path, "Excel Dosyaları (*.xlsx)"
        )
        if not save_path:
            return

        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "VARDIYA_KAYIT"

            headers = [h for h in self.current_data.headers if h != "_rowIndex"]

            # Başlık satırı stili
            header_fill = PatternFill(start_color="1B2838", end_color="1B2838", fill_type="solid")
            header_font = Font(name="Segoe UI", bold=True, color="FFFFFF", size=11)
            header_align = Alignment(horizontal="center", vertical="center")
            thin = Side(border_style="thin", color="E5E7EB")
            border = Border(left=thin, right=thin, top=thin, bottom=thin)

            for col_idx, h in enumerate(headers, start=1):
                cell = ws.cell(row=1, column=col_idx, value=h)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = header_align
                cell.border = border

            # Veri satırları — yalnızca görünür satırlar
            data_rows = []
            for row_idx in range(self.table.rowCount()):
                if not self.table.isRowHidden(row_idx):
                    data_rows.append(self.current_data.rows[row_idx])

            alt_fill = PatternFill(start_color="F4F6F9", end_color="F4F6F9", fill_type="solid")
            data_font = Font(name="Segoe UI", size=11)
            data_align = Alignment(vertical="center")

            for row_offset, row in enumerate(data_rows, start=2):
                fill = alt_fill if row_offset % 2 == 1 else PatternFill()
                for col_idx, h in enumerate(headers, start=1):
                    val = row.get(h, "")
                    cell = ws.cell(row=row_offset, column=col_idx, value=val)
                    cell.font = data_font
                    cell.alignment = data_align
                    cell.border = border
                    if row_offset % 2 == 1:
                        cell.fill = fill

            # Sütun genişliği
            for col_idx in range(1, len(headers) + 1):
                col_letter = get_column_letter(col_idx)
                max_width = max(
                    (len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(1, ws.max_row + 1)),
                    default=10
                )
                ws.column_dimensions[col_letter].width = min(max_width + 4, 40)

            # Satır yüksekliği
            ws.row_dimensions[1].height = 30
            for row in range(2, ws.max_row + 1):
                ws.row_dimensions[row].height = 22

            wb.save(save_path)
            self.lbl_status.setText(f"✅ Excel kaydedildi: {save_path}")

            ret = QMessageBox.question(
                self, "Başarılı",
                f"{len(data_rows)} satır Excel'e aktarıldı.\nDosyayı açmak ister misiniz?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ret == QMessageBox.StandardButton.Yes:
                import subprocess
                subprocess.Popen(["start", "", save_path], shell=True)

        except ImportError:
            QMessageBox.critical(self, "Hata", "openpyxl kütüphanesi yüklü değil.\nTerminalde: pip install openpyxl")
        except Exception as e:
            QMessageBox.critical(self, "Hata", f"Excel aktarımı başarısız:\n{e}")

    def _on_error(self, message: str):
        self.lbl_status.setText(f"❌ Hata: {message}")
