"""A revisão guarda se veio do aquecimento (ADR 0062).

Revision ID: 0020
Revises: 0019
Create Date: 2026-12-23
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: str | None = "0019"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "revisao",
        sa.Column("aquecimento", sa.Boolean(), server_default=sa.false(), nullable=False),
        schema="pratica",
    )


def downgrade() -> None:
    op.drop_column("revisao", "aquecimento", schema="pratica")
