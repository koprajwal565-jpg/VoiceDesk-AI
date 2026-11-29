import re
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.models import (
    Appointment,
    Business,
    Customer,
    FAQ,
    ReceptionistSettings,
    VoiceMessage,
    VoiceSession,
    VoiceUsageEvent,
)
from app.models import HandoffHistory, HandoffRequest, InAppNotification
from app.services.appointment_tools import is_slot_available, lock_business
from app.services.usage import reserve_usage
from app.services.voice_providers import (
    AssistantTurn,
    LanguageModelProvider,
    MockLanguageModelProvider,
    MockRealtimeSessionManager,
    MockSpeechToTextProvider,
    MockTextToSpeechProvider,
    RealtimeSessionManager,
    VoicePrompt,
    VoiceProviderUnavailable,
)
from app.services.localai_voice import (
    LocalAILanguageModelProvider,
    LocalAISpeechToTextProvider,
    LocalAITextToSpeechProvider,
    build_localai_client,
)

localai_client = build_localai_client()
language_model_provider: LanguageModelProvider = (
    LocalAILanguageModelProvider(localai_client, settings.localai_llm_model)
    if settings.voice_llm_provider == 'localai'
    else MockLanguageModelProvider()
)
speech_to_text_provider = (
    LocalAISpeechToTextProvider(
        localai_client,
        settings.localai_stt_model,
        settings.voice_language,
        settings.voice_audio_max_bytes,
    )
    if settings.voice_stt_provider == 'localai'
    else MockSpeechToTextProvider()
)
text_to_speech_provider = (
    LocalAITextToSpeechProvider(
        localai_client,
        settings.localai_tts_model,
        settings.voice_tts_name,
        settings.voice_tts_speed,
        settings.voice_tts_format,
    )
    if settings.voice_tts_provider == 'localai'
    else MockTextToSpeechProvider()
)
realtime_session_manager: RealtimeSessionManager = MockRealtimeSessionManager()


def get_scoped_session(db: Session, business_id: UUID, session_id: UUID) -> VoiceSession | None:
    return db.scalar(
        select(VoiceSession)
        .options(selectinload(VoiceSession.messages))
        .where(VoiceSession.id == session_id, VoiceSession.business_id == business_id)
    )


def create_session(db: Session, business: Business) -> VoiceSession:
    reserve_usage(db, business, receptionist_sessions=1)
    receptionist = db.scalar(
        select(ReceptionistSettings).where(ReceptionistSettings.business_id == business.id)
    )
    if receptionist is None:
        receptionist = ReceptionistSettings(business_id=business.id)
        db.add(receptionist)
        db.flush()
    session = VoiceSession(business_id=business.id, status='active')
    db.add(session)
    db.flush()
    greeting = (
        f'{receptionist.greeting_message} You are speaking with {business.name}. '
        f'I am {receptionist.name}, and my configured style is {receptionist.tone}.'
    )
    db.add(
        VoiceMessage(
            session_id=session.id,
            business_id=business.id,
            role='assistant',
            content=greeting,
        )
    )
    db.commit()
    db.refresh(session)
    realtime_session_manager.start(str(session.id))
    return session


def restart_session(session: VoiceSession) -> None:
    session.status = 'active'
    session.ended_at = None
    realtime_session_manager.start(str(session.id))


def end_session(db: Session, session: VoiceSession) -> VoiceSession:
    if session.status == 'active':
        now = datetime.now(timezone.utc)
        session.status = 'ended'
        session.ended_at = now
        caller_turns = sum(message.role == 'user' for message in session.messages)
        session.summary = f'Mock receptionist session ended after {caller_turns} caller message(s).'
        db.commit()
        db.refresh(session)
        realtime_session_manager.stop(str(session.id))
    return session


