from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_business, get_db
from app.models import Business, FAQ
from app.schemas.faq import FAQCreate, FAQResponse, FAQUpdate

router = APIRouter(prefix='/knowledge/faqs', tags=['knowledge base'])


def faq_response(faq: FAQ) -> FAQResponse:
    return FAQResponse(
        id=str(faq.id),
        question=faq.question,
        answer=faq.answer,
        created_at=faq.created_at.isoformat(),
        updated_at=faq.updated_at.isoformat(),
    )


@router.get('', response_model=list[FAQResponse])
def list_faqs(
    q: str | None = Query(default=None, max_length=500),
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> list[FAQResponse]:
    query = select(FAQ).where(FAQ.business_id == business.id)
    if q and q.strip():
        search = f'%{q.strip()}%'
        query = query.where(FAQ.question.ilike(search) | FAQ.answer.ilike(search))
    faqs = db.scalars(query.order_by(FAQ.updated_at.desc())).all()
    return [faq_response(faq) for faq in faqs]


@router.post('', response_model=FAQResponse, status_code=status.HTTP_201_CREATED)
def create_faq(
    payload: FAQCreate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> FAQResponse:
    faq = FAQ(business_id=business.id, **payload.model_dump())
    db.add(faq)
    db.commit()
    db.refresh(faq)
    return faq_response(faq)


@router.get('/{faq_id}', response_model=FAQResponse)
def get_faq(
    faq_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> FAQResponse:
    faq = db.scalar(select(FAQ).where(FAQ.id == faq_id, FAQ.business_id == business.id))
    if faq is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='FAQ not found')
    return faq_response(faq)


@router.put('/{faq_id}', response_model=FAQResponse)
def update_faq(
    faq_id: UUID,
    payload: FAQUpdate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> FAQResponse:
    faq = db.scalar(select(FAQ).where(FAQ.id == faq_id, FAQ.business_id == business.id))
    if faq is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='FAQ not found')
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(faq, field, value)
    db.commit()
    db.refresh(faq)
    return faq_response(faq)


@router.delete('/{faq_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_faq(
    faq_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> Response:
    faq = db.scalar(select(FAQ).where(FAQ.id == faq_id, FAQ.business_id == business.id))
    if faq is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='FAQ not found')
    db.delete(faq)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
