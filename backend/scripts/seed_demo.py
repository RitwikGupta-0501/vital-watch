#!/usr/bin/env python3
"""Seed realistic demo data into a running VitalWatch backend via its HTTP API.

Usage:
    python3 backend/scripts/seed_demo.py [--base-url http://localhost:8000]

Respects the backend's 10 req/min auth rate limit automatically by retrying
with a short backoff on HTTP 429 responses.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_TENANT_ID = "00000000-0000-0000-0000-000000000000"
DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD", "DemoPass123!")
TIMEZONE = "Asia/Kolkata"

EXTRA_TENANTS = [
    {"name": "Sunrise Family Clinic", "domain": "sunrise.vitalwatch.demo"},
    {"name": "Metro Heart & Care", "domain": "metro.vitalwatch.demo"},
]

DOCTORS = [
    {
        "first_name": "Priya",
        "last_name": "Sharma",
        "email": "dr.sharma@vitalwatch.demo",
        "specialty": "Cardiology",
        "experience": 12,
    },
    {
        "first_name": "Marcus",
        "last_name": "Chen",
        "email": "dr.chen@vitalwatch.demo",
        "specialty": "Internal Medicine",
        "experience": 9,
    },
    {
        "first_name": "Elena",
        "last_name": "Rodriguez",
        "email": "dr.rodriguez@vitalwatch.demo",
        "specialty": "Family Medicine",
        "experience": 7,
    },
]

PATIENTS = [
    {"first_name": "Aarav", "last_name": "Patel", "email": "aarav.patel@vitalwatch.demo"},
    {"first_name": "Sophia", "last_name": "Williams", "email": "sophia.williams@vitalwatch.demo"},
    {"first_name": "Rohan", "last_name": "Mehta", "email": "rohan.mehta@vitalwatch.demo"},
    {"first_name": "Maya", "last_name": "Nair", "email": "maya.nair@vitalwatch.demo"},
]


def load_admin_invite_code() -> str:
    env_val = os.environ.get("ADMIN_INVITE_CODE", "").strip()
    if env_val:
        return env_val
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line.startswith("ADMIN_INVITE_CODE="):
                return line.split("=", 1)[1].strip()
    raise RuntimeError("ADMIN_INVITE_CODE not found in environment or backend/.env")


class APIClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def request(
        self,
        method: str,
        path: str,
        body: dict | list | None = None,
        token: str | None = None,
        allow_statuses: tuple[int, ...] = (200, 201),
    ) -> tuple[int, dict | list | str]:
        url = f"{self.base_url}{path}"
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        for attempt in range(5):
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    raw = resp.read().decode("utf-8")
                    return resp.status, json.loads(raw) if raw else {}
            except urllib.error.HTTPError as exc:
                raw = exc.read().decode("utf-8")
                if exc.code == 429:
                    wait = int(exc.headers.get("Retry-After", "62"))
                    wait = max(wait, 5)
                    print(f"  [rate limit] waiting {wait}s before retrying {method} {path}...")
                    time.sleep(wait)
                    continue
                if exc.code in allow_statuses:
                    try:
                        return exc.code, json.loads(raw) if raw else {}
                    except json.JSONDecodeError:
                        return exc.code, raw
                raise RuntimeError(f"{method} {path} failed ({exc.code}): {raw}") from exc
        raise RuntimeError(f"{method} {path} failed after repeated rate-limit retries")


def login(client: APIClient, role: str, email: str, password: str) -> tuple[str, dict]:
    _, data = client.request("POST", "/api/login", {"role": role, "email": email, "password": password})
    assert isinstance(data, dict)
    token = data.get("token") or data.get("access_token")
    if not token:
        raise RuntimeError(f"Login response for {email} missing token: {data}")
    return token, data


def register_or_login(
    client: APIClient,
    payload: dict,
    password: str,
) -> tuple[str, str]:
    status, data = client.request(
        "POST",
        "/api/register",
        payload,
        allow_statuses=(200, 201, 409),
    )
    email = payload["email"]
    if status == 409:
        print(f"  = already exists: {email}")
    else:
        print(f"  + registered: {email} ({payload['role']})")
    token, login_data = login(client, payload["role"], email, password)
    # Grab user ID from profile endpoint to be reliable across response shapes.
    _, profile = client.request("GET", "/api/profile", token=token)
    assert isinstance(profile, dict)
    user_id = profile.get("id") or profile.get("user_id") or login_data.get("user_id")
    if not user_id:
        raise RuntimeError(f"Could not determine user id for {email}: {profile}")
    return token, str(user_id)


def find_next_weekday(days_ahead: int = 1, hour_utc: int = 5, minute_utc: int = 0) -> datetime:
    dt = datetime.now(timezone.utc).replace(hour=hour_utc, minute=minute_utc, second=0, microsecond=0)
    dt += timedelta(days=days_ahead)
    while dt.weekday() >= 5:  # skip Sat/Sun
        dt += timedelta(days=1)
    return dt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--skip-tenants", action="store_true")
    args = parser.parse_args()

    client = APIClient(args.base_url)
    admin_invite = load_admin_invite_code()

    print("1) Checking API health...")
    _, health = client.request("GET", "/healthz")
    print(f"  OK: {health}")

    print("\n2) Ensuring platform admin...")
    admin_token, _ = register_or_login(
        client,
        {
            "role": "platform_admin",
            "first_name": "Alex",
            "last_name": "Rivera",
            "email": "admin@vitalwatch.demo",
            "password": DEMO_PASSWORD,
            "invite_code": admin_invite,
        },
        DEMO_PASSWORD,
    )

    print("\n3) Creating demo tenants...")
    tenant_ids: dict[str, str] = {}
    if args.skip_tenants:
        print("  (skipped via --skip-tenants)")
    else:
        for t in EXTRA_TENANTS:
            _, created = client.request("POST", "/api/platform/tenants", t, token=admin_token)
            assert isinstance(created, dict)
            tid = created.get("id") or created.get("ID")
            tenant_ids[t["name"]] = str(tid)
            print(f"  + tenant: {t['name']} ({tid})")

    print("\n4) Registering demo doctors in System Default tenant (visible to demo patients)...")
    doctor_sessions: list[dict] = []
    for doc in DOCTORS:
        _, invite = client.request(
            "POST",
            f"/api/platform/tenants/{DEFAULT_TENANT_ID}/invites",
            {"role": "doctor", "expires_in_hours": 24},
            token=admin_token,
        )
        assert isinstance(invite, dict)
        code = invite.get("invite_code") or invite.get("InviteCode")
        if not code:
            raise RuntimeError(f"Invite creation response missing invite_code: {invite}")

        token, doc_id = register_or_login(
            client,
            {
                "role": "doctor",
                "first_name": doc["first_name"],
                "last_name": doc["last_name"],
                "email": doc["email"],
                "password": DEMO_PASSWORD,
                "specialty": doc["specialty"],
                "experience": doc["experience"],
                "invite_code": code,
            },
            DEMO_PASSWORD,
        )
        doctor_sessions.append({**doc, "id": doc_id, "token": token})

        # Set Mon-Fri 09:00-17:00 schedules
        schedules = [
            {
                "day_of_week": day,
                "start_time": "09:00",
                "end_time": "17:00",
                "slot_duration": 30,
                "timezone": TIMEZONE,
                "is_active": True,
            }
            for day in range(1, 6)
        ]
        client.request("PUT", "/api/doctor/schedules", schedules, token=token)
        print(f"    -> configured Mon-Fri 09:00-17:00 ({TIMEZONE}) schedule")

    print("\n5) Registering demo patients...")
    patient_sessions: list[dict] = []
    for pat in PATIENTS:
        token, pat_id = register_or_login(
            client,
            {
                "role": "patient",
                "first_name": pat["first_name"],
                "last_name": pat["last_name"],
                "email": pat["email"],
                "password": DEMO_PASSWORD,
            },
            DEMO_PASSWORD,
        )
        patient_sessions.append({**pat, "id": pat_id, "token": token})

    print("\n6) Booking demo appointments...")
    # Map (patient_idx, doctor_idx, days_ahead, hour_utc, min_utc, appt_type, mark_complete)
    bookings = [
        (0, 0, 1, 4, 30, "in_person", True),   # Aarav -> Dr. Sharma (completed)
        (0, 0, 2, 5, 0, "virtual", False),     # Aarav -> Dr. Sharma (upcoming)
        (1, 0, 1, 6, 0, "in_person", False),   # Sophia -> Dr. Sharma (upcoming)
        (1, 1, 2, 6, 30, "virtual", False),    # Sophia -> Dr. Chen (upcoming)
        (2, 1, 3, 5, 30, "in_person", False),  # Rohan -> Dr. Chen (upcoming)
        (3, 2, 1, 7, 0, "in_person", False),   # Maya -> Dr. Rodriguez (upcoming)
        (3, 2, 4, 7, 30, "virtual", False),    # Maya -> Dr. Rodriguez (upcoming)
    ]
    for p_idx, d_idx, days_ahead, hr, mn, appt_type, complete in bookings:
        pat = patient_sessions[p_idx]
        doc = doctor_sessions[d_idx]
        start = find_next_weekday(days_ahead, hr, mn)
        end = start + timedelta(minutes=30)
        status, appt = client.request(
            "POST",
            "/api/appointments",
            {
                "doctor_id": doc["id"],
                "start_time": start.isoformat().replace("+00:00", "Z"),
                "end_time": end.isoformat().replace("+00:00", "Z"),
                "type": appt_type,
            },
            token=pat["token"],
            allow_statuses=(200, 201, 409),
        )
        if status == 409:
            print(f"  = slot already booked: {pat['first_name']} -> Dr. {doc['last_name']}")
            continue
        assert isinstance(appt, dict)
        appt_id = appt.get("id") or appt.get("data", {}).get("id")
        print(f"  + appt: {pat['first_name']} -> Dr. {doc['last_name']} ({appt_type}, {start.strftime('%Y-%m-%d %H:%M UTC')})")
        if complete and appt_id and start <= datetime.now(timezone.utc):
            client.request(
                "PATCH",
                f"/api/appointments/{appt_id}",
                {"status": "completed"},
                token=doc["token"],
            )
            print(f"    -> marked completed")

    print("\n7) Issuing digital prescriptions (with PDF + QR code)...")
    rx_specs = [
        (
            0,
            0,
            "Essential hypertension follow-up. Monitor home BP twice daily.",
            [
                {
                    "medication_name": "Lisinopril",
                    "dosage": "10 mg",
                    "frequency": "Once daily",
                    "duration": "30 days",
                    "timing": "Morning",
                    "instructions": "Take with water, same time each morning.",
                },
                {
                    "medication_name": "Aspirin",
                    "dosage": "81 mg",
                    "frequency": "Once daily",
                    "duration": "30 days",
                    "timing": "After breakfast",
                    "instructions": "Take with food to reduce stomach irritation.",
                },
            ],
        ),
        (
            1,
            1,
            "Mild seasonal allergic rhinitis.",
            [
                {
                    "medication_name": "Cetirizine",
                    "dosage": "10 mg",
                    "frequency": "Once daily",
                    "duration": "14 days",
                    "timing": "Evening",
                    "instructions": "May cause mild drowsiness.",
                },
            ],
        ),
        (
            3,
            2,
            "Vitamin D insufficiency replenishment.",
            [
                {
                    "medication_name": "Cholecalciferol (Vitamin D3)",
                    "dosage": "2000 IU",
                    "frequency": "Once daily",
                    "duration": "60 days",
                    "timing": "After lunch",
                    "instructions": "Take with a meal containing healthy fats.",
                },
            ],
        ),
    ]
    verify_links: list[str] = []
    for p_idx, d_idx, notes, items in rx_specs:
        pat = patient_sessions[p_idx]
        doc = doctor_sessions[d_idx]
        _, rx = client.request(
            "POST",
            "/api/prescriptions/digital",
            {"patient_id": pat["id"], "notes": notes, "items": items},
            token=doc["token"],
        )
        assert isinstance(rx, dict)
        rx_id = rx.get("id") or rx.get("prescription", {}).get("id") or rx.get("data", {}).get("id")
        print(f"  + rx for {pat['first_name']} by Dr. {doc['last_name']}: {rx_id}")
        if rx_id:
            verify_links.append(f"http://localhost:5173/verify/rx/{rx_id}")

    print("\n8) Recording sample patient vitals...")
    vitals = [
        (0, {"systolic_bp": 124, "diastolic_bp": 80, "heart_rate": 72, "oxygen_saturation": 98.5, "weight_kg": 74.2, "notes": "Resting morning reading"}),
        (0, {"systolic_bp": 128, "diastolic_bp": 82, "heart_rate": 76, "blood_glucose": 96.0, "notes": "Post-walk check"}),
        (1, {"systolic_bp": 116, "diastolic_bp": 74, "heart_rate": 68, "oxygen_saturation": 99.0, "temperature": 36.6}),
        (3, {"systolic_bp": 118, "diastolic_bp": 76, "heart_rate": 70, "weight_kg": 61.5}),
    ]
    for p_idx, payload in vitals:
        pat = patient_sessions[p_idx]
        client.request("POST", "/api/vitals", payload, token=pat["token"])
        print(f"  + vital logged for {pat['first_name']}")

    print("\n=== DEMO DATA READY ===")
    print(f"Password for all accounts: {DEMO_PASSWORD}")
    print("\nPlatform Admin:")
    print("  admin@vitalwatch.demo")
    print("\nDoctors:")
    for d in DOCTORS:
        print(f"  {d['email']} ({d['specialty']})")
    print("\nPatients:")
    for p in PATIENTS:
        print(f"  {p['email']}")
    print("\nExtra Tenants Created:")
    for name, tid in tenant_ids.items():
        print(f"  {name}: {tid}")
    if verify_links:
        print("\nPublic QR Verification Links:")
        for link in verify_links:
            print(f"  {link}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        sys.exit(1)
