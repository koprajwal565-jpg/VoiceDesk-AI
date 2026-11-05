from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from typing import Self


class CustomerCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    phone: str | None = Field(default=None, max_length=40)
    email: EmailStr | None = None
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator('name', 'phone', 'notes')
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator('name')
    @classmethod
    def require_customer_name(cls, value: str | None) -> str:
        if value is None or len(value.strip()) < 2:
            raise ValueError('Customer name must contain at least 2 characters')
        return value.strip()

    @field_validator('email', mode='before')
    @classmethod
    def allow_empty_email(cls, value):
        return None if isinstance(value, str) and not value.strip() else value


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    phone: str | None = Field(default=None, max_length=40)
    email: EmailStr | None = None
    notes: str | None = Field(default=None, max_length=4000)

    @field_validator('name', 'phone', 'notes')
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator('name', mode='before')
    @classmethod
    def reject_null_name(cls, value):
        if value is None:
            raise ValueError('Customer name cannot be null')
        return value

    @field_validator('name')
    @classmethod
    def require_customer_name(cls, value: str | None) -> str:
        if value is None or len(value.strip()) < 2:
            raise ValueError('Customer name must contain at least 2 characters')
        return value.strip()

    @field_validator('email', mode='before')
    @classmethod
    def allow_empty_email(cls, value):
        return None if isinstance(value, str) and not value.strip() else value

    @model_validator(mode='after')
    def require_update_values(self) -> Self:
        if not self.model_fields_set:
            raise ValueError('Provide at least one field to update')
        return self


class CustomerResponse(BaseModel):
    id: str
    name: str
    phone: str | None
    email: str | None
    notes: str | None
    created_at: str
    updated_at: str
