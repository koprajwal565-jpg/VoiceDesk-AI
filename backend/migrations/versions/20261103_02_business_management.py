"""Add business settings, receptionist, customer, appointment and FAQ data.

Revision ID: 20261103_02
Revises: 20261103_01
Create Date: 2026-11-03
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '20261103_02'
down_revision = '20261103_01'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('businesses', sa.Column('description', sa.Text(), nullable=True))
    op.add_column('businesses', sa.Column('contact_phone', sa.String(length=40), nullable=True))
    op.add_column('businesses', sa.Column('contact_email', sa.String(length=320), nullable=True))
    op.add_column('businesses', sa.Column('address', sa.Text(), nullable=True))
    op.add_column(
        'businesses',
        sa.Column('timezone', sa.String(length=80), server_default='UTC', nullable=False),
    )
    op.add_column(
        'businesses',
        sa.Column(
            'working_hours',
            postgresql.JSON(astext_type=sa.Text()),
            server_default=sa.text("'{}'::json"),
            nullable=False,
        ),
    )

    op.create_table(
        'receptionist_settings',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('business_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=100), server_default='VoiceDesk', nullable=False),
        sa.Column(
            'greeting_message',
            sa.String(length=1000),
            server_default='Hello, thanks for calling. How can I help you today?',
            nullable=False,
        ),
        sa.Column('language', sa.String(length=80), server_default='English', nullable=False),
        sa.Column('tone', sa.String(length=80), server_default='Warm and professional', nullable=False),
        sa.Column('instructions', sa.Text(), server_default='', nullable=False),
        sa.Column('is_available', sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('business_id'),
    )
    op.create_index(
        'ix_receptionist_settings_business_id',
        'receptionist_settings',
        ['business_id'],
        unique=True,
    )

    op.create_table(
        'customers',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('business_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=160), nullable=False),
        sa.Column('phone', sa.String(length=40), nullable=True),
        sa.Column('email', sa.String(length=320), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('id', 'business_id', name='uq_customers_id_business'),
    )
    op.create_index('ix_customers_business_id', 'customers', ['business_id'], unique=False)

    op.create_table(
        'appointments',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('business_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('customer_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('service', sa.String(length=160), nullable=False),
        sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ends_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(length=20), server_default='confirmed', nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(
            ['customer_id', 'business_id'],
            ['customers.id', 'customers.business_id'],
            ondelete='RESTRICT',
            name='fk_appointments_customer_business',
        ),
        sa.CheckConstraint('ends_at > starts_at', name='ck_appointments_positive_interval'),
        sa.CheckConstraint(
            "status IN ('pending', 'confirmed', 'cancelled', 'completed', 'rescheduled')",
            name='ck_appointments_status',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_appointments_business_id', 'appointments', ['business_id'], unique=False)
    op.create_index('ix_appointments_starts_at', 'appointments', ['starts_at'], unique=False)

    op.create_table(
        'faqs',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('business_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('question', sa.String(length=500), nullable=False),
        sa.Column('answer', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_faqs_business_id', 'faqs', ['business_id'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_faqs_business_id', table_name='faqs')
    op.drop_table('faqs')
    op.drop_index('ix_appointments_starts_at', table_name='appointments')
    op.drop_index('ix_appointments_business_id', table_name='appointments')
    op.drop_table('appointments')
    op.drop_index('ix_customers_business_id', table_name='customers')
    op.drop_table('customers')
    op.drop_index('ix_receptionist_settings_business_id', table_name='receptionist_settings')
    op.drop_table('receptionist_settings')
    op.drop_column('businesses', 'working_hours')
    op.drop_column('businesses', 'timezone')
    op.drop_column('businesses', 'address')
    op.drop_column('businesses', 'contact_email')
    op.drop_column('businesses', 'contact_phone')
    op.drop_column('businesses', 'description')
