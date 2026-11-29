from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_business, get_db
from app.models import (
    Appointment,
    Business,
    Customer,
    HandoffRequest,
    VoiceSession,
    VoiceUsageEvent,
)
from app.schemas.analytics import AnalyticsSummary

router = APIRouter(prefix='/analytics', tags=['analytics'])


def count_for(db: Session, model, *conditions) -> int:
    return int(db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0)


@router.get('/summary', response_model=AnalyticsSummary)
def analytics_summary(
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> AnalyticsSummary:
    now = datetime.now(timezone.utc)
    total_appointments = count_for(db, Appointment, Appointment.business_id == business.id)
    return AnalyticsSummary(
        total_customers=count_for(db, Customer, Customer.business_id == business.id),
        total_appointments=total_appointments,
        upcoming_appointments=count_for(
            db,
            Appointment,
            Appointment.business_id == business.id,
            Appointment.starts_at > now,
            Appointment.status.in_(['pending', 'confirmed', 'rescheduled']),
        ),
        completed_appointments=count_for(
            db, Appointment, Appointment.business_id == business.id, Appointment.status == 'completed'
        ),
        cancelled_appointments=count_for(
            db, Appointment, Appointment.business_id == business.id, Appointment.status == 'cancelled'
        ),
        receptionist_sessions=count_for(db, VoiceSession, VoiceSession.business_id == business.id),
        human_handoffs=count_for(db, HandoffRequest, HandoffRequest.business_id == business.id),
        unresolved_handoffs=count_for(
            db,
            HandoffRequest,
            HandoffRequest.business_id == business.id,
            HandoffRequest.status.not_in(['resolved', 'closed']),
        ),
        usage_input_units=int(
            db.scalar(
                select(func.coalesce(func.sum(VoiceUsageEvent.input_units), 0)).where(
                    VoiceUsageEvent.business_id == business.id
                )
            )
            or 0
        ),
        usage_output_units=int(
            db.scalar(
                select(func.coalesce(func.sum(VoiceUsageEvent.output_units), 0)).where(
                    VoiceUsageEvent.business_id == business.id
                )
            )
            or 0
        ),
    )
