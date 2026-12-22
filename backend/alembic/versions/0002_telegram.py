"""telegram mini app: username and notification switch

Revision ID: 0002
Revises: 0001
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("telegram_username", sa.String(length=100), nullable=False, server_default=""))
    op.add_column("users", sa.Column("notify_telegram", sa.Boolean(), nullable=False, server_default=sa.true()))


def downgrade() -> None:
    op.drop_column("users", "notify_telegram")
    op.drop_column("users", "telegram_username")
