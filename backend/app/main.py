import logging

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from fastapi.responses import JSONResponse
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import get_db
from app.api.v1.router import router as v1_router
from app.core.config import settings
from app.core.rate_limit import get_rate_limit_store

logger = logging.getLogger(__name__)

app = FastAPI(
    title='VoiceDesk AI API',
    version='0.1.0',
    description='Multi-tenant business workspace API with a persisted text-only mock receptionist.',
    docs_url='/docs',
    redoc_url='/redoc',
)

allowed_origins = [settings.frontend_origin]
if settings.app_env.casefold() != 'production':
    allowed_origins.extend(['http://localhost:5173', 'http://127.0.0.1:5173'])

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(dict.fromkeys(allowed_origins)),
    allow_credentials=True,
    allow_methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],
    allow_headers=['Authorization', 'Content-Type'],
)


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    route = request.scope.get('route')
    route_path = getattr(route, 'path', '<unmatched>')
    logger.error(
        'event=api_unhandled_exception method=%s path=%s error_type=%s',
        request.method,
        route_path,
        type(exc).__name__,
    )
    return JSONResponse(
        status_code=500,
        content={'detail': 'An unexpected server error occurred.'},
    )


app.include_router(v1_router)


@app.get('/health')
def health_check() -> dict[str, str]:
    return {'status': 'ok'}


@app.get('/health/ready')
def readiness_check(
    db: Session = Depends(get_db),
    rate_limit_store: Redis = Depends(get_rate_limit_store),
) -> dict[str, str]:
    try:
        db.execute(text('SELECT 1'))
    except SQLAlchemyError as exc:
        logger.error('event=database_readiness_failed error_type=%s', type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail='Database unavailable',
        ) from None
    if settings.auth_rate_limit_enabled:
        try:
            rate_limit_store.ping()
        except RedisError as exc:
            logger.error('event=rate_limit_store_readiness_failed error_type=%s', type(exc).__name__)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail='Rate limit service unavailable',
            ) from None
        return {'status': 'ok', 'database': 'available', 'rate_limit_store': 'available'}
    return {'status': 'ok', 'database': 'available', 'rate_limit_store': 'disabled'}
