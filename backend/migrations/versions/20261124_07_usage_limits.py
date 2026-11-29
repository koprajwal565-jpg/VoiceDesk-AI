"""Add configurable SaaS usage limits and monthly accounting.

Revision ID: 20261124_07
Revises: 20261124_06
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '20261124_07'
down_revision: Union[str, None] = '20261124_06'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('businesses', sa.Column('plan', sa.String(length=20), nullable=False, server_default='free'))
    op.alter_column('businesses', 'plan', server_default=None)
    op.create_check_constraint(
        'ck_businesses_plan',
        'businesses',
        "plan IN ('free', 'starter', 'professional', 'business')",
    )
    op.create_table(
        'usage_periods',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('business_id', sa.Uuid(), nullable=False),
        sa.Column('period_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('period_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ai_requests', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('audio_seconds', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('stt_seconds', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('tts_seconds', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('business_id', 'period_start', name='uq_usage_period_business_start'),
    )
    op.create_index('ix_usage_period_business_start', 'usage_periods', ['business_id', 'period_start'])
    op.create_index(op.f('ix_usage_periods_business_id'), 'usage_periods', ['business_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_usage_periods_business_id'), table_name='usage_periods')
    op.drop_index('ix_usage_period_business_start', table_name='usage_periods')
    op.drop_table('usage_periods')
    op.drop_constraint('ck_businesses_plan', 'businesses', type_='check')
    op.drop_column('businesses', 'plan')
