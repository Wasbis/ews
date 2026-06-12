# Rangkuman Project: EWS HSSE Berbasis Satelit (untuk Tim)

> Dokumen ini ditulis dengan bahasa sederhana supaya mudah disampaikan ke tim/klien. Untuk detail teknis lengkap, lihat `prd_ews.md` (requirement) dan `DATA_SOURCES.md` (validasi sumber data).

---

## 1. Apa yang sedang dibangun?

Sebuah **dashboard early warning system (EWS)** untuk fasilitas migas (kilang Pertamina) yang memantau dua jenis risiko **dari citra satelit**, tanpa perlu pasang sensor fisik tambahan di lapangan:

1. **Kebocoran gas metana (CH4)** — dipantau dari konsentrasi gas di atmosfer di atas kilang.
2. **Cuaca ekstrem (badai/awan konvektif)** — dipantau pergerakannya dan diproyeksikan apakah akan mengarah ke kilang.

**3 site demo yang dipakai:**

- Kilang Cilacap (RU IV)
- Kilang Balikpapan (RU V)
- Kilang Balongan (RU VI)

**Posisi sistem ini**: bukan pengganti sensor gas/alarm darurat. Ini adalah **lapisan monitoring strategis tambahan** — untuk melihat tren & anomali area luas, lalu jadi dasar prioritas inspeksi lapangan. Delay deteksinya 3-6 jam (sesuai jadwal lewat satelit), bukan real-time detik/menit.

---

## 2. Arsitektur singkat

| Bagian   | Teknologi                     | Fungsi                                                              |
| -------- | ----------------------------- | ------------------------------------------------------------------- |
| Database | PostgreSQL + PostGIS (Docker) | Simpan data observasi, baseline, alert (termasuk data spasial/peta) |
| Backend  | FastAPI (Python)              | API + pipeline pengambilan & analisis data satelit                  |
| Frontend | Next.js                       | Dashboard web untuk melihat peta, alert, dan tren                   |

Alur kerja: **Satelit → Pipeline ingest data → Analisis/deteksi anomali → Simpan ke DB → Tampil di dashboard + alert**

---

## 3. Sumber Data Satelit & Validasinya

Ini bagian penting untuk disampaikan ke klien — **mana yang data asli, mana yang masih simulasi**.

### 3.1 Data CH4 (gas metana) — Sentinel-5P TROPOMI

- **Sumber**: produk resmi `COPERNICUS/S5P/OFFL/L3_CH4` dari ESA (badan antariksa Eropa), diakses lewat Google Earth Engine.
- **Status**: ✅ **DATA ASLI**, sudah aktif sejak 11 Juni 2026.
- **Cara validasi yang sudah dilakukan**:
  - Cek dataset ini memang ada di katalog resmi Earth Engine (bisa diverifikasi di link publik Google).
  - **Sanity check angka**: nilai XCH4 yang masuk ke sistem berkisar 1796-1922 ppb. Ini masuk akal dibanding data referensi global NOAA (~1900-1950 ppb), jadi tidak ada kesalahan satuan/skala.
  - Kolom `source_file` di database menandai data asli dengan label `gee:COPERNICUS/S5P/OFFL/L3_CH4` (vs `synthetic` untuk data simulasi) — jadi gampang dibedakan.
- **Catatan jujur soal keterbatasan**:
  - Cakupan satelit per titik (~7 km) ternyata cukup jarang: dalam 270 hari, satu titik biasanya cuma dapat 5-15 data valid (bukan tiap hari), karena sering ketutup awan.
  - **Balikpapan** hampir tidak punya data sama sekali (1 sampel dalam 270 hari) — kemungkinan besar karena area itu hampir selalu tertutup awan tropis sepanjang tahun. Statusnya jadi "belum ada data" (NO_DATA), bukan error sistem.
  - Cilacap dan Balongan sudah punya cukup data untuk membentuk "baseline normal", dan saat ini status keduanya **NORMAL** (tidak ada anomali — karena memang berbasis data real terkini, bukan dibuat-buat).

### 3.2 Data Cuaca — Himawari-9 (satelit cuaca Jepang)

- **Sumber**: Himawari-9 milik JMA (Badan Meteorologi Jepang), di-mirror gratis oleh NOAA (Amerika) di AWS.
- **Status**: ⚠️ **SEBAGIAN ASLI, sebagian masih simulasi**.
  - Bagian "ambil daftar file terbaru dari satelit" → **sudah real**, sistem benar-benar mengakses server data publik tersebut.
  - Bagian "baca isi file & ubah jadi peta suhu awan" → **belum dikerjakan** (perlu library tambahan `satpy`), jadi data peta awan yang dipakai untuk analisis **masih simulasi/dummy**.
- **Kenapa ini di-disclose**: supaya saat demo, kalau ditanya "ini data cuaca real-time?", jawabannya jujur: "sumbernya sudah terhubung & terverifikasi, tapi tahap decoding-nya jadi pekerjaan tahap berikutnya."

### Ringkasan status data

