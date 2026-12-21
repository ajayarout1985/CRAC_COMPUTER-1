from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.orm import sessionmaker

from app.core.security import hash_password
from app.models.public import Course, Enquiry
from app.models.user import Role, User

PASSWORD = "LocalTest-Passphrase-2030"
BASE = "/api/v1"


def _seed_user(sessions: sessionmaker[Any], role: Role) -> User:
    with sessions() as db:
        user = User(
            email=f"{role.value}@management.example.org",
            password_hash=hash_password(PASSWORD),
            role=role.value,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user


async def _login(client: AsyncClient, user: User) -> str:
    response = await client.post(
        f"{BASE}/auth/login",
        json={"email": user.email, "password": PASSWORD},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def _course(*, published: bool) -> Course:
    slug = "visible" if published else "draft"
    return Course(
        code=f"COURSE-{slug}",
        slug=slug,
        title=f"Course {slug}",
        category="Synthetic",
        short_description="Synthetic course summary",
        description="Synthetic course details",
        duration="8 weeks",
        eligibility="Open",
        learning_outcomes=[],
        mode="classroom",
        fee_amount=Decimal("1000.00"),
        is_published=published,
        status="active",
    )


def _client(app: FastAPI) -> AsyncClient:
    return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")


@pytest.mark.anyio
async def test_dashboard_returns_only_real_role_scoped_metrics_and_date_range(
    auth_context,
) -> None:
    app, sessions = auth_context
    admin = _seed_user(sessions, Role.ADMIN)
    accountant = _seed_user(sessions, Role.ACCOUNTANT)
    student = _seed_user(sessions, Role.STUDENT)
    with sessions() as db:
        db.add_all([_course(published=True), _course(published=False)])
        db.add(
            Enquiry(
                full_name="Synthetic Visitor",
                phone="9876543210",
                message="Please share course details.",
                privacy_consent_at=datetime(2026, 12, 21, 12, tzinfo=UTC),
                created_at=datetime(2026, 12, 21, 12, tzinfo=UTC),
            )
        )
        db.commit()

    async with _client(app) as client:
        admin_token = await _login(client, admin)
        accountant_token = await _login(client, accountant)
        student_token = await _login(client, student)
        params = {"date_from": "2026-12-21", "date_to": "2026-12-21"}
        admin_response = await client.get(
            f"{BASE}/dashboard/summary",
            headers={"Authorization": f"Bearer {admin_token}"},
            params=params,
        )
        accountant_response = await client.get(
            f"{BASE}/dashboard/summary",
            headers={"Authorization": f"Bearer {accountant_token}"},
            params=params,
        )
        student_response = await client.get(
            f"{BASE}/dashboard/summary",
            headers={"Authorization": f"Bearer {student_token}"},
            params=params,
        )
        invalid_range = await client.get(
            f"{BASE}/dashboard/summary",
            headers={"Authorization": f"Bearer {admin_token}"},
            params={"date_from": "2026-12-22", "date_to": "2026-12-21"},
        )

    admin_metrics = {
        item["key"]: item["value"] for item in admin_response.json()["metrics"]
    }
    accountant_metrics = {
        item["key"]: item["value"]
        for item in accountant_response.json()["metrics"]
    }
    student_metrics = {
        item["key"]: item["value"] for item in student_response.json()["metrics"]
    }
    assert admin_response.status_code == 200
    assert admin_metrics["active_courses"] == 2
    assert admin_metrics["new_enquiries"] == 1
    assert admin_metrics["active_accounts"] == 3
    assert accountant_metrics == {"new_enquiries": 1}
    assert student_metrics == {"published_courses": 1}
    assert admin_response.json()["activity"][0]["summary"] == "New enquiry received"
    assert invalid_range.status_code == 422


@pytest.mark.anyio
async def test_settings_are_super_admin_editable_and_publicly_reflected(
    auth_context,
) -> None:
    app, sessions = auth_context
    owner = _seed_user(sessions, Role.SUPER_ADMIN)
    admin = _seed_user(sessions, Role.ADMIN)
    accountant = _seed_user(sessions, Role.ACCOUNTANT)
    payload = {
        "name": "CRAC COMPUTER",
        "address": "Agarapada, Bhadrak – 756115, Odisha, India",
        "phone": None,
        "email": None,
        "website": "https://crac.example.org",
    }
    async with _client(app) as client:
        owner_token = await _login(client, owner)
        admin_token = await _login(client, admin)
        accountant_token = await _login(client, accountant)
        saved = await client.put(
            f"{BASE}/settings/institute",
            headers={"Authorization": f"Bearer {owner_token}"},
            json=payload,
        )
        public_settings = await client.get(f"{BASE}/public/institute")
        admin_update = await client.put(
            f"{BASE}/settings/institute",
            headers={"Authorization": f"Bearer {admin_token}"},
            json=payload,
        )
        accountant_read = await client.get(
            f"{BASE}/settings/institute",
            headers={"Authorization": f"Bearer {accountant_token}"},
        )
        audit = await client.get(
            f"{BASE}/audit",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        forbidden_audit = await client.get(
            f"{BASE}/audit",
            headers={"Authorization": f"Bearer {accountant_token}"},
        )

    assert saved.status_code == 200
    assert saved.json()["website"] == payload["website"]
    assert public_settings.json()["website"] == payload["website"]
    assert admin_update.status_code == 403
    assert accountant_read.status_code == 403
    assert forbidden_audit.status_code == 403
    assert audit.status_code == 200
    assert audit.json()[0]["action"] == "institute.settings.updated"
    assert audit.json()[0]["summary"] == "Institute profile updated"
