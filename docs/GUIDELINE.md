# Guideline Menjalankan Project (EWS HSSE Satelit Mockup)

Project ini terdiri dari 3 bagian:
- **Database**: PostgreSQL + PostGIS, dijalankan via Docker Compose
- **Backend**: FastAPI (Python) di `backend/`
- **Frontend**: Next.js di `frontend/`

---

## 1. Prasyarat

- Docker & Docker Compose
- Python 3.11+ (virtualenv sudah ada di `backend/venv`)
- Node.js 20+ & npm

---

## 2. Setup Environment Variables

Copy `.env.example` menjadi `.env` di root project, lalu sesuaikan jika perlu:

```bash
cp .env.example .env
```

Untuk development lokal dengan docker-compose, nilai default `.env.example` sudah cocok (DB di `localhost:55432`).

---

## 3. Menjalankan Database (PostgreSQL + PostGIS)

```bash
docker compose up -d
```

Ini akan menjalankan PostGIS di port `55432` (mapped ke `5432` dalam container), dengan kredensial:
- user: `ews`
- password: `ews_dev_password`
- db: `ews_mockup`

Cek statusnya:
```bash
docker compose ps
```

---

## 4. Menjalankan Backend (FastAPI)

```bash
cd backend
source venv/bin/activate          # aktifkan virtualenv yang sudah ada
pip install -r requirements.txt   # jika ada dependency baru
```

### 4.1 Migrasi Database (Alembic)

```bash
alembic upgrade head
```

### 4.2 Seed Data Awal (3 AOI demo: Cilacap, Balikpapan, Balongan)

```bash
python -m app.seed
```

### 4.3 Jalankan Server API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API akan tersedia di `http://localhost:8000`, cek health check di `http://localhost:8000/health`.
Dokumentasi interaktif (Swagger) tersedia di `http://localhost:8000/docs`.

---

## 5. Menjalankan Frontend (Next.js)

```bash
cd frontend
npm install   # jika belum
npm run dev
```

Frontend akan tersedia di `http://localhost:3000`, dan akan memanggil backend via `NEXT_PUBLIC_API_BASE_URL` (default `http://localhost:8000`, lihat `.env.example`).

---

## 6. Menjalankan Pipeline Deteksi (CH4 / Cuaca)

Pipeline bisa dipicu via API (lihat `backend/app/api/pipeline.py`):

- `POST /pipeline/run/ch4` — ingest data TROPOMI (sintetis by default), bangun baseline, deteksi anomali CH4
- `POST /pipeline/run/weather` — tracking sistem cuaca konvektif via Himawari (sintetis by default)
- `GET /pipeline/runs` — riwayat eksekusi pipeline

Secara default, `USE_SYNTHETIC_TROPOMI=True` dan `USE_SYNTHETIC_HIMAWARI=True` di `app/config.py`, sehingga pipeline bisa berjalan tanpa kredensial Copernicus/Earth Engine untuk keperluan demo.

---

## 7. Urutan Lengkap dari Nol (Quick Start)

```bash
# 1. Setup env
cp .env.example .env

# 2. Jalankan database
docker compose up -d

# 3. Setup backend
cd backend
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8000 &

# 4. Setup frontend (di terminal terpisah)
cd ../frontend
npm install
npm run dev
```

Akses dashboard di `http://localhost:3000`, API di `http://localhost:8000`.

---

## 8. Menghentikan Service

```bash
# Hentikan frontend/backend dengan Ctrl+C (atau kill proses uvicorn jika di-background)
docker compose down   # hentikan database (gunakan -v untuk hapus volume data)
```
