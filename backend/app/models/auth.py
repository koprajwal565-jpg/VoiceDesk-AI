import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    JSON,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


class User(Base):
    __tablename__ = 'users'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    business: Mapped['Business | None'] = relationship(
        back_populates='owner', cascade='all, delete-orphan', uselist=False
    )
    refresh_sessions: Mapped[list['RefreshSession']] = relationship(
        back_populates='user', cascade='all, delete-orphan'
    )
    password_reset_tokens: Mapped[list['PasswordResetToken']] = relationship(
        back_populates='user', cascade='all, delete-orphan'
    )


class Business(Base):
    __tablename__ = 'businesses'
    __table_args__ = (
        CheckConstraint(
            "plan IN ('free', 'starter', 'professional', 'business')",
            name='ck_businesses_plan',
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('users.id', ondelete='CASCADE'), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(180), unique=True, index=True, nullable=False)
    industry: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    timezone: Mapped[str] = mapped_column(String(80), default='UTC', nullable=False)
    working_hours: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    plan: Mapped[str] = mapped_column(String(20), default='free', nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    owner: Mapped[User] = relationship(back_populates='business')
    receptionist_settings: Mapped['ReceptionistSettings | None'] = relationship(
        back_populates='business', cascade='all, delete-orphan', uselist=False
    )
    customers: Mapped[list['Customer']] = relationship(back_populates='business', cascade='all, delete-orphan')
    appointments: Mapped[list['Appointment']] = relationship(back_populates='business', cascade='all, delete-orphan')
    faqs: Mapped[list['FAQ']] = relationship(back_populates='business', cascade='all, delete-orphan')
    voice_sessions: Mapped[list['VoiceSession']] = relationship(
        back_populates='business', cascade='all, delete-orphan'
    )


class RefreshSession(Base):
    __tablename__ = 'refresh_sessions'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped[User] = relationship(back_populates='refresh_sessions')


class PasswordResetToken(Base):
    __tablename__ = 'password_reset_tokens'

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('users.id', ondelete='CASCADE'), index=True, nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    user: Mapped[User] = relationship(back_populates='password_reset_tokens')


class ReceptionistSettings(Base):
    __tablename__ = 'receptionist_settings'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), unique=True, index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), default='VoiceDesk', nullable=False)
    greeting_message: Mapped[str] = mapped_column(
        String(1000), default='Hello, thanks for calling. How can I help you today?', nullable=False
    )
    language: Mapped[str] = mapped_column(String(80), default='English', nullable=False)
    tone: Mapped[str] = mapped_column(String(80), default='Warm and professional', nullable=False)
    instructions: Mapped[str] = mapped_column(Text, default='', nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    business: Mapped[Business] = relationship(back_populates='receptionist_settings')


class Customer(Base):
    __tablename__ = 'customers'
    __table_args__ = (UniqueConstraint('id', 'business_id', name='uq_customers_id_business'),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    business: Mapped[Business] = relationship(back_populates='customers')
    appointments: Mapped[list['Appointment']] = relationship(
        back_populates='customer', overlaps='business,appointments'
    )
    voice_sessions: Mapped[list['VoiceSession']] = relationship(back_populates='customer')


class Appointment(Base):
    __tablename__ = 'appointments'
    __table_args__ = (
        CheckConstraint('ends_at > starts_at', name='ck_appointments_positive_interval'),
        CheckConstraint(
            "status IN ('pending', 'confirmed', 'cancelled', 'completed', 'rescheduled')",
            name='ck_appointments_status',
        ),
        ForeignKeyConstraint(
            ['customer_id', 'business_id'],
            ['customers.id', 'customers.business_id'],
            ondelete='RESTRICT',
            name='fk_appointments_customer_business',
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    service: Mapped[str] = mapped_column(String(160), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default='confirmed', nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    business: Mapped[Business] = relationship(back_populates='appointments', overlaps='customer,appointments')
    customer: Mapped[Customer] = relationship(back_populates='appointments', overlaps='business,appointments')
    audit_events: Mapped[list['AppointmentAudit']] = relationship(
        back_populates='appointment', cascade='all, delete-orphan'
    )


class AppointmentAudit(Base):
    __tablename__ = 'appointment_audit_events'
    __table_args__ = (
        UniqueConstraint(
            'business_id',
            'idempotency_key',
            name='uq_appointment_audit_business_idempotency',
        ),
        Index('ix_appointment_audit_appointment_created', 'appointment_id', 'created_at'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    appointment_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('appointments.id', ondelete='CASCADE'), index=True, nullable=False
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('users.id', ondelete='SET NULL'), nullable=True
    )
    action: Mapped[str] = mapped_column(String(30), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    appointment: Mapped[Appointment] = relationship(back_populates='audit_events')


class HandoffStaff(Base):
    __tablename__ = 'handoff_staff'
    __table_args__ = (
        UniqueConstraint('business_id', 'email', name='uq_handoff_staff_business_email'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    role: Mapped[str] = mapped_column(String(80), default='staff', nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class HandoffRequest(Base):
    __tablename__ = 'handoff_requests'
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'assigned', 'in_progress', 'resolved', 'rejected', 'closed')",
            name='ck_handoff_requests_status',
        ),
        CheckConstraint(
            "priority IN ('low', 'normal', 'high', 'urgent')",
            name='ck_handoff_requests_priority',
        ),
        Index('ix_handoff_requests_business_status_created', 'business_id', 'status', 'created_at'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('voice_sessions.id', ondelete='SET NULL'), nullable=True
    )
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('customers.id', ondelete='SET NULL'), nullable=True
    )
    assigned_staff_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('handoff_staff.id', ondelete='SET NULL'), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), default='pending', nullable=False)
    priority: Mapped[str] = mapped_column(String(20), default='normal', nullable=False)
    subject: Mapped[str] = mapped_column(String(240), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class HandoffHistory(Base):
    __tablename__ = 'handoff_history'
    __table_args__ = (
        Index('ix_handoff_history_request_created', 'handoff_request_id', 'created_at'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    handoff_request_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('handoff_requests.id', ondelete='CASCADE'), index=True, nullable=False
    )
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('users.id', ondelete='SET NULL'), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    details: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class InAppNotification(Base):
    __tablename__ = 'in_app_notifications'
    __table_args__ = (
        Index('ix_in_app_notifications_business_created', 'business_id', 'created_at'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    staff_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('handoff_staff.id', ondelete='CASCADE'), nullable=True
    )
    handoff_request_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('handoff_requests.id', ondelete='CASCADE'), nullable=True
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class VoiceUsageEvent(Base):
    __tablename__ = 'voice_usage_events'
    __table_args__ = (
        Index('ix_voice_usage_business_created', 'business_id', 'created_at'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('voice_sessions.id', ondelete='SET NULL'), nullable=True
    )
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    operation: Mapped[str] = mapped_column(String(40), nullable=False)
    input_units: Mapped[int] = mapped_column(default=0, nullable=False)
    output_units: Mapped[int] = mapped_column(default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class UsagePeriod(Base):
    __tablename__ = 'usage_periods'
    __table_args__ = (
        UniqueConstraint('business_id', 'period_start', name='uq_usage_period_business_start'),
        Index('ix_usage_period_business_start', 'business_id', 'period_start'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ai_requests: Mapped[int] = mapped_column(default=0, nullable=False)
    receptionist_sessions: Mapped[int] = mapped_column(default=0, nullable=False)
    tokens: Mapped[int] = mapped_column(default=0, nullable=False)
    audio_seconds: Mapped[int] = mapped_column(default=0, nullable=False)
    stt_seconds: Mapped[int] = mapped_column(default=0, nullable=False)
    tts_seconds: Mapped[int] = mapped_column(default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class FAQ(Base):
    __tablename__ = 'faqs'

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), index=True, nullable=False
    )
    question: Mapped[str] = mapped_column(String(500), nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    business: Mapped[Business] = relationship(back_populates='faqs')


class VoiceSession(Base):
    __tablename__ = 'voice_sessions'
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'ended', 'interrupted', 'failed')",
            name='ck_voice_sessions_status',
        ),
        UniqueConstraint('id', 'business_id', name='uq_voice_sessions_id_business'),
        Index('ix_voice_sessions_business_started', 'business_id', 'started_at'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    business_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('businesses.id', ondelete='CASCADE'), nullable=False
    )
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('customers.id', ondelete='SET NULL'), nullable=True
    )
    status: Mapped[str] = mapped_column(String(20), default='active', nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    workflow_state: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    business: Mapped[Business] = relationship(back_populates='voice_sessions')
    customer: Mapped[Customer | None] = relationship(back_populates='voice_sessions')
    messages: Mapped[list['VoiceMessage']] = relationship(
        back_populates='session', cascade='all, delete-orphan', order_by='VoiceMessage.created_at'
    )


class VoiceMessage(Base):
    __tablename__ = 'voice_messages'
    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'assistant', 'system')",
            name='ck_voice_messages_role',
        ),
        ForeignKeyConstraint(
            ['session_id', 'business_id'],
            ['voice_sessions.id', 'voice_sessions.business_id'],
            ondelete='CASCADE',
            name='fk_voice_messages_session_business',
        ),
        Index('ix_voice_messages_session_created', 'session_id', 'created_at'),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    business_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    session: Mapped[VoiceSession] = relationship(back_populates='messages')
