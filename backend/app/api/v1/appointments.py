from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_business, get_db
from app.models import Appointment, Business, Customer
from app.schemas.appointment import ACTIVE_STATUSES, AppointmentCreate, AppointmentResponse, AppointmentStatus, AppointmentUpdate
from app.services.appointment_tools import has_appointment_overlap, lock_business

router = APIRouter(prefix='/appointments', tags=['appointments'])


def appointment_response(appointment: Appointment) -> AppointmentResponse:
    return AppointmentResponse(
        id=str(appointment.id),
        customer_id=str(appointment.customer_id),
        customer_name=appointment.customer.name,
        service=appointment.service,
        starts_at=ensure_utc(appointment.starts_at),
        ends_at=ensure_utc(appointment.ends_at),
        status=appointment.status,
        notes=appointment.notes,
        created_at=ensure_utc(appointment.created_at),
        updated_at=ensure_utc(appointment.updated_at),
    )


def ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def ensure_customer(db: Session, business_id: UUID, customer_id: UUID) -> None:
    exists = db.scalar(
        select(Customer.id).where(Customer.id == customer_id, Customer.business_id == business_id)
    )
    if exists is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Customer not found')


def ensure_no_overlap(
    db: Session,
    business_id: UUID,
    starts_at: datetime,
    ends_at: datetime,
    exclude_id: UUID | None = None,
) -> None:
    if has_appointment_overlap(db, business_id, starts_at, ends_at, exclude_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='This time overlaps an existing appointment',
        )


def get_scoped_appointment(db: Session, business_id: UUID, appointment_id: UUID) -> Appointment:
    appointment = db.scalar(
        select(Appointment)
        .join(Customer, Appointment.customer_id == Customer.id)
        .where(
            Appointment.id == appointment_id,
            Appointment.business_id == business_id,
            Customer.business_id == business_id,
        )
    )
    if appointment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Appointment not found')
    return appointment


@router.get('', response_model=list[AppointmentResponse])
def list_appointments(
    q: str | None = Query(default=None, max_length=160),
    appointment_status: AppointmentStatus | None = Query(default=None, alias='status'),
    starts_after: datetime | None = None,
    starts_before: datetime | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> list[AppointmentResponse]:
    query = (
        select(Appointment)
        .join(Customer, Appointment.customer_id == Customer.id)
        .where(Appointment.business_id == business.id, Customer.business_id == business.id)
    )
    if starts_after and (starts_after.tzinfo is None or starts_after.utcoffset() is None):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='starts_after must include a timezone')
    if starts_before and (starts_before.tzinfo is None or starts_before.utcoffset() is None):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='starts_before must include a timezone')
    if q and q.strip():
        search = f'%{q.strip()}%'
        query = query.where(or_(Customer.name.ilike(search), Appointment.service.ilike(search)))
    if appointment_status:
        query = query.where(Appointment.status == appointment_status)
    if starts_after:
        query = query.where(Appointment.starts_at >= starts_after)
    if starts_before:
        query = query.where(Appointment.starts_at <= starts_before)
    appointments = db.scalars(
        query.order_by(Appointment.starts_at.asc()).limit(limit).offset(offset)
    ).all()
    return [appointment_response(appointment) for appointment in appointments]


@router.post('', response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def create_appointment(
    payload: AppointmentCreate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    lock_business(db, business.id)
    ensure_customer(db, business.id, payload.customer_id)
    if payload.status in ACTIVE_STATUSES:
        ensure_no_overlap(db, business.id, ensure_utc(payload.starts_at), ensure_utc(payload.ends_at))
    values = payload.model_dump()
    values['starts_at'] = ensure_utc(values['starts_at'])
    values['ends_at'] = ensure_utc(values['ends_at'])
    appointment = Appointment(business_id=business.id, **values)
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment_response(appointment)


@router.get('/{appointment_id}', response_model=AppointmentResponse)
def get_appointment(
    appointment_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    return appointment_response(get_scoped_appointment(db, business.id, appointment_id))


@router.put('/{appointment_id}', response_model=AppointmentResponse)
def update_appointment(
    appointment_id: UUID,
    payload: AppointmentUpdate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    lock_business(db, business.id)
    appointment = get_scoped_appointment(db, business.id, appointment_id)
    updates = payload.model_dump(exclude_unset=True)
    customer_id = updates.get('customer_id', appointment.customer_id)
    starts_at = ensure_utc(updates.get('starts_at', appointment.starts_at))
    ends_at = ensure_utc(updates.get('ends_at', appointment.ends_at))
    next_status = updates.get('status', appointment.status)
    if starts_at is None or ends_at is None or ends_at <= starts_at:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Appointment end must be after its start')
    if 'customer_id' in updates:
        ensure_customer(db, business.id, customer_id)
    if next_status in ACTIVE_STATUSES:
        ensure_no_overlap(db, business.id, starts_at, ends_at, appointment.id)
    if 'starts_at' in updates:
        updates['starts_at'] = starts_at
    if 'ends_at' in updates:
        updates['ends_at'] = ends_at
    for field, value in updates.items():
        setattr(appointment, field, value)
    db.commit()
    db.refresh(appointment)
    return appointment_response(appointment)


@router.post('/{appointment_id}/cancel', response_model=AppointmentResponse)
def cancel_appointment(
    appointment_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    lock_business(db, business.id)
    appointment = get_scoped_appointment(db, business.id, appointment_id)
    if appointment.status == 'completed':
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='Completed appointments cannot be cancelled')
    appointment.status = 'cancelled'
    db.commit()
    db.refresh(appointment)
    return appointment_response(appointment)


@router.delete('/{appointment_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_appointment(
    appointment_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> Response:
    appointment = get_scoped_appointment(db, business.id, appointment_id)
    db.delete(appointment)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
