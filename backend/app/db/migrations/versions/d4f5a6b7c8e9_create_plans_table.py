"""create plans table and seed default plans

Revision ID: d4f5a6b7c8e9
Revises: c3e4a5b6d7f8
Create Date: 2026-12-08 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'd4f5a6b7c8e9'
down_revision: Union[str, None] = 'c3e4a5b6d7f8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    plans = op.create_table(
        'plans',
        sa.Column('id', sa.UUID(), server_default=sa.text('gen_random_uuid()'), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('price_cents', sa.Integer(), nullable=True),
        sa.Column('currency', sa.String(length=3), server_default='INR', nullable=False),
        sa.Column('max_documents', sa.Integer(), nullable=True),
        sa.Column('max_messages_per_month', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('name'),
    )
    op.create_index('ix_plans_name', 'plans', ['name'], unique=True)

    # Seed the current (previously hardcoded) plans so behavior is unchanged.
    op.bulk_insert(
        plans,
        [
            {"name": "trial", "display_name": "Trial", "price_cents": 0, "currency": "INR",
             "max_documents": 10, "max_messages_per_month": 500, "is_active": True},
            {"name": "starter", "display_name": "Starter", "price_cents": 0, "currency": "INR",
             "max_documents": 50, "max_messages_per_month": 5000, "is_active": True},
            {"name": "pro", "display_name": "Pro", "price_cents": 0, "currency": "INR",
             "max_documents": 500, "max_messages_per_month": 50000, "is_active": True},
        ],
    )


def downgrade() -> None:
    op.drop_index('ix_plans_name', table_name='plans')
    op.drop_table('plans')
