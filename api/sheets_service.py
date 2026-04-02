"""
Vardiya Desktop — Google Apps Script API Servisi
"""
import requests
import urllib.parse
from typing import List, Optional

from .models import Personnel, VardiyaRecord, Sebep, IzinTuru, ResmiTatil, DriveFolder, DrivePdf, SheetData


class SheetsService:
    """Google Apps Script Web App ile haberleşen servis."""

    def __init__(self, script_url: str):
        self.script_url = script_url
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})
        self.timeout = 30

    # ==========================================
    # PERSONEL
    # ==========================================

    def get_personnel(self) -> List[Personnel]:
        data = self._do_get("getPersonnel")
        return [Personnel.from_dict(item) for item in data]

    # ==========================================
    # VARDIYA KAYITLARI
    # ==========================================

    def get_records(self, tarih: str = None, personel_id: str = None) -> List[VardiyaRecord]:
        params = {}
        if tarih:
            params["tarih"] = tarih
        if personel_id:
            params["personel_id"] = personel_id
        data = self._do_get("getRecords", params)
        return [VardiyaRecord.from_dict(item) for item in data]

    def delete_record(self, kayit_id: str) -> dict:
        return self._do_post({"action": "deleteRecord", "kayit_id": kayit_id})

    # ==========================================
    # YENİ TABLOLAR
    # ==========================================

    def get_sebepler(self) -> List[Sebep]:
        data = self._do_get("getSebepler")
        return [Sebep.from_dict(item) for item in data]

    def get_izinler(self) -> List[IzinTuru]:
        data = self._do_get("getIzinler")
        return [IzinTuru.from_dict(item) for item in data]

    def get_resmi_tatiller(self) -> List[ResmiTatil]:
        data = self._do_get("getResmiTatiller")
        return [ResmiTatil.from_dict(item) for item in data]

    # ==========================================
    # GENERIC TABLO CRUD (Desktop)
    # ==========================================

    def get_sheet_names(self) -> List[str]:
        return self._do_get("getSheetNames")

    def get_sheet_data(self, sheet_name: str) -> SheetData:
        data = self._do_get("getSheetData", {"sheetName": sheet_name})
        return SheetData(
            headers=data.get("headers", []),
            rows=data.get("rows", []),
        )

    def add_sheet_row(self, sheet_name: str, row_data: list) -> dict:
        return self._do_post({
            "action": "addSheetRow",
            "sheetName": sheet_name,
            "rowData": row_data,
        })

    def update_sheet_row(self, sheet_name: str, row_index: int, row_data: list) -> dict:
        return self._do_post({
            "action": "updateSheetRow",
            "sheetName": sheet_name,
            "rowIndex": row_index,
            "rowData": row_data,
        })

    def delete_sheet_row(self, sheet_name: str, row_index: int) -> dict:
        return self._do_post({
            "action": "deleteSheetRow",
            "sheetName": sheet_name,
            "rowIndex": row_index,
        })

    # ==========================================
    # DİLEKÇE PDF YÖNETİMİ (Drive)
    # ==========================================

    def get_dilekce_folders(self) -> List[DriveFolder]:
        data = self._do_get("getDilekceFolders")
        return [DriveFolder(folder_id=item["id"], name=item["name"]) for item in data]

    def get_dilekce_pdfs(self, folder_id: str) -> List[DrivePdf]:
        data = self._do_get("getDilekcePdfs", {"folderId": folder_id})
        return [
            DrivePdf(
                file_id=item["id"],
                name=item["name"],
                date=item.get("date", ""),
                size=int(item.get("size", 0)),
            )
            for item in data
        ]

    def get_dilekce_pdf_content(self, file_id: str) -> Optional[bytes]:
        """PDF içeriğini base64'ten bytes olarak döndürür."""
        import base64
        data = self._do_get("getDilekcePdfContent", {"fileId": file_id})
        b64 = data.get("base64", "")
        if b64:
            return base64.b64decode(b64)
        return None

    def delete_dilekce_pdf(self, file_id: str) -> dict:
        return self._do_post({"action": "deleteDilekcePdf", "fileId": file_id})

    # ==========================================
    # BAĞLANTI TESTİ
    # ==========================================

    def test_connection(self) -> bool:
        try:
            self.get_personnel()
            return True
        except Exception:
            return False

    # ==========================================
    # HTTP YARDIMCI FONKSİYONLAR
    # ==========================================

    def _do_get(self, action: str, extra_params: dict = None):
        params = {"action": action}
        if extra_params:
            params.update(extra_params)
        url = f"{self.script_url}?{urllib.parse.urlencode(params)}"
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        json_data = response.json()
        if json_data.get("status") != "success":
            raise Exception(json_data.get("message", "Bilinmeyen hata"))
        return json_data.get("data")

    def _do_post(self, body: dict) -> dict:
        response = self.session.post(self.script_url, json=body, timeout=self.timeout)
        response.raise_for_status()
        json_data = response.json()
        if json_data.get("status") != "success":
            raise Exception(json_data.get("message", "Bilinmeyen hata"))
        return json_data.get("data", {})
