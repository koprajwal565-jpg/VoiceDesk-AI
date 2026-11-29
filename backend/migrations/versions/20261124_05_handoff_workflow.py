"""Add human handoff workflow, staff, notifications and history.

Revision ID: 20261124_05
Revises: 20261124_04
Create Date: 2026-11-24
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '20261124_05'
down_revision = '20261124_04'
branch_labels = None
depends_on = None


def uuid_column(name: str, nullable: bool = False):
    return sa.Column(name, postgresql.UUID(as_uuid=True), nullable=nullable)


def upgrade() -> None:
    op.create_table(
        'handoff_staff',
        uuid_column('id'),
        uuid_column('business_id'),
        sa.Column('name', sa.String(length=160), nullable=False),
        sa.Column('email', sa.String(length=320), nullable=False),
        sa.Column('role', sa.String(length=80), server_default='staff', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('business_id', 'email', name='uq_handoff_staff_business_email'),
    )
    op.create_index('ix_handoff_staff_business_id', 'handoff_staff', ['business_id'])

    op.create_table(
        'handoff_requests',
        uuid_column('id'),
        uuid_column('business_id'),
        uuid_column('session_id', nullable=True),
        uuid_column('customer_id', nullable=True),
        uuid_column('assigned_staff_id', nullable=True),
        sa.Column('status', sa.String(length=20), server_default='pending', nullable=False),
        sa.Column('priority', sa.String(length=20), server_default='normal', nullable=False),
        sa.Column('subject', sa.String(length=240), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'assigned', 'in_progress', 'resolved', 'closed')",
            name='ck_handoff_requests_status',
        ),
        sa.CheckConstraint(
            "priority IN ('low', 'normal', 'high', 'urgent')",
            name='ck_handoff_requests_priority',
        ),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['session_id'], ['voice_sessions.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['assigned_staff_id'], ['handoff_staff.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_handoff_requests_business_id', 'handoff_requests', ['business_id'])
    op.create_index(
        'ix_handoff_requests_business_status_created',
        'handoff_requests',
        ['business_id', 'status', 'created_at'],
    )

    op.create_table(
        'handoff_history',
        uuid_column('id'),
        uuid_column('business_id'),
        uuid_column('handoff_request_id'),
        uuid_column('actor_user_id', nullable=True),
        sa.Column('event_type', sa.String(length=40), nullable=False),
        sa.Column('details', postgresql.JSON(astext_type=sa.Text()), server_default=sa.text("'{}'::json"), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['handoff_request_id'], ['handoff_requests.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['actor_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_handoff_history_business_id', 'handoff_history', ['business_id'])
    op.create_index('ix_handoff_history_request_created', 'handoff_history', ['handoff_request_id', 'created_at'])

    op.create_table(
        'in_app_notifications',
        uuid_column('id'),
        uuid_column('business_id'),
        uuid_column('staff_id', nullable=True),
        uuid_column('handoff_request_id', nullable=True),
        sa.Column('title', sa.String(length=240), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['business_id'], ['businesses.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['staff_id'], ['handoff_staff.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['handoff_request_id'], ['handoff_requests.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_in_app_notifications_business_id', 'in_app_notifications', ['business_id'])
    op.create_index('ix_in_app_notifications_business_created', 'in_app_notifications', ['business_id', 'created_at'])


def downgrade() -> None:
    op.drop_index('ix_in_app_notifications_business_created', table_name='in_app_notifications')
    op.drop_index('ix_in_app_notifications_business_id', table_name='in_app_notifications')
    op.drop_table('in_app_notifications')
    op.drop_index('ix_handoff_history_request_created', table_name='handoff_history')
    op.drop_index('ix_handoff_history_business_id', table_name='handoff_history')
    op.drop_table('handoff_history')
    op.drop_index('ix_handoff_requests_business_status_created', table_name='handoff_requests')
    op.drop_index('ix_handoff_requests_business_id', table_name='handoff_requests')
    op.drop_table('handoff_requests')
    op.drop_index('ix_handoff_staff_business_id', table_name='handoff_staff')
    op.drop_table('handoff_staff')