| Data             | Sumber                                             | Status                                          |
| ---------------- | -------------------------------------------------- | ----------------------------------------------- |
| CH4 (gas metana) | Sentinel-5P TROPOMI (ESA, via Google Earth Engine) | ✅ Real, aktif                                  |
| Cuaca / awan     | Himawari-9 (JMA via NOAA AWS)                      | ⚠️ Koneksi sumber real, isi data masih simulasi |

---

## 4. Bagaimana cara analisisnya (metodologi)

### 4.1 Deteksi Anomali CH4 — pendekatan statistik

Langkah-langkahnya:

1. **Bangun "baseline normal"** — untuk tiap titik (~7km) di area kilang, hitung nilai median & variasi (std deviation) gas metana dari data historis 270 hari terakhir. Minimal butuh 5 data per titik untuk dianggap valid.
2. **Bandingkan data hari ini vs baseline** — hitung "skor anomali" = seberapa jauh nilai hari ini menyimpang dari biasanya (dalam satuan std deviation).
3. **Hitung berapa persen area yang anomali** — dari semua titik yang datanya valid, berapa persen yang nilainya menyimpang signifikan.
4. **Tentukan level alert** berdasarkan persentase area anomali:
   - **NORMAL**: di bawah 20% area menyimpang
   - **WARNING**: 20-40% area menyimpang → "tingkatkan monitoring"
   - **CRITICAL**: ≥40% area menyimpang → "rekomendasi eskalasi ke tim HSSE"
   - **NO_DATA**: data terlalu sedikit/tertutup awan → status belum bisa dinilai
5. **Skor kepercayaan (confidence)** — dihitung dari seberapa luas area anomali dan seberapa lengkap datanya hari itu (kalau data yang valid <70%, confidence dikurangi).

### 4.2 Deteksi & Proyeksi Cuaca Ekstrem

1. **Identifikasi awan badai** — titik-titik di citra satelit dengan suhu awan sangat dingin (di bawah -38°C / 235K) ditandai sebagai sistem cuaca konvektif (potensi badai).
2. **Lacak pergerakannya** — bandingkan posisi awan ini antara 2 frame citra (selisih 10 menit) menggunakan teknik computer vision (optical flow) untuk mengetahui arah & kecepatan pergerakan.
3. **Proyeksikan ke depan** — perkirakan posisi sistem cuaca ini 6, 12, dan 24 jam ke depan berdasarkan arah pergerakannya.
4. **Bandingkan jarak ke tiap kilang**:
   - Jika jalur proyeksi melewati < 50 km dari kilang → **CRITICAL** ("siapkan protokol darurat")
   - Jika < 100 km → **WARNING** ("tingkatkan kesiagaan")
   - Lebih jauh dari itu → tidak ada alert untuk site tersebut

---

## 5. Apa yang sudah jalan vs yang masih kerja tambahan

| Komponen                                           | Status                                                                  |
| -------------------------------------------------- | ----------------------------------------------------------------------- |
| Database + 3 site demo                             | ✅ Selesai                                                              |
| Pipeline ambil data CH4 dari satelit asli          | ✅ Selesai & aktif                                                      |
| Analisis & alert anomali CH4                       | ✅ Selesai (berbasis data real)                                         |
| Pipeline ambil daftar file cuaca dari satelit asli | ✅ Selesai (listing real)                                               |
| Decoding data cuaca jadi peta suhu awan asli       | ❌ Belum (butuh library tambahan `satpy`), saat ini pakai data simulasi |
| Dashboard web (peta + alert + tren)                | ✅ Ada (Next.js)                                                        |

---

## 6. Cara presentasi yang aman ke klien

- Untuk CH4: **bisa bilang "ini data satelit asli ESA, bukan simulasi"**, dengan bukti angka yang masuk akal dibanding referensi global.
- Untuk cuaca: jelaskan sebagai **"koneksi ke sumber data real sudah terverifikasi & jalan, tahap decoding citra menjadi tahap pengembangan berikutnya"** — jangan klaim sebagai data cuaca real-time.
- Kalau ditanya kenapa Balikpapan belum ada alert/data: jelaskan itu **karena tutupan awan tropis tinggi** (limitasi natural satelit), bukan bug sistem — dan akan membaik kalau area pemantauan diperluas atau periode data diperpanjang.
- Semua data sintetis (kalau dipakai untuk demo skenario "CRITICAL") harus disebut eksplisit sebagai **"simulasi untuk demo pipeline"**.

---

## 7. Cara cek ulang sendiri (kalau ada yang mau verifikasi)

```bash
# Cek apakah mode data real atau simulasi sedang aktif
cd backend && source venv/bin/activate
python -c "from app.config import settings; print('CH4 synthetic:', settings.use_synthetic_tropomi); print('Cuaca synthetic:', settings.use_synthetic_himawari)"
```

```sql
-- Cek sumber data CH4 yang tersimpan (asli vs simulasi)
SELECT source_file, COUNT(*) FROM ch4_observations GROUP BY source_file;

-- Cek riwayat alert
SELECT site_id, type, level, confidence, message, satellite_timestamp FROM alerts ORDER BY satellite_timestamp DESC LIMIT 10;
```

Detail lengkap tiap langkah validasi ada di `DATA_SOURCES.md`.
