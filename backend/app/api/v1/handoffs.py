import logging
import smtplib
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_business, get_current_user, get_db
from app.models import (
    Business,
    HandoffHistory,
    HandoffRequest,
    HandoffStaff,
    InAppNotification,
    Customer,
    User,
)
from app.schemas.handoff import (
    HandoffCreate,
    HandoffHistoryResponse,
    HandoffResponse,
    HandoffStaffCreate,
    HandoffStaffResponse,
    HandoffUpdate,
    NotificationResponse,
)
from app.services.email import send_handoff_email

logger = logging.getLogger(__name__)
router = APIRouter(prefix='/handoffs', tags=['human handoff'])


def scoped_handoff(db: Session, business_id: UUID, handoff_id: UUID) -> HandoffRequest:
    handoff = db.scalar(
        select(HandoffRequest).where(
            HandoffRequest.id == handoff_id,
            HandoffRequest.business_id == business_id,
        )
    )
    if handoff is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Handoff request not found')
    return handoff


def handoff_response(db: Session, handoff: HandoffRequest) -> HandoffResponse:
    customer = db.scalar(select(Customer).where(
        Customer.id == handoff.customer_id,
        Customer.business_id == handoff.business_id,
    )) if handoff.customer_id is not None else None
    staff = db.scalar(select(HandoffStaff).where(
        HandoffStaff.id == handoff.assigned_staff_id,
        HandoffStaff.business_id == handoff.business_id,
    )) if handoff.assigned_staff_id is not None else None
    context_messages: list[dict] = []
    if handoff.session_id is not None:
        from app.models import VoiceMessage
        messages = db.scalars(
            select(VoiceMessage)
            .where(
                VoiceMessage.session_id == handoff.session_id,
                VoiceMessage.business_id == handoff.business_id,
            )
            .order_by(VoiceMessage.created_at.asc())
            .limit(50)
        ).all()
        context_messages = [
            {'role': message.role, 'content': message.content, 'created_at': message.created_at.isoformat()}
            for message in messages
        ]
    return HandoffResponse(
        id=handoff.id,
        session_id=handoff.session_id,
        customer_id=handoff.customer_id,
        assigned_staff_id=handoff.assigned_staff_id,
        status=handoff.status,
        priority=handoff.priority,
        subject=handoff.subject,
        reason=handoff.reason,
        created_at=handoff.created_at,
        updated_at=handoff.updated_at,
        customer_name=customer.name if customer else None,
        customer_phone=customer.phone if customer else None,
        customer_email=customer.email if customer else None,
        assigned_staff_name=staff.name if staff else None,
        context_messages=context_messages,
    )


def record_history(db: Session, handoff: HandoffRequest, user: User, event_type: str, details: dict) -> None:
    db.add(
        HandoffHistory(
            business_id=handoff.business_id,
            handoff_request_id=handoff.id,
            actor_user_id=user.id,
            event_type=event_type,
            details=details,
        )
    )


