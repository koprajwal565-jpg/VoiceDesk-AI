from functools import cached_property
import json
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


class Settings(BaseSettings):
    app_name: str = 'VoiceDesk AI'
    app_env: Literal['development', 'production']
    secret_key: str = Field(default='change-me-in-production', repr=False)
    jwt_algorithm: str = 'HS256'
    access_token_expire_minutes: int = Field(default=15, gt=0, le=1440)
    refresh_token_expire_days: int = Field(default=14, gt=0, le=365)
    password_reset_expire_minutes: int = Field(default=30, gt=0, le=1440)
    postgres_server: str = 'localhost'
    postgres_port: int = 5432
    postgres_db: str = 'voicedesk'
    postgres_user: str = 'postgres'
    postgres_password: str = Field(default='postgres', repr=False)
    postgres_sslmode: str = 'prefer'
    database_url_override: str | None = Field(default=None, validation_alias='DATABASE_URL', repr=False)
    redis_url: str = Field(default='redis://localhost:6379/0', repr=False)
    auth_rate_limit_enabled: bool = True
    auth_rate_limit_requests: int = Field(default=10, ge=1, le=1000)
    auth_rate_limit_window_seconds: int = Field(default=60, ge=1, le=86400)
    frontend_origin: str = 'http://localhost:5173'
    cookie_secure: bool = False
    smtp_host: str = 'localhost'
    smtp_port: int = 1025
    smtp_user: str | None = Field(default=None, repr=False)
    smtp_password: str | None = Field(default=None, repr=False)
    smtp_from_email: str = 'no-reply@voicedesk.local'
    smtp_use_tls: bool = False
    voice_llm_provider: Literal['mock', 'localai'] = 'mock'
    voice_stt_provider: Literal['mock', 'localai'] = 'mock'
    voice_tts_provider: Literal['mock', 'localai'] = 'mock'
    voice_localai_enabled: bool = False
    localai_base_url: str = 'http://127.0.0.1:8080'
    localai_api_key: str | None = Field(default=None, repr=False)
    localai_llm_model: str = ''
    localai_stt_model: str = ''
    localai_tts_model: str = ''
    voice_language: str = 'en'
    voice_tts_name: str | None = None
    voice_tts_speed: float = Field(default=1.0, ge=0.25, le=4.0)
    voice_tts_format: Literal['wav', 'mp3', 'opus', 'aac', 'flac'] = 'wav'
    voice_provider_timeout_seconds: int = Field(default=20, ge=1, le=120)
    voice_provider_retries: int = Field(default=1, ge=0, le=2)
    voice_audio_max_bytes: int = Field(default=10_000_000, ge=1024, le=25_000_000)
    usage_plan_limits_json: str = Field(
        default='{"free":{"ai_requests":100,"receptionist_sessions":100,"tokens":100000,"audio_seconds":600,"stt_seconds":600,"tts_seconds":600},"starter":{"ai_requests":1000,"receptionist_sessions":1000,"tokens":1000000,"audio_seconds":6000,"stt_seconds":6000,"tts_seconds":6000},"professional":{"ai_requests":5000,"receptionist_sessions":5000,"tokens":5000000,"audio_seconds":30000,"stt_seconds":30000,"tts_seconds":30000},"business":{"ai_requests":20000,"receptionist_sessions":20000,"tokens":20000000,"audio_seconds":120000,"stt_seconds":120000,"tts_seconds":120000}}',
        validation_alias='USAGE_PLAN_LIMITS_JSON',
        repr=False,
    )

    @cached_property
    def usage_plan_limits(self) -> dict[str, dict[str, int]]:
        try:
            value = json.loads(self.usage_plan_limits_json)
        except json.JSONDecodeError as exc:
            raise ValueError('USAGE_PLAN_LIMITS_JSON must contain valid JSON') from exc
        required_plans = {'free', 'starter', 'professional', 'business'}
        required_limits = {'ai_requests', 'receptionist_sessions', 'tokens', 'audio_seconds', 'stt_seconds', 'tts_seconds'}
        if not isinstance(value, dict) or set(value) != required_plans:
            raise ValueError('USAGE_PLAN_LIMITS_JSON must define free, starter, professional and business')
        normalized: dict[str, dict[str, int]] = {}
        for plan, limits in value.items():
            if not isinstance(limits, dict) or not required_limits.issubset(set(limits)):
                missing = required_limits - set(limits)
                if missing == {'receptionist_sessions'}:
                    limits = dict(limits)
                    limits['receptionist_sessions'] = {
                        'free': 100,
                        'starter': 1000,
                        'professional': 5000,
                        'business': 20000,
                    }[plan]
                else:
                    raise ValueError('Each usage plan must define all usage limits')
            if any(not isinstance(amount, int) or isinstance(amount, bool) or amount < 0 for amount in limits.values()):
                raise ValueError('Usage limits must be non-negative integers')
            normalized[plan] = limits
        return normalized

    @field_validator('jwt_algorithm')
    @classmethod
    def restrict_jwt_algorithm(cls, value: str) -> str:
        if value != 'HS256':
            raise ValueError('JWT_ALGORITHM must be HS256')
        return value

    @model_validator(mode='after')
    def require_secure_production_cookies(self):
        localai_selected = any(
            provider == 'localai'
            for provider in (self.voice_llm_provider, self.voice_stt_provider, self.voice_tts_provider)
        )
        if self.voice_llm_provider == 'localai' and not self.localai_llm_model.strip():
            raise ValueError('LOCALAI_LLM_MODEL is required when VOICE_LLM_PROVIDER=localai')
        if self.voice_stt_provider == 'localai' and not self.localai_stt_model.strip():
            raise ValueError('LOCALAI_STT_MODEL is required when VOICE_STT_PROVIDER=localai')
        if self.voice_tts_provider == 'localai' and not self.localai_tts_model.strip():
            raise ValueError('LOCALAI_TTS_MODEL is required when VOICE_TTS_PROVIDER=localai')
        if localai_selected and not self.voice_localai_enabled:
            raise ValueError('Set VOICE_LOCALAI_ENABLED=true before selecting a LocalAI provider')
        if localai_selected:
            localai_url = urlsplit(self.localai_base_url)
            localai_host = (localai_url.hostname or '').casefold()
            if (
                localai_url.scheme not in {'http', 'https'}
                or not localai_host
                or localai_url.username
                or localai_url.password
                or localai_url.query
                or localai_url.fragment
            ):
                raise ValueError('LOCALAI_BASE_URL must be an HTTP(S) origin without credentials or query data')
            if localai_url.scheme == 'http' and localai_host not in {
                'localhost',
                '127.0.0.1',
                '::1',
                'host.docker.internal',
            }:
                raise ValueError('HTTP LocalAI connections are allowed only to local development hosts')
            if self.app_env.casefold() == 'production':
                if localai_url.scheme != 'https':
                    raise ValueError('LOCALAI_BASE_URL must use HTTPS in production')
                if not self.localai_api_key:
                    raise ValueError('LOCALAI_API_KEY is required when using LocalAI in production')
        if self.app_env.casefold() == 'production':
            if (
                self.secret_key == 'change-me-in-production'
                or self.secret_key.casefold().startswith('replace-')
                or len(self.secret_key.encode('utf-8')) < 32
            ):
                raise ValueError('SECRET_KEY must contain at least 32 bytes in production')
            if not self.cookie_secure:
                raise ValueError('COOKIE_SECURE must be true in production')
            if not self.auth_rate_limit_enabled:
                raise ValueError('AUTH_RATE_LIMIT_ENABLED must be true in production')
            if not self.smtp_use_tls:
                raise ValueError('SMTP_USE_TLS must be true in production')
            frontend = urlsplit(self.frontend_origin)
            if (
                frontend.scheme != 'https'
                or not frontend.netloc
                or frontend.username
                or frontend.password
                or frontend.path not in {'', '/'}
                or frontend.query
                or frontend.fragment
            ):
                raise ValueError('FRONTEND_ORIGIN must use HTTPS in production')
            if self.database_url_override:
                database_url = make_url(self.database_url_override)
                sslmode = str(database_url.query.get('sslmode', '')).casefold()
            else:
                sslmode = self.postgres_sslmode.casefold()
                if (
                    len(self.postgres_password) < 16
                    or self.postgres_password.casefold().startswith('replace-')
                    or self.postgres_password == 'postgres'
                ):
                    raise ValueError('Set a strong POSTGRES_PASSWORD or DATABASE_URL in production')
            if sslmode not in {'verify-ca', 'verify-full'}:
                raise ValueError('Production PostgreSQL connections must use sslmode=verify-ca or verify-full')
        if bool(self.smtp_user) != bool(self.smtp_password):
            raise ValueError('SMTP_USER and SMTP_PASSWORD must either both be set or both be empty')
        return self

    @cached_property
    def sqlalchemy_database_url(self) -> URL | str:
        if self.database_url_override:
            return self.database_url_override
        database_url = URL.create(
            'postgresql+psycopg',
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_server,
            port=self.postgres_port,
            database=self.postgres_db,
        )
        if self.postgres_sslmode != 'prefer':
            return database_url.update_query_dict({'sslmode': self.postgres_sslmode})
        return database_url

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / '.env',
        env_file_encoding='utf-8',
        case_sensitive=False,
        populate_by_name=True,
        extra='ignore',
    )


settings = Settings()
