"""Role-scoped management dashboard, institute settings, and audit endpoints."""

from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import DbSession, get_current_user, require_roles
from app.core.config import settings
from app.models.public import AuditLog, Certificate, Course, Enquiry, InstituteSetting
from app.models.user import Role, User
from app.schemas.management import (
    AuditLogRead,
    DashboardActivity,
    DashboardMetric,
    DashboardSummary,
    InstituteSettingsRead,
    InstituteSettingsUpdate,
)

router = APIRouter(tags=["management"])
AdminUser = Annotated[
    User, Depends(require_roles(Role.SUPER_ADMIN, Role.ADMIN))
]
SuperAdmin = Annotated[User, Depends(require_roles(Role.SUPER_ADMIN))]


def _date_window(date_from: date | None, date_to: date | None) -> tuple[date, date]:
    today = datetime.now(UTC).date()
    start = date_from or today.replace(day=1)
    end = date_to or today
    if start > end:
        raise HTTPException(
            status_code=422, detail="date_from must be on or before date_to."
        )
    if (end - start).days > 366:
        raise HTTPException(
            status_code=422, detail="Date range cannot exceed 366 days."
        )
    return start, end


def _as_utc(value: date, *, end: bool = False) -> datetime:
    boundary = value + timedelta(days=1) if end else value
    return datetime.combine(boundary, time.min, tzinfo=UTC)


def _settings_or_defaults(db: Session) -> InstituteSetting | None:
    return db.get(InstituteSetting, 1)


def _settings_response(
    institute: InstituteSetting | None,
) -> InstituteSettingsRead:
    if institute is not None:
        return InstituteSettingsRead.model_validate(institute)
    return InstituteSettingsRead(
        name=settings.institute_name,
        address=settings.institute_address,
        phone=settings.institute_phone,
        email=settings.institute_email,
        website=settings.institute_website,
    )


@router.get("/dashboard/summary", response_model=DashboardSummary)
def dashboard_summary(
    db: DbSession,
    user: Annotated[User, Depends(get_current_user)],
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
) -> DashboardSummary:
    start, end = _date_window(date_from, date_to)
    cards: list[DashboardMetric] = []
    roles = {Role.SUPER_ADMIN, Role.ADMIN}

    if Role(user.role) in roles:
        cards.extend(
            [
                DashboardMetric(
                    key="active_courses",
                    label="Active courses",
                    value=db.scalar(
                        select(func.count()).select_from(Course).where(
                            Course.status == "active"
                        )
                    )
                    or 0,
                ),
                DashboardMetric(
                    key="new_enquiries",
                    label="New enquiries",
                    value=db.scalar(
                        select(func.count())
                        .select_from(Enquiry)
                        .where(
                            Enquiry.created_at >= _as_utc(start),
                            Enquiry.created_at < _as_utc(end, end=True),
                        )
                    )
                    or 0,
                ),
                DashboardMetric(
                    key="issued_certificates",
                    label="Issued certificates",
                    value=db.scalar(
                        select(func.count())
                        .select_from(Certificate)
                        .where(Certificate.status == "issued")
                    )
                    or 0,
                ),
                DashboardMetric(
                    key="active_accounts",
                    label="Active accounts",
                    value=db.scalar(
                        select(func.count())
                        .select_from(User)
                        .where(User.is_active.is_(True))
                    )
                    or 0,
                ),
            ]
        )
    elif Role(user.role) is Role.ACCOUNTANT:
        cards.append(
            DashboardMetric(
                key="new_enquiries",
                label="New enquiries",
                value=db.scalar(
                    select(func.count())
                    .select_from(Enquiry)
                    .where(
                        Enquiry.created_at >= _as_utc(start),
                        Enquiry.created_at < _as_utc(end, end=True),
                    )
                )
                or 0,
            )
        )
    elif Role(user.role) in {Role.TEACHER, Role.STUDENT}:
        cards.append(
            DashboardMetric(
                key="published_courses",
                label="Published courses",
                value=db.scalar(
                    select(func.count())
                    .select_from(Course)
                    .where(
                        Course.status == "active",
                        Course.is_published.is_(True),
                    )
                )
                or 0,
            )
        )

    activity: list[DashboardActivity] = []
    if Role(user.role) in roles | {Role.ACCOUNTANT}:
        enquiries = db.scalars(
            select(Enquiry)
            .where(
                Enquiry.created_at >= _as_utc(start),
                Enquiry.created_at < _as_utc(end, end=True),
            )
            .order_by(Enquiry.created_at.desc())
            .limit(8)
        )
        activity.extend(
            DashboardActivity(
                id=enquiry.id,
                kind="enquiry",
                summary="New enquiry received",
                occurred_at=enquiry.created_at,
            )
            for enquiry in enquiries
        )
    if Role(user.role) in roles:
        audit_events = db.scalars(
            select(AuditLog)
            .where(
                AuditLog.occurred_at >= _as_utc(start),
                AuditLog.occurred_at < _as_utc(end, end=True),
            )
            .order_by(AuditLog.occurred_at.desc())
            .limit(8)
        )
        activity.extend(
            DashboardActivity(
                id=event.id,
                kind="audit",
                summary=event.summary,
                occurred_at=event.occurred_at,
            )
            for event in audit_events
        )
    activity.sort(key=lambda event: event.occurred_at, reverse=True)

    return DashboardSummary(
        date_from=start,
        date_to=end,
        metrics=cards,
        activity=activity[:8],
    )


@router.get("/settings/institute", response_model=InstituteSettingsRead)
def get_institute_settings(db: DbSession, _: AdminUser) -> InstituteSettingsRead:
    return _settings_response(_settings_or_defaults(db))


@router.put("/settings/institute", response_model=InstituteSettingsRead)
def update_institute_settings(
    body: InstituteSettingsUpdate,
    db: DbSession,
    actor: SuperAdmin,
) -> InstituteSettingsRead:
    institute = _settings_or_defaults(db)
    if institute is None:
        institute = InstituteSetting(id=1, **body.model_dump())
        db.add(institute)
    else:
        for field, value in body.model_dump().items():
            setattr(institute, field, value)
    db.add(
        AuditLog(
            actor_id=actor.id,
            action="institute.settings.updated",
            entity_type="institute_settings",
            summary="Institute profile updated",
        )
    )
    db.commit()
    db.refresh(institute)
    return _settings_response(institute)


@router.get("/audit", response_model=list[AuditLogRead])
def list_audit_logs(
    db: DbSession,
    _: AdminUser,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[AuditLog]:
    return list(
        db.scalars(
            select(AuditLog)
            .order_by(AuditLog.occurred_at.desc())
            .offset(offset)
            .limit(limit)
        )
    )
