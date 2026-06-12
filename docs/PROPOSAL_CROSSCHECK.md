# Cross-check: Proposal vs Mockup Implementation

Dokumen ini membandingkan klaim/spesifikasi di `Proposal_EWS_HSSE_Satelit_CRI claude.docx`
(proposal teknis untuk Pertamina, ruang lingkup ±5,5 bulan: Fase 0–2) dengan apa yang
**sudah benar-benar dibangun** di mockup 3-hari ini. Tujuannya supaya kalau proposal ini
dipakai sebagai acuan demo, tahu persis bagian mana yang representasinya akurat dan
bagian mana yang masih "gap" / perlu disclaimer ke audiens.

Catatan umum: proposal ini menjual **proyek 5,5 bulan** (Fase 0 Discovery 2 minggu →
Fase 1 MVP 3 bulan → Fase 2 Production Hardening 2 bulan). Mockup ini secara kasar
adalah **potongan kecil dari Fase 0 + sebagian Fase 1** — jadi banyak item di
"Fase 1/2" pada proposal memang **belum** dan memang tidak diharapkan ada di mockup.
Yang penting ditandai adalah klaim yang **bisa disalahartikan sebagai "sudah jadi"**
kalau proposal ini ditunjukkan bersamaan dengan demo mockup.

---

## ✅ Bagian yang SUDAH align

| Proposal | Status di mockup |
|---|---|
| §IV.4 — Sentinel-5P sebagai sumber primer CH4, gratis, harian sejak 2018 | ✅ **Sekarang real** — `COPERNICUS/S5P/OFFL/L3_CH4` via Earth Engine aktif sejak 2026-06-11 (lihat `DATA_SOURCES.md`) |
| §IV.2.3 — Tabel level CRITICAL ≥40%, WARNING 20–40%, NORMAL <20%, NO DATA (cloud cover/gagal unduh) | ✅ Sama persis di `detect_ch4.py` (`anomaly_fraction` thresholds, `valid_fraction < 0.3` → NO_DATA) |
| §IV.2.2 — resolusi piksel ~7,5 x 5,5 km | ✅ Mockup pakai `scale=7000` (7 km) di `sampleRegions` — pendekatan wajar |
| §IV.3.1/IV.3.2 — Band 13 IR, threshold TBB < 235K, optical flow, proyeksi 6/12/24 jam, alert CRITICAL ≤50km / WARNING 50–100km | ✅ Algoritma di `track_weather.py` implementasi persis sesuai deskripsi (Farneback optical flow, 3 horizon proyeksi, threshold jarak sama) — **tapi lihat catatan input data di bawah** |
| §V.2.3 — Export alert log CSV | ✅ Endpoint `/alerts/export` + tombol "Export CSV" di frontend |
| §V.2.4 — Admin panel AOI/threshold/pipeline status | ✅ Ada halaman `/admin` dengan trigger pipeline + konfigurasi |
| §V.1 — Nilai XCH4 ditampilkan sebagai % vs baseline, bukan angka ppb mentah | ✅ Sesuai pendekatan dashboard (status warna + anomaly_fraction) |

---

## ⚠️ Bagian yang TIDAK align / perlu disclaimer

### 1. §IV.2.3 & Deliverable #3 (baris ~202) — "statistical baseline rolling **60 hari**, ... `qa_value ≥ 0,5`"
**Gap:** Setelah uji dengan data real, ditemukan:
- Produk `COPERNICUS/S5P/OFFL/L3_CH4` **tidak punya field `qa_value`** sama sekali (itu field L2/swath, bukan L3 gridded). Klaim filter "qa_value ≥ 0,5" di proposal **tidak applicable** ke produk L3 yang dipakai — semua sampel yang lolos di-treat `qa_value=1.0`.
- Window baseline **60 hari tidak cukup** — coverage real per piksel AOI 7km hanya ~5–15 sampel valid dalam 270 hari. Mockup mengganti kriteria jadi `MIN_SAMPLES_PER_PIXEL=5` dengan window **270 hari** (`detect_ch4.py`).

