"""Descarte de um item da fila de aprendizado (ADR 0050).

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-14
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # Vazio: o item está na fila. Os que já existem continuam nela.
    op.add_column(
        "item_da_fila",
        sa.Column("descartado_em", sa.DateTime(timezone=True), nullable=True),
        schema="conhecimento",
    )


def downgrade() -> None:
    op.drop_column("item_da_fila", "descartado_em", schema="conhecimento")
