# Guideline Cross-Check Sumber Data

Dokumen ini menjelaskan **dari mana data yang masuk ke sistem berasal**, **apakah sumber itu valid/asli**, dan **cara verifikasi** untuk tiap jenis data. Tujuannya supaya sebelum demo/presentasi, kamu tahu persis bagian mana yang pakai data nyata dan bagian mana yang masih simulasi.

---

## 1. Ringkasan Status Saat Ini (PENTING)

| Data | Sumber yang dituju | Status saat ini | Flag config |
|---|---|---|---|
| CH4 (XCH4) | Sentinel-5P TROPOMI via Google Earth Engine (`COPERNICUS/S5P/OFFL/L3_CH4`) | **REAL** — diaktifkan 2026-06-11, project GEE `gen-lang-client-0297220641` | `USE_SYNTHETIC_TROPOMI=false` |
| Cuaca/awan konvektif | Himawari-9 Band 13 via AWS Open Data (`s3://noaa-himawari9`) | **SINTETIS** (listing S3 asli dicek, tapi grid TBB digenerate) | `USE_SYNTHETIC_HIMAWARI=true` (default) |

Cek cepat status aktif:
```bash
cd backend
python -c "from app.config import settings; print('TROPOMI synthetic:', settings.use_synthetic_tropomi); print('Himawari synthetic:', settings.use_synthetic_himawari)"
```

### 1.1 Hasil cross-check data CH4 real (2026-06-11)

Setelah GEE diaktifkan, ingest 270 hari data real dijalankan untuk 3 site. Temuan:

| Site | Observasi tertarik | Hari distinct dengan data | Baseline | Alert terkini |
|---|---|---|---|---|
| Cilacap | 87 (9 piksel, 5-13 sampel/piksel) | 16 | OK (9 piksel) | NORMAL |
| Balongan | ~75 (8 piksel) | 15 | OK (8 piksel) | NORMAL |
| Balikpapan | 1 | 1 | data_accumulation | NO_DATA |

**Sanity check nilai**: contoh XCH4 real di Cilacap = 1796-1922 ppb — dalam rentang plausible (NOAA GML referensi ~1900-1950 ppb global, variasi piksel-individual karena noise retrieval bisa lebih lebar).

**Catatan penting — perubahan dari asumsi awal:**
- Produk `COPERNICUS/S5P/OFFL/L3_CH4` **tidak punya band `qa_value`** (itu field level-2/swath). L3 sudah merupakan produk gridded yang ter-filter kualitasnya oleh ESA, jadi setiap sampel yang berhasil diambil diperlakukan `qa_value=1.0`.
- Cakupan real per piksel AOI (~7km) jauh lebih jarang dari asumsi sintetis: rata-rata **5-15 sampel valid per piksel dalam 270 hari** (bukan ~daily). Karena itu kriteria baseline diubah dari "≥30 hari distinct site-wide" menjadi **"≥5 sampel per piksel"** (`MIN_SAMPLES_PER_PIXEL` di `detect_ch4.py`), dan window default baseline diperbesar dari 60 → **270 hari** (`DEFAULT_WINDOW_DAYS`).
- **Balikpapan (Kalimantan)** hampir tidak punya data valid sama sekali (1 sampel dalam 270 hari) — kemungkinan besar karena tutupan awan tropis yang sangat tinggi di area tersebut sepanjang tahun. Site ini akan tetap **NO_DATA / data_accumulation** dengan data real kecuali AOI diperbesar atau window diperpanjang lebih jauh lagi (>1 tahun).
- Karena baseline dibangun dari data real, alert CH4 saat ini menunjukkan **NORMAL di semua site** (tidak ada anomali buatan). Untuk demo skenario CRITICAL, gunakan `USE_SYNTHETIC_TROPOMI=true` (mode sintetis tetap tersedia dan menyuntikkan anomali demo), atau jelaskan ke audiens bahwa kondisi NORMAL di sini adalah hasil pengamatan real terkini.

