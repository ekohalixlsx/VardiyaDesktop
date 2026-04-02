# VardiyaTakipPro — Teknik Dokümantasyon

> **Versiyon:** 1.2.0 (Mevcut) → 2.0.0 (Planlanan)  
> **Son Güncelleme:** 28 Mart 2026  
> **Geliştirici:** İlyas YEŞİL  
> **Paket Adı:** `com.ekomak.vardiyatakippro`

---

## 1. Projenin Amacı

VardiyaTakipPro, bir üretim tesisinde temassız kart okutma sistemiyle çalışan giriş-çıkış takip sisteminin **yedek çözümüdür**. Çalışan kartını kaybettiğinde, evde unuttuğunda, bozulduğunda veya cihaz okumadığında bu Android uygulaması üzerinden giriş/çıkış saatini manuel olarak kaydeder. Ustabaşı/yönetim, WhatsApp üzerinden bilgilendirilir.

---

## 2. Mevcut Sistem Mimarisi

```mermaid
graph TD
    A[Android App<br/>Kotlin + Jetpack Compose] -->|HTTP GET/POST| B[Google Apps Script<br/>Code.gs]
    B -->|Read/Write| C[Google Sheets<br/>Vardiya_Takip]
    D[Desktop App YENİ<br/>Python + PyQt6] -->|HTTP GET/POST| B
    B -->|DriveApp| E[Google Drive<br/>Vardiya_EKOHALI]
    A -->|Intent| F[WhatsApp<br/>Mesaj Gönderme]
    D -->|webbrowser| F
```

---

## 3. Android Uygulama (Mevcut Durum v1.2.0)

### 3.1 Teknoloji Stack

| Bileşen | Teknoloji | Versiyon |
|---|---|---|
| Dil | Kotlin | JVM 17 |
| UI Framework | Jetpack Compose + Material 3 | BOM 2024.12.01 |
| HTTP İstemci | java.net.HttpURLConnection | Standart |
| Serialization | org.json (JSONObject/JSONArray) | Standart |
| Navigation | HorizontalPager (Compose Foundation) | - |
| Local Storage | SharedPreferences | Standart |
| Grafikler | Vico Charts | 2.0.0-beta.2 |
| Build Sistemi | Gradle KTS | - |
| Min SDK | 26 (Android 8.0) | - |
| Target SDK | 35 | - |

### 3.2 Dosya Yapısı

```
app/src/main/java/com/ekomak/vardiyatakippro/
├── VardiyaTakipApp.kt      → Application sınıfı
├── MainActivity.kt          → Tüm UI composable'lar (595 satır)
│   ├── AppNavigator()       → Setup/Main yönlendirme
│   ├── SetupScreen()        → İlk kurulum (personel seçimi)
│   ├── MainScreen()         → Bottom nav + HorizontalPager
│   ├── EntryScreen()        → Kayıt oluşturma formu
│   ├── HistoryScreen()      → Geçmiş kayıtlar listesi
│   └── AboutScreen()        → Hakkında + ayarlar
├── ApiService.kt            → Backend iletişimi (249 satır)
│   ├── getPersonnelList()   → Personel listesi (7 gün cache)
│   ├── getAdmins()          → Admin listesi
│   ├── getOwnerRecords()    → Kullanıcının kayıtları
│   ├── saveRecord()         → Kayıt oluştur/güncelle
│   ├── deleteRecord()       → Kayıt sil
│   └── getMesaiSettings()   → Mesai saatleri (7 gün cache)
└── PdfGenerator.kt          → Aylık rapor PDF üretimi (143 satır)
    └── generateMonthlyReport() → A4 PDF (android.graphics.pdf)
```

### 3.3 Renk Paleti

| Renk | Hex | Kullanım |
|---|---|---|
| PrimaryTeal | `#00C49A` | Accent, butonlar, aktif elemanlar |
| DarkNavy | `#1A1E36` | Header, navbar, başlıklar |
| BgLight | `#F3F4F9` | Sayfa arka planı |
| White | `#FFFFFF` | Kart arka planları |

### 3.4 Ekranlar ve Bileşenler

