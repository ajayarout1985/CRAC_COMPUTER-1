"""Service layer for student, teacher, batch, and enrolment operations."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import verify_password_or_dummy
from app.models import BatchStudent, Batch, StudentProfile, TeacherProfile, User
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


class StudentService:
    """Service for student profile CRUD operations."""

    @staticmethod
    def create_student(db: Session, body: StudentProfileCreate, user_id: UUID | None = None) -> StudentProfileRead:
        # Check admission number uniqueness
        existing = db.scalar(
            select(StudentProfile).where(StudentProfile.admission_number == body.admission_number)
        )
        if existing:
            raise HTTPException(status_code=409, detail="Admission number already exists.")

        # If user_id provided, check that user exists and doesn't already have a student profile
        if user_id:
            existing_user_profile = db.scalar(
                select(StudentProfile).where(StudentProfile.user_id == user_id)
            )
            if existing_user_profile:
                raise HTTPException(status_code=409, detail="User already has a student profile.")

        student = StudentProfile(
            user_id=user_id,
            admission_number=body.admission_number,
            full_name=body.full_name,
            guardian_name=body.guardian_name,
            date_of_birth=body.date_of_birth,
            phone=body.phone,
            alternate_phone=body.alternate_phone,
            email=body.email,
            address=body.address,
            photo=body.photo,
            emergency_contact_name=body.emergency_contact_name,
            emergency_contact_phone=body.emergency_contact_phone,
            joining_date=body.joining_date,
            status=body.status,
            notes=body.notes,
        )
        db.add(student)
        db.commit()
        db.refresh(student)
        return StudentProfileRead.model_validate(student)

    @staticmethod
    def get_student(db: Session, student_id: UUID) -> StudentProfileRead | None:
        student = db.get(StudentProfile, student_id)
        if student is None:
            return None
        return StudentProfileRead.model_validate(student)

    @staticmethod
    def get_student_by_admission(db: Session, admission_number: str) -> StudentProfileRead | None:
        student = db.scalar(
            select(StudentProfile).where(StudentProfile.admission_number == admission_number)
        )
        if student is None:
            return None
        return StudentProfileRead.model_validate(student)

    @staticmethod
    def update_student(db: Session, student_id: UUID, body: StudentProfileUpdate) -> StudentProfileRead:
        student = db.get(StudentProfile, student_id)
        if student is None:
            raise HTTPException(status_code=404, detail="Student profile not found.")

        update_data = body.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(student, field, value)

        db.add(student)
        db.commit()
        db.refresh(student)
        return StudentProfileRead.model_validate(student)

    @staticmethod
    def delete_student(db: Session, student_id: UUID) -> None:
        student = db.get(StudentProfile, student_id)
        if student is None:
            raise HTTPException(status_code=404, detail="Student profile not found.")
        db.delete(student)
        db.commit()


class TeacherService:
    """Service for teacher profile CRUD operations."""

    @staticmethod
    def create_teacher(db: Session, body: TeacherProfileCreate, user_id: UUID | None = None) -> TeacherProfileRead:
        # Check that user_id doesn't already have a teacher profile
        if user_id:
            existing = db.scalar(
                select(TeacherProfile).where(TeacherProfile.user_id == user_id)
            )
            if existing:
                raise HTTPException(status_code=409, detail="User already has a teacher profile.")

        teacher = TeacherProfile(
            user_id=user_id,
            full_name=body.full_name,
            phone=body.phone,
            email=body.email,
            designation=body.designation,
            joining_date=body.joining_date,
            employment_status=body.employment_status or "active",
            address=body.address,
        )
        db.add(teacher)
        db.commit()
        db.refresh(teacher)
        return TeacherProfileRead.model_validate(teacher)

    @staticmethod
    def get_teacher(db: Session, teacher_id: UUID) -> TeacherProfileRead | None:
        teacher = db.get(TeacherProfile, teacher_id)
        if teacher is None:
            return None
        return TeacherProfileRead.model_validate(teacher)

    @staticmethod
    def update_teacher(db: Session, teacher_id: UUID, body: TeacherProfileUpdate) -> TeacherProfileRead:
        teacher = db.get(TeacherProfile, teacher_id)
        if teacher is None:
            raise HTTPException(status_code=404, detail="Teacher profile not found.")

        update_data = body.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(teacher, field, value)

        db.add(teacher)
        db.commit()
        db.refresh(teacher)
        return TeacherProfileRead.model_validate(teacher)

    @staticmethod
    def delete_teacher(db: Session, teacher_id: UUID) -> None:
        teacher = db.get(TeacherProfile, teacher_id)
        if teacher is None:
            raise HTTPException(status_code=404, detail="Teacher profile not found.")
        db.delete(teacher)
        db.commit()


class BatchService:
    """Service for batch management operations."""

    @staticmethod
    def create_batch(db: Session, body: BatchCreate, course_id: UUID) -> BatchRead:
        # Verify course exists
        from app.models.public import Course as CourseModel
        course = db.get(CourseModel, course_id)
        if course is None:
            raise HTTPException(status_code=404, detail="Course not found.")

        batch = Batch(
            code=body.code,
            name=body.name,
            course_id=course_id,
            teacher_id=body.teacher_id,
            start_date=body.start_date,
            end_date=body.end_date,
            schedule=body.schedule,
            capacity=body.capacity,
            classroom=body.classroom,
            status=body.status or "active",
        )
        db.add(batch)
        db.commit()
        db.refresh(batch)
        return BatchRead.model_validate(batch)

    @staticmethod
    def get_batch(db: Session, batch_id: UUID) -> BatchRead | None:
        batch = db.get(Batch, batch_id)
        if batch is None:
            return None
        return BatchRead.model_validate(batch)

    @staticmethod
    def update_batch(db: Session, batch_id: UUID, body: BatchUpdate) -> BatchRead:
        batch = db.get(Batch, batch_id)
        if batch is None:
            raise HTTPException(status_code=404, detail="Batch not found.")

        update_data = body.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(batch, field, value)

        db.add(batch)
        db.commit()
        db.refresh(batch)
        return BatchRead.model_validate(batch)

    @staticmethod
    def delete_batch(db: Session, batch_id: UUID) -> None:
        batch = db.get(Batch, batch_id)
        if batch is None:
            raise HTTPException(status_code=404, detail="Batch not found.")
        # Check for existing enrolments - prevent deletion if students enrolled
        existing = db.scalar(
            select(BatchStudent).where(BatchStudent.batch_id == batch_id)
        )
        if existing:
            raise HTTPException(
                status_code=409,
                detail="Cannot delete batch with existing enrolments. Archive it instead.",
            )
        db.delete(batch)
        db.commit()

    @staticmethod
    def get_batches_by_course(db: Session, course_id: UUID) -> list[BatchRead]:
        from app.models.public import Course as CourseModel
        course = db.get(CourseModel, course_id)
        if course is None:
            return []
        batches = db.scalars(
            select(Batch).where(Batch.course_id == course_id).order_by(Batch.code)
        ).all()
        return [BatchRead.model_validate(b) for b in batches]

    @staticmethod
    def get_batches_by_teacher(db: Session, teacher_id: UUID) -> list[BatchRead]:
        batches = db.scalars(
            select(Batch).where(Batch.teacher_id == teacher_id).order_by(Batch.code)
        ).all()
        return [BatchRead.model_validate(b) for b in batches]


class EnrolmentService:
    """Service for enrolment management operations."""

    @staticmethod
    def enrol_student(db: Session, body: CourseEnrolmentCreate, student_id: UUID) -> BatchStudentRead:
        # Verify batch exists and has capacity
        batch = db.get(Batch, body.batch_id)
        if batch is None:
            raise HTTPException(status_code=404, detail="Batch not found.")

        if batch.status != "active":
            raise HTTPException(status_code=400, detail="Batch is not active.")

        # Check capacity using func.count
        from sqlalchemy import func as sa_func
        count_result = db.scalar(
            select(sa_func.count(BatchStudent.id))
            .where(
                BatchStudent.batch_id == body.batch_id,
                BatchStudent.status == "active",
            )
        )
        current = count_result if count_result is not None else 0

        if current >= (batch.capacity or 0):
            raise HTTPException(
                status_code=409,
                detail=f"Batch is at full capacity ({batch.capacity}). Authorized override required.",
            )

        # Verify student exists
        student = db.get(StudentProfile, student_id)
        if student is None:
            raise HTTPException(status_code=404, detail="Student profile not found.")

        enrolment = BatchStudent(
            batch_id=body.batch_id,
            student_id=student_id,
            enrolment_date=date.today(),
            status=body.status or "active",
            agreed_fee=body.agreed_fee if body.agreed_fee is not None else Decimal("0.00"),
            discount_amount=body.discount_amount if body.discount_amount is not None else Decimal("0.00"),
        )
        db.add(enrolment)
        db.commit()
        db.refresh(enrolment)
        return BatchStudentRead.model_validate(enrolment)

    @staticmethod
    def update_enrolment(
        db: Session, enrolment_id: UUID, body: CourseEnrolmentUpdate
    ) -> BatchStudentRead | None:
        enrolment = db.get(BatchStudent, enrolment_id)
        if enrolment is None:
            raise HTTPException(status_code=404, detail="Enrolment not found.")

        update_data = body.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(enrolment, field, value)

        db.add(enrolment)
        db.commit()
        db.refresh(enrolment)
        return BatchStudentRead.model_validate(enrolment)

    @staticmethod
    def get_enrolment(db: Session, enrolment_id: UUID) -> BatchStudentRead | None:
        enrolment = db.get(BatchStudent, enrolment_id)
        if enrolment is None:
            return None
        return BatchStudentRead.model_validate(enrolment)

    @staticmethod
    def get_enrolments_by_student(db: Session, student_id: UUID) -> list[BatchStudentRead]:
        enrolments = db.scalars(
            select(BatchStudent).where(BatchStudent.student_id == student_id)
            .order_by(BatchStudent.batch_id)
        ).all()
        return [BatchStudentRead.model_validate(e) for e in enrolments]

    @staticmethod
    def get_enrolments_by_batch(db: Session, batch_id: UUID) -> list[BatchStudentRead]:
        enrolments = db.scalars(
            select(BatchStudent).where(BatchStudent.batch_id == batch_id)
            .order_by(BatchStudent.student_id)
        ).all()
        return [BatchStudentRead.model_validate(e) for e in enrolments]

    @staticmethod
    def withdraw_enrolment(db: Session, enrolment_id: UUID) -> BatchStudentRead:
        """Withdraw a student from a batch (soft delete - set status to withdrawn)."""
        enrolment = db.get(BatchStudent, enrolment_id)
        if enrolment is None:
            raise HTTPException(status_code=404, detail="Enrolment not found.")

        enrolment.status = "withdrawn"
        db.add(enrolment)
        db.commit()
        db.refresh(enrolment)
        return BatchStudentRead.model_validate(enrolment)

    @staticmethod
    def check_batch_capacity(db: Session, batch_id: UUID) -> dict[str, Any]:
        """Check current enrolment count vs capacity for a batch."""
        batch = db.get(Batch, batch_id)
        if batch is None:
            raise HTTPException(status_code=404, detail="Batch not found.")

        from sqlalchemy import func as sa_func
        current = db.scalar(
            select(sa_func.count(BatchStudent.id))
            .where(
                BatchStudent.batch_id == batch_id,
                BatchStudent.status == "active",
            )
        )

        return {
            "batch_id": str(batch_id),
            "batch_code": batch.code,
            "capacity": batch.capacity,
            "current_enrolled": current or 0,
            "available_slots": (batch.capacity or 0) - (current or 0),
            "at_capacity": (current or 0) >= (batch.capacity or 0),
        }