---

## 2. Sumber Data CH4: TROPOMI / Sentinel-5P

### 2.1 Sumber resmi yang dirujuk
- **Dataset**: Sentinel-5P TROPOMI Level-3 CH4 (`COPERNICUS/S5P/OFFL/L3_CH4`)
- **Provider**: Copernicus (ESA) via Google Earth Engine catalog
- **Field yang dipakai**: `CH4_column_volume_mixing_ratio_dry_air` (XCH4, satuan ppb), `qa_value` (0-1)
- **Implementasi**: `backend/app/pipeline/ingest_tropomi.py` fungsi `_gee_observations()`

### 2.2 Apakah sumber ini valid?
Ya — `COPERNICUS/S5P/OFFL/L3_CH4` adalah collection resmi di Earth Engine Data Catalog (bisa dicek di https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S5P_OFFL_L3_CH4). Ini adalah produk turunan resmi ESA yang di-mirror Google, **bukan data pihak ketiga yang tidak jelas asalnya**.

### 2.3 Syarat untuk mengaktifkan data asli
1. Install `earthengine-api` (sudah ada di `requirements.txt`)
2. Punya akun Google Earth Engine (gratis, register di https://earthengine.google.com/) + Cloud Project ID
3. Autentikasi:
   ```bash
   earthengine authenticate
   ```
   atau set service account JSON via `GEE_SERVICE_ACCOUNT_JSON` + `GEE_PROJECT_ID` di `.env`
4. Set `USE_SYNTHETIC_TROPOMI=false` di `.env`

### 2.4 Cara cross-check validitas data setelah diaktifkan
1. **Sanity range check** — XCH4 atmosfer global saat ini ~1900-1950 ppb (naik ~10-12 ppb/tahun). Bandingkan dengan data NOAA Global Monitoring Lab: https://gml.noaa.gov/ccgg/trends_ch4/ — kalau hasil ingest jauh di luar 1850-2050 ppb, ada yang salah (unit/scale).
2. **qa_value** — hanya pakai piksel dengan `qa_value >= 0.5` (sudah difilter di `detect_ch4.build_baseline`). Field ini standar dari produk S5P, menandakan kualitas retrieval (cloud, albedo, dst).
3. **Cek `source_file`** — kolom ini di tabel `ch4_observations` akan berisi `gee:COPERNICUS/S5P/OFFL/L3_CH4` untuk data asli vs `synthetic` untuk data simulasi:
   ```sql
   SELECT source_file, COUNT(*) FROM ch4_observations GROUP BY source_file;
   ```
4. **Cek tanggal observasi** — TROPOMI overpass Indonesia ~1x/hari (siang lokal). Pastikan `observed_at` punya gap harian yang masuk akal, dan ada hari-hari kosong (cloud cover) — ini normal.
5. **Cross-check manual via Earth Engine Code Editor** (https://code.earthengine.google.com/) — jalankan query yang sama untuk 1 titik koordinat & tanggal, bandingkan nilainya dengan yang tersimpan di DB.

### 2.5 Alternatif sumber (kalau GEE bermasalah)
- **Copernicus Data Space Ecosystem (CDSE)**: https://dataspace.copernicus.eu/ — register gratis, download NetCDF L2 CH4 langsung (`sentinelsat`/`openeo` API). Lebih "raw" tapi butuh preprocessing manual (cropping AOI, regridding).

---

## 3. Sumber Data Cuaca: Himawari-9

### 3.1 Sumber resmi yang dirujuk
- **Dataset**: Himawari-9 AHI Level-1B Full Disk (FLDK), Band 13 (IR, 10.4 µm — brightness temperature/TBB)
- **Provider**: JMA (Japan Meteorological Agency), di-mirror sebagai **AWS Open Data** (`s3://noaa-himawari9/AHI-L1b-FLDK/`)
- **Implementasi**: `backend/app/pipeline/ingest_himawari.py`

### 3.2 Apakah sumber ini valid?
Ya — bucket `noaa-himawari9` adalah bagian dari NOAA Open Data Dissemination program (bisa dicek di https://registry.opendata.aws/noaa-himawari/), publik dan tidak butuh auth (`UNSIGNED` signature). **Ini sumber resmi**, bukan reupload pihak ketiga.

### 3.3 Status implementasi saat ini
- `list_latest_band13_keys()` **sudah benar-benar mengakses S3 asli** dan men-list file Band 13 terbaru — bagian ini sudah valid/real.
- Tapi file HSD (binary format proprietary JMA) **belum di-decode** menjadi grid TBB — butuh library `satpy`. Jadi grid TBB yang dipakai untuk optical flow saat ini tetap **sintetis** (`_synthetic_tbb_frame`), meskipun listing file aslinya sudah dicek.

### 3.4 Cara cross-check
1. **Cek listing S3 asli berfungsi**:
   ```bash
   cd backend && source venv/bin/activate
   python -c "from app.pipeline.ingest_himawari import list_latest_band13_keys; print(list_latest_band13_keys())"
   ```
   Harus mengembalikan daftar key seperti `AHI-L1b-FLDK/2026/06/11/0300/HS_H09_20260611_0300_B13_FLDK_R20_S0110.DAT.bz2` dengan `last_modified` mendekati waktu sekarang (Himawari update tiap 10 menit).
2. **Cek `source` di tabel `weather_systems`**:
   ```sql
   SELECT source, observed_at FROM weather_systems ORDER BY created_at DESC LIMIT 5;
   ```
   `source = "synthetic"` berarti data posisi sistem cuaca masih simulasi.
3. **Untuk mengaktifkan decoding asli**: perlu implementasi tambahan dengan `satpy` (baca `.DAT.bz2` → scene → resample ke grid lat/lon → ekstrak band 13 sebagai TBB dalam Kelvin), lalu set `USE_SYNTHETIC_HIMAWARI=false`. Ini **belum dikerjakan** (di luar scope mockup 3 hari).
4. **Cross-check visual** (kalau decoding sudah ada): bandingkan posisi sistem konvektif (TBB < 235K) dengan citra Himawari real-time publik, mis. https://www.jma.go.jp/bosai/map.html#contents=himawari atau https://zoom.earth/.

---

## 4. Checklist Praktis Sebelum Demo

1. Jalankan pipeline dan cek `pipeline_runs.log_summary` untuk tahu sumber apa yang dipakai:
   ```sql
   SELECT type, status, log_summary, started_at FROM pipeline_runs ORDER BY started_at DESC LIMIT 5;
   ```
2. Cek `source_file` (CH4) dan `source` (weather) untuk memastikan label data jelas — **semua data sintetis sebaiknya disebutkan eksplisit ke audiens** sebagai "simulasi statistik untuk demo pipeline", bukan "hasil pengamatan satelit real-time".
3. Untuk klaim "pipeline bisa jalan dengan data satelit asli":
   - CH4: cukup aktifkan `USE_SYNTHETIC_TROPOMI=false` + setup GEE auth (relatif cepat, ~30 menit).
   - Cuaca: listing S3 sudah real, tapi decoding TBB butuh kerja tambahan (`satpy`) — sampaikan sebagai "data source terverifikasi, decoding pipeline tahap berikutnya".

---

## 5. Ringkasan Validitas Sumber

| Aspek | Valid sebagai sumber? | Sudah dipakai nyata? |
|---|---|---|
| `COPERNICUS/S5P/OFFL/L3_CH4` (Earth Engine) | ✅ Ya, dataset resmi ESA/Copernicus | ✅ Aktif sejak 2026-06-11 |
| `s3://noaa-himawari9/AHI-L1b-FLDK` (AWS Open Data) | ✅ Ya, mirror resmi JMA via NOAA | ⚠️ Listing file ✅, decoding TBB ❌ |
