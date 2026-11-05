from typing import Self

from pydantic import BaseModel, Field, ValidationInfo, field_validator, model_validator


class FAQCreate(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    answer: str = Field(min_length=1, max_length=8000)

    @field_validator('question', 'answer')
    @classmethod
    def normalize_text(cls, value: str, info: ValidationInfo) -> str:
        normalized = value.strip()
        minimum = 3 if info.field_name == 'question' else 1
        if len(normalized) < minimum:
            raise ValueError('Question must contain at least 3 characters' if minimum == 3 else 'Answer cannot be empty')
        return normalized


class FAQUpdate(BaseModel):
    question: str | None = Field(default=None, min_length=3, max_length=500)
    answer: str | None = Field(default=None, min_length=1, max_length=8000)

    @field_validator('question', 'answer')
    @classmethod
    def normalize_text(cls, value: str | None, info: ValidationInfo) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        minimum = 3 if info.field_name == 'question' else 1
        if len(normalized) < minimum:
            raise ValueError('Question must contain at least 3 characters' if minimum == 3 else 'Answer cannot be empty')
        return normalized

    @field_validator('question', 'answer', mode='before')
    @classmethod
    def reject_null_values(cls, value):
        if value is None:
            raise ValueError('This field cannot be null')
        return value

    @model_validator(mode='after')
    def require_update_values(self) -> Self:
        if not self.model_fields_set:
            raise ValueError('Provide at least one field to update')
        return self


class FAQResponse(BaseModel):
    id: str
    question: str
    answer: str
    created_at: str
    updated_at: str
