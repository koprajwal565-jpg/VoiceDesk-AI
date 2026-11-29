from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

AppointmentStatus = Literal['pending', 'confirmed', 'cancelled', 'completed', 'rescheduled']
ACTIVE_STATUSES = ('pending', 'confirmed', 'rescheduled')


class AppointmentCreate(BaseModel):
    customer_id: UUID
    service: str = Field(min_length=2, max_length=160)
    starts_at: datetime
    ends_at: datetime
    status: AppointmentStatus = 'confirmed'
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator('starts_at', 'ends_at')
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError('Appointment times must include a timezone')
        return value

    @field_validator('service', 'notes')
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator('service')
    @classmethod
    def require_service_name(cls, value: str) -> str:
        if len(value) < 2:
            raise ValueError('Service must contain at least 2 characters')
        return value

    @model_validator(mode='after')
    def validate_interval(self) -> Self:
        if self.ends_at <= self.starts_at:
            raise ValueError('Appointment end must be after its start')
        return self


class AppointmentUpdate(BaseModel):
    customer_id: UUID | None = None
    service: str | None = Field(default=None, min_length=2, max_length=160)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    status: AppointmentStatus | None = None
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator('starts_at', 'ends_at')
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        if value is not None and (value.tzinfo is None or value.utcoffset() is None):
            raise ValueError('Appointment times must include a timezone')
        return value

    @field_validator('customer_id', 'service', 'starts_at', 'ends_at', 'status', mode='before')
    @classmethod
    def reject_null_required_values(cls, value):
        if value is None:
            raise ValueError('This field cannot be null')
        return value

    @field_validator('service', 'notes')
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @model_validator(mode='after')
    def require_update_values(self) -> Self:
        if not self.model_fields_set:
            raise ValueError('Provide at least one field to update')
        if self.service is not None and len(self.service.strip()) < 2:
            raise ValueError('Service must contain at least 2 characters')
        return self


class AppointmentResponse(BaseModel):
    id: str
    customer_id: str
    customer_name: str
    service: str
    starts_at: datetime
    ends_at: datetime
    status: AppointmentStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime


class AppointmentAuditResponse(BaseModel):
    id: UUID
    appointment_id: UUID
    action: str
    actor_user_id: UUID | None
    idempotency_key: str
    details: dict
    created_at: datetime


class AppointmentCancelRequest(BaseModel):
    customer_id: UUID
    customer_phone: str = Field(min_length=7, max_length=40)
    confirmation: Literal[True]
    idempotency_key: str = Field(min_length=8, max_length=120)

    @field_validator('customer_phone', 'idempotency_key')
    @classmethod
    def normalize_request_text(cls, value: str) -> str:
        return value.strip()


class AppointmentRescheduleRequest(AppointmentCancelRequest):
    starts_at: datetime
    ends_at: datetime

    @field_validator('starts_at', 'ends_at')
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError('Appointment times must include a timezone')
        return value

    @model_validator(mode='after')
    def validate_interval(self) -> Self:
        if self.ends_at <= self.starts_at:
            raise ValueError('Appointment end must be after its start')
        return self
