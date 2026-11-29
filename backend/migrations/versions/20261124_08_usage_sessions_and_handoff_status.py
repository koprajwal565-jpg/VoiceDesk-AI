"""Add receptionist session accounting and rejected handoff status.

Revision ID: 20261124_08
Revises: 20261124_07
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '20261124_08'
down_revision: Union[str, None] = '20261124_07'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'usage_periods',
        sa.Column('receptionist_sessions', sa.Integer(), nullable=False, server_default='0'),
    )
    op.alter_column('usage_periods', 'receptionist_sessions', server_default=None)
    op.drop_constraint('ck_handoff_requests_status', 'handoff_requests', type_='check')
    op.create_check_constraint(
        'ck_handoff_requests_status',
        'handoff_requests',
        "status IN ('pending', 'assigned', 'in_progress', 'resolved', 'rejected', 'closed')",
    )


def downgrade() -> None:
    op.drop_constraint('ck_handoff_requests_status', 'handoff_requests', type_='check')
    op.create_check_constraint(
        'ck_handoff_requests_status',
        'handoff_requests',
        "status IN ('pending', 'assigned', 'in_progress', 'resolved', 'closed')",
    )
    op.drop_column('usage_periods', 'receptionist_sessions')
