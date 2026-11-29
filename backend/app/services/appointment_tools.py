from datetime import datetime, time
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Appointment, Business
from app.schemas.appointment import ACTIVE_STATUSES


def lock_business(db: Session, business_id: UUID) -> None:
    db.execute(select(Business.id).where(Business.id == business_id).with_for_update())


def has_appointment_overlap(
    db: Session,
    business_id: UUID,
    starts_at: datetime,
    ends_at: datetime,
    exclude_id: UUID | None = None,
) -> bool:
    query = select(Appointment.id).where(
        Appointment.business_id == business_id,
        Appointment.status.in_(ACTIVE_STATUSES),
        Appointment.starts_at < ends_at,
        Appointment.ends_at > starts_at,
    )
    if exclude_id is not None:
        query = query.where(Appointment.id != exclude_id)
    return db.scalar(query.limit(1)) is not None


def is_within_business_hours(
    business: Business,
    starts_at: datetime,
    ends_at: datetime,
) -> bool:
    hours = business.working_hours or {}
    if not hours:
        return False
    try:
        timezone = ZoneInfo(business.timezone)
    except ZoneInfoNotFoundError:
        return False
    local_start = starts_at.astimezone(timezone)
    local_end = ends_at.astimezone(timezone)
    if local_start.date() != local_end.date():
        return False
    day_hours = hours.get(local_start.strftime('%A').lower())
    if not isinstance(day_hours, dict) or day_hours.get('closed', True):
        return False
    opening = day_hours.get('open')
    closing = day_hours.get('close')
    if not opening or not closing:
        return False
    try:
        opens_at = datetime.combine(local_start.date(), time.fromisoformat(opening), timezone)
        closes_at = datetime.combine(local_start.date(), time.fromisoformat(closing), timezone)
    except ValueError:
        return False
    return opens_at <= local_start and local_end <= closes_at


def is_slot_available(
    db: Session,
    business: Business,
    starts_at: datetime,
    ends_at: datetime,
    exclude_id: UUID | None = None,
) -> bool:
    return (
        starts_at > datetime.now(starts_at.tzinfo)
        and ends_at > starts_at
        and is_within_business_hours(business, starts_at, ends_at)
        and not has_appointment_overlap(db, business.id, starts_at, ends_at, exclude_id)
    )
