"""add plans.features and tenants.bot_settings

Revision ID: e5a6b7c8d9f0
Revises: d4f5a6b7c8e9
Create Date: 2026-12-16 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'e5a6b7c8d9f0'
down_revision: Union[str, None] = 'd4f5a6b7c8e9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'plans',
        sa.Column(
            'features',
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
    )
    op.add_column(
        'tenants',
        sa.Column('bot_settings', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    # Default entitlement: answer-style customization on starter and pro, off for trial.
    # Superadmins can change this per plan from the Plans panel.
    op.execute(
        "UPDATE plans SET features = '{\"answer_customization\": true}'::jsonb "
        "WHERE name IN ('starter', 'pro')"
    )


def downgrade() -> None:
    op.drop_column('tenants', 'bot_settings')
    op.drop_column('plans', 'features')
