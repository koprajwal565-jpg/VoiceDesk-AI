"""Add persistent voice sessions and conversation messages.

Revision ID: 20261105_03
Revises: 20261103_02
Create Date: 2026-11-05
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '20261105_03'
down_revision = '20261103_02'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'voice_sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('business_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('customer_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('status', sa.String(length=20), server_default='active', nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column(
            'workflow_state',
            postgresql.JSON(astext_type=sa.Text()),
            server_default=sa.text("'{}'::json"),
            nullable=False,
        ),
        sa.Column('started_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('active', 'ended', 'interrupted', 'failed')",
            name='ck_voice_sessions_status',
        ),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('id', 'business_id', name='uq_voice_sessions_id_business'),
    )
    op.create_index(
        'ix_voice_sessions_business_started',
        'voice_sessions',
        ['business_id', 'started_at'],
    )

    op.create_table(
        'voice_messages',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('business_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "role IN ('user', 'assistant', 'system')",
            name='ck_voice_messages_role',
        ),
        sa.ForeignKeyConstraint(
            ['session_id', 'business_id'],
            ['voice_sessions.id', 'voice_sessions.business_id'],
            ondelete='CASCADE',
            name='fk_voice_messages_session_business',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_voice_messages_session_created',
        'voice_messages',
        ['session_id', 'created_at'],
    )


def downgrade() -> None:
    op.drop_index('ix_voice_messages_session_created', table_name='voice_messages')
    op.drop_table('voice_messages')
    op.drop_index('ix_voice_sessions_business_started', table_name='voice_sessions')
    op.drop_table('voice_sessions')