→ **Rekomendasi**: update bagian metodologi proposal (§IV.2.3 & deliverable #3) agar tidak menjanjikan "60 hari rolling + qa_value≥0,5" sebagai metodologi final — ini adalah temuan teknis dari technical spike yang seharusnya jadi salah satu output Fase 0 ("Assessment kualitas data... cloud cover analysis", §IV.6 Fase 0).

### 2. §IV.3 / Deliverable #2 & #4 — Himawari-9 weather tracking
**Gap:** Engine optical flow (`track_weather.py`) sudah berfungsi penuh dan algoritmanya sesuai proposal — **tapi inputnya masih grid TBB sintetis** (`_synthetic_tbb_frame` di `ingest_himawari.py`). Yang real baru **listing file Band 13 di S3** (`list_latest_band13_keys()` berhasil mengakses `s3://noaa-himawari9`), belum decoding HSD → grid TBB (butuh `satpy`, dan kode akan `raise NotImplementedError` kalau `USE_SYNTHETIC_HIMAWARI=false`).

→ **Rekomendasi**: kalau proposal/demo menyebut "EWS Cuaca Ekstrem berbasis citra Himawari-9" sebagai working end-to-end, perlu jelas ke audiens bahwa **pipeline & algoritma sudah siap**, tapi **input citra real belum di-decode** — ini explicitly di luar scope mockup 3 hari (lihat `DATA_SOURCES.md` §3.3).

### 3. §IV.5 Arsitektur Sistem (tabel layer 1–5)
| Klaim proposal | Realita mockup |
|---|---|
| Layer 1: **Celery Beat** scheduler (ingest tiap jam/30 menit) | ❌ Tidak ada scheduler — semua trigger manual via tombol di `/admin` atau CLI |
| Layer 2: `rasterio, GDAL, geopandas` untuk preprocessing | ❌ Tidak dipakai — CH4 preprocessing dilakukan server-side oleh Earth Engine (`sampleRegions`); Himawari preprocessing (decoding HSD) belum ada sama sekali |
| Layer 4: **Redis** | ❌ Tidak digunakan |
| Layer 5: **WebSocket** realtime | ❌ Diganti polling HTTP (~10–15 detik) |

→ Ini semua sudah tercatat sebagai simplifikasi yang disengaja (lihat plan "Penyederhanaan vs PRD asli"), tapi **proposal versi ini belum mencerminkan simplifikasi tsb** — kalau dikirim ke klien sebagai gambaran arsitektur final MVP, perlu di-footnote atau diupdate supaya tidak menjanjikan Celery/Redis/WebSocket sebagai arsitektur Fase 1 jika rencana sebenarnya beda.

### 4. §III.1 Deliverable #7 & §V.2.3 — "Export ... summary mingguan/bulanan otomatis (PDF)"
**Gap:** Mockup hanya punya **CSV export alert log**. Tidak ada generator PDF, tidak ada summary mingguan/bulanan otomatis.

→ Sesuai plan ("PDF report → skip"), ini memang out-of-scope mockup — tapi proposal mencantumkannya sebagai deliverable Fase 1–2, jadi pastikan tidak terkesan sudah ada di demo.

### 5. §V.1 / Tim Proyek — "berbagai tingkatan pengguna" & multi-role
**Gap:** Mockup **tidak ada autentikasi/role** sama sekali — semua halaman publik termasuk `/admin`. Proposal (§V.1) menyiratkan ada user-level differentiation ("dapat diakses oleh berbagai tingkatan pengguna dalam organisasi HSSE").

→ Tidak ada masalah konsep, tapi pastikan demo tidak menunjukkan `/admin` seolah itu sudah role-gated.

### 6. §IV.6 Fase 1 — "1–3 site kilang Pertamina" dengan pipeline penuh
**Gap:** Dari 3 site (Cilacap, Balongan, Balikpapan):
- Cilacap & Balongan: baseline real terbentuk (9 & 8 piksel), alert NORMAL berdasarkan data real.
- **Balikpapan**: hanya 1 sampel valid dalam 270 hari (kemungkinan tutupan awan tropis Kalimantan persisten) → masih `data_accumulation`/NO_DATA.

→ Kalau demo menampilkan ke-3 site sebagai "fully operational", Balikpapan perlu dijelaskan sebagai keterbatasan data real (bukan bug), konsisten dengan catatan di `DATA_SOURCES.md` §1.1.

### 7. Skala waktu keseluruhan
Proposal menjual proses **Fase 0 (2 minggu) → Fase 1 (3 bulan) → Fase 2 (2 bulan)**. Mockup 3-hari ini secara fungsional adalah **demo/proof-of-concept** yang melampaui cakupan Fase 0 (sudah ada dashboard, alert engine, baseline dari data real) tapi jauh di bawah cakupan Fase 1 penuh (no scheduler, 1 dari 3 use-case input masih sintetis, no auth, no PDF). Tidak masalah selama posisi mockup ini dikomunikasikan sebagai **"proof of concept hasil technical spike"**, bukan "MVP Fase 1 yang sudah selesai".

---

## Ringkasan untuk audiens demo

Kalimat yang aman dipakai saat presentasi:
> "Apa yang Anda lihat hari ini adalah **proof-of-concept hasil technical spike** — pipeline CH4 sudah berjalan dengan data satelit real (Sentinel-5P via Earth Engine) untuk 2 dari 3 site, algoritma deteksi anomali & weather tracking sudah berfungsi end-to-end, dan dashboard sudah interaktif. Komponen seperti scheduler otomatis, decoding citra Himawari real-time, multi-role access, dan automated PDF report adalah bagian dari **Fase 1 MVP (3 bulan)** yang diusulkan, belum bagian dari proof-of-concept ini."
