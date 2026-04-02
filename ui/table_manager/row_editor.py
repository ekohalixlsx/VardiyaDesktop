"""
Vardiya Desktop — Satır Ekleme / Düzenleme Dialog
"""
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QScrollArea, QWidget, QFormLayout
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from ui.styles.theme import ACCENT, BORDER, CARD_BACKGROUND, TEXT_SECONDARY, BACKGROUND


class RowEditorDialog(QDialog):
    """Yeni satır ekleme veya mevcut satır düzenleme dialog penceresi."""

    def __init__(self, headers: list, row_data: dict = None, parent=None):
        super().__init__(parent)
        self.headers = headers
        self.row_data = row_data or {}
        self.result_data = None

        self.setWindowTitle("Satır Ekle" if not row_data else "Satır Düzenle")
        self.setMinimumWidth(500)
        self.setStyleSheet(f"background-color: {CARD_BACKGROUND};")
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel("✏️  " + ("Yeni Satır Ekle" if not self.row_data else "Satırı Düzenle"))
        title.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))
        layout.addWidget(title)

        # Form alanları
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(scroll.Shape.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        content = QWidget()
        form = QFormLayout(content)
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)

        self.inputs = {}
        for h in self.headers:
            if h == "_rowIndex":
                continue
            le = QLineEdit()
            le.setText(str(self.row_data.get(h, "") or ""))
            le.setFixedHeight(36)
            le.setStyleSheet(f"""
                QLineEdit {{
                    border: 1px solid {BORDER};
                    border-radius: 8px;
                    padding: 6px 10px;
                    background: {BACKGROUND};
                    font-size: 13px;
                }}
                QLineEdit:focus {{
                    border-color: {ACCENT};
                }}
            """)
            lbl = QLabel(h)
            lbl.setFont(QFont("Segoe UI", 12))
            lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; font-weight: bold;")
            form.addRow(lbl, le)
            self.inputs[h] = le

        scroll.setWidget(content)
        layout.addWidget(scroll)

        # Butonlar
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        btn_cancel = QPushButton("İptal")
        btn_cancel.setObjectName("btn_secondary")
        btn_cancel.setFixedWidth(100)
        btn_cancel.setFixedHeight(38)
        btn_cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_cancel.setFont(QFont("Segoe UI", 12))
        btn_cancel.clicked.connect(self.reject)

        btn_save = QPushButton("Kaydet")
        btn_save.setObjectName("btn_accent")
        btn_save.setFixedWidth(100)
        btn_save.setFixedHeight(38)
        btn_save.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_save.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        btn_save.clicked.connect(self._on_save)

        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_save)
        layout.addLayout(btn_layout)

    def _on_save(self):
        self.result_data = [self.inputs[h].text().strip() for h in self.headers if h != "_rowIndex"]
        self.accept()
