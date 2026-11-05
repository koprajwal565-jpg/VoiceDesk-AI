import jwt
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


@pytest.fixture(autouse=True)
def isolate_database_url(monkeypatch):
    monkeypatch.delenv('DATABASE_URL', raising=False)


def test_passwords_use_argon2_and_reject_mismatches():
    encoded = hash_password('a-long-secure-passphrase')

    assert encoded.startswith('$argon2id$')
    assert verify_password('a-long-secure-passphrase', encoded)
    assert not verify_password('incorrect-passphrase', encoded)


def test_jwt_token_types_are_separated():
    access = create_access_token('user-id')
    refresh, _, _ = create_refresh_token('user-id')

    assert decode_token(access, 'access')['sub'] == 'user-id'
    assert decode_token(refresh, 'refresh')['type'] == 'refresh'
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(refresh, 'access')
    with pytest.raises(jwt.InvalidTokenError):
        decode_token(access, 'refresh')


def test_production_settings_require_strong_secrets_and_secure_cookies():
    with pytest.raises(ValidationError):
        Settings(app_env='production', secret_key='too-short', cookie_secure=True)

    with pytest.raises(ValidationError):
        Settings(
            app_env='production',
            secret_key='replace-with-a-random-secret-at-least-32-characters',
            cookie_secure=True,
        )

    with pytest.raises(ValidationError):
        Settings(
            app_env='production',
            secret_key='s' * 40,
            cookie_secure=False,
            postgres_password='a-strong-postgres-password',
        )

    with pytest.raises(ValidationError):
        Settings(
            app_env='production',
            secret_key='s' * 40,
            cookie_secure=True,
            postgres_password='postgres',
        )

    settings = Settings(
        app_env='production',
        secret_key='s' * 40,
        cookie_secure=True,
        frontend_origin='https://app.example.com',
        postgres_sslmode='verify-full',
        smtp_use_tls=True,
        postgres_password='a-strong-postgres-password',
        _env_file=None,
    )
    assert settings.cookie_secure is True


def test_production_requires_tls_for_smtp_and_paired_credentials():
    with pytest.raises(ValidationError, match='SMTP_USE_TLS'):
        Settings(
            app_env='production',
            secret_key='s' * 40,
            cookie_secure=True,
            frontend_origin='https://app.example.com',
            postgres_sslmode='verify-full',
            postgres_password='a-strong-postgres-password',
            _env_file=None,
        )

    with pytest.raises(ValidationError, match='both be set'):
        Settings(app_env='development', smtp_user='smtp-user', _env_file=None)

    with pytest.raises(ValidationError, match='AUTH_RATE_LIMIT_ENABLED'):
        Settings(
            app_env='production',
            secret_key='s' * 40,
            cookie_secure=True,
            smtp_use_tls=True,
            auth_rate_limit_enabled=False,
            postgres_password='a-strong-postgres-password',
            frontend_origin='https://app.example.com',
            postgres_sslmode='verify-full',
            _env_file=None,
        )


def test_settings_repr_redacts_credentials_and_database_urls():
    settings = Settings(
        app_env='development',
        secret_key='sensitive-signing-key',
        postgres_password='sensitive-database-password',
        smtp_user='test-smtp-user',
        smtp_password='sensitive-smtp-password',
        database_url_override='postgresql://user:sensitive-url-password@localhost/db',
        redis_url='redis://user:sensitive-redis-password@localhost/0',
        _env_file=None,
    )

    representation = repr(settings)
    assert 'sensitive-signing-key' not in representation
    assert 'sensitive-database-password' not in representation
    assert 'sensitive-smtp-password' not in representation
    assert 'sensitive-url-password' not in representation
    assert 'sensitive-redis-password' not in representation


def test_only_hs256_is_permitted_for_jwt_signing():
    with pytest.raises(ValidationError):
        Settings(app_env='development', jwt_algorithm='none', _env_file=None)


def test_app_environment_must_be_explicit_and_recognized():
    with pytest.raises(ValidationError, match='app_env'):
        Settings(_env_file=None)

    with pytest.raises(ValidationError):
        Settings(app_env='prod', _env_file=None)

    Settings(app_env='development', _env_file=None)


def test_production_requires_https_frontend_and_verified_database_tls():
    with pytest.raises(ValidationError, match='FRONTEND_ORIGIN'):
        Settings(
            app_env='production',
            secret_key='s' * 40,
            cookie_secure=True,
            postgres_password='a-strong-postgres-password',
            postgres_sslmode='verify-full',
            smtp_use_tls=True,
            _env_file=None,
        )

    with pytest.raises(ValidationError, match='sslmode'):
        Settings(
            app_env='production',
            secret_key='s' * 40,
            cookie_secure=True,
            frontend_origin='https://app.example.com',
            database_url_override='postgresql+psycopg://user:password@db.example.com/voicedesk?sslmode=require',
            smtp_use_tls=True,
            _env_file=None,
        )

    Settings(
        app_env='production',
        secret_key='s' * 40,
        cookie_secure=True,
        frontend_origin='https://app.example.com',
        database_url_override='postgresql+psycopg://user:password@db.example.com/voicedesk?sslmode=verify-full',
        smtp_use_tls=True,
        _env_file=None,
    )

    with pytest.raises(ValidationError, match='sslmode'):
        Settings(
            app_env='production',
            secret_key='s' * 40,
            cookie_secure=True,
            frontend_origin='https://app.example.com',
            postgres_password='a-strong-postgres-password',
            smtp_use_tls=True,
            _env_file=None,
        )
