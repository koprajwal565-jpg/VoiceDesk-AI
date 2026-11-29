from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

VoiceSessionStatus = Literal['active', 'ended', 'interrupted', 'failed']
VoiceMessageRole = Literal['user', 'assistant', 'system']


class VoiceMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)

    @field_validator('content')
    @classmethod
    def require_nonblank_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError('Message cannot be blank')
        return value


class VoiceMessageResponse(BaseModel):
    id: UUID
    role: VoiceMessageRole
    content: str
    created_at: datetime


class VoiceSessionResponse(BaseModel):
    id: UUID
    business_id: UUID
    customer_id: UUID | None
    status: VoiceSessionStatus
    summary: str | None
    started_at: datetime
    ended_at: datetime | None
    created_at: datetime
    updated_at: datetime
    messages: list[VoiceMessageResponse] = Field(default_factory=list)


class VoiceSessionHistoryItem(BaseModel):
    id: UUID
    customer_id: UUID | None
    status: VoiceSessionStatus
    summary: str | None
    started_at: datetime
    ended_at: datetime | None
    human_handoff: bool


class VoiceTurnResponse(BaseModel):
    session_id: UUID
    status: VoiceSessionStatus
    user_message: VoiceMessageResponse
    assistant_message: VoiceMessageResponse
    human_handoff: bool


class VoiceAudioTurnResponse(VoiceTurnResponse):
    transcript: str
    audio_base64: str | None = None
    audio_content_type: str | None = None
    speech_available: bool = False
