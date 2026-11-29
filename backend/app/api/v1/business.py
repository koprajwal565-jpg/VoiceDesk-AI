from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_business, get_db
from app.models import Business, ReceptionistSettings
from app.schemas.business import (
    BusinessResponse,
    BusinessUpdate,
    ReceptionistResponse,
    ReceptionistUpdate,
)

router = APIRouter(tags=['business management'])


def business_response(business: Business) -> BusinessResponse:
    return BusinessResponse(
        id=str(business.id),
        name=business.name,
        industry=business.industry,
        description=business.description,
        contact_phone=business.contact_phone,
        contact_email=business.contact_email,
        address=business.address,
        timezone=business.timezone,
        working_hours=business.working_hours or {},
        plan=business.plan,
    )


def receptionist_response(settings: ReceptionistSettings) -> ReceptionistResponse:
    return ReceptionistResponse(
        id=str(settings.id),
        name=settings.name,
        greeting_message=settings.greeting_message,
        language=settings.language,
        tone=settings.tone,
        instructions=settings.instructions,
        is_available=settings.is_available,
    )


@router.get('/business', response_model=BusinessResponse)
def get_business(business: Business = Depends(get_current_business)) -> BusinessResponse:
    return business_response(business)


@router.put('/business', response_model=BusinessResponse)
def update_business(
    payload: BusinessUpdate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> BusinessResponse:
    updates = payload.model_dump(exclude_unset=True, mode='json')
    if updates.get('contact_email'):
        updates['contact_email'] = str(updates['contact_email']).casefold()
    for field, value in updates.items():
        setattr(business, field, value)
    db.commit()
    db.refresh(business)
    return business_response(business)


@router.get('/receptionist', response_model=ReceptionistResponse)
def get_receptionist(
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> ReceptionistResponse:
    settings = db.query(ReceptionistSettings).filter_by(business_id=business.id).one_or_none()
    if settings is None:
        settings = ReceptionistSettings(business_id=business.id)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return receptionist_response(settings)


@router.put('/receptionist', response_model=ReceptionistResponse)
def update_receptionist(
    payload: ReceptionistUpdate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> ReceptionistResponse:
    settings = db.query(ReceptionistSettings).filter_by(business_id=business.id).one_or_none()
    if settings is None:
        settings = ReceptionistSettings(business_id=business.id)
        db.add(settings)
        db.flush()
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(settings, field, value)
    db.commit()
    db.refresh(settings)
    return receptionist_response(settings)
