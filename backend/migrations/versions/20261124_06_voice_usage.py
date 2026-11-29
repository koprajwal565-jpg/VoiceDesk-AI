"""Add provider usage ledger for voice operations.

Revision ID: 20261124_06
Revises: 20261124_05
Create Date: 2026-11-24
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '20261124_06'
down_revision = '20261124_05'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'voice_usage_events',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('business_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('provider', sa.String(length=40), nullable=False),
        sa.Column('operation', sa.String(length=40), nullable=False),
        sa.Column('input_units', sa.Integer(), server_default='0', nullable=False),
        sa.Column('output_units', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['session_id'], ['voice_sessions.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_voice_usage_events_business_id', 'voice_usage_events', ['business_id'])
    op.create_index('ix_voice_usage_business_created', 'voice_usage_events', ['business_id', 'created_at'])


def downgrade() -> None:
    op.drop_index('ix_voice_usage_business_created', table_name='voice_usage_events')
    op.drop_index('ix_voice_usage_events_business_id', table_name='voice_usage_events')
    op.drop_table('voice_usage_events')
