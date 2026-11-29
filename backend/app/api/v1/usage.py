from fastapi import APIRouter, Depends
from fastapi import Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_business, get_db
from app.models import Business, VoiceUsageEvent
from app.services.usage import usage_snapshot

router = APIRouter(prefix='/usage', tags=['usage'])


@router.get('/current')
def current_usage(
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> dict:
    snapshot = usage_snapshot(db, business)
    db.commit()
    return snapshot


@router.get('/history')
def usage_history(
    limit: int = Query(default=100, ge=1, le=500),
    business: Business = Depends(get_current_business),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.scalars(
        select(VoiceUsageEvent)
        .where(VoiceUsageEvent.business_id == business.id)
        .order_by(VoiceUsageEvent.created_at.desc())
        .limit(limit)
    ).all()
    return [
        {
            'id': str(row.id),
            'provider': row.provider,
            'operation': row.operation,
            'input_units': row.input_units,
            'output_units': row.output_units,
            'created_at': row.created_at.isoformat(),
        }
        for row in rows
    ]
