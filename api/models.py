"""
Vardiya Desktop — Veri Modelleri
"""
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Personnel:
    personel_id: str
    ad_soyad: str
    bolum_adi: str

    @classmethod
    def from_dict(cls, d: dict) -> "Personnel":
        return cls(
            personel_id=str(d.get("personel_id", "")),
            ad_soyad=str(d.get("adSoyad", "")),
            bolum_adi=str(d.get("bolumAdi", "")),
        )


@dataclass
class VardiyaRecord:
    kayit_id: str
    tarih: str
    personel_id: str
    ad_soyad: str
    bolum_adi: str
    sebep: str
    giris_saati: str
    cikis_saati: str
    toplam_calisma: str

    @classmethod
    def from_dict(cls, d: dict) -> "VardiyaRecord":
        return cls(
            kayit_id=str(d.get("kayit_id", "")),
            tarih=str(d.get("tarih", "")),
            personel_id=str(d.get("personel_id", "")),
            ad_soyad=str(d.get("adSoyad", "")),
            bolum_adi=str(d.get("bolumAdi", "")),
            sebep=str(d.get("sebep", "")),
            giris_saati=str(d.get("girisSaati", "")),
            cikis_saati=str(d.get("cikisSaati", "")),
            toplam_calisma=str(d.get("toplamCalisma", "")),
        )


@dataclass
class Sebep:
    sebep_id: str
    sebep: str

    @classmethod
    def from_dict(cls, d: dict) -> "Sebep":
        return cls(
            sebep_id=str(d.get("sebep_id", "")),
            sebep=str(d.get("sebep", "")),
        )


@dataclass
class IzinTuru:
    izin_id: str
    izin: str

    @classmethod
    def from_dict(cls, d: dict) -> "IzinTuru":
        return cls(
            izin_id=str(d.get("izin_id", "")),
            izin=str(d.get("izin", "")),
        )


@dataclass
class ResmiTatil:
    tatil_id: str
    tatil_adi: str
    tarih: str
    tam_yarim: str

    @classmethod
    def from_dict(cls, d: dict) -> "ResmiTatil":
        return cls(
            tatil_id=str(d.get("tatil_id", "")),
            tatil_adi=str(d.get("tatilAdi", "")),
            tarih=str(d.get("tarih", "")),
            tam_yarim=str(d.get("tam-yarim_gun", "")),
        )


@dataclass
class DriveFolder:
    folder_id: str
    name: str


@dataclass
class DrivePdf:
    file_id: str
    name: str
    date: str
    size: int = 0


@dataclass
class SheetData:
    headers: List[str] = field(default_factory=list)
    rows: List[dict] = field(default_factory=list)
