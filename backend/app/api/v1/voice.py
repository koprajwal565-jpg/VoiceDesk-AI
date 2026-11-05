from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_business, get_db
from app.models import Business, VoiceMessage, VoiceSession
from app.schemas.voice import (
    VoiceMessageCreate,
    VoiceMessageResponse,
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
)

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
