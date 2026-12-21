"""Pydantic schemas for students, teachers, batches, and enrolments."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, validator


class StudentProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None = None
    admission_number: str
    full_name: str
    guardian_name: str | None = None
    date_of_birth: date | None = None
    phone: str
    alternate_phone: str | None = None
    email: str | None = None
    address: str | None = None
    photo: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    joining_date: date
    status: str
    notes: str | None = None

    user: "UserRead | None" = None


class StudentProfileCreate(BaseModel):
    admission_number: str = Field(min_length=3, max_length=32)
    full_name: str = Field(min_length=2, max_length=160)
    guardian_name: str | None = None
    date_of_birth: date | None = None
    phone: str = Field(min_length=7, max_length=32)
    alternate_phone: str | None = None
    email: str | None = None
    address: str | None = None
    photo: str | None = None
    emergency_contact_name: str | None = None
    emergency_contact_phone: str | None = None
    joining_date: date
    status: str = "active"
    notes: str | None = None


class StudentProfileUpdate(BaseModel):
    admission_number: str | None = Field(default=None, max_length=32)
    full_name: str | None = Field(default=None, max_length=160)
    guardian_name: str | None = Field(default=None, max_length=160)
    date_of_birth: date | None = None
    phone: str | None = Field(default=None, max_length=32)
    alternate_phone: str | None = Field(default=None, max_length=32)
    email: str | None = None
    address: str | None = None
    photo: str | None = Field(default=None, max_length=512)
    emergency_contact_name: str | None = Field(default=None, max_length=160)
    emergency_contact_phone: str | None = Field(default=None, max_length=32)
    joining_date: date | None = None
    status: str | None = Field(default=None, max_length=20)
    notes: str | None = None


class BatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    course_id: UUID
    teacher_id: UUID | None = None
    start_date: date
    end_date: date
    schedule: str
    capacity: int
    classroom: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime | None = None

    course: "CourseRead | None" = None
    teacher: "TeacherProfileRead | None" = None


class BatchCreate(BaseModel):
    code: str = Field(min_length=3, max_length=32)
    name: str = Field(min_length=2, max_length=160)
    course_id: UUID
    teacher_id: UUID | None = None
    start_date: date
    end_date: date
    schedule: str
    capacity: int = 30
    classroom: str | None = None


class BatchUpdate(BaseModel):
    code: str | None = Field(default=None, max_length=32)
    name: str | None = Field(default=None, max_length=160)
    teacher_id: UUID | None = Field(default=None)
    start_date: date | None = None
    end_date: date | None = None
    schedule: str | None = Field(default=None)
    capacity: int | None = Field(default=None)
    classroom: str | None = Field(default=None)
    status: str | None = Field(default=None, max_length=20)


class BatchStudentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    batch_id: UUID
    student_id: UUID
    enrolment_date: date
    status: str
    agreed_fee: Decimal
    discount_amount: Decimal
    created_at: datetime
    updated_at: datetime | None = None

    batch: "BatchRead | None" = None
    student: "StudentProfileRead | None" = None


class BatchStudentCreate(BaseModel):
    student_id: UUID
    batch_id: UUID
    enrolment_date: date
    status: str = "active"
    agreed_fee: Decimal = 0.00
    discount_amount: Decimal = 0.00


class TeacherProfileRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID | None = None
    full_name: str
    phone: str
    email: str | None = None
    designation: str | None = None
    joining_date: date
    employment_status: str
    address: str | None = None
    created_at: datetime
    updated_at: datetime | None = None

    user: "UserRead | None" = None


class TeacherProfileCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=7, max_length=32)
    email: str | None = None
    designation: str | None = None
    joining_date: date


class TeacherProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, max_length=160)
    phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=254)
    designation: str | None = Field(default=None, max_length=120)
    joining_date: date | None = None
    employment_status: str | None = Field(default=None, max_length=20)
    address: str | None = Field(default=None, max_length=512)


class CourseEnrolmentCreate(BaseModel):
    """Create or update a student's enrolment in a batch."""

    batch_id: UUID
    agreed_fee: Decimal = Field(default=0.00, ge=0)
    discount_amount: Decimal = Field(default=0.00, ge=0)
    status: str = "active"


class CourseEnrolmentUpdate(BaseModel):
    """Update an existing enrolment."""

    agreed_fee: Decimal | None = Field(default=None, ge=0)
    discount_amount: Decimal | None = Field(default=None, ge=0)
    status: str | None = Field(default=None, max_length=20)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    role: str
    is_active: bool
