"""
Vardiya Desktop — İstatistik Kart Bileşeni
Gradient arka planlı özet kart widget'ı.
"""
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPainter, QLinearGradient, QColor, QBrush

from ui.styles.theme import TEXT_ON_PRIMARY


class StatCard(QWidget):
    """Renkli gradient arka planlı istatistik kartı."""

    def __init__(self, title: str, value: str, subtitle: str, gradient: tuple, parent=None):
        super().__init__(parent)
        self._gradient_start = QColor(gradient[0])
        self._gradient_end = QColor(gradient[1])
        self.setMinimumHeight(110)
        self._setup_ui(title, value, subtitle)

    def _setup_ui(self, title: str, value: str, subtitle: str):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(4)

        self.lbl_title = QLabel(title)
        self.lbl_title.setFont(QFont("Segoe UI", 11))
        self.lbl_title.setStyleSheet("color: rgba(255,255,255,0.8); background: transparent;")
        layout.addWidget(self.lbl_title)

        self.lbl_value = QLabel(value)
        self.lbl_value.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        self.lbl_value.setStyleSheet("color: white; background: transparent;")
        layout.addWidget(self.lbl_value)

        self.lbl_subtitle = QLabel(subtitle)
        self.lbl_subtitle.setFont(QFont("Segoe UI", 11))
        self.lbl_subtitle.setStyleSheet("color: rgba(255,255,255,0.7); background: transparent;")
        layout.addWidget(self.lbl_subtitle)

    def update_values(self, value: str, subtitle: str):
        self.lbl_value.setText(value)
        self.lbl_subtitle.setText(subtitle)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, self._gradient_start)
        gradient.setColorAt(1, self._gradient_end)
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 14, 14)
