# Contributing to VitalWatch

Thank you for contributing to VitalWatch! This document outlines the workflow, coding standards, and verification steps for pull requests.

---

## Local Setup

Follow [docs/getting-started.md](docs/getting-started.md) to configure `backend/.env` and start the stack with Docker Compose or directly on your host.

---

## Branching & Commit Conventions

1. Create a focused branch from `main`:
   - Features: `feature/<short-description>`
   - Bug fixes: `fix/<short-description>`
   - Documentation: `docs/<short-description>`
2. Keep commits small, clear, and atomic (e.g., `fix(ocr): cast optional notes param in UpdatePrescriptionOCRStatus`).
3. Do **not** commit `.env` files, API keys, local storage uploads (`backend/storage/`), or generated demo recordings.

---

## Database Migrations & `sqlc`

- Schema migrations live in `backend/migrations/` using sequential `golang-migrate` files (`*.up.sql` / `*.down.sql`).
- Always provide both `.up.sql` and `.down.sql` migrations.
- Queries live in `backend/internal/repository/queries/` and generated code lives in `backend/internal/repository/dbgen/`.
- Remember that core clinical tables enforce **PostgreSQL Row-Level Security (RLS)** on `tenant_id`. Ensure background workers and queries set `app.current_tenant` properly.

---

## Running Checks & Tests

### Backend (`backend/`)
```bash
cd backend
go vet ./...
go test -race ./...
CGO_ENABLED=0 go build -o /dev/null ./cmd/main
```

If Go is not installed locally, run tests in Docker:
```bash
docker run --rm -v "$PWD/backend:/app" -w /app golang:1.27-alpine go test ./...
```

### Frontend (`frontend/`)
```bash
cd frontend
npm test
npm run lint
npm run build
```

---

## Security & PHI Guidelines

Because VitalWatch handles clinical data and Protected Health Information (PHI):
- Never log raw passwords, JWTs, API keys, or full prescription payloads.
- Keep patient, doctor, and admin endpoints strictly scoped with RBAC middleware and ownership checks.
- Preserve audit logging (`h.audit(...)`) on new PHI read/write handlers.
- Public endpoints (such as `/verify/rx/:id`) must only expose masked identifiers and approved prescription data.
- Never hardcode cloud credentials, invite codes, or third-party AI keys.

---

## Pull Request Checklist

- [ ] Changes are minimal, focused, and follow existing repository conventions
- [ ] Backend tests/build and/or frontend tests/lint/build pass
- [ ] New migrations include matching `.up.sql` and `.down.sql` files (if applicable)
- [ ] No secrets, `.env` values, or local uploads are included in the diff
- [ ] Relevant documentation in `README.md` or `docs/` is updated
