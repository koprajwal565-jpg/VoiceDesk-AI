"""Add guarded appointment operation audit history.

Revision ID: 20261124_04
Revises: 20261105_03
Create Date: 2026-11-24
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '20261124_04'
down_revision = '20261105_03'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'appointment_audit_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('business_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('appointment_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('actor_user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('action', sa.String(length=30), nullable=False),
        sa.Column('idempotency_key', sa.String(length=120), nullable=False),
        sa.Column('details', postgresql.JSON(astext_type=sa.Text()), server_default=sa.text("'{}'::json"), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('business_id', 'idempotency_key', name='uq_appointment_audit_business_idempotency'),
    )
    op.create_index(
        'ix_appointment_audit_events_business_id',
        'appointment_audit_events',
        ['business_id'],
    )
    op.create_index(
        'ix_appointment_audit_events_appointment_id',
        'appointment_audit_events',
        ['appointment_id'],
    )
    op.create_index(
        'ix_appointment_audit_appointment_created',
        'appointment_audit_events',
        ['appointment_id', 'created_at'],
    )


def downgrade() -> None:
    op.drop_index('ix_appointment_audit_appointment_created', table_name='appointment_audit_events')
    op.drop_index('ix_appointment_audit_events_appointment_id', table_name='appointment_audit_events')
    op.drop_index('ix_appointment_audit_events_business_id', table_name='appointment_audit_events')
    op.drop_table('appointment_audit_events')
