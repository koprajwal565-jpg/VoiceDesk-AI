import calendar
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Business, UsagePeriod


def current_period(now: datetime | None = None) -> tuple[datetime, datetime]:
    now = now or datetime.now(timezone.utc)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_day = calendar.monthrange(start.year, start.month)[1]
    end = start.replace(day=last_day)
    end = end.replace(hour=23, minute=59, second=59, microsecond=999999)
    return start, end


def get_usage_period(db: Session, business: Business) -> UsagePeriod:
    start, end = current_period()
    period = db.scalar(
        select(UsagePeriod)
        .where(UsagePeriod.business_id == business.id, UsagePeriod.period_start == start)
        .with_for_update()
    )
    if period is None:
        period = UsagePeriod(
            business_id=business.id,
            period_start=start,
            period_end=end,
        )
        db.add(period)
        db.flush()
    return period


def reserve_usage(
    db: Session,
    business: Business,
    *,
    ai_requests: int = 0,
    receptionist_sessions: int = 0,
    tokens: int = 0,
    audio_seconds: int = 0,
    stt_seconds: int = 0,
    tts_seconds: int = 0,
) -> UsagePeriod:
    plan = business.plan if business.plan in settings.usage_plan_limits else 'free'
    limits = settings.usage_plan_limits[plan]
    period = get_usage_period(db, business)
    requested = {
        'ai_requests': ai_requests,
        'receptionist_sessions': receptionist_sessions,
        'tokens': tokens,
        'audio_seconds': audio_seconds,
        'stt_seconds': stt_seconds,
        'tts_seconds': tts_seconds,
    }
    for name, increment in requested.items():
        used = getattr(period, name)
        limit = limits.get(name, 1_000_000_000)
        if increment and used + increment > limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f'Monthly {name.replace("_", " ")} limit reached for the {plan} plan.',
            )
    for name, increment in requested.items():
        setattr(period, name, getattr(period, name) + increment)
    db.flush()
    return period


def usage_snapshot(db: Session, business: Business) -> dict:
    plan = business.plan if business.plan in settings.usage_plan_limits else 'free'
    limits = settings.usage_plan_limits[plan]
    limits = {
        name: limits.get(name, 1_000_000_000)
        for name in ('ai_requests', 'receptionist_sessions', 'tokens', 'audio_seconds', 'stt_seconds', 'tts_seconds')
    }
    period = get_usage_period(db, business)
    start, end = current_period()
    return {
        'plan': plan,
        'period_start': start.isoformat(),
        'period_end': end.isoformat(),
        'usage': {
            name: getattr(period, name)
            for name in ('ai_requests', 'receptionist_sessions', 'tokens', 'audio_seconds', 'stt_seconds', 'tts_seconds')
        },
        'limits': limits,
        'remaining': {
            name: max(0, limits[name] - getattr(period, name))
            for name in ('ai_requests', 'receptionist_sessions', 'tokens', 'audio_seconds', 'stt_seconds', 'tts_seconds')
        },
    }
