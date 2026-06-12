# Deployment Guideline — diyaserver1 (Cloudflare Tunnel)

Konteks: diyaserver1 hanya bisa diakses via Tailscale/LAN, tidak punya IP publik.
Karena itu kita pakai **Cloudflare Tunnel** (`cloudflared`) — tidak perlu port
forwarding di router, dan kamu sudah punya domain dari Rumahweb yang akan
diarahkan ke Cloudflare.

## Arsitektur target

```
Internet ── Cloudflare (DNS + Tunnel) ── cloudflared (di diyaserver1)
                                            ├── app.domain.com   -> localhost:3000  (Next.js frontend)
                                            └── api.domain.com   -> localhost:8000  (FastAPI backend)

Postgres (ews_postgres, port 5433) - TIDAK di-expose ke tunnel, hanya localhost
```

---

## 0. Prasyarat

- Domain aktif di Rumahweb (kamu sudah punya).
- Akun Cloudflare (gratis cukup).
- Akses SSH ke diyaserver1.
- Database `ews_mockup` di container `ews_postgres` (port 5433) sudah jalan ✅ (sudah kita setup sebelumnya).

---

## 1. Pindahkan domain ke Cloudflare

1. Login/daftar di [dash.cloudflare.com](https://dash.cloudflare.com) → **Add a Site** → masukkan domain dari Rumahweb.
2. Cloudflare akan scan DNS record yang ada (kalau ada email/hosting lain, pastikan record itu ikut ter-import — terutama MX kalau pakai email di domain itu).
3. Cloudflare akan kasih 2 nameserver (misal `xxx.ns.cloudflare.com`, `yyy.ns.cloudflare.com`).
4. Login ke **panel Rumahweb** → cari menu **Nameserver / DNS Management** untuk domain tersebut → ganti nameserver ke 2 nameserver Cloudflare di atas.
5. Tunggu propagasi (biasanya 15 menit - beberapa jam). Cek status di dashboard Cloudflare — kalau sudah "Active", lanjut.

> Catatan: setelah pindah ke Cloudflare, manajemen DNS (A/CNAME records) dilakukan dari **dashboard Cloudflare**, bukan Rumahweb lagi.

---

## 2. Install & konfigurasi `cloudflared` di diyaserver1

SSH ke diyaserver1, lalu:

```bash
# Install cloudflared (Debian/Ubuntu)
curl -L --output cloudflared.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i cloudflared.deb

# Login - akan buka link, buka di browser, pilih domain yang barusan ditambahkan
cloudflared tunnel login
```

### Buat tunnel

```bash
cloudflared tunnel create ews-satelit
# Catat Tunnel ID yang muncul, dan file credentials di ~/.cloudflared/<TUNNEL_ID>.json
```

### Buat config file `~/.cloudflared/config.yml`

```yaml
tunnel: <TUNNEL_ID>
credentials-file: /home/diya/.cloudflared/<TUNNEL_ID>.json

ingress:
  - hostname: app.namadomainkamu.com
    service: http://localhost:3000
  - hostname: api.namadomainkamu.com
    service: http://localhost:8000
  - service: http_status:404
```

### Arahkan DNS ke tunnel

```bash
cloudflared tunnel route dns ews-satelit app.namadomainkamu.com
cloudflared tunnel route dns ews-satelit api.namadomainkamu.com
```

Ini otomatis membuat CNAME record di Cloudflare DNS yang menunjuk ke tunnel.

### Jalankan sebagai service (auto-start)

```bash
sudo cloudflared service install
sudo systemctl enable --now cloudflared
sudo systemctl status cloudflared
```

---

## 3. Deploy backend (FastAPI)

Repo sudah ada di server (kamu sudah punya `~/db/satelit-db` untuk DB; tambahkan
clone project di lokasi lain, misal `~/apps/satelit_mockup`).

```bash
cd ~/apps/satelit_mockup/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### `.env` production (di root project, `~/apps/satelit_mockup/.env`)

```env
DATABASE_URL=postgresql+psycopg://ews:ews_dev_password@localhost:5433/ews_mockup

CDSE_USERNAME=
CDSE_PASSWORD=

GEE_PROJECT_ID=gen-lang-client-0297220641
GEE_SERVICE_ACCOUNT_JSON=   # isi dengan service account JSON (1 baris) untuk auth non-interaktif di server
USE_SYNTHETIC_TROPOMI=false
USE_SYNTHETIC_HIMAWARI=true

API_HOST=0.0.0.0
API_PORT=8000

NEXT_PUBLIC_API_BASE_URL=https://api.namadomainkamu.com
```

> **Penting soal GEE auth**: di laptop kamu, `earthengine authenticate` menyimpan
> credential interaktif (browser login). Di server, itu tidak praktis — gunakan
> **service account**:
> 1. Buat service account di Google Cloud Console project `gen-lang-client-0297220641`, beri role "Earth Engine Resource Viewer".
> 2. Download JSON key-nya.
> 3. Daftarkan service account itu ke Earth Engine via https://signup.earthengine.google.com/ (untuk akun service account).
> 4. Isi `GEE_SERVICE_ACCOUNT_JSON` di `.env` dengan isi file JSON tersebut (string, satu baris).

### Update CORS di backend untuk domain production

Edit `backend/app/main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.namadomainkamu.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

(Bisa tetap `["*"]` untuk demo awal, tapi sebaiknya dibatasi sebelum publik.)

### systemd service: `/etc/systemd/system/ews-backend.service`

```ini
[Unit]
Description=EWS HSSE Satelit - Backend (FastAPI/uvicorn)
After=network.target docker.service

[Service]
Type=simple
User=diya
WorkingDirectory=/home/diya/apps/satelit_mockup/backend
EnvironmentFile=/home/diya/apps/satelit_mockup/.env
ExecStart=/home/diya/apps/satelit_mockup/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

### Jalankan migrasi & start

```bash
cd ~/apps/satelit_mockup/backend
source venv/bin/activate
alembic upgrade head   # schema sudah ada (kita sudah migrasi data), aman dijalankan ulang (idempotent)

sudo systemctl daemon-reload
sudo systemctl enable --now ews-backend
sudo systemctl status ews-backend
```

---

## 4. Deploy frontend (Next.js)

```bash
cd ~/apps/satelit_mockup/frontend
cat > .env.local <<'EOF'
NEXT_PUBLIC_API_BASE_URL=https://api.namadomainkamu.com
EOF

npm install
npm run build
```

### systemd service: `/etc/systemd/system/ews-frontend.service`

```ini
[Unit]
Description=EWS HSSE Satelit - Frontend (Next.js)
After=network.target ews-backend.service

[Service]
Type=simple
User=diya
WorkingDirectory=/home/diya/apps/satelit_mockup/frontend
ExecStart=/usr/bin/npm run start -- --port 3000
Restart=on-failure
Environment=NODE_ENV=production

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ews-frontend
sudo systemctl status ews-frontend
```

---

## 5. Pipeline scheduler (cron)

Supaya data CH4 & cuaca terus update otomatis, tambahkan cron job (`crontab -e`):

```cron
# Ingest CH4 TROPOMI + deteksi anomali, tiap 6 jam
0 */6 * * * cd /home/diya/apps/satelit_mockup/backend && venv/bin/python -m app.pipeline.ingest_tropomi && venv/bin/python -m app.pipeline.detect_ch4 >> /home/diya/apps/satelit_mockup/logs/ch4.log 2>&1

# Weather tracking, tiap 1 jam
0 * * * * cd /home/diya/apps/satelit_mockup/backend && venv/bin/python -m app.pipeline.track_weather >> /home/diya/apps/satelit_mockup/logs/weather.log 2>&1
```

```bash
mkdir -p ~/apps/satelit_mockup/logs
```

---

## 6. Verifikasi akhir

1. `curl http://localhost:8000/health` di server → `{"status":"ok"}`
2. `curl http://localhost:3000` di server → HTML Next.js
3. Dari luar: buka `https://api.namadomainkamu.com/health` dan `https://app.namadomainkamu.com` di browser — Cloudflare otomatis kasih SSL (tidak perlu Certbot/Let's Encrypt manual).
4. Cek `https://app.namadomainkamu.com/sites/1` — pastikan map, heatmap, dan trend chart load (heatmap fetch client-side ke `api.namadomainkamu.com`, jadi pastikan CORS sudah benar).

---

## 7. Checklist keamanan ringan (opsional, sebelum benar2 publik)

- [ ] Batasi CORS `allow_origins` ke domain frontend saja.
- [ ] Set `Access` policy di Cloudflare (Zero Trust) untuk `api.namadomainkamu.com` kalau API tidak perlu diakses publik (misal hanya frontend yang panggil via server-side, browser tidak perlu akses langsung).
- [ ] Pastikan Postgres (port 5433) **tidak** masuk ke `ingress` cloudflared — biarkan hanya `localhost`.
- [ ] Ganti password default `ews_dev_password` untuk environment yang lebih permanen.
- [ ] Aktifkan firewall (`ufw`) di diyaserver1: cuma izinkan port yang perlu untuk Tailscale/SSH; `cloudflared` jalan outbound saja, tidak butuh inbound port terbuka.

---

## Ringkasan langkah cepat

1. Pindahkan nameserver domain Rumahweb → Cloudflare.
2. `cloudflared tunnel create` + `route dns` untuk `app.` dan `api.` subdomain.
3. Deploy backend (venv + systemd, `.env` dengan `DATABASE_URL` ke `localhost:5433`, GEE service account).
4. Deploy frontend (`npm run build` + systemd, `NEXT_PUBLIC_API_BASE_URL=https://api...`).
5. Update CORS backend ke domain frontend.
6. Setup cron untuk pipeline ingestion.
7. `systemctl enable --now` semua service + `cloudflared`.
