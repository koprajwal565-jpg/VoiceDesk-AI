import hashlib
import logging

from fastapi import HTTPException, Request, status
from redis import Redis
from redis.exceptions import RedisError

from app.core.config import settings

logger = logging.getLogger(__name__)

_INCREMENT_WITH_EXPIRY = """
local count = redis.call('INCR', KEYS[1])
local ttl = redis.call('TTL', KEYS[1])
if count == 1 or ttl < 0 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return {count, redis.call('TTL', KEYS[1])}
"""

redis_client: Redis = Redis.from_url(
    settings.redis_url,
    socket_connect_timeout=1,
    socket_timeout=1,
    decode_responses=True,
)


def get_rate_limit_store() -> Redis:
    return redis_client


def enforce_auth_rate_limit(request: Request) -> None:
    if not settings.auth_rate_limit_enabled:
        return

    client_host = request.client.host if request.client else 'unknown'
    host_hash = hashlib.sha256(client_host.encode('utf-8')).hexdigest()
    scope_hash = hashlib.sha256(request.url.path.encode('utf-8')).hexdigest()[:16]
    key = f'voicedesk:auth-rate-limit:{scope_hash}:{host_hash}'

    try:
        count, ttl = redis_client.eval(
            _INCREMENT_WITH_EXPIRY,
            1,
            key,
            settings.auth_rate_limit_window_seconds,
        )
    except RedisError as exc:
        logger.error('event=auth_rate_limit_store_unavailable error_type=%s', type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail='Authentication service temporarily unavailable',
            headers={'Retry-After': '1'},
        ) from None

    if int(count) > settings.auth_rate_limit_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail='Too many authentication requests. Try again later.',
            headers={'Retry-After': str(max(int(ttl), 1))},
        )
