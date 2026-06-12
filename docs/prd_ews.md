# PRD: Sistem Early Warning System (EWS) HSSE Berbasis Citra Satelit

| | |
|---|---|
| **Status** | Draft v0.1 — Berbasis Asumsi Internal |
| **Versi** | 0.1 |
| **Tanggal** | Juni 2025 |
| **Dibuat oleh** | PT Cliste Rekayasa Indonesia (CRI) |
| **Diperuntukkan** | Internal Engineering + Presentasi Klien |

> ⚠️ **Catatan Penting:** Dokumen ini disusun berdasarkan asumsi internal CRI sebelum discovery session dengan klien. Setiap item bertanda `[ASUMSI]` harus divalidasi bersama klien sebelum development dimulai. Item bertanda `[CONFIRMED]` sudah dikonfirmasi.

---

## Daftar Isi

1. [Ringkasan Eksekutif](#1-ringkasan-eksekutif)
2. [Konteks & Latar Belakang](#2-konteks--latar-belakang)
3. [Asumsi Dokumen](#3-asumsi-dokumen)
4. [Goals & Success Metrics](#4-goals--success-metrics)
5. [Pengguna & Personas](#5-pengguna--personas)
6. [Use Cases](#6-use-cases)
7. [Functional Requirements](#7-functional-requirements)
8. [Non-Functional Requirements](#8-non-functional-requirements)
9. [Arsitektur Data & Pipeline](#9-arsitektur-data--pipeline)
10. [Sumber Data Satelit](#10-sumber-data-satelit)
11. [Metodologi Deteksi](#11-metodologi-deteksi)
12. [Dashboard & UI](#12-dashboard--ui)
13. [Sistem Alert (MVP)](#13-sistem-alert-mvp)
14. [Reporting & Compliance](#14-reporting--compliance)
15. [Tech Stack](#15-tech-stack)
16. [MVP Scope](#16-mvp-scope)
17. [Out of Scope (MVP)](#17-out-of-scope-mvp)
18. [Open Questions untuk Klien](#18-open-questions-untuk-klien)
19. [Roadmap & Timeline](#19-roadmap--timeline)
20. [Risiko & Mitigasi](#20-risiko--mitigasi)

---

## 1. Ringkasan Eksekutif

CRI membangun sistem **Strategic Early Warning System (EWS) HSSE berbasis citra satelit** untuk operator migas — dalam konteks ini diasumsikan Pertamina. Sistem ini memantau dua kategori risiko secara otomatis:

1. **Anomali konsentrasi gas metana (CH4)** di area fasilitas — sebagai indikator strategis potensi kebocoran yang belum terdeteksi sensor fisik
2. **Pergerakan sistem cuaca ekstrem** yang berpotensi berdampak pada aset operasional

Sistem ini bukan pengganti sensor gas fisik atau prosedur HSSE lapangan. Posisinya adalah **lapisan monitoring strategis tambahan** yang memberikan visibility regional yang tidak mungkin dicapai sensor konvensional: pemantauan area luas, tanpa instalasi hardware tambahan di lapangan, dengan biaya operasional tetap (no per-sensor cost).

**Scope MVP:** Prototipikal functional di 1-3 site kilang Pertamina, berbasis data satelit publik gratis (TROPOMI/Sentinel-5P + Himawari-9), dengan dashboard web interaktif dan alert in-app.

---

## 2. Konteks & Latar Belakang

### 2.1 Problem Statement

Fasilitas migas skala besar seperti kilang Pertamina menghadapi tantangan monitoring yang tidak bisa diselesaikan sepenuhnya dengan pendekatan konvensional:

- **Skala area:** Satu kilang besar dapat memiliki 10.000+ potential leak points di area ratusan hektare
- **Distribusi aset:** Jaringan pipa dan fasilitas tersebar di area yang sangat luas, sebagian di lokasi remote
- **Biaya sensor fisik:** Instalasi dan maintenance sensor gas fisik di setiap titik kritis secara ekonomi tidak feasible untuk coverage penuh
- **Blind spot regional:** Tidak ada mekanisme yang memberikan gambaran konsentrasi metana di skala regional secara periodik dan otomatis

### 2.2 Kenapa Satelit

Satelit polar orbit seperti Sentinel-5P mengukur konsentrasi metana (XCH4) di seluruh kolom atmosfer di atas suatu area. Satu "piksel" = area 7.5×5.5 km di permukaan bumi. Ini memberikan kemampuan yang tidak dimiliki sensor fisik:

- **Coverage tanpa batas titik:** Satu satelit bisa cover seluruh fasilitas O&G Indonesia sekaligus
- **Zero hardware cost:** Tidak ada sensor yang perlu dipasang, dikalibrasi, atau dirawat di lapangan
- **Historical baseline:** Data tersedia sejak 2018, memungkinkan analisis tren jangka panjang
- **Compliance-ready:** Data dapat mendukung pelaporan emisi yang dipersyaratkan SKK Migas dan KLHK

### 2.3 Batasan yang Harus Dipahami

Sistem ini adalah **strategic monitoring**, bukan tactical real-time alarm:

| Aspek | Sistem Ini | Sensor Gas Fisik |
|---|---|---|
| **Delay deteksi** | 3–6 jam setelah satellite pass | Detik-menit |
| **Resolusi spasial** | ~7.5 km per piksel | Radius 1–3 meter |
| **Coverage** | Area regional tanpa batas titik | Titik pemasangan saja |
| **Use case** | Tren, anomali regional, compliance | Alarm insiden akut |
| **Cocok untuk** | Identifikasi fasilitas risiko tinggi | Emergency response |

Kedua pendekatan **saling melengkapi**, bukan menggantikan. Rekomendasi: sistem satelit sebagai early indicator untuk memprioritas inspeksi lapangan dengan sensor fisik.

---

## 3. Asumsi Dokumen

### 3.1 Asumsi yang Sudah Dikonfirmasi [CONFIRMED]

- [CONFIRMED] Sistem mencakup dua use case: deteksi anomali CH4 dan EWS cuaca ekstrem
- [CONFIRMED] Target klien: operator migas besar (diasumsikan Pertamina)
- [CONFIRMED] Scope deployment: multiple kilang/site
- [CONFIRMED] MVP alert: via dashboard web (bukan WhatsApp/email di fase ini)
- [CONFIRMED] Infrastructure: local server untuk development dan demo
- [CONFIRMED] Pendekatan: strategic monitoring, bukan tactical real-time alarm
- [CONFIRMED] Tipe proyek: mockup/prototype fungsional dengan data satelit nyata dari internet

### 3.2 Asumsi yang Belum Dikonfirmasi [ASUMSI]

- [ASUMSI] Klien adalah Pertamina — belum dikonfirmasi, mungkin konsultan HSSE yang melayani Pertamina
- [ASUMSI] Site percontohan adalah kilang onshore (bukan offshore/remote)
- [ASUMSI] Tidak ada integrasi sistem HSSE existing di MVP — standalone dulu
- [ASUMSI] Format laporan compliance mengikuti standar SKK Migas GHG reporting
- [ASUMSI] Data harus on-premise pada deployment production (belum dikonfirmasi)
- [ASUMSI] Bahasa interface: Bahasa Indonesia
- [ASUMSI] Pengguna tidak memiliki background teknis GIS atau remote sensing

---

## 4. Goals & Success Metrics

### 4.1 Goals

| # | Goal | Tipe |
|---|---|---|
| G-01 | Sistem dapat mengingesti data satelit TROPOMI secara otomatis untuk koordinat AOI yang dikonfigurasi | Teknis |
| G-02 | Sistem mendeteksi anomali XCH4 menggunakan statistical baseline dan menampilkannya di dashboard GIS | Fungsional |
| G-03 | Sistem menampilkan proyeksi lintasan cuaca ekstrem terhadap posisi aset | Fungsional |
| G-04 | Alert level bahaya tampil di dashboard secara otomatis tanpa intervensi manual | Fungsional |
| G-05 | Dashboard dapat digunakan oleh pengguna non-teknis tanpa training khusus | UX |
| G-06 | Sistem memiliki audit trail lengkap untuk semua alert yang pernah dihasilkan | Compliance |

### 4.2 Success Metrics (MVP Demo)

| Metrik | Target |
|---|---|
| Data TROPOMI berhasil diingesti untuk koordinat Indonesia | ≥ 1 AOI fungsional |
| Baseline XCH4 terbentuk dari data historis | Minimum 30 hari data valid |
| Alert terpicu untuk anomali yang disimulasikan | False positive rate < 30% pada data uji |
| Dashboard dapat diakses dan dipahami tanpa briefing teknis | Feedback positif dari demo |
| Data cuaca Himawari-9 teringesti dan ditampilkan di peta | Fungsional real-time |

---

## 5. Pengguna & Personas

### Persona 1 — HSSE Field Officer (Pengguna Utama)

**Profil:** Staf HSSE operasional di lapangan kilang. Tidak memiliki background teknis GIS atau data science. Akses utama via tablet atau laptop lapangan.

**Kebutuhan:**
- Melihat status terkini area kerjanya dalam hitungan detik
- Menerima notifikasi alert yang jelas dan actionable
- Tidak perlu memahami detail teknis (ppb, XCH4, confidence score)

**Rekomendasi UI:** Tampilan peta dengan warna status per site (Hijau/Kuning/Merah). Tidak ada angka teknis di halaman utama. Alert berupa card yang langsung menyebut lokasi dan tindakan yang disarankan.

### Persona 2 — HSSE Manager / Site Manager (Pengguna Sekunder)

**Profil:** Manajemen tingkat menengah yang bertanggung jawab atas laporan HSSE dan pengambilan keputusan. Tidak teknis tapi familiar dengan chart dan laporan.

**Kebutuhan:**
- Melihat tren emisi per site dari waktu ke waktu
- Export data untuk laporan management dan regulasi
- Perbandingan kondisi antar site
- Summary mingguan/bulanan dalam format yang bisa dipresentasikan

**Rekomendasi UI:** Dashboard summary dengan chart tren, tabel alert historis, tombol export PDF/Excel. Angka ditampilkan dalam % anomali vs baseline, bukan raw ppb.

### Persona 3 — System Admin / Technical Operator (Pengguna Internal CRI)

**Profil:** Tim teknis CRI yang mengoperasikan dan mengkonfigurasi sistem.

**Kebutuhan:**
- Konfigurasi AOI baru (tambah/hapus koordinat site)
- Monitoring status pipeline data (apakah ingestsi berjalan, data kualitas apa)
- Tuning threshold deteksi
- Melihat log error dan health check sistem

**Rekomendasi UI:** Admin panel terpisah dengan technical dashboard, log viewer, dan form konfigurasi.

---

## 6. Use Cases

### UC-01: Deteksi Anomali Metana (CH4)

**Deskripsi:** Sistem secara otomatis memantau konsentrasi XCH4 di area sekitar fasilitas O&G dan mendeteksi ketika nilai menyimpang signifikan dari baseline historis.

**Trigger:** Scheduler otomatis berjalan setiap jam. Ketika data TROPOMI terbaru tersedia untuk AOI target, pipeline deteksi berjalan.

**Happy Path:**
1. Scheduler mendeteksi file TROPOMI baru di Copernicus Hub untuk AOI target
2. File diunduh dan di-preprocess (filter quality flag ≥ 0.5, crop ke AOI)
3. Nilai XCH4 per piksel dibandingkan dengan baseline historis (rolling 60 hari)
4. Piksel dengan nilai > baseline + 2.5σ di-flag sebagai anomali
5. Jika ≥ 20% piksel dalam AOI ter-flag → level WARNING
6. Jika ≥ 40% piksel dalam AOI ter-flag → level CRITICAL
7. Alert tercatat di database dengan: koordinat, level, confidence score, timestamp data satelit, timestamp deteksi
8. Dashboard diperbarui otomatis
9. Operator melihat bounding box anomali di peta dengan kode warna

**Edge Cases:**
- Cloud cover tinggi → qa_value rendah → data tidak cukup valid → skip alert, catat sebagai "no valid data"
- Baseline belum terbentuk (site baru dikonfigurasi < 30 hari) → mode "data accumulation", tidak ada alert
- Server ESA down → retry dengan exponential backoff → alert system admin jika gagal 3x

**Output:** GeoJSON bounding box anomali, level bahaya, confidence score, link ke visualisasi heatmap

---

### UC-02: EWS Cuaca Ekstrem

**Deskripsi:** Sistem memantau pergerakan sistem cuaca ekstrem (badai, siklon, MCS — Mesoscale Convective System) berbasis citra Himawari-9 dan memproyeksikan apakah lintasannya akan mendekati koordinat aset dalam 6/12/24 jam ke depan.

**Trigger:** Scheduler berjalan setiap 30 menit, mengunduh frame Himawari-9 Band 13 (IR) terbaru.

**Happy Path:**
1. Dua frame Himawari-9 berurutan diunduh (t dan t-10 menit)
2. Sistem konvektif aktif diidentifikasi: piksel dengan Brightness Temperature < 235K
3. Optical flow dihitung antar dua frame untuk menghasilkan motion vector field
4. Lintasan sistem cuaca diproyeksikan ke depan 6, 12, dan 24 jam
5. Jarak minimum antara projected path dan setiap koordinat aset dihitung
6. Jika jarak < 100 km → WARNING; jika < 50 km → CRITICAL
7. Alert dicatat dan dashboard diperbarui
8. Peta menampilkan posisi sistem cuaca saat ini + proyeksi lintasan sebagai overlay

**Edge Cases:**
- Sistem cuaca bergerak tidak konsisten (loop atau U-turn) → proyeksi menjadi tidak valid → confidence score rendah, cantumkan disclaimer di alert
- Multiple sistem cuaca aktif bersamaan → masing-masing ditrack secara independen
- Data Himawari-9 dari AWS terlambat → gunakan frame terakhir yang valid, catat delay di log

**Output:** Posisi sistem cuaca (GeoJSON point/polygon), projected path (GeoJSON linestring), jarak ke aset terdekat, level bahaya, estimasi waktu kedatangan (ETA)

---

## 7. Functional Requirements

### 7.1 Data Ingestion

| ID | Requirement | Prioritas |
|---|---|---|
| FR-01 | Sistem mengunduh data TROPOMI L2 CH4 dari Copernicus Hub secara otomatis terjadwal | P0 |
| FR-02 | Sistem mengunduh frame Himawari-9 Band 13 dari AWS S3 public bucket secara otomatis | P0 |
| FR-03 | Data mentah disimpan ke object storage (local filesystem → MinIO) | P0 |
| FR-04 | Sistem mencatat metadata setiap file yang diingesti: source, timestamp, ukuran, quality flag summary | P0 |
| FR-05 | Sistem mendeteksi dan skip file yang sudah pernah diproses (idempotent) | P0 |
| FR-06 | Jika ingesti gagal, sistem retry dengan backoff dan notifikasi admin setelah N kegagalan | P1 |
| FR-07 | Sistem mendukung konfigurasi multiple AOI (minimal 3 site untuk MVP demo) | P1 |

### 7.2 Pre-processing

| ID | Requirement | Prioritas |
|---|---|---|
| FR-08 | Filter piksel TROPOMI berdasarkan qa_value ≥ 0.5 sebelum analisis | P0 |
| FR-09 | Crop data ke bounding box AOI yang dikonfigurasi | P0 |
| FR-10 | Konversi proyeksi dari geostationary (Himawari) ke WGS84 lat/lon standard | P0 |
| FR-11 | Jika persentase piksel valid < 30% untuk satu AOI, tandai data sebagai "insufficient quality" dan skip deteksi | P0 |

### 7.3 Deteksi & Analisis

| ID | Requirement | Prioritas |
|---|---|---|
| FR-12 | Sistem membangun dan memperbarui baseline XCH4 rolling 60 hari per piksel per AOI | P0 |
| FR-13 | Deteksi anomali CH4 menggunakan threshold baseline + kσ (k dikonfigurasi, default 2.5) | P0 |
| FR-14 | Sistem menghitung motion vector field dari dua frame Himawari-9 berurutan | P0 |
| FR-15 | Sistem memproyeksikan lintasan cuaca ke depan 6, 12, dan 24 jam | P0 |
| FR-16 | Sistem menghitung jarak minimum antara projected path dan setiap site yang dikonfigurasi | P0 |
| FR-17 | Setiap anomali yang terdeteksi memiliki confidence score (0–100%) | P1 |

### 7.4 Storage & Database

| ID | Requirement | Prioritas |
|---|---|---|
| FR-18 | Semua alert tersimpan di database dengan audit trail lengkap (tidak bisa dihapus) | P0 |
| FR-19 | Data spasial (bounding box, koordinat) disimpan dalam format PostGIS geometry | P0 |
| FR-20 | Baseline historis per piksel per AOI tersimpan dan dapat di-query | P0 |
| FR-21 | Metadata setiap satellite pass (coverage quality, cloud percentage) tercatat | P1 |

### 7.5 Dashboard & Visualisasi

| ID | Requirement | Prioritas |
|---|---|---|
| FR-22 | Peta interaktif menampilkan semua site yang dipantau dengan status terkini (warna) | P0 |
| FR-23 | Heatmap overlay XCH4 dapat ditampilkan dan disembunyikan | P0 |
| FR-24 | Bounding box anomali ditampilkan di peta dengan kode warna level bahaya | P0 |
| FR-25 | Sistem cuaca aktif dan projected path ditampilkan sebagai overlay di peta | P0 |
| FR-26 | Alert feed menampilkan daftar alert terbaru dengan filter per site dan per tipe | P0 |
| FR-27 | Chart tren XCH4 per site dapat ditampilkan untuk periode yang dipilih | P1 |
| FR-28 | Dashboard dapat diakses oleh pengguna yang berbeda dengan role yang berbeda | P1 |

### 7.6 Alert

| ID | Requirement | Prioritas |
|---|---|---|
| FR-29 | Alert CRITICAL dan WARNING muncul di dashboard secara real-time (WebSocket atau polling) | P0 |
| FR-30 | Setiap alert menampilkan: tipe anomali, lokasi/site, level bahaya, waktu data satelit, confidence score | P0 |
| FR-31 | Alert memiliki status: OPEN, ACKNOWLEDGED, RESOLVED | P1 |
| FR-32 | Pengguna dapat acknowledge alert dan menambahkan catatan tindak lanjut | P1 |

---

## 8. Non-Functional Requirements

| ID | Requirement | Target |
|---|---|---|
| NFR-01 | **Availability** sistem dashboard | ≥ 95% uptime (lokal server) |
| NFR-02 | **Latency pipeline:** Dari data satelit tersedia di ESA hingga alert muncul di dashboard | ≤ 30 menit |
| NFR-03 | **Response time** dashboard halaman utama | ≤ 3 detik pada koneksi normal |
| NFR-04 | **Data retention:** Alert dan log historis disimpan | Minimum 2 tahun |
| NFR-05 | **False positive rate** anomali CH4 (baseline 60 hari, k=2.5) | ≤ 30% (divalidasi setelah data terkumpul) |
| NFR-06 | **Coverage gap:** Persentase hari dengan data valid TROPOMI untuk Indonesia | ≥ 50% hari per bulan (musim kering) |
| NFR-07 | **Browser compatibility** dashboard | Chrome, Firefox, Edge — 2 versi terakhir |
| NFR-08 | **Mobile friendly** dashboard | Responsive hingga lebar 375px |
| NFR-09 | **Bahasa interface** | Bahasa Indonesia [ASUMSI] |

---

## 9. Arsitektur Data & Pipeline

```
┌─────────────────────────────────────────────────────────┐
│                    LAYER 1: INGESTION                    │
│                                                         │
│  Scheduler (Celery Beat)                               │
│  ├── Setiap jam: cek TROPOMI baru di Copernicus Hub   │
│  └── Setiap 30 mnt: unduh frame Himawari-9 dari AWS   │
│                      ↓                                  │
│  File mentah → Object Storage (MinIO / local FS)       │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│                  LAYER 2: PRE-PROCESSING                 │
│                                                         │
│  Worker (Celery)                                        │
│  ├── TROPOMI: filter qa_value, crop AOI, ekstrak XCH4  │
│  └── Himawari: convert proyeksi, crop region, ekstrak  │
│                band IR (Band 13)                       │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│                  LAYER 3: AI PROCESSING                  │
│                                                         │
│  CH4 Anomaly Detection:                                │
│  ├── Update rolling baseline (60 hari) per piksel      │
│  ├── Hitung z-score vs baseline                        │
│  └── Flag piksel > baseline + 2.5σ                     │
│                                                         │
│  Weather Tracking:                                      │
│  ├── Deteksi sistem konvektif (TBB < 235K)            │
│  ├── Hitung optical flow antar frame                   │
│  └── Proyeksikan lintasan 6/12/24 jam ke depan         │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│              LAYER 4: STORAGE & ALERT ENGINE             │
│                                                         │
│  PostgreSQL + PostGIS                                   │
│  ├── Simpan anomali GeoJSON + metadata                  │
│  ├── Simpan baseline per piksel per AOI                │
│  └── Simpan alert log (immutable audit trail)          │
│                                                         │
│  Redis (Message Queue)                                  │
│  └── Trigger notifikasi ke alert worker                │
└─────────────────────────────────────────────────────────┘
                         ↓
┌─────────────────────────────────────────────────────────┐
│              LAYER 5: PRESENTATION & ALERTING           │
│                                                         │
│  Next.js Dashboard                                      │
│  ├── Peta GIS (MapLibre GL) + heatmap + projected path │
│  ├── Alert feed (WebSocket realtime)                   │
│  └── Chart tren & export                               │
│                                                         │
│  Alert System (MVP: in-app only)                       │
│  └── Push notification ke dashboard (WebSocket)       │
└─────────────────────────────────────────────────────────┘
```

---

## 10. Sumber Data Satelit

### 10.1 TROPOMI / Sentinel-5P — PRIMARY (CH4)

| Atribut | Detail |
|---|---|
| **Operator** | ESA (European Space Agency) |
| **Biaya** | Gratis — Copernicus Open Data Policy |
| **Akses** | Copernicus Data Space Ecosystem (https://dataspace.copernicus.eu) |
| **Historical data** | Tersedia sejak April 2018 |
| **Resolusi spasial** | ~7.5 × 5.5 km per piksel |
| **Frekuensi** | ~1x per hari per area (coverage Indonesia ~harian) |
| **Delay ketersediaan** | 2–6 jam setelah satellite pass |
| **Format file** | NetCDF4 (.nc) |
| **Product ID** | L2__CH4___ |
| **Python library** | `sentinelsat`, atau langsung via `openeo` client |
| **Quality flag** | `qa_value` — gunakan hanya piksel dengan qa_value ≥ 0.5 |
| **Limitasi utama** | Cloud cover memblokir pembacaan; resolusi 7.5km tidak bisa deteksi kebocoran level valve |

**Catatan implementasi:**
```python
# Akses via sentinelsat
from sentinelsat import SentinelAPI

api = SentinelAPI(user, password, 'https://apihub.copernicus.eu/apihub')
products = api.query(
    area_wkt,  # WKT polygon AOI
    date=('20250101', '20250131'),
    platformname='Sentinel-5P',
    producttype='L2__CH4___'
)
```

### 10.2 Himawari-9 — PRIMARY (Cuaca)

| Atribut | Detail |
|---|---|
| **Operator** | JMA (Japan Meteorological Agency) |
| **Biaya** | Gratis via AWS Open Data |
| **Akses** | `s3://noaa-himawari9/` (public, no authentication) |
| **Tipe orbit** | Geostasioner (diam di atas ekuator ~140.7°E) |
| **Coverage** | Asia-Pasifik termasuk seluruh Indonesia |
| **Frekuensi update** | Setiap 10 menit (Full Disk) |
| **Delay** | ~15 menit setelah observasi |
| **Format file** | HSD (Himawari Standard Data) atau NetCDF |
| **Band yang digunakan** | Band 13 (IR 10.4μm) untuk sistem konvektif |
| **Python library** | `satpy`, `xarray`, `boto3` untuk download dari S3 |

### 10.3 Tanager-1 / Carbon Mapper — SUPPLEMENTARY (CH4 High-Res)

| Atribut | Detail |
|---|---|
| **Operator** | Carbon Mapper / Planet Labs |
| **Biaya** | Gratis (non-commercial use), perlu request form |
| **Akses** | https://carbonmapper.org/data-portal — tidak ada API publik yang stabil saat ini |
| **Resolusi** | ~30 meter (jauh lebih detail dari TROPOMI) |
| **Coverage** | Targeted (bukan global daily) — hanya area yang di-observe |
| **Delay** | 30 hari setelah observasi (data dipublikasi sebulan kemudian) |
| **Rekomendasi** | Gunakan sebagai referensi manual untuk validasi, bukan sebagai sumber data otomatis di MVP |

### 10.4 NASA EMIT — SUPPLEMENTARY (CH4 High-Res)

| Atribut | Detail |
|---|---|
| **Operator** | NASA / JPL (di ISS) |
| **Biaya** | Gratis via NASA EARTHDATA |
| **Akses** | https://earthdata.nasa.gov, library `earthaccess` |
| **Resolusi** | ~60 meter |
| **Coverage** | Terbatas oleh orbit ISS — tidak predictable seperti polar orbit |
| **Rekomendasi** | Gunakan untuk validasi ketika tersedia untuk area target |

### 10.5 MethaneSAT — TIDAK DIGUNAKAN

MethaneSAT kehilangan kontak dengan satelitnya pada Juli 2025 dan tidak lagi operasional. Data historis (Mei 2024–Juni 2025) masih dapat diakses via Google Earth Engine untuk keperluan riset, namun tidak relevan sebagai sumber data ongoing.

### 10.6 GHGSat — FUTURE / COMMERCIAL

GHGSat menyediakan resolusi sangat tinggi (~25 meter) namun bersifat komersial dan berbayar. Dapat dievaluasi pada fase pengembangan lanjutan jika klien bersedia investasi di data komersial.

---

## 11. Metodologi Deteksi

### 11.1 Metana — Statistical Baseline Detection (MVP)

Pendekatan deteksi MVP menggunakan statistik sederhana yang dapat dijelaskan ke auditor dan regulator tanpa perlu memahami machine learning.

**Step 1: Bangun Baseline**
```
Baseline(piksel_i) = rolling_median(XCH4(piksel_i), 60 hari terakhir)
Std(piksel_i)      = rolling_std(XCH4(piksel_i), 60 hari terakhir)
```
- Window: 60 hari (dapat dikonfigurasi, minimum 30 hari)
- Hanya piksel dengan qa_value ≥ 0.5 yang masuk ke baseline
- Baseline diperbarui setiap kali data baru masuk

**Step 2: Deteksi Anomali**
```
anomaly_score(piksel_i) = (XCH4_today(piksel_i) - Baseline(piksel_i)) / Std(piksel_i)
is_anomalous = anomaly_score > k   # k = 2.5 (default)
```

**Step 3: Agregasi ke Level Site**
```
anomaly_fraction = (jumlah piksel anomali dalam AOI) / (jumlah piksel valid dalam AOI)

Level CRITICAL : anomaly_fraction ≥ 0.40
Level WARNING  : anomaly_fraction ≥ 0.20 dan < 0.40
Level NORMAL   : anomaly_fraction < 0.20
```

**Step 4: Confidence Score**
```
confidence = min(anomaly_fraction * 2.5, 1.0) * data_quality_factor

data_quality_factor:
  - valid_pixel_fraction ≥ 0.7 → 1.0
  - valid_pixel_fraction 0.4–0.7 → 0.75
  - valid_pixel_fraction < 0.4 → skip (insufficient data)
```

**Catatan penting:**
- Threshold k dapat dikonfigurasi per site (area rawa butuh k yang lebih tinggi karena background natural lebih tinggi)
- Setelah data aktual terkumpul, threshold harus di-tune berdasarkan false positive rate aktual
- Baseline harus di-refresh setidaknya tahunan karena background atmosfer global naik ~10 ppb per tahun

### 11.2 Metana — ML Enhancement (Post-MVP, Fase 2)

Setelah baseline data terkumpul minimal 6 bulan:

- **Isolation Forest:** Deteksi anomali multivariat menggunakan XCH4 + variabel meteorologi (suhu, tekanan, kelembaban dari ERA5 reanalysis)
- **CNN Plume Detection:** Deteksi pola spasial dispersi gas di citra XCH4 untuk estimasi arah dan jangkauan emisi
- **Source Attribution:** Korelasi arah angin dengan posisi anomali untuk estimasi fasilitas sumber

### 11.3 Cuaca Ekstrem — Optical Flow Tracking (MVP)

**Step 1: Identifikasi Sistem Konvektif**
```
Threshold: Brightness Temperature (TBB) < 235 Kelvin = sistem konvektif aktif
Metode: threshold masking pada Band 13 Himawari-9
```

**Step 2: Motion Estimation (Optical Flow)**
```python
# Menggunakan PySTEPS atau OpenCV Farneback
import cv2
flow = cv2.calcOpticalFlowFarneback(frame_t, frame_t_minus_10min, ...)
# Output: velocity vector (vx, vy) per piksel dalam unit piksel/menit
```

**Step 3: Ekstrapolasi Lintasan**
```
position_t+6h  = current_position + flow_vector * 36 (frames × 10 mnt)
position_t+12h = current_position + flow_vector * 72
position_t+24h = current_position + flow_vector * 144
```

**Step 4: Intersection Analysis**
```python
from shapely.geometry import Point, LineString

storm_path = LineString([pos_now, pos_t6h, pos_t12h, pos_t24h])
for site in sites:
    asset_point = Point(site.lon, site.lat)
    distance_km = geodesic_distance(storm_path, asset_point)
    
    if distance_km < 50:  → CRITICAL
    elif distance_km < 100: → WARNING
```

**Catatan:**
- Optical flow akurat untuk sistem cuaca yang bergerak konsisten
- Untuk siklon tropis dengan perubahan arah mendadak, confidence score otomatis diturunkan
- Validasi dengan data NWP (BMKG API atau ECMWF open data) direkomendasikan sebagai fase lanjutan

### 11.4 Klasifikasi Level Bahaya

| Level | Kondisi CH4 | Kondisi Cuaca | Warna UI | Tindakan Sistem | Tindakan Operator [ASUMSI] |
|---|---|---|---|---|---|
| **CRITICAL** | anomaly_fraction ≥ 40% | Sistem cuaca dalam radius ≤ 50 km | Merah | Alert push di dashboard + log insiden | Eskalasi ke tim HSSE, persiapkan protokol darurat |
| **WARNING** | anomaly_fraction 20–40% | Sistem cuaca dalam radius 50–100 km | Kuning | Notifikasi dashboard + catat di feed | Tingkatkan monitoring, siapkan tim siaga |
| **NORMAL** | anomaly_fraction < 20% | Tidak ada ancaman cuaca signifikan | Hijau | Update dashboard tanpa alert | Operasional normal |
| **NO DATA** | Data satelit tidak tersedia (cloud cover / gagal download) | - | Abu-abu | Update status di dashboard | Tidak ada aksi khusus |

---

## 12. Dashboard & UI

### 12.1 Halaman Utama — Peta Overview

**Elemen:**
- Peta dasar (MapLibre GL + tile layer OpenStreetMap/Mapbox)
- Marker per site dengan warna status terkini (CRITICAL/WARNING/NORMAL/NO DATA)
- Toggle layer: Heatmap XCH4 | Sistem cuaca aktif | Projected path cuaca
- Panel alert terbaru (5 alert terakhir) di sisi kanan atau bottom
- Timestamp "Last updated" yang jelas

**Interaksi:**
- Klik marker site → popup detail: nama site, status, last alert, link ke halaman site
- Klik bounding box anomali → detail anomali: confidence score, nilai XCH4 (dalam % vs baseline, bukan raw ppb), waktu data

### 12.2 Halaman Site Detail

**Elemen:**
- Header: nama site, koordinat, status saat ini
- Chart tren XCH4 (line chart, 30/60/90 hari, normalized ke % vs baseline)
- Tabel alert historis untuk site ini
- Data quality indicator: berapa hari dalam bulan terakhir ada data valid
- Peta detail AOI dengan heatmap terkini

### 12.3 Halaman Alert Feed

**Elemen:**
- List semua alert dengan filter: tipe (CH4/cuaca), level (CRITICAL/WARNING), site, periode
- Setiap alert: timestamp, site, tipe, level, confidence, status (OPEN/ACK/RESOLVED)
- Detail alert: bisa expand untuk lihat konteks lengkap
- Tombol acknowledge + field catatan

### 12.4 Halaman Admin (System Operator Only)

**Elemen:**
- Form konfigurasi AOI: tambah/edit site (nama, koordinat, polygon batas)
- Konfigurasi threshold per site (nilai k, distance cuaca)
- Pipeline status: status terakhir tiap job (ingestion, processing)
- Log viewer
- Data quality summary: persentase hari valid per site per bulan terakhir

### 12.5 Rekomendasi UX untuk Non-Technical User

- Semua nilai XCH4 ditampilkan sebagai **persentase anomali vs baseline**, bukan raw ppb
  - Contoh: "112% di atas normal" bukan "2,145 ppb"
- Kode warna konsisten di seluruh aplikasi (merah/kuning/hijau/abu-abu)
- Setiap alert menyertakan **rekomendasi tindakan** dalam bahasa sederhana
- Tidak ada jargon teknis (XCH4, ppb, σ, optical flow) di halaman pengguna — hanya di admin panel
- Status "NO DATA" harus dijelaskan: "Data tidak tersedia hari ini karena tutupan awan" bukan blank

---

## 13. Sistem Alert (MVP)

### MVP: In-App Alert via Dashboard Web

Untuk MVP/demo, alert hanya via dashboard web. Tidak ada WhatsApp, email, atau push notification mobile.

**Implementasi:**
- Alert baru di-push ke frontend via WebSocket (atau Server-Sent Events sebagai fallback)
- Toast notification muncul di kanan atas ketika ada alert baru
- Badge counter pada tab browser untuk menandai ada alert yang belum dibaca
- Halaman alert feed selalu updated realtime

### Future: Multi-Channel Alert (Post-MVP)

Setelah MVP tervalidasi:
- **WhatsApp Business API** ke grup HSSE operasional
- **Email digest** harian/mingguan ke management
- **Webhook** untuk integrasi ke sistem HSSE existing klien [ASUMSI: ada sistem yang bisa menerima webhook]

---

## 14. Reporting & Compliance

### 14.1 Rekomendasi Format Laporan

Berdasarkan kebutuhan umum operator migas di Indonesia dan potensi compliance SKK Migas:

**Laporan Per-Alert (Auto-generated PDF)**
Dipicu otomatis saat terjadi alert CRITICAL. Konten:
- Ringkasan insiden: site, waktu, level, koordinat bounding box anomali
- Visualisasi: screenshot peta dengan heatmap XCH4 dan bounding box
- Data teknis terbatas: persentase anomali vs baseline, confidence score, kualitas data
- Tindakan yang disarankan

**Laporan Summary Mingguan (PDF/Excel)**
Digenerate otomatis setiap Senin. Konten:
- Jumlah alert per site per level per minggu
- Tren XCH4 per site (chart 4 minggu terakhir)
- Data quality summary: hari dengan data valid vs total
- Perbandingan antar site

**Laporan Emisi Bulanan (Excel)**
Untuk keperluan compliance. Konten:
- Time series XCH4 per site sepanjang bulan
- Anomali yang terdeteksi dengan timestamp dan durasi
- Coverage gaps (hari tanpa data valid)
- Format siap pakai untuk input ke laporan inventori emisi

> **[ASUMSI - PERLU DIKONFIRMASI]:** Format laporan di atas adalah rekomendasi awal. Format spesifik yang dipersyaratkan SKK Migas untuk pelaporan emisi GHG harus dikonfirmasi langsung dengan klien dan/atau merujuk pada Permen ESDM yang berlaku.

---

## 15. Tech Stack

### 15.1 Backend (Data Pipeline & API)

| Komponen | Teknologi | Alasan |
|---|---|---|
| **API Framework** | FastAPI (Python) | Konsisten dengan scraper-engine CRI, native async |
| **Task Queue** | Celery + Redis | Scheduled ingestion, async processing |
| **Geospatial processing** | `xarray`, `rasterio`, `GDAL`, `shapely`, `geopandas` | Standard stack untuk satellite data |
| **Satellite data access** | `sentinelsat` (TROPOMI), `boto3` (Himawari S3) | |
| **Weather processing** | `pysteps`, `opencv-python` | Optical flow dan nowcasting |
| **Database** | PostgreSQL 16 + PostGIS | Geospatial queries, konsisten dengan stack CRI |
| **ORM** | SQLAlchemy atau Prisma (via Python client) | |
| **Object Storage** | MinIO (local) → S3 compatible | Simpan raw satellite files |
| **Cache** | Redis | Queue + caching baseline stats |

### 15.2 Frontend

| Komponen | Teknologi | Alasan |
|---|---|---|
| **Framework** | Next.js 14 | Konsisten dengan stack CRI |
| **Peta** | MapLibre GL | Open source, performant, geospatial layers |
| **Charts** | Recharts atau Chart.js | |
| **Realtime** | WebSocket (via Next.js API routes) | Push alert ke dashboard |
| **UI Components** | Tailwind CSS | |

### 15.3 Infrastructure (MVP/Local)

| Komponen | Setup |
|---|---|
| **Development** | Local laptop / local server |
| **Database** | PostgreSQL di Docker |
| **Queue** | Redis di Docker |
| **Storage** | MinIO di Docker |
| **Scheduler** | Celery Beat |
| **Deployment** | Docker Compose |

---

## 16. MVP Scope

### Yang Ada di MVP (Demo-ready)

**Data & Pipeline:**
- [x] Ingesti otomatis TROPOMI data untuk 1–3 AOI Indonesia (koordinat kilang Pertamina)
- [x] Ingesti otomatis Himawari-9 Band 13 dari AWS S3
- [x] Pre-processing TROPOMI: quality filter, AOI crop, ekstrak XCH4
- [x] Pre-processing Himawari: proyeksi conversion, system convective detection

**Deteksi:**
- [x] Statistical baseline CH4 (rolling 60 hari)
- [x] Anomali detection dengan threshold konfigurabel
- [x] Optical flow weather tracking
- [x] 6/12/24 jam proyeksi lintasan cuaca
- [x] Intersection analysis dengan koordinat site

**Dashboard:**
- [x] Peta overview dengan status per site
- [x] Heatmap XCH4 overlay
- [x] Proyeksi lintasan cuaca overlay
- [x] Alert feed realtime (in-app)
- [x] Halaman site detail dengan tren chart
- [x] Admin panel: konfigurasi AOI dan threshold

**Reporting:**
- [x] Export alert list ke CSV
- [ ] Auto-generated PDF report (nice to have, bukan blocker MVP)

### Target Timeline MVP

```
Bulan 1 — Spike & Foundation
├── Akses dan eksplorasi data TROPOMI di Google Earth Engine (1 minggu)
├── Setup pipeline ingestion TROPOMI + pre-processing (2 minggu)
└── Setup pipeline ingestion Himawari-9 (1 minggu)

Bulan 2 — Core Detection
├── Statistical baseline CH4 + anomaly detection (2 minggu)
├── Optical flow + weather projection (2 minggu)
└── Database schema + API endpoints (paralel)

Bulan 3 — Dashboard & Demo
├── Dashboard frontend: peta + heatmap + alert feed (2 minggu)
├── Site detail page + trend chart (1 minggu)
└── Demo preparation + bug fixes (1 minggu)
```

---

## 17. Out of Scope (MVP)

- ❌ WhatsApp / email alert
- ❌ Mobile app (native iOS/Android)
- ❌ Machine learning / Isolation Forest / CNN plume detection
- ❌ Integrasi dengan sistem HSSE existing klien
- ❌ Multi-user authentication dengan role management kompleks
- ❌ Data komersial (GHGSat, Tanager-1 via API berbayar)
- ❌ Estimasi laju emisi (kg CH4/jam)
- ❌ Auto-generated PDF report
- ❌ API publik untuk third-party integration
- ❌ On-premise deployment di infrastruktur klien
- ❌ Training data historical untuk validasi (belum ada dari klien)

---

## 18. Open Questions untuk Klien

Pertanyaan-pertanyaan ini **harus dijawab sebelum development production** dimulai. Gunakan sebagai agenda discovery session.

### Kritis (Blocker)

| # | Pertanyaan | Implikasi |
|---|---|---|
| OQ-01 | "EWS" yang dimaksud — strategic monitoring tren, atau tactical alarm insiden akut? | Menentukan apakah arsitektur satelit ini sesuai atau perlu dikombinasikan dengan sensor fisik |
| OQ-02 | Berapa jumlah dan koordinat tepat site yang akan dipantau di fase pertama? | Menentukan scope AOI dan validasi coverage TROPOMI |
| OQ-03 | Data harus disimpan on-premise di server Pertamina atau boleh di cloud/CRI server? | Menentukan deployment architecture sepenuhnya |
| OQ-04 | Apakah ada kejadian historis (kebocoran, insiden) yang koordinat dan tanggalnya diketahui? | Krusial untuk validasi akurasi sistem |

### Penting (Non-blocker tapi perlu cepat dijawab)

| # | Pertanyaan | Implikasi |
|---|---|---|
| OQ-05 | Siapa end user operasional sistem ini? Tim HSSE, management, atau keduanya? | Menentukan UI/UX dan fitur prioritas |
| OQ-06 | Ada sistem HSSE atau GIS existing yang perlu diintegrasikan? | Scope integrasi |
| OQ-07 | Format laporan apa yang dipersyaratkan untuk compliance SKK Migas? | Format reporting |
| OQ-08 | Apakah ada Pertamina site offshore yang perlu dipantau? | Cloud cover offshore lebih ekstrem, perlu treatment berbeda |
| OQ-09 | Siapa yang akan jadi technical point of contact dari sisi klien? | Untuk akses data historis dan koordinat |
| OQ-10 | Apakah vendor data satelit komersial (GHGSat) bisa dipertimbangkan jika diperlukan? | Budget planning |

---

## 19. Roadmap & Timeline

```
FASE 0 — Technical Spike (2 minggu, sekarang)
├── Tujuan: validasi data access dan metodologi sebelum full development
├── Deliverable:
│   ├── Notebook eksplorasi data TROPOMI untuk area Indonesia (Cilacap)
│   ├── Plot XCH4 time series 90 hari dengan statistik dasar
│   ├── Proof of concept optical flow pada 2 frame Himawari-9
│   └── Assessment: berapa % hari ada data valid untuk area target
└── Output → Update PRD berdasarkan temuan nyata, bukan asumsi

FASE 1 — MVP Development (3 bulan)
├── Tujuan: system fungsional di 1–3 site untuk demo ke klien
├── Deliverable: dashboard + pipeline + detection + in-app alert
└── Output → Demo live + proposal untuk production phase

FASE 2 — Production Hardening (2 bulan, setelah klien onboard)
├── Multi-site expansion
├── Automated reporting (PDF)
├── WhatsApp / email alert
└── On-premise deployment di server klien

FASE 3 — Enhancement (ongoing)
├── ML-based anomaly detection
├── Integrasi data komersial jika diperlukan
└── Integrasi dengan sistem HSSE existing klien
```

---

## 20. Risiko & Mitigasi

| ID | Risiko | Probabilitas | Dampak | Mitigasi |
|---|---|---|---|---|
| R-01 | Cloud cover Indonesia tinggi → sering no valid data untuk site tertentu | Tinggi | Tinggi | Komunikasikan ke klien sejak awal; tampilkan data coverage statistics; akumulasi multi-pass |
| R-02 | Klien expect sistem bisa detect insiden akut (bukan strategic) → mismatch ekspektasi | Sedang | Tinggi | Klarifikasi di discovery session sebelum development dimulai |
| R-03 | TROPOMI server ESA tidak stabil atau rate limit | Rendah | Sedang | Implement retry logic; cache data yang sudah diunduh; monitor daily availability |
| R-04 | False positive rate terlalu tinggi di area sekitar rawa/pertanian → tim lapangan tidak percaya sistem | Sedang | Tinggi | Tuning threshold per site; tambahkan confidence score; validasi dengan data historis |
| R-05 | Pertamina meminta on-premise deployment sebelum MVP selesai | Sedang | Sedang | Scope perjanjian: MVP di local CRI server, on-premise di fase produksi |
| R-06 | Data TROPOMI delay > 6 jam akibat perubahan ESA pipeline | Rendah | Rendah | Monitor dan update scheduler jika needed; komunikasikan delay ke klien |
| R-07 | Optical flow tidak akurat untuk siklon tropis yang berbelok mendadak | Tinggi | Sedang | Tambahkan confidence score rendah untuk proyeksi jangka panjang; integrasikan NWP sebagai validasi di fase 2 |
| R-08 | Tanager-1 tidak cover Indonesia secara rutin | Sedang | Rendah | Tidak rely pada Tanager-1 untuk MVP; gunakan hanya sebagai referensi manual |

---

*Dokumen ini adalah living document. Update diperlukan setelah:*
- *Discovery session dengan klien*
- *Selesainya Technical Spike (Fase 0)*
- *Setiap perubahan scope yang disepakati*

---

**PT Cliste Rekayasa Indonesia — Confidential**