@router.post('/staff', response_model=HandoffStaffResponse, status_code=status.HTTP_201_CREATED)
def create_staff(
    payload: HandoffStaffCreate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> HandoffStaffResponse:
    staff = HandoffStaff(
        business_id=business.id,
        name=payload.name,
        email=payload.email.casefold(),
        role=payload.role,
    )
    db.add(staff)
    db.commit()
    db.refresh(staff)
    return HandoffStaffResponse.model_validate(staff, from_attributes=True)


@router.get('/staff', response_model=list[HandoffStaffResponse])
def list_staff(
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> list[HandoffStaffResponse]:
    staff = db.scalars(
        select(HandoffStaff)
        .where(HandoffStaff.business_id == business.id, HandoffStaff.is_active.is_(True))
        .order_by(HandoffStaff.name.asc())
    ).all()
    return [HandoffStaffResponse.model_validate(row, from_attributes=True) for row in staff]


@router.post('', response_model=HandoffResponse, status_code=status.HTTP_201_CREATED)
def create_handoff(
    payload: HandoffCreate,
    business: Business = Depends(get_current_business),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HandoffResponse:
    if payload.customer_id is not None:
        customer = db.scalar(select(Customer).where(
            Customer.id == payload.customer_id,
            Customer.business_id == business.id,
        ))
        if customer is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Customer not found')
    if payload.session_id is not None:
        from app.models import VoiceSession
        session = db.scalar(select(VoiceSession).where(
            VoiceSession.id == payload.session_id,
            VoiceSession.business_id == business.id,
        ))
        if session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Voice session not found')
    handoff = HandoffRequest(
        business_id=business.id,
        session_id=payload.session_id,
        customer_id=payload.customer_id,
        subject=payload.subject,
        reason=payload.reason,
        priority=payload.priority,
    )
    db.add(handoff)
    db.flush()
    record_history(db, handoff, user, 'created', {'priority': handoff.priority})
    db.add(
        InAppNotification(
            business_id=business.id,
            handoff_request_id=handoff.id,
            title='New human handoff request',
            body=handoff.subject,
        )
    )
    db.commit()
    db.refresh(handoff)
    return handoff_response(db, handoff)


@router.get('', response_model=list[HandoffResponse])
def list_handoffs(
    handoff_status: str | None = Query(default=None, alias='status'),
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> list[HandoffResponse]:
    query = select(HandoffRequest).where(HandoffRequest.business_id == business.id)
    if handoff_status:
        query = query.where(HandoffRequest.status == handoff_status)
    return [handoff_response(db, row) for row in db.scalars(query.order_by(HandoffRequest.created_at.desc())).all()]


@router.get('/notifications', response_model=list[NotificationResponse])
def list_notifications(
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> list[NotificationResponse]:
    rows = db.scalars(
        select(InAppNotification)
        .where(InAppNotification.business_id == business.id)
        .order_by(InAppNotification.created_at.desc())
        .limit(100)
    ).all()
    return [NotificationResponse.model_validate(row, from_attributes=True) for row in rows]


@router.patch('/notifications/{notification_id}/read', response_model=NotificationResponse)
def mark_notification_read(
    notification_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> NotificationResponse:
    notification = db.scalar(
        select(InAppNotification).where(
            InAppNotification.id == notification_id,
            InAppNotification.business_id == business.id,
        )
    )
    if notification is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Notification not found')
    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notification)
    return NotificationResponse.model_validate(notification, from_attributes=True)


@router.get('/{handoff_id}', response_model=HandoffResponse)
def get_handoff(
    handoff_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> HandoffResponse:
    return handoff_response(db, scoped_handoff(db, business.id, handoff_id))


@router.patch('/{handoff_id}', response_model=HandoffResponse)
def update_handoff(
    handoff_id: UUID,
    payload: HandoffUpdate,
    business: Business = Depends(get_current_business),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HandoffResponse:
    handoff = scoped_handoff(db, business.id, handoff_id)
    updates = payload.model_dump(exclude_unset=True)
    if 'assigned_staff_id' in updates:
        staff_id = updates['assigned_staff_id']
        if staff_id is None:
            previous_staff_id = handoff.assigned_staff_id
            if previous_staff_id is not None:
                handoff.assigned_staff_id = None
                if handoff.status == 'assigned':
                    handoff.status = 'pending'
                record_history(db, handoff, user, 'unassigned', {'staff_id': str(previous_staff_id)})
        else:
            staff = db.scalar(select(HandoffStaff).where(
                HandoffStaff.id == staff_id,
                HandoffStaff.business_id == business.id,
                HandoffStaff.is_active.is_(True),
            ))
            if staff is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Staff member not found')
            handoff.assigned_staff_id = staff.id
            if handoff.status == 'pending':
                handoff.status = 'assigned'
            record_history(db, handoff, user, 'assigned', {'staff_id': str(staff.id)})
            try:
                send_handoff_email(staff.email, business.name, handoff.subject, handoff.reason)
            except (OSError, TimeoutError, smtplib.SMTPException):
                logger.warning('event=handoff_email_failed error_type=transport')
    if 'status' in updates and updates['status'] is not None:
        previous = handoff.status
        handoff.status = updates['status']
        record_history(db, handoff, user, 'status_changed', {'from': previous, 'to': handoff.status})
    if 'priority' in updates and updates['priority'] is not None:
        previous = handoff.priority
        handoff.priority = updates['priority']
        record_history(db, handoff, user, 'priority_changed', {'from': previous, 'to': handoff.priority})
    db.commit()
    db.refresh(handoff)
    return handoff_response(db, handoff)


@router.get('/{handoff_id}/history', response_model=list[HandoffHistoryResponse])
def list_handoff_history(
    handoff_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> list[HandoffHistoryResponse]:
    handoff = scoped_handoff(db, business.id, handoff_id)
    rows = db.scalars(
        select(HandoffHistory)
        .where(
            HandoffHistory.business_id == business.id,
            HandoffHistory.handoff_request_id == handoff.id,
        )
        .order_by(HandoffHistory.created_at.asc())
    ).all()
    return [HandoffHistoryResponse.model_validate(row, from_attributes=True) for row in rows]
