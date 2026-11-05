from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_business, get_db
from app.models import Appointment, Business, Customer
from app.schemas.customer import CustomerCreate, CustomerResponse, CustomerUpdate

router = APIRouter(prefix='/customers', tags=['customers'])


def customer_response(customer: Customer) -> CustomerResponse:
    return CustomerResponse(
        id=str(customer.id),
        name=customer.name,
        phone=customer.phone,
        email=customer.email,
        notes=customer.notes,
        created_at=customer.created_at.isoformat(),
        updated_at=customer.updated_at.isoformat(),
    )


@router.get('', response_model=list[CustomerResponse])
def list_customers(
    q: str | None = Query(default=None, max_length=160),
    has_email: bool | None = None,
    has_phone: bool | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> list[CustomerResponse]:
    query = select(Customer).where(Customer.business_id == business.id)
    if q and q.strip():
        search = f'%{q.strip()}%'
        query = query.where(or_(Customer.name.ilike(search), Customer.email.ilike(search), Customer.phone.ilike(search)))
    if has_email is True:
        query = query.where(Customer.email.is_not(None), Customer.email != '')
    elif has_email is False:
        query = query.where(or_(Customer.email.is_(None), Customer.email == ''))
    if has_phone is True:
        query = query.where(Customer.phone.is_not(None), Customer.phone != '')
    elif has_phone is False:
        query = query.where(or_(Customer.phone.is_(None), Customer.phone == ''))
    rows = db.scalars(query.order_by(Customer.created_at.desc()).limit(limit).offset(offset)).all()
    return [customer_response(customer) for customer in rows]


@router.post('', response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    values = payload.model_dump()
    if values.get('email'):
        values['email'] = str(values['email']).casefold()
    customer = Customer(business_id=business.id, **values)
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return customer_response(customer)


@router.get('/{customer_id}', response_model=CustomerResponse)
def get_customer(
    customer_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    customer = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.business_id == business.id)
    )
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Customer not found')
    return customer_response(customer)


@router.put('/{customer_id}', response_model=CustomerResponse)
def update_customer(
    customer_id: UUID,
    payload: CustomerUpdate,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> CustomerResponse:
    customer = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.business_id == business.id)
    )
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Customer not found')
    updates = payload.model_dump(exclude_unset=True)
    if updates.get('email'):
        updates['email'] = str(updates['email']).casefold()
    for field, value in updates.items():
        setattr(customer, field, value)
    db.commit()
    db.refresh(customer)
    return customer_response(customer)


@router.delete('/{customer_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: UUID,
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> Response:
    customer = db.scalar(
        select(Customer).where(Customer.id == customer_id, Customer.business_id == business.id)
    )
    if customer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Customer not found')
    if db.scalar(
        select(Appointment.id)
        .where(Appointment.business_id == business.id, Appointment.customer_id == customer.id)
        .limit(1)
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='This customer has appointment history and cannot be deleted.',
        )
    db.delete(customer)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