#### SetupScreen (İlk Kurulum)
- Personel dropdown ile aranabilir seçim
- `SharedPreferences`'a `ownerId` ve `ownerName` kaydeder
- Sadece ilk kurulumda gösterilir

#### EntryScreen (Kayıt Ekranı)
- Personel dropdown (başkası için de giriş yapılabilir)
- Tarih seçici (DatePickerDialog)
- "Bugün İzinliyim" checkbox *(kaldırılacak)*
- Giriş/Çıkış saati (TimePickerDialog)
- Kaydet butonu → `ApiService.saveRecord()`
- Otomatik `kayit_id` üretimi: `yyyyMMddHHmmss-INITIALS`

#### HistoryScreen (Geçmiş Kayıtlar)
- `LazyColumn` ile son 33 kayıt
- Her kayıt: tarih, ad soyad, bölüm, giriş/çıkış, toplam çalışma
- Silme butonu
- PDF rapor indirme butonu

#### AboutScreen (Hakkında)
- Şirket adı giriş alanı
- Uygulama açıklaması
- Admin/geliştirici listesi (email ile iletişim)

### 3.5 Veri Akışı

```mermaid
sequenceDiagram
    participant User as Kullanıcı
    participant App as Android App
    participant GAS as Apps Script
    participant GS as Google Sheets

    User->>App: Personel seç, saat gir
    App->>GAS: POST /saveRecord
    GAS->>GS: Satır ekle/güncelle (VARDIYA_KAYIT)
    GS-->>GAS: Başarılı
    GAS-->>App: {status: "success"}
    App-->>User: "Kayıt Başarılı!" toast
```

### 3.6 Cache Mekanizması
- **Personel listesi:** 7 gün geçerli, `SharedPreferences` ile (`personnel_cache`, `personnel_last_update`)
- **Mesai ayarları:** 7 gün geçerli, `SharedPreferences` ile (`mesai_cache`, `mesai_last_update`)
- Cache süresi dolduktan sonra API'den yeniden çeker

---

## 4. Google Apps Script Backend (Code.gs)

### 4.1 Endpoint'ler

| Action | Method | Parametreler | Açıklama |
|---|---|---|---|
| `getPersonnel` | GET | - | PERSONEL tablosunu döndürür |
| `getAdmins` | GET | - | ADMINS tablosunu döndürür |
| `getRecords` | GET | `tarih`, `personel_id` (opsiyonel) | VARDIYA_KAYIT kayıtları (son 33) |
| `saveRecord` | POST | `kayit_id, tarih, personel_id, adSoyad, bolumAdi, girisSaati, cikisSaati` | Kayıt oluştur/güncelle |
| `deleteRecord` | POST | `kayit_id` | Kayıt sil |
| `getMesai` | GET | - | MESAI tablosundan giriş/çıkış saatleri |

### 4.2 İş Mantığı

**Toplam Çalışma Hesaplama (`saveRecord` içinde):**
1. Giriş ve çıkış saatlerini dakikaya çevir
2. Gece vardiyası desteği (çıkış < giriş ise +24 saat)
3. MOLA tablosundan aktif molaları al
4. Mola süresini çalışma süresinden düş (overlap hesaplama)
5. Sonuç: `Xs Yd` formatında (X saat, Y dakika)

**Aynı gün güncelleme:**
- Aynı `personel_id` + `tarih` için kayıt varsa güncellenir, yoksa yeni satır eklenir

### 4.3 Yanıt Formatı

```json
{
  "status": "success",
  "data": [...],
  "message": "Kayıt Güncellendi."
}
```

---

## 5. Google Sheets Veritabanı

### 5.1 Mevcut Tablolar

#### PERSONEL
| Sütun | Tip | Açıklama |
|---|---|---|
| personel_id | String | Benzersiz ID (P001, P002...) |
| adSoyad | String | Tam ad |
| bolumAdi | String | Departman adı |

#### ADMINS
| Sütun | Tip | Açıklama |
|---|---|---|
| email | String | İletişim email adresi |
| adSoyad | String | Yetkili adı |
| rol | String | Rol tanımı |

#### MESAI
| Sütun | Tip | Açıklama |
|---|---|---|
| girisSaati | String | Varsayılan giriş (ör: 08:00) |
| cikisSaati | String | Varsayılan çıkış (ör: 17:00) |

