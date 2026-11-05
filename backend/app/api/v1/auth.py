import logging
import re
import smtplib
from datetime import datetime, timezone
from datetime import timedelta
from urllib.parse import quote
from uuid import UUID

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    digest_token,
    hash_password,
    new_token_id,
    verify_password,
)
from app.core.rate_limit import enforce_auth_rate_limit
from app.models import Business, PasswordResetToken, RefreshSession, User
from app.schemas.auth import (
    AuthResponse,
    BusinessResponse,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    ResetPasswordRequest,
    UserResponse,
)
from app.services.email import send_password_reset_email

router = APIRouter(prefix='/auth', tags=['authentication'])
REFRESH_COOKIE = 'voicedesk_refresh'
logger = logging.getLogger(__name__)


def user_response(user: User) -> UserResponse:
    business = user.business
    return UserResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        business=(
            BusinessResponse(id=str(business.id), name=business.name, industry=business.industry)
            if business
            else None
        ),
    )


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite='lax',
        path='/api/v1/auth',
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
    )


def issue_tokens(response: Response, db: Session, user: User) -> AuthResponse:
    refresh_token, session_id, expires_at = create_refresh_token(str(user.id))
    db.add(RefreshSession(id=session_id, user_id=user.id, expires_at=expires_at))
    set_refresh_cookie(response, refresh_token)
    return AuthResponse(access_token=create_access_token(str(user.id)), user=user_response(user))


def slugify(value: str) -> str:
    slug = re.sub(r'[^a-z0-9]+', '-', value.casefold()).strip('-')
    return (slug[:160] or 'business') + '-' + new_token_id()[:8]


@router.post(
    '/register',
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_auth_rate_limit)],
)
def register(
    payload: RegisterRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    email = str(payload.email).casefold()
    if db.scalar(select(User.id).where(User.email == email)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail='An account with this email already exists')

    user = User(email=email, full_name=payload.full_name, password_hash=hash_password(payload.password))
    business = Business(
        name=payload.business_name,
        slug=slugify(payload.business_name),
        industry=payload.industry,
    )
    user.business = business
    db.add(user)
    try:
        db.flush()
        result = issue_tokens(response, db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='An account with this email already exists',
        ) from None
    return result


@router.post('/login', response_model=AuthResponse, dependencies=[Depends(enforce_auth_rate_limit)])
def login(
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    email = str(payload.email).casefold()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Email or password is incorrect')
    result = issue_tokens(response, db, user)
    db.commit()
    return result


@router.post('/refresh', response_model=AuthResponse)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Refresh session is missing')
    try:
        claims = decode_token(token, 'refresh')
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Refresh session is invalid') from None

    now = datetime.now(timezone.utc)
    try:
        user_id = UUID(claims.get('sub', ''))
    except (AttributeError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Refresh session is invalid') from None
    result = db.execute(
        update(RefreshSession)
        .where(
            RefreshSession.id == claims.get('jti'),
            RefreshSession.user_id == user_id,
            RefreshSession.revoked_at.is_(None),
            RefreshSession.expires_at > now,
        )
        .values(revoked_at=now)
    )
    if result.rowcount != 1:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Refresh session has expired')

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Account is unavailable')
    result = issue_tokens(response, db, user)
    db.commit()
    return result


@router.post('/logout', response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> MessageResponse:
    token = request.cookies.get(REFRESH_COOKIE)
    if token:
        try:
            claims = decode_token(token, 'refresh')
        except jwt.PyJWTError:
            claims = {}
        session = db.get(RefreshSession, claims.get('jti')) if claims.get('jti') else None
        if session and session.revoked_at is None:
            session.revoked_at = datetime.now(timezone.utc)
            db.commit()
    response.delete_cookie(key=REFRESH_COOKIE, path='/api/v1/auth', httponly=True, samesite='lax')
    return MessageResponse(message='Signed out')


@router.get('/me', response_model=UserResponse)
def me(user: User = Depends(get_current_user)) -> UserResponse:
    return user_response(user)


@router.post('/forgot-password', response_model=MessageResponse, dependencies=[Depends(enforce_auth_rate_limit)])
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> MessageResponse:
    user = db.scalar(select(User).where(User.email == str(payload.email).casefold()))
    generic_message = (
        'If an account exists for that email, reset instructions may be sent shortly. '
        'Contact your administrator if they do not arrive.'
    )
    if user is None:
        return MessageResponse(message=generic_message)

    raw_token = new_token_id() + new_token_id()
    reset = PasswordResetToken(
        id=new_token_id(),
        user_id=user.id,
        token_hash=digest_token(raw_token),
        expires_at=datetime.now(timezone.utc).replace(microsecond=0)
        + timedelta(minutes=settings.password_reset_expire_minutes),
    )
    db.add(reset)
    db.commit()
    reset_url = f'{settings.frontend_origin}/reset-password?token={quote(raw_token)}'
    try:
        send_password_reset_email(user.email, reset_url)
    except (OSError, smtplib.SMTPException) as exc:
        logger.error('event=password_reset_email_delivery_failed error_type=%s', type(exc).__name__)
        db.delete(reset)
        db.commit()
    return MessageResponse(message=generic_message)


@router.post('/reset-password', response_model=MessageResponse, dependencies=[Depends(enforce_auth_rate_limit)])
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> MessageResponse:
    token_hash = digest_token(payload.token)
    now = datetime.now(timezone.utc)
    consume = db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
        .values(used_at=now)
    )
    if consume.rowcount != 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Reset link is invalid or expired')

    reset = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash))
    if reset is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Reset link is invalid or expired')
    user = db.get(User, reset.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Reset link is invalid or expired')
    user.password_hash = hash_password(payload.new_password)
    for session in user.refresh_sessions:
        if session.revoked_at is None:
            session.revoked_at = now
    db.commit()
    return MessageResponse(message='Password updated. You can now sign in.')
