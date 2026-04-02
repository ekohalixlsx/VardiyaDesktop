"""
Vardiya Desktop — Bar Chart Widget
VardiyaRecord verilerinden günlük çalışma süresi grafiği.
"""
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QPainter, QColor, QFont, QBrush, QPen, QLinearGradient
from typing import List, Dict
from datetime import datetime, timedelta
from collections import defaultdict

from api.models import VardiyaRecord
from ui.styles.theme import ACCENT, TEXT_SECONDARY, PRIMARY, BORDER


def _parse_toplam(toplam: str) -> float:
    """'Xs Yd' formatını saat cinsinden float'a çevirir."""
    if not toplam:
        return 0.0
    hours = 0.0
    minutes = 0.0
    parts = toplam.lower().replace("s", "s ").split()
    for part in parts:
        if "s" in part:
            try:
                hours = float(part.replace("s", ""))
            except ValueError:
                pass
        elif "d" in part:
            try:
                minutes = float(part.replace("d", ""))
            except ValueError:
                pass
    return hours + minutes / 60.0


def group_by_day(records: List[VardiyaRecord], days: int = 14) -> Dict[str, float]:
    """Son N günü grup hallinde döndürür."""
    result = {}
    today = datetime.now().date()
    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        key = d.strftime("%d.%m")
        result[key] = 0.0
    for rec in records:
        try:
            dt = datetime.strptime(rec.tarih, "%Y-%m-%d").date()
            if (today - dt).days < days:
                key = dt.strftime("%d.%m")
                if key in result:
                    result[key] += _parse_toplam(rec.toplam_calisma)
        except Exception:
            pass
    return result


def group_by_month(records: List[VardiyaRecord]) -> Dict[str, float]:
    """Ay bazlı gruplama."""
    TR_MONTHS = {
        "01": "OCA", "02": "ŞUB", "03": "MAR", "04": "NİS",
        "05": "MAY", "06": "HAZ", "07": "TEM", "08": "AĞU",
        "09": "EYL", "10": "EKİ", "11": "KAS", "12": "ARA",
    }
    result: Dict[str, float] = defaultdict(float)
    for rec in records:
        try:
            parts = rec.tarih.split("-")
            if len(parts) >= 2:
                key = f"{TR_MONTHS.get(parts[1], parts[1])} {parts[0]}"
                result[key] += _parse_toplam(rec.toplam_calisma)
        except Exception:
            pass
    return dict(sorted(result.items()))


class VardiyaChart(QWidget):
    """VardiyaRecord verilerinden bar chart."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._data: Dict[str, float] = {}
        self._unit = "saat"
        self.setMinimumHeight(300)

    def update_chart(self, data: Dict[str, float], unit: str = "saat"):
        self._data = data
        self._unit = unit
        self.update()

    def paintEvent(self, event):
        if not self._data:
            painter = QPainter(self)
            painter.setPen(QColor(TEXT_SECONDARY))
            painter.setFont(QFont("Segoe UI", 12))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Veri bulunamadı")
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        W, H = self.width(), self.height()
        pad_l, pad_r, pad_t, pad_b = 50, 20, 20, 80
        chart_w = W - pad_l - pad_r
        chart_h = H - pad_t - pad_b

        # Arka plan
        painter.fillRect(self.rect(), QColor("white"))

        items = list(self._data.items())
        if not items:
            return

        max_val = max(v for _, v in items) if items else 1
        if max_val == 0:
            max_val = 1

        bar_count = len(items)
        bar_width = max(6, chart_w // bar_count - 6)
        spacing = (chart_w - bar_count * bar_width) / (bar_count + 1)

        accent = QColor(ACCENT)
        accent_dark = QColor("#00897B")

        grid_pen = QPen(QColor(BORDER))
        grid_pen.setWidth(1)
        painter.setPen(grid_pen)
        for i in range(1, 5):
            y = pad_t + chart_h - (i / 4) * chart_h
            painter.drawLine(pad_l, int(y), W - pad_r, int(y))

        for idx, (label, value) in enumerate(items):
            x = int(pad_l + spacing + idx * (bar_width + spacing))
            bar_h = int((value / max_val) * chart_h) if max_val > 0 else 0
            y = pad_t + chart_h - bar_h

            # Gradient bar
            gradient = QLinearGradient(x, y, x, pad_t + chart_h)
            gradient.setColorAt(0, accent)
            gradient.setColorAt(1, accent_dark)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(gradient))
            painter.drawRoundedRect(x, y, bar_width, bar_h, 4, 4)

            # Değer
            if value > 0:
                painter.setPen(QColor(PRIMARY))
                painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
                val_str = f"{value:.1f}".rstrip("0").rstrip(".")
                painter.drawText(x - 5, y - 4, bar_width + 10, 14,
                                  Qt.AlignmentFlag.AlignCenter, val_str)

            # Etiket (90° döndürülmüş)
            painter.save()
            painter.setPen(QColor(TEXT_SECONDARY))
            painter.setFont(QFont("Segoe UI", 8))
            label_x = x + bar_width // 2
            label_y = pad_t + chart_h + 6
            painter.translate(label_x, label_y)
            painter.rotate(90)
            painter.drawText(0, -bar_width // 2, 60, bar_width,
                              Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, label)
            painter.restore()

        # Sol eksen
        painter.setPen(QColor(TEXT_SECONDARY))
        painter.setFont(QFont("Segoe UI", 8))
        for i in range(5):
            val = max_val * i / 4
            y = pad_t + chart_h - (i / 4) * chart_h
            painter.drawText(2, int(y) - 6, pad_l - 4, 14,
                              Qt.AlignmentFlag.AlignRight, f"{val:.0f}")