#### MOLA
| Sütun | Tip | Açıklama |
|---|---|---|
| durum | String | "active" veya "aktif" |
| basla | String | Mola başlangıcı (HH:MM) |
| bitir | String | Mola bitişi (HH:MM) |

#### VARDIYA_KAYIT
| Sütun | Tip | Açıklama |
|---|---|---|
| kayit_id | String | UUID veya timestamp tabanlı ID |
| tarih | String | yyyy-MM-dd formatında |
| personel_id | String | Personel referansı |
| adSoyad | String | Personel adı |
| bolumAdi | String | Departman |
| **sebep** | String | **Kart okutmama sebebi (YENİ)** |
| girisSaati | String | HH:MM formatında |
| cikisSaati | String | HH:MM formatında |
| toplamCalisma | String | "Xs Yd" formatında |

### 5.2 Yeni Tablolar

#### SEBEP
| Sütun | Tip | Örnek Veri |
|---|---|---|
| sebep_id | String | s01, s02, s03... |
| sebep | String | Kartımı kaybettim, Kartımı evde unuttum, Kartımı okutmayı unuttum, Cihaz kartımı okumadı, Fazla mesai yaptım cihaza ulaşamadım |

#### IZINLER
| Sütun | Tip | Örnek Veri |
|---|---|---|
| izin_id | String | izin01, izin02... |
| izin | String | Yıllık İzin, Ücretsiz İzin, Sağlık İzni (Belgelemek Şartıyla) - Raporlu, Mazeret İzni (Belgelemek Şartıyla), Diğer (Açıklama Yazınız) |

#### RESMI_TATILLER
| Sütun | Tip | Örnek Veri |
|---|---|---|
| tatil_id | String | tatil01, tatil02... |
| tatilAdi | String | Yılbaşı, Cumhuriyet Bayramı |
| tarih | String | 01.01.2026, 29.10.2026 |
| tam-yarim_gun | String | TAM, YARIM |

#### HAFTA_TATILI
| Sütun | Tip | Örnek Veri |
|---|---|---|
| gun | String | Pazartesi, Salı, ..., Pazar |
| secim | Boolean/Checkbox | ☐ (FALSE), ☑ (TRUE - Pazar seçili) |

---

## 6. Google Drive Yapısı

```
Drive'ım/
└── Vardiya_EKOHALI/
    ├── Vardiya_Takip                     (Google Sheets dosyası)
    └── Dilekceler_PDF/                   (İzin dilekçeleri klasörü)
        ├── Ali Yılmaz - P001/
        │   ├── Ali Yılmaz - P001 - 20260326.pdf
        │   └── Ali Yılmaz - P001 - 20261015.pdf
        └── Mehmet Kaya - P002/
            └── Mehmet Kaya - P002 - 20260401.pdf
```

**PDF Dosya Adlandırma Kuralı:**
`{Personel Adı} - {Personel ID} - {YYYYAAGG (İznin İlk Günü)}.pdf`

**Klasör Oluşturma:**
- İlk izin dilekçesi PDF üretiminde `{Personel Adı} - {Personel ID}` klasörü otomatik oluşturulur
- Sonraki dilekçelerde mevcut klasör kullanılır

---

## 7. İzinDilekcesi Referans Uygulama

### 7.1 Mevcut Özellikler (Referans)
- XML View tabanlı UI (eski teknoloji, bu projede Compose kullanılacak)
- İzin türleri: RadioButton ile seçim
- Tarih seçimi: MaterialDatePicker
- İzin gün sayısı hesaplama: Hafta sonu + resmi tatiller hariç
- PDF üretimi: `android.graphics.pdf.PdfDocument`
- CSV arşiv desteği
- Fotoğraf ekleme (galeri/kamera)
- WhatsApp ile paylaşım (Intent)

### 7.2 İzin Gün Sayısı Hesaplama Algoritması
```
function calculateLeaveDays(startDate, endDate):
    days = 0
    for each day from startDate to endDate (exclusive):
        if day is NOT in weeklyOffDays AND day is NOT a publicHoliday:
            days++
    return days
```

