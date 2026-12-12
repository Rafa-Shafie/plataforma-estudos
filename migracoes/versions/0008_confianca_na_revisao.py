"""Confiança marcada antes de revelar a resposta (ADR 0037).

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-11
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | None = None
depends_on: str | None = None

GRAUS = "'chutando', 'talvez', 'seguro', 'certeza'"


def upgrade() -> None:
    # Opcional: as revisões já feitas ficam sem confiança, e pular a marca também a deixa vazia.
    op.add_column(
        "revisao", sa.Column("confianca", sa.String(length=10), nullable=True), schema="pratica"
    )
    op.create_check_constraint(
        "ck_revisao_confianca",
        "revisao",
        f"confianca is null or confianca in ({GRAUS})",
        schema="pratica",
    )


def downgrade() -> None:
    op.drop_constraint("ck_revisao_confianca", "revisao", schema="pratica")
    op.drop_column("revisao", "confianca", schema="pratica")
