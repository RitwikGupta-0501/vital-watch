# 🩺 VitalWatch

**Full-stack clinical management, AI prescription OCR, drug safety screening, and QR-verifiable prescriptions.**

[![Go Version](https://img.shields.io/badge/Go-1.26+-00ADD8?style=flat&logo=go)](https://golang.org/)
[![React](https://img.shields.io/badge/Frontend-React%2019%20%2B%20Vite%208-61DAFB?style=flat&logo=react)](https://react.dev/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791?style=flat&logo=postgresql)](https://www.postgresql.org/)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](./LICENSE)

---

## 🎥 Watch the Demo

[![VitalWatch Demo Video](https://img.youtube.com/vi/20DZZDbzX1s/maxresdefault.jpg)](https://youtu.be/20DZZDbzX1s)

▶️ **[Watch the 2-minute walkthrough on YouTube](https://youtu.be/20DZZDbzX1s)**

---

## ✨ Key Features

- **Conflict-Free Scheduling:** Doctors manage recurring working hours; patients book open in-person or virtual slots with zero double-booking.
- **Unified Patient Chart:** Past visits, active prescriptions, and biometric vitals in one clinician view.
- **Digital Prescriptions & QR Verification:** Issue clean PDFs with embedded QR codes that pharmacies can verify at `/verify/rx/:id` without an account or exposing private medical history.
- **Live Drug Safety Screening:** OpenFDA-backed drug-drug interaction checks with clinician override justification and audit logging.
- **AI Prescription OCR:** Upload scanned clinic slips for asynchronous extraction via BYOK Google Gemini Vision (`gemini-3.5-flash-lite`) with side-by-side human review.
- **Multi-Tenant Security:** Role-based access control (`patient`, `doctor`, `tenant_admin`, `platform_admin`), PostgreSQL RLS tenant isolation, httpOnly cookie auth, and PHI audit logs.

---

## 🚀 Quick Start

```bash
git clone https://github.com/RitwikGupta-0501/vital-watch-backend.git
cd vital-watch-backend
cp backend/.env.example backend/.env
sudo chown -R 10001:10001 backend/storage
docker compose up --build
```

Open:
- **Frontend:** `http://localhost:5173`
- **API:** `http://localhost:8000` (`/healthz`)
- **Grafana:** `http://localhost:3001` · **Prometheus:** `http://localhost:9090`

For full environment options, demo data seeding, host-only setup, and API reference, see **[docs/getting-started.md](docs/getting-started.md)**.

---

## 📚 Documentation

| Document | Purpose |
| :--- | :--- |
| [Getting Started](docs/getting-started.md) | Environment setup, Docker & host dev, demo seeding, API overview |
| [Architecture & Roadmap](docs/architecture-and-roadmap.md) | System design, security model, and technical roadmap |
| [Implementation Plan](docs/implementation-plan.md) | Detailed engineering milestones and ADRs |
| [Frontend Page Inventory](docs/frontend-page-inventory.md) | Route and screen reference |
| [Load Testing](docs/LOAD_TESTING.md) | Benchmarking and capacity testing guide |
| [Contributing](CONTRIBUTING.md) | Branching, tests, migrations, and PR guidelines |

---

## 🛠️ Tech Stack

- **Backend:** Go 1.26+, Gin, PostgreSQL (`pgx/v5` + `sqlc`), `golang-migrate`, River job queue, AWS S3 / local HMAC storage
- **Frontend:** React 19, TypeScript, Vite 8, Tailwind CSS v4, TanStack Query
- **AI & Safety:** Google Gemini Vision (`google.golang.org/genai`), OpenFDA drug label API
- **Observability:** Prometheus, Grafana, Loki, Alloy, `postgres-exporter`

---

## 📄 License

Licensed under the terms specified in [LICENSE](LICENSE).
