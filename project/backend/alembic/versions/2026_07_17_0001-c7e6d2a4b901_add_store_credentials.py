"""Add credential columns to stores.

Revision ID: c7e6d2a4b901
Revises:
Create Date: 2026-07-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c7e6d2a4b901"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "stores",
        sa.Column("api_key", sa.Text(), nullable=True, comment="API Key"),
    )
    op.add_column(
        "stores",
        sa.Column("api_secret", sa.Text(), nullable=True, comment="API Secret"),
    )
    op.add_column(
        "stores",
        sa.Column("refresh_token", sa.Text(), nullable=True, comment="Refresh Token"),
    )


def downgrade() -> None:
    op.drop_column("stores", "refresh_token")
    op.drop_column("stores", "api_secret")
    op.drop_column("stores", "api_key")
