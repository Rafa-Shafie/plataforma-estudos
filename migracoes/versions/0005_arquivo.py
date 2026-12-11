"""Arquivo: guardar o card sem apagar nem mudar a situação (ADR 0045).

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-11
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "card",
        sa.Column("arquivado_em", sa.DateTime(timezone=True), nullable=True),
        schema="pratica",
    )


def downgrade() -> None:
    op.drop_column("card", "arquivado_em", schema="pratica")
