"""
Vardiya Desktop — PDF Rapor Servisi
reportlab ile A4 aylık vardiya raporu üretimi.
Kişi+ay bazlı, resmi imza alanı içeren profesyonel format.
"""
import os
import subprocess
import sys
from datetime import datetime
from typing import List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from api.models import Personnel, VardiyaRecord

PRIMARY_COLOR = colors.Color(26/255, 31/255, 54/255)
ACCENT_COLOR  = colors.Color(0/255, 196/255, 154/255)
TEXT_SEC      = colors.Color(107/255, 114/255, 128/255)
LINE_COLOR    = colors.Color(229/255, 231/255, 235/255)
ALT_ROW_COLOR = colors.Color(244/255, 246/255, 249/255)
FOOTER_COLOR  = colors.Color(156/255, 163/255, 175/255)

TR_MONTHS = {
    "01": "OCAK", "02": "ŞUBAT", "03": "MART", "04": "NİSAN",
    "05": "MAYIS", "06": "HAZİRAN", "07": "TEMMUZ", "08": "AĞUSTOS",
    "09": "EYLÜL", "10": "EKİM", "11": "KASIM", "12": "ARALIK",
}


def _tr_date(tarih: str) -> str:
    """yyyy-MM-dd → dd.MM.yyyy"""
    try:
        parts = tarih.split("-")
        if len(parts) == 3:
            return f"{parts[2]}.{parts[1]}.{parts[0]}"
    except Exception:
        pass
    return tarih


def _tr_month_year(tarih: str) -> str:
    """yyyy-MM-dd → 'MART 2026'"""
    try:
        parts = tarih.split("-")
        return f"{TR_MONTHS.get(parts[1], parts[1])} {parts[0]}"
    except Exception:
        return tarih


