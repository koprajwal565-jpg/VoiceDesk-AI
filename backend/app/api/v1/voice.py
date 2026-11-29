import base64
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_business, get_db
from app.models import Business, VoiceMessage, VoiceSession, VoiceUsageEvent
from app.schemas.voice import (
    VoiceMessageCreate,
    VoiceMessageResponse,
    VoiceAudioTurnResponse,
    VoiceSessionHistoryItem,
    VoiceSessionResponse,
    VoiceTurnResponse,
)
from app.services.voice_receptionist import (
    create_session,
    end_session,
    get_scoped_session,
    history_has_handoff,
    process_message,
    restart_session,
    speech_to_text_provider,
    text_to_speech_provider,
)
from app.services.voice_providers import VoiceProviderUnavailable
from app.core.config import settings
from app.services.usage import reserve_usage

router = APIRouter(prefix='/voice', tags=['voice sessions'])


def message_response(message: VoiceMessage) -> VoiceMessageResponse:
    return VoiceMessageResponse(
        id=message.id,
        role=message.role,
        content=message.content,
        created_at=message.created_at,
    )


def session_response(session: VoiceSession) -> VoiceSessionResponse:
    return VoiceSessionResponse(
        id=session.id,
        business_id=session.business_id,
        customer_id=session.customer_id,
        status=session.status,
        summary=session.summary,
        started_at=session.started_at,
        ended_at=session.ended_at,
        created_at=session.created_at,
        updated_at=session.updated_at,
        messages=[message_response(message) for message in session.messages],
    )


@router.post('/sessions', response_model=VoiceSessionResponse, status_code=status.HTTP_201_CREATED)
def start_voice_session(
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> VoiceSessionResponse:
    return session_response(create_session(db, business))


@router.get('/sessions', response_model=list[VoiceSessionHistoryItem])
def list_voice_sessions(
    limit: int = Query(default=30, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> list[VoiceSessionHistoryItem]:
    sessions = db.scalars(
        select(VoiceSession)
        .where(VoiceSession.business_id == business.id)
        .order_by(VoiceSession.started_at.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [
        VoiceSessionHistoryItem(
            id=session.id,
            customer_id=session.customer_id,
            status=session.status,
            summary=session.summary,
            started_at=session.started_at,
            ended_at=session.ended_at,
            human_handoff=history_has_handoff(session),
        )
        for session in sessions
    ]


@router.get('/sessions/{session_id}', response_model=VoiceSessionResponse)
def get_voice_session(
    session_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> VoiceSessionResponse:
    session = get_scoped_session(db, business.id, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Voice session not found')
    return session_response(session)


@router.post('/sessions/{session_id}/start', response_model=VoiceSessionResponse)
def resume_voice_session(
    session_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> VoiceSessionResponse:
    session = get_scoped_session(db, business.id, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Voice session not found')
    if session.status == 'ended':
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Ended sessions cannot be restarted')
    if session.status in {'interrupted', 'failed'}:
        restart_session(session)
        db.commit()
        db.refresh(session)
    return session_response(session)


@router.post('/sessions/{session_id}/messages', response_model=VoiceTurnResponse)
def send_voice_message(
    session_id: UUID,
    payload: VoiceMessageCreate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> VoiceTurnResponse:
    session = get_scoped_session(db, business.id, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Voice session not found')
    if session.status != 'active':
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Voice session is not active')
    user_message, assistant_message, handoff = process_message(
        db,
        business,
        session,
        payload.content,
    )
    return VoiceTurnResponse(
        session_id=session.id,
        status=session.status,
        user_message=message_response(user_message),
        assistant_message=message_response(assistant_message),
        human_handoff=handoff,
    )


@router.post('/sessions/{session_id}/audio', response_model=VoiceAudioTurnResponse)
async def send_voice_audio(
    session_id: UUID,
    audio: UploadFile = File(...),
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> VoiceAudioTurnResponse:
    session = get_scoped_session(db, business.id, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Voice session not found')
    if session.status != 'active':
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Voice session is not active')
    content_type = (audio.content_type or '').split(';', 1)[0].strip().lower()
    if not content_type:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail='Audio content type is required')
    data = await audio.read(settings.voice_audio_max_bytes + 1)
    if not data or len(data) > settings.voice_audio_max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail='Audio is empty or exceeds the configured size limit',
        )
    estimated_seconds = max(1, (len(data) + 15999) // 16000)
    reserve_usage(
        db,
        business,
        audio_seconds=estimated_seconds,
        stt_seconds=estimated_seconds,
    )
    try:
        transcript = speech_to_text_provider.transcribe(data, content_type)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail=str(exc)) from None
    except VoiceProviderUnavailable:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail='Speech recognition is not available. Use typed input or configure a provider.',
        ) from None
    db.add(
        VoiceUsageEvent(
            business_id=business.id,
            session_id=session.id,
            provider=settings.voice_stt_provider,
            operation='transcription',
            input_units=len(data),
            output_units=len(transcript),
        )
    )
    user_message, assistant_message, handoff = process_message(
        db,
        business,
        session,
        transcript,
    )
    audio_base64 = None
    audio_content_type = None
    speech_available = False
    try:
        reserve_usage(
            db,
            business,
            tts_seconds=max(1, (len(assistant_message.content) + 11) // 12),
        )
        spoken = text_to_speech_provider.synthesize(assistant_message.content)
        audio_base64 = base64.b64encode(spoken).decode('ascii')
        audio_content_type = f'audio/{settings.voice_tts_format}'
        speech_available = True
    except (ValueError, VoiceProviderUnavailable):
        pass
    if speech_available:
        db.add(
            VoiceUsageEvent(
                business_id=business.id,
                session_id=session.id,
                provider=settings.voice_tts_provider,
                operation='synthesis',
                input_units=len(assistant_message.content),
                output_units=len(base64.b64decode(audio_base64)),
            )
        )
        db.commit()
    return VoiceAudioTurnResponse(
        session_id=session.id,
        status=session.status,
        user_message=message_response(user_message),
        assistant_message=message_response(assistant_message),
        human_handoff=handoff,
        transcript=transcript,
        audio_base64=audio_base64,
        audio_content_type=audio_content_type,
        speech_available=speech_available,
    )


@router.post('/sessions/{session_id}/end', response_model=VoiceSessionResponse)
def stop_voice_session(
    session_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> VoiceSessionResponse:
    session = get_scoped_session(db, business.id, session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Voice session not found')
    return session_response(end_session(db, session))
