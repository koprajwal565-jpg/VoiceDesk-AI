from datetime import time
from typing import Self
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class DayHours(BaseModel):
    closed: bool = True
    open: time | None = None
    close: time | None = None

    @model_validator(mode='after')
    def validate_hours(self) -> Self:
        if self.closed:
            if self.open is not None or self.close is not None:
                raise ValueError('Closed days cannot have opening or closing times')
        elif self.open is None or self.close is None or self.open >= self.close:
            raise ValueError('Open days need a valid opening time before closing time')
        return self


WorkingHours = dict[str, DayHours]
VALID_DAYS = {'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'}


class BusinessUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    industry: str | None = Field(default=None, min_length=2, max_length=80)
    description: str | None = Field(default=None, max_length=4000)
    contact_phone: str | None = Field(default=None, max_length=40)
    contact_email: EmailStr | None = None
    address: str | None = Field(default=None, max_length=1000)
    timezone: str | None = Field(default=None, min_length=1, max_length=80)
    working_hours: WorkingHours | None = None

    @field_validator('timezone', 'working_hours', mode='before')
    @classmethod
    def reject_null_patch_values(cls, value):
        if value is None:
            raise ValueError('This field cannot be null')
        return value

    @field_validator('name', 'industry', 'description', 'contact_phone', 'address')
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip() or None

    @field_validator('name', 'industry')
    @classmethod
    def require_nonempty_required_text(cls, value: str | None) -> str:
        if value is None or len(value.strip()) < 2:
            raise ValueError('This field must contain at least 2 characters')
        return value.strip()

    @field_validator('name', 'industry', mode='before')
    @classmethod
    def reject_null_required_text(cls, value):
        if value is None:
            raise ValueError('This field cannot be null')
        return value

    @field_validator('contact_email', mode='before')
    @classmethod
    def allow_clearing_email(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator('timezone')
    @classmethod
    def validate_timezone(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                ZoneInfo(value)
            except ZoneInfoNotFoundError as exc:
                raise ValueError('Use a valid IANA timezone, such as America/Chicago') from exc
        return value

    @field_validator('working_hours')
    @classmethod
    def validate_days(cls, value: WorkingHours | None) -> WorkingHours | None:
        if value is not None and not set(value).issubset(VALID_DAYS):
            raise ValueError('Working hours keys must be weekday names')
        return value

    @model_validator(mode='after')
    def require_update_values(self) -> Self:
        if not self.model_fields_set:
            raise ValueError('Provide at least one field to update')
        return self


class BusinessResponse(BaseModel):
    id: str
    name: str
    industry: str
    description: str | None
    contact_phone: str | None
    contact_email: str | None
    address: str | None
    timezone: str
    working_hours: dict
    plan: str = 'free'


class ReceptionistUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    greeting_message: str | None = Field(default=None, min_length=2, max_length=1000)
    language: str | None = Field(default=None, min_length=2, max_length=80)
    tone: str | None = Field(default=None, min_length=2, max_length=80)
    instructions: str | None = Field(default=None, max_length=5000)
    is_available: bool | None = None

    @field_validator('instructions', 'is_available', mode='before')
    @classmethod
    def reject_null_patch_values(cls, value):
        if value is None:
            raise ValueError('This field cannot be null')
        return value

    @field_validator('name', 'greeting_message', 'language', 'tone', 'instructions')
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip()

    @field_validator('name', 'greeting_message', 'language', 'tone')
    @classmethod
    def require_nonempty_required_text(cls, value: str | None) -> str:
        if value is None or len(value.strip()) < 2:
            raise ValueError('This field must contain at least 2 characters')
        return value.strip()

    @field_validator('name', 'greeting_message', 'language', 'tone', mode='before')
    @classmethod
    def reject_null_required_text(cls, value):
        if value is None:
            raise ValueError('This field cannot be null')
        return value

    @model_validator(mode='after')
    def require_update_values(self) -> Self:
        if not self.model_fields_set:
            raise ValueError('Provide at least one field to update')
        return self


class ReceptionistResponse(BaseModel):
    id: str
    name: str
    greeting_message: str
    language: str
    tone: str
    instructions: str
    is_available: bool
