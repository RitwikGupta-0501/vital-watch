# Getting Started & Local Development

This guide covers full-stack Docker setup, host development, demo seeding, and API route overview.

---

## Prerequisites

- **Docker path (recommended):** [Docker](https://docs.docker.com/get-docker/), Docker Compose v2, and Buildx
  - On Arch Linux: `sudo pacman -S docker docker-compose docker-buildx && sudo systemctl enable --now docker`
- **Host dev path:** [Go](https://golang.org/doc/install) 1.26+, Node.js 20.19+ / 22+, and PostgreSQL 15+
- **Optional:** A free **Google AI Studio** API key for Gemini Vision OCR (`gemini-3.5-flash-lite`)

---

## 1. Environment Configuration

Copy the sample environment file into `backend/`:

```bash
cp backend/.env.example backend/.env
```

Required and common variables:

| Variable | Description | Local Default |
| :--- | :--- | :--- |
| `JWT_SECRET` | Signing secret (≥ 32 bytes) | Required |
| `DOCTOR_INVITE_CODE` | Legacy invite code (≥ 12 chars) | Required |
| `ADMIN_INVITE_CODE` | Platform admin registration code (≥ 12 chars) | Required |
| `KMS_MASTER_KEY` | Symmetric encryption key for stored OCR API keys | Required |
| `METRICS_SCRAPE_TOKEN` | Bearer token for Prometheus `/metrics` scraping | `vital-watch-prometheus-scrape-token` |
| `DB_HOST` | `db` inside Docker Compose, `localhost` on host | `db` / `localhost` |
| `STORAGE_PROVIDER` | `local` (HMAC signed disk) or `s3` | `local` |
| `LOCAL_STORAGE_BASE_URL` | Base URL for signed upload/download links | `http://localhost:5173` |
| `GEMINI_MODEL` | Gemini Vision model for BYOK OCR extraction | `gemini-3.5-flash-lite` |
| `AUTO_MIGRATE` | Run SQL migrations on API startup | `true` |

Ensure the non-root API container (`uid 10001`) can write to local storage:

```bash
sudo chown -R 10001:10001 backend/storage
```

---

## 2. Run with Docker Compose

Start the full stack:

```bash
docker compose up --build
```

Or run only the core application services (lighter on RAM and disk):

```bash
docker compose up --build db api frontend
```

### Local Service URLs

| Service | URL | Notes |
| :--- | :--- | :--- |
| Frontend (Vite + React) | `http://localhost:5173` | Proxies `/api`, `/storage`, and JSON `/verify` |
| API Server (Go + Gin) | `http://localhost:8000` | Health check: `/healthz` |
| PostgreSQL | `localhost:5432` | User `appuser` / DB `appdb` |
| Grafana | `http://localhost:3001` | Default login: `admin` / `admin` |
| Prometheus | `http://localhost:9090` | Targets: `/targets` |
| Loki | `http://localhost:3100` | Ready check: `/ready` |

---

## 3. Seed Demo Data (Optional)

With `db` and `api` running, populate sample tenants, doctors, patients, schedules, appointments, digital prescriptions, and vitals:

```bash
python3 backend/scripts/seed_demo.py
```

All seeded accounts share the password `DemoPass123!`:
- Platform Admin: `admin@vitalwatch.demo`
- Doctors: `dr.sharma@vitalwatch.demo`, `dr.chen@vitalwatch.demo`, `dr.rodriguez@vitalwatch.demo`
- Patients: `aarav.patel@vitalwatch.demo`, `sophia.williams@vitalwatch.demo`, `rohan.mehta@vitalwatch.demo`, `maya.nair@vitalwatch.demo`

To enable live Gemini Vision OCR for the default tenant, register your API key via `POST /api/admin/ocr-settings/configs` and activate it in `PUT /api/admin/ocr-settings/chain`.

---

## 4. Run Without Docker (Host Dev)

1. Start PostgreSQL:
   ```bash
   docker compose up db -d
   ```
2. Set `DB_HOST=localhost` in `backend/.env` and start the API:
   ```bash
   cd backend && go run ./cmd/main/main.go
   ```
3. Start the frontend:
   ```bash
   cd frontend && npm install && npm run dev
   ```

---

## 5. API Endpoints Overview

### Public Routes
- `GET /healthz`, `GET /api/healthz`, `GET /api/ping` — Health checks
- `POST /api/register` — Register a patient, doctor (tenant invite), or platform admin
- `POST /api/login` — Authenticate and receive httpOnly session cookies
- `POST /api/auth/refresh` — Rotate refresh token
- `GET /verify/rx/:id` — Public QR prescription verification (masked patient ID + medications)

### Protected Routes (Patient / Doctor / Admin)
- **Common:** `GET /api/profile`, `POST /api/auth/logout`, `GET /api/notifications/stream` (SSE), `GET/POST /api/vitals`
- **Patient:** `GET /api/doctors`, `GET /api/doctors/:id/available-slots`, `POST /api/appointments`, `GET /api/patient/appointments`, `GET /api/patient/prescriptions`
- **Doctor:** `GET/PUT/DELETE /api/doctor/schedules`, `GET /api/doctor/appointments`, `GET /api/doctor/patients`, `POST /api/prescriptions/digital`, `POST /api/prescriptions/upload-url`, `POST /api/prescriptions`, `GET /api/prescriptions/pending-review`, `PATCH /api/prescriptions/:id/verify`
- **Admin:** `GET /api/admin/users`, `PATCH /api/admin/users/:id/status`, `GET /api/admin/audit-logs`, `GET/POST/PUT /api/admin/ocr-settings/*`
- **Platform Admin:** `POST /api/platform/tenants`, `POST /api/platform/tenants/:id/invites`