> [!NOTE]
> İzinDilekcesi uygulamasında bitiş tarihi "işe başlama tarihi" olarak kullanılıyor. VardiyaTakipPro'da ise bitiş tarihi "iznin son günü" olarak kullanılacak (inclusive hesaplama yapılacak).

### 7.3 PDF Dilekçe İçeriği (Mevcut)
- Başlık: "İZİN TALEP DİLEKÇESİ"
- Müdürlük bilgisi
- Dilekçe metni (görev, sebep, tarihler, gün sayısı)
- Adres bilgisi
- Kapanış: "Gereğini bilgilerinize arz ederim."
- İmza bloğu (tarih, ad soyad, imza alanı)
- Fotoğraf (opsiyonel, sağ üst köşe)

---

## 8. PerformansDesktop Referans Uygulama

### 8.1 Teknoloji Stack
| Bileşen | Teknoloji |
|---|---|
| Dil | Python 3 |
| UI Framework | PyQt6 |
| PDF Üretimi | reportlab |
| HTTP | requests |
| Paketleme | PyInstaller + Inno Setup |

### 8.2 Mimari Pattern
```
main.py → LoginDialog → MainWindow
                            ├── DashboardView (istatistik + grafikler + PDF)
                            ├── TableView (CRUD tablo yönetimi)
                            └── SettingsPage (şirket adı, şifre değiştir)
```

### 8.3 Tema Sistemi
- QSS (Qt Style Sheets) tabanlı tema
- Sidebar: `#1B2838` (koyu navy)
- Accent: `#26C6DA` (teal/cyan)
- Background: `#F4F6F9`
- Kartlar: `#FFFFFF` (beyaz, yuvarlatılmış köşeler, gölge)
- Butonlar: accent, danger, secondary, success varyantları
- Tablo: Alternating row colors, bold header

---

## 9. WhatsApp Entegrasyon Detayları

### Hedef Grup
**Link:** `https://chat.whatsapp.com/K9otHQtZyypDjXjx7nYMJa`

### Mesaj Formatları

**Vardiya Kaydı:**
```
P001 | Ali Yılmaz | 2026-03-28 | Giriş Saati: 08:00 | Çıkış Saati: 17:00 | (Kartımı evde unuttum)
```

**İzin Bildirimi:**
```
P001 | Ali Yılmaz | Yıllık İzin | 26.10.2026 - 31.10.2026 | 4 gün
```

### Gönderim Yöntemi
- **Android:** `Intent.ACTION_SEND` ile WhatsApp paylaşım ekranı açılır
- **Desktop:** `webbrowser.open()` ile `https://wa.me/?text=...` açılır

---

## 10. Güvenlik ve İzinler

### Android Manifest İzinleri
```xml
<uses-permission android:name="android.permission.INTERNET" />
<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />
<uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
<uses-permission android:name="android.permission.VIBRATE" />
<uses-permission android:name="android.permission.RECEIVE_BOOT_COMPLETED" />
```

### Desktop Güvenliği
- Admin giriş sistemi (kullanıcı adı + şifre)
- "Beni Hatırla" toggle
- Şifre değiştirme desteği
- JSON tabanlı lokal ayar dosyası

---

## 11. Bağımlılıklar

### Android (build.gradle.kts)
| Kütüphane | Versiyon | Kullanım |
|---|---|---|
| Compose BOM | 2024.12.01 | UI Framework |
| Material 3 | BOM | Tasarım sistemi |
| Navigation Compose | 2.8.5 | Sayfa yönlendirme |
| DataStore Preferences | 1.1.1 | Lokal veri |
| OkHttp | 4.12.0 | HTTP istemci |
| Vico Charts | 2.0.0-beta.2 | Grafik widget |
| WorkManager | 2.10.0 | Arka plan görevleri |
| Gson | 2.11.0 | JSON parsing |
| Kotlin Serialization | 1.7.3 | Data serialization |

### Desktop (requirements.txt — Planlanan)
| Kütüphane | Kullanım |
|---|---|
| PyQt6 | UI Framework |
| requests | HTTP istemci |
| reportlab | PDF üretimi |
| openpyxl | Excel dosya üretimi |
| Pillow | Görüntü işleme |
