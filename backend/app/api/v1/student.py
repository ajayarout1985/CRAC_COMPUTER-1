"""Student, teacher, batch, and enrolment management API endpoints."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.api.v1.auth import DbSession, get_current_user, require_roles
from app.core.config import settings
from app.models import BatchStudent, Course as CourseModel, Role, TeacherProfile, User
from app.models.public import InstituteSetting
from app.schemas.student import (
    BatchCreate,
    BatchRead,
    BatchStudentCreate,
    BatchStudentRead,
    BatchUpdate,
    CourseEnrolmentCreate,
    CourseEnrolmentUpdate,
    StudentProfileCreate,
    StudentProfileRead,
    StudentProfileUpdate,
    TeacherProfileCreate,
    TeacherProfileUpdate,
    TeacherProfileRead,
    UserRead,
)
from app.services.student_service import (
    BatchService,
    EnrolmentService,
    StudentService,
    TeacherService,
)

router = APIRouter(prefix="/management", tags=["management"])


# ---- Student Profiles ----

@router.post(
    "/students",
    response_model=StudentProfileRead,
    status_code=201,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def create_student(
    body: StudentProfileCreate,
    db: DbSession,
) -> StudentProfileRead:
    return StudentService.create_student(db, body)


@router.get(
    "/students/{student_id}",
    response_model=StudentProfileRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def get_student(
    student_id: UUID,
    db: DbSession,
) -> StudentProfileRead:
    result = StudentService.get_student(db, student_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")
    return result


@router.get(
    "/students/by-admission/{admission_number}",
    response_model=StudentProfileRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def get_student_by_admission(
    admission_number: str,
    db: DbSession,
) -> StudentProfileRead:
    result = StudentService.get_student_by_admission(db, admission_number)
    if result is None:
        raise HTTPException(status_code=404, detail="Student profile not found.")
    return result


@router.patch(
    "/students/{student_id}",
    response_model=StudentProfileRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def update_student(
    student_id: UUID,
    body: StudentProfileUpdate,
    db: DbSession,
) -> StudentProfileRead:
    return StudentService.update_student(db, student_id, body)


@router.delete(
    "/students/{student_id}",
    status_code=204,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def delete_student(
    student_id: UUID,
    db: DbSession,
) -> None:
    StudentService.delete_student(db, student_id)


# ---- Teacher Profiles ----

@router.post(
    "/teachers",
    response_model=TeacherProfileRead,
    status_code=201,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def create_teacher(
    body: TeacherProfileCreate,
    db: DbSession,
) -> TeacherProfileRead:
    return TeacherService.create_teacher(db, body)


@router.get(
    "/teachers/{teacher_id}",
    response_model=TeacherProfileRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def get_teacher(
    teacher_id: UUID,
    db: DbSession,
) -> TeacherProfileRead:
    result = TeacherService.get_teacher(db, teacher_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Teacher profile not found.")
    return result


@router.patch(
    "/teachers/{teacher_id}",
    response_model=TeacherProfileRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def update_teacher(
    teacher_id: UUID,
    body: TeacherProfileUpdate,
    db: DbSession,
) -> TeacherProfileRead:
    return TeacherService.update_teacher(db, teacher_id, body)


@router.delete(
    "/teachers/{teacher_id}",
    status_code=204,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def delete_teacher(
    teacher_id: UUID,
    db: DbSession,
) -> None:
    TeacherService.delete_teacher(db, teacher_id)


# ---- Batch Management ----

@router.post(
    "/batches",
    response_model=BatchRead,
    status_code=201,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def create_batch(
    body: BatchCreate,
    db: DbSession,
) -> BatchRead:
    return BatchService.create_batch(db, body, course_id=body.course_id)


@router.get(
    "/batches",
    response_model=list[BatchRead],
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def list_batches(
    db: DbSession,
    course_id: UUID | None = Query(default=None),
    teacher_id: UUID | None = Query(default=None),
) -> list[BatchRead]:
    if course_id:
        return BatchService.get_batches_by_course(db, course_id)
    if teacher_id:
        return BatchService.get_batches_by_teacher(db, teacher_id)
    # Default: list all batches
    batches = db.scalars(select(Batch).order_by(Batch.code)).all()
    return [BatchRead.model_validate(b) for b in batches]


@router.get(
    "/batches/{batch_id}",
    response_model=BatchRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def get_batch(
    batch_id: UUID,
    db: DbSession,
) -> BatchRead:
    result = BatchService.get_batch(db, batch_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Batch not found.")
    return result


@router.patch(
    "/batches/{batch_id}",
    response_model=BatchRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def update_batch(
    batch_id: UUID,
    body: BatchUpdate,
    db: DbSession,
) -> BatchRead:
    return BatchService.update_batch(db, batch_id, body)


@router.delete(
    "/batches/{batch_id}",
    status_code=204,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def delete_batch(
    batch_id: UUID,
    db: DbSession,
) -> None:
    BatchService.delete_batch(db, batch_id)


# ---- Enrolment Management ----

@router.post(
    "/enrolments",
    response_model=BatchStudentRead,
    status_code=201,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def enrol_student(
    body: CourseEnrolmentCreate,
    db: DbSession,
) -> BatchStudentRead:
    return EnrolmentService.enrol_student(db, body, student_id=body.student_id)  # type: ignore


@router.get(
    "/enrolments",
    response_model=list[BatchStudentRead],
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def list_enrolments(
    db: DbSession,
    student_id: UUID | None = Query(default=None),
    batch_id: UUID | None = Query(default=None),
) -> list[BatchStudentRead]:
    if student_id:
        return EnrolmentService.get_enrolments_by_student(db, student_id)
    if batch_id:
        return EnrolmentService.get_enrolments_by_batch(db, batch_id)
    # Default: list all
    enrolments = db.scalars(select(BatchStudent).order_by(BatchStudent.id)).all()
    return [BatchStudentRead.model_validate(e) for e in enrolments]


@router.get(
    "/enrolments/{enrolment_id}",
    response_model=BatchStudentRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def get_enrolment(
    enrolment_id: UUID,
    db: DbSession,
) -> BatchStudentRead:
    result = EnrolmentService.get_enrolment(db, enrolment_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Enrolment not found.")
    return result


@router.patch(
    "/enrolments/{enrolment_id}",
    response_model=BatchStudentRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def update_enrolment(
    enrolment_id: UUID,
    body: CourseEnrolmentUpdate,
    db: DbSession,
) -> BatchStudentRead:
    return EnrolmentService.update_enrolment(db, enrolment_id, body)


@router.post(
    "/enrolments/{enrolment_id}/withdraw",
    response_model=BatchStudentRead,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def withdraw_enrolment(
    enrolment_id: UUID,
    db: DbSession,
) -> BatchStudentRead:
    return EnrolmentService.withdraw_enrolment(db, enrolment_id)


@router.get(
    "/enrolments/capacity/{batch_id}",
    response_model=dict,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def check_enrolment_capacity(
    batch_id: UUID,
    db: DbSession,
) -> dict:
    return EnrolmentService.check_batch_capacity(db, batch_id)


# ---- Student Dashboard Summary ----

@router.get(
    "/dashboard/summary",
    response_model=dict,
    dependencies=[Depends(require_roles(Role.ADMIN, Role.SUPER_ADMIN))],
)
def management_dashboard_summary(
    db: DbSession,
    user: Annotated[User, Depends(get_current_user)],
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
) -> dict:
    """Role-scoped dashboard summary for management roles."""
    from datetime import datetime as _datetime, timedelta as _timedelta, timezone as _tz

    from app.models.public import Certificate, Enquiry
    from app.models.user import Role

    start, end = _date_window(date_from, date_to)

    roles = {Role.SUPER_ADMIN, Role.ADMIN}

    result: dict = {"date_from": start, "date_to": end}

    if Role(user.role) in roles:
        # Super admin / Admin metrics
        active_courses = db.scalar(
            select(func.count()).select_from(CourseModel).where(
                CourseModel.status == "active"
            )
        ) or 0
        new_enquiries = db.scalar(
            select(func.count())
            .select_from(Enquiry)
            .where(
                Enquiry.created_at >= start,
                Enquiry.created_at < end,
            )
        ) or 0
        issued_certificates = db.scalar(
            select(func.count()).select_from(Certificate).where(
                Certificate.status == "issued"
            )
        ) or 0
        active_accounts = db.scalar(
            select(func.count()).select_from(User).where(User.is_active.is_(True))
        ) or 0
        result["metrics"] = [
            {"key": "active_courses", "label": "Active courses", "value": active_courses},
            {"key": "new_enquiries", "label": "New enquiries", "value": new_enquiries},
            {"key": "issued_certificates", "label": "Issued certificates", "value": issued_certificates},
            {"key": "active_accounts", "label": "Active accounts", "value": active_accounts},
        ]
    elif Role(user.role) is Role.ACCOUNTANT:
        result["metrics"] = [
            {"key": "new_enquiries", "label": "New enquiries", "value": new_enquiries}
        ]
    elif Role(user.role) in {Role.TEACHER, Role.STUDENT}:
        published_courses = db.scalar(
            select(func.count())
            .select_from(CourseModel)
            .where(
                CourseModel.status == "active",
                CourseModel.is_published.is_(True),
            )
        ) or 0
        result["metrics"] = [
            {"key": "published_courses", "label": "Published courses", "value": published_courses}
        ]

    # Activity feed
    activity = []
    if Role(user.role) in roles | {Role.ACCOUNTANT}:
        enquiries = db.scalars(
            select(Enquiry)
            .where(
                Enquiry.created_at >= start,
                Enquiry.created_at < end,
            )
            .order_by(Enquiry.created_at.desc())
            .limit(8)
        )
        for enquiry in enquiries:
            activity.append(
                {"id": enquiry.id, "kind": "enquiry", "summary": "New enquiry received", "occurred_at": enquiry.created_at}
            )

    result["activity"] = activity[:8]
    return result


def _date_window(date_from: date | None, date_to: date | None) -> tuple[date, date]:
    from datetime import datetime as _datetime, timezone as _tz, timedelta as _timedelta

    today = _datetime.now(_tz.utc).date()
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