class PdfReportService:
    """PDF rapor oluşturma servisi."""

    PAGE_WIDTH, PAGE_HEIGHT = A4

    def __init__(self):
        self._register_fonts()

    def _register_fonts(self):
        try:
            if getattr(sys, "frozen", False):
                base_path = sys._MEIPASS
            else:
                base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            fp = os.path.join(base_path, "resources", "arial.ttf")
            fb = os.path.join(base_path, "resources", "arialbd.ttf")
            if os.path.exists(fp):
                pdfmetrics.registerFont(TTFont("Arial", fp))
                self.font = "Arial"
            else:
                self.font = "Helvetica"
            if os.path.exists(fb):
                pdfmetrics.registerFont(TTFont("Arial-Bold", fb))
                self.font_bold = "Arial-Bold"
            else:
                self.font_bold = "Helvetica-Bold"
        except Exception:
            self.font = "Helvetica"
            self.font_bold = "Helvetica-Bold"

    def generate_monthly_report(
        self,
        personnel: Personnel,
        records: List[VardiyaRecord],
        company_name: str = "",
        output_path: str = None,
    ) -> Optional[str]:
        try:
            if output_path is None:
                base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                name_part = personnel.ad_soyad.replace(" ", "_")
                date_part = datetime.now().strftime("%Y%m")
                output_path = os.path.join(base, f"Vardiya_{name_part}_{date_part}.pdf")

            c = canvas.Canvas(output_path, pagesize=A4)
            w, h = self.PAGE_WIDTH, self.PAGE_HEIGHT

            # ---- HEADER ----
            c.setFillColor(PRIMARY_COLOR)
            c.rect(0, h - 90, w, 90, fill=True, stroke=False)

            title = f"{company_name.upper()} — AYLIK VARDİYA RAPORU" if company_name else "VARDİYA TAKİP — AYLIK RAPOR"
            c.setFillColor(colors.white)
            c.setFont(self.font_bold, 17)
            c.drawString(28, h - 35, title)

            today = datetime.now().strftime("%d.%m.%Y")
            # Dönem bilgisi
            period = ""
            if records:
                first_tarih = sorted(r.tarih for r in records)[0]
                period = _tr_month_year(first_tarih)

            c.setFont(self.font, 11)
            c.setFillColor(colors.Color(200/255, 200/255, 200/255))
            c.drawString(28, h - 55, f"Dönem: {period}    |    Rapor Tarihi: {today}")

            # Accent line
            c.setFillColor(ACCENT_COLOR)
            c.rect(0, h - 94, w, 4, fill=True, stroke=False)

            y = h - 118

            # ---- PERSONEL BİLGİLERİ ----
            c.setFillColor(PRIMARY_COLOR)
            c.setFont(self.font_bold, 12)
            c.drawString(28, y, f"Personel: {personnel.ad_soyad}  (ID: {personnel.personel_id})")
            y -= 16
            c.setFont(self.font, 11)
            c.drawString(28, y, f"Bölüm: {personnel.bolum_adi}")
            y -= 18

            c.setStrokeColor(LINE_COLOR)
            c.setLineWidth(0.8)
            c.line(28, y, w - 28, y)
            y -= 16

            # ---- TABLO BAŞLIĞI ----
            cols = [
                ("TARİH",  28,  70),
                ("GİRİŞ",  140, 40),
                ("ÇIKIŞ",  210, 40),
                ("TOPLAM", 285, 55),
                ("SEBEP",  360, 180),
            ]
            c.setFillColor(PRIMARY_COLOR)
            c.rect(28, y - 4, w - 56, 18, fill=True, stroke=False)
            c.setFillColor(colors.white)
            c.setFont(self.font_bold, 9)
            for label, x, _ in cols:
                c.drawString(x + 2, y + 3, label)
            y -= 20

            # ---- VERİ SATIRLARI ----
            c.setFont(self.font, 9)
            sorted_records = sorted(records, key=lambda r: r.tarih)
            total_min = 0

            for idx, rec in enumerate(sorted_records):
                if y < 160:
                    # Yeni sayfa (basit yeni sayfa — tek page)
                    break

                if idx % 2 == 0:
                    c.setFillColor(ALT_ROW_COLOR)
                    c.rect(28, y - 4, w - 56, 16, fill=True, stroke=False)

                c.setFillColor(PRIMARY_COLOR)
                c.drawString(30, y + 2, _tr_date(rec.tarih))
                c.drawString(142, y + 2, rec.giris_saati)
                c.drawString(212, y + 2, rec.cikis_saati)
                c.drawString(287, y + 2, rec.toplam_calisma)

                # Sebep — kırp
                sebep = rec.sebep or ""
                if len(sebep) > 35:
                    sebep = sebep[:34] + "…"
                c.drawString(362, y + 2, sebep)

                # Toplam dakika topla
                raw = rec.toplam_calisma or ""
                h_val, m_val = 0, 0
                for part in raw.lower().replace("s", "s ").split():
                    if "s" in part:
                        try: h_val = int(part.replace("s", ""))
                        except: pass
                    elif "d" in part:
                        try: m_val = int(part.replace("d", ""))
                        except: pass
                total_min += h_val * 60 + m_val

                y -= 18

            # ---- ÖZET ----
            y -= 8
            c.setStrokeColor(LINE_COLOR)
            c.line(28, y, w - 28, y)
            y -= 20

            total_h = total_min // 60
            total_m = total_min % 60
            avg_min = total_min // len(records) if records else 0
            avg_h = avg_min // 60
            avg_m = avg_min % 60

            c.setFillColor(PRIMARY_COLOR)
            c.setFont(self.font_bold, 12)
            c.drawString(28, y, "ÖZET")
            y -= 18

            c.setFont(self.font, 11)
            label_x, colon_x, val_x = 28, 130, 142
            for label, val in [
                ("Toplam Çalışma", f"{total_h}s {total_m}d ({len(records)} kayıt)"),
                ("Kayıt Başına Ort.", f"{avg_h}s {avg_m}d"),
                ("Kayıt Sayısı", str(len(records))),
            ]:
                c.drawString(label_x, y, label)
                c.drawString(colon_x, y, ":")
                c.drawString(val_x, y, val)
                y -= 16

            # ---- İMZA BLOĞU ----
            y -= 30
            c.setStrokeColor(LINE_COLOR)
            c.line(28, y, w - 28, y)
            y -= 30

            c.setFont(self.font_bold, 11)
            c.drawString(50, y, "Personel Onayı:")
            c.drawString(340, y, "Yönetici Onayı:")
            y -= 22
            c.setFont(self.font, 11)
            for label in ["Ad Soyad:", "İmza:", "Tarih:"]:
                c.drawString(50, y, label)
                c.setStrokeColor(LINE_COLOR)
                c.line(120, y + 2, 280, y + 2)
                c.drawString(340, y, label)
                c.line(410, y + 2, 565, y + 2)
                y -= 20

            # ---- FOOTER ----
            c.setFillColor(FOOTER_COLOR)
            c.setFont(self.font, 8)
            footer = f"{company_name} © 2026 | Vardiya Desktop | Otomatik oluşturulmuştur" if company_name else "Vardiya Desktop © 2026 | Otomatik oluşturulmuştur"
            c.drawString(28, 18, footer)

            c.showPage()
            c.save()
            return output_path

        except Exception as e:
            print(f"PDF hatası: {e}")
            return None

    @staticmethod
    def open_pdf(file_path: str):
        try:
            if sys.platform == "win32":
                os.startfile(file_path)
            elif sys.platform == "darwin":
                subprocess.call(["open", file_path])
            else:
                subprocess.call(["xdg-open", file_path])
        except Exception as e:
            print(f"PDF açma hatası: {e}")
