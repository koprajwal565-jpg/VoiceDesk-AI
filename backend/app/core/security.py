from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import settings

password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return password_hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def digest_token(token: str) -> str:
    return sha256(token.encode('utf-8')).hexdigest()


def create_access_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            'sub': user_id,
            'type': 'access',
            'iat': now,
            'exp': now + timedelta(minutes=settings.access_token_expire_minutes),
        },
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(user_id: str, session_id: str | None = None) -> tuple[str, str, datetime]:
    now = datetime.now(timezone.utc)
    token_id = session_id or str(uuid4())
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    token = jwt.encode(
        {
            'sub': user_id,
            'type': 'refresh',
            'jti': token_id,
            'iat': now,
            'exp': expires_at,
        },
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return token, token_id, expires_at


def decode_token(token: str, expected_type: str) -> dict:
    claims = jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    if claims.get('type') != expected_type:
        raise jwt.InvalidTokenError('Unexpected token type')
    return claims


def new_token_id() -> str:
    return str(uuid4())
