from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

HandoffStatus = Literal['pending', 'assigned', 'in_progress', 'resolved', 'rejected', 'closed']
HandoffPriority = Literal['low', 'normal', 'high', 'urgent']


class HandoffStaffCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: str = Field(min_length=3, max_length=320)
    role: str = Field(default='staff', min_length=2, max_length=80)

    @field_validator('name', 'email', 'role')
    @classmethod
    def normalize_text(cls, value: str) -> str:
        return value.strip()


class HandoffStaffResponse(HandoffStaffCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    is_active: bool


class HandoffCreate(BaseModel):
    subject: str = Field(min_length=2, max_length=240)
    reason: str = Field(min_length=2, max_length=4000)
    priority: HandoffPriority = 'normal'
    session_id: UUID | None = None
    customer_id: UUID | None = None

    @field_validator('subject', 'reason')
    @classmethod
    def normalize_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError('This field cannot be blank')
        return value


class HandoffUpdate(BaseModel):
    status: HandoffStatus | None = None
    priority: HandoffPriority | None = None
    assigned_staff_id: UUID | None = None


class HandoffResponse(BaseModel):
    id: UUID
    session_id: UUID | None
    customer_id: UUID | None
    assigned_staff_id: UUID | None
    status: HandoffStatus
    priority: HandoffPriority
    subject: str
    reason: str
    created_at: datetime
    updated_at: datetime
    customer_name: str | None = None
    customer_phone: str | None = None
    customer_email: str | None = None
    assigned_staff_name: str | None = None
    context_messages: list[dict] = Field(default_factory=list)


class HandoffHistoryResponse(BaseModel):
    id: UUID
    event_type: str
    actor_user_id: UUID | None
    details: dict
    created_at: datetime


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    handoff_request_id: UUID | None
    title: str
    body: str
    read_at: datetime | None
    created_at: datetime