def process_message(
    db: Session,
    business: Business,
    session: VoiceSession,
    content: str,
) -> tuple[VoiceMessage, VoiceMessage, bool]:
    reserve_usage(
        db,
        business,
        ai_requests=1,
        tokens=max(1, len(content.strip()) // 4),
    )
    user_message = VoiceMessage(
        session_id=session.id,
        business_id=business.id,
        role='user',
        content=content.strip(),
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)

    receptionist = db.scalar(
        select(ReceptionistSettings).where(ReceptionistSettings.business_id == business.id)
    )
    if receptionist is None:
        receptionist = ReceptionistSettings(business_id=business.id)
    faqs = db.scalars(select(FAQ).where(FAQ.business_id == business.id)).all()
    try:
        turn = language_model_provider.respond(
            content,
            VoicePrompt(business, receptionist, faqs, dict(session.workflow_state or {})),
        )
        db.add(
            VoiceUsageEvent(
                business_id=business.id,
                session_id=session.id,
                provider=settings.voice_llm_provider,
                operation='chat',
                input_units=len(content),
                output_units=len(turn.text),
            )
        )
    except (TimeoutError, VoiceProviderUnavailable):
        return _interrupt_for_provider_failure(db, session, user_message)

    turn = _guard_provider_turn(turn, content, dict(session.workflow_state or {}))
    reply, handoff = _apply_receptionist_turn(db, business, session, turn)
    assistant_message = VoiceMessage(
        session_id=session.id,
        business_id=business.id,
        role='assistant',
        content=reply,
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    db.refresh(session)
    return user_message, assistant_message, handoff


def _guard_provider_turn(turn: AssistantTurn, message: str, workflow_state: dict) -> AssistantTurn:
    if turn.intent == 'confirm_booking':
        explicit_confirmation = message.strip().casefold() in {
            'confirm',
            'confirm booking',
            'yes, book it',
        }
        if not isinstance(workflow_state.get('pending_booking'), dict) or not explicit_confirmation:
            return AssistantTurn(
                'I can only submit a pending booking after you explicitly reply CONFIRM.',
                intent='clarify',
            )
    if turn.intent == 'save_contact' and not workflow_state.get('collecting_contact'):
        return AssistantTurn(
            'Please request a follow-up and provide your contact details before I can save them.',
            intent='clarify',
        )
    if turn.intent == 'handoff' and not turn.human_handoff:
        return AssistantTurn(turn.text, intent='handoff', human_handoff=True)
    return turn


def _interrupt_for_provider_failure(
    db: Session,
    session: VoiceSession,
    user_message: VoiceMessage,
) -> tuple[VoiceMessage, VoiceMessage, bool]:
    session.status = 'interrupted'
    session.workflow_state = dict(session.workflow_state or {})
    session.workflow_state.pop('pending_booking', None)
    session.workflow_state.pop('collecting_contact', None)
    assistant_message = VoiceMessage(
        session_id=session.id,
        business_id=session.business_id,
        role='assistant',
        content='I could not process that message. The mock session was interrupted; please start again or contact the business.',
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)
    realtime_session_manager.stop(str(session.id))
    return user_message, assistant_message, False


def _apply_receptionist_turn(
    db: Session,
    business: Business,
    session: VoiceSession,
    turn: AssistantTurn,
) -> tuple[str, bool]:
    state = dict(session.workflow_state or {})
    if turn.intent == 'faq':
        if turn.source_faq_id is None:
            return _unverified_answer(business), False
        try:
            faq_id = UUID(turn.source_faq_id)
        except ValueError:
            return _unverified_answer(business), False
        faq = db.scalar(
            select(FAQ).where(
                FAQ.id == faq_id,
                FAQ.business_id == business.id,
            )
        )
        return (faq.answer, False) if faq is not None else (_unverified_answer(business), False)
    if turn.intent in {'answer', 'clarify'}:
        return _unverified_answer(business), False
    if turn.intent == 'check_booking':
        booking, error = _validate_booking(turn.booking or {})
        if error:
            return error, False
        if not is_slot_available(db, business, booking['starts_at'], booking['ends_at']):
            state.pop('pending_booking', None)
            session.workflow_state = state
            return (
                'I could not verify that exact time as available during the configured business hours. Please suggest another time or ask the team for help.',
                False,
            )
        customer = _customer_by_phone(db, business.id, booking['phone'])
        if customer is not None and customer.name.casefold() != booking['name'].casefold():
            return (
                'I could not match the provided name to that existing contact. I will not change or book against that customer record; please ask the business team to verify it.',
                True,
            )
        state['pending_booking'] = {
            **booking,
            'starts_at': booking['starts_at'].isoformat(),
            'ends_at': booking['ends_at'].isoformat(),
            'customer_id': str(customer.id) if customer else None,
        }
        session.workflow_state = state
        return (
            'That requested interval appears open. No appointment has been created yet. Reply CONFIRM to recheck availability and submit this booking.',
            False,
        )

    if turn.intent == 'confirm_booking':
        pending = state.get('pending_booking')
        if not isinstance(pending, dict):
            return 'There is no pending booking to confirm. Please provide a new exact booking request.', False
        booking, error = _validate_booking(pending)
        if error:
            state.pop('pending_booking', None)
            session.workflow_state = state
            return error, False
        lock_business(db, business.id)
        if not is_slot_available(db, business, booking['starts_at'], booking['ends_at']):
            state.pop('pending_booking', None)
            session.workflow_state = state
            return (
                'That time is no longer available or is outside configured business hours. No appointment was created. Please request another time.',
                False,
            )
        customer = _customer_by_phone(db, business.id, booking['phone'])
        if customer is not None and customer.name.casefold() != booking['name'].casefold():
            state.pop('pending_booking', None)
            session.workflow_state = state
            return 'I could not verify the contact details, so no appointment was created. Please ask the business team for help.', True
        if customer is None:
            customer = Customer(
                business_id=business.id,
                name=booking['name'],
                phone=booking['phone'],
            )
            db.add(customer)
            db.flush()
        appointment = Appointment(
            business_id=business.id,
            customer_id=customer.id,
            service=booking['service'],
            starts_at=booking['starts_at'],
            ends_at=booking['ends_at'],
            status='confirmed',
        )
        db.add(appointment)
        db.flush()
        session.customer_id = customer.id
        state.pop('pending_booking', None)
        session.workflow_state = state
        return (
            f'Your {appointment.service} appointment is confirmed for {appointment.starts_at.isoformat()}.',
            False,
        )

    if turn.intent == 'collect_contact':
        state['collecting_contact'] = True
        session.workflow_state = state
        return (
            'I can request a follow-up. Please provide your name, phone number, and reason for the request.',
            False,
        )
    elif turn.intent == 'save_contact':
        contact = turn.contact or {}
        name = str(contact.get('name', '')).strip()
        phone = str(contact.get('phone', '')).strip()
        purpose = str(contact.get('purpose', '')).strip()
        if not name or not phone or not purpose or len(name) > 160 or len(phone) > 40 or len(purpose) > 1000:
            return 'I could not save those details. Please provide a valid name, phone number, and short reason.', False
        customer = _customer_by_phone(db, business.id, phone)
        if customer is not None and customer.name.casefold() != name.casefold():
            return 'I could not verify the contact details against the existing customer record, so I did not change it. Please ask the business team for help.', True
        if customer is None:
            customer = Customer(
                business_id=business.id,
                name=name,
                phone=phone,
                notes=f'Voice follow-up requested: {purpose}',
            )
            db.add(customer)
            db.flush()
        else:
            customer.notes = f'{customer.notes or ""}\nVoice follow-up requested: {purpose}'.strip()
        session.customer_id = customer.id
        handoff_id = _create_handoff_request(
            db,
            business,
            session,
            customer.id,
            'Customer follow-up requested',
            purpose,
        )
        state['handoff_request_id'] = handoff_id
        state.pop('collecting_contact', None)
        session.workflow_state = state
        return (
            'Your contact details and follow-up request are saved for this business team.',
            False,
        )
    elif turn.human_handoff:
        handoff_id = _create_handoff_request(
            db,
            business,
            session,
            session.customer_id,
            'Human follow-up requested',
            turn.text,
        )
        state['handoff_request_id'] = handoff_id
        state['human_handoff_requested'] = True
        session.workflow_state = state
        return (
            'I will flag this request for the business team. This mock does not transfer calls or notify staff.',
            True,
        )
    if turn.intent == 'collect_booking':
        return (
            'To request a booking, provide exact start and end times with timezone, service, full name, and phone. No appointment has been created.',
            False,
        )
    return turn.text, turn.human_handoff


def _create_handoff_request(
    db: Session,
    business: Business,
    session: VoiceSession,
    customer_id: UUID | None,
    subject: str,
    reason: str,
) -> str:
    existing = (session.workflow_state or {}).get('handoff_request_id')
    if isinstance(existing, str):
        return existing
    handoff = HandoffRequest(
        business_id=business.id,
        session_id=session.id,
        customer_id=customer_id,
        subject=subject[:240],
        reason=reason[:4000],
        priority='normal',
    )
    db.add(handoff)
    db.flush()
    db.add(
        HandoffHistory(
            business_id=business.id,
            handoff_request_id=handoff.id,
            event_type='created',
            details={'source': 'voice_session'},
        )
    )
    db.add(
        InAppNotification(
            business_id=business.id,
            handoff_request_id=handoff.id,
            title='New voice handoff request',
            body=handoff.subject,
        )
    )
    return str(handoff.id)


def _unverified_answer(business: Business) -> str:
    return (
        f'I could not verify an answer from {business.name}’s saved information. '
        'Would you like me to ask for more detail or flag this for the business team?'
    )


def _validate_booking(values: dict) -> tuple[dict | None, str | None]:
    try:
        starts_at = datetime.fromisoformat(str(values.get('starts_at', '')))
        ends_at = datetime.fromisoformat(str(values.get('ends_at', '')))
    except ValueError:
        return None, 'Please provide valid ISO start and end date/times with a timezone. No appointment was created.'
    if starts_at.tzinfo is None or starts_at.utcoffset() is None or ends_at.tzinfo is None or ends_at.utcoffset() is None:
        return None, 'Both appointment times must include a timezone, such as -05:00 or Z. No appointment was created.'
    service = str(values.get('service', '')).strip()
    name = str(values.get('name', '')).strip()
    phone = str(values.get('phone', '')).strip()
    if (
        not service
        or len(service) > 160
        or len(name) < 2
        or len(name) > 160
        or len(re.sub(r'\D', '', phone)) < 7
        or len(phone) > 40
    ):
        return None, 'Please provide a service, full name, and valid phone number. No appointment was created.'
    if ends_at <= starts_at or (ends_at - starts_at).total_seconds() > 8 * 60 * 60:
        return None, 'Please provide an end time after the start time, within an eight-hour interval. No appointment was created.'
    if starts_at <= datetime.now(timezone.utc):
        return None, 'The requested appointment must be in the future. No appointment was created.'
    return {
        'starts_at': starts_at.astimezone(timezone.utc),
        'ends_at': ends_at.astimezone(timezone.utc),
        'service': service,
        'name': name,
        'phone': phone,
    }, None


def _customer_by_phone(db: Session, business_id: UUID, phone: str) -> Customer | None:
    normalized = re.sub(r'\D', '', phone)
    if len(normalized) < 7:
        return None
    customers = db.scalars(
        select(Customer).where(Customer.business_id == business_id, Customer.phone.is_not(None))
    ).all()
    return next(
        (customer for customer in customers if re.sub(r'\D', '', customer.phone or '') == normalized),
        None,
    )


def history_has_handoff(session: VoiceSession) -> bool:
    return bool((session.workflow_state or {}).get('human_handoff_requested'))
