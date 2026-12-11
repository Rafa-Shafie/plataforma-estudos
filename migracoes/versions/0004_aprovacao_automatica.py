"""Aprovação automática: o interruptor e o rastro de cada card (ADR 0042).

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-11
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    for coluna in (
        sa.Column("aprovado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("aprovado_por", sa.String(length=20), nullable=True),
        sa.Column("versao_da_politica", sa.Integer(), nullable=True),
        sa.Column("retido_por", sa.Text(), nullable=True),
    ):
        op.add_column("card", coluna, schema="pratica")
    op.create_check_constraint(
        "ck_card_aprovado_por",
        "card",
        "aprovado_por in ('rafael', 'lote', 'politica')",
        schema="pratica",
    )
    op.create_check_constraint(
        "ck_card_aprovacao_completa",
        "card",
        "(aprovado_em is null) = (aprovado_por is null)",
        schema="pratica",
    )
    op.create_table(
        "politica_de_aprovacao",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("ligada", sa.Boolean(), nullable=False),
        sa.Column("mudada_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("id = 1", name="ck_politica_uma_so"),
        sa.PrimaryKeyConstraint("id"),
        schema="pratica",
    )


def downgrade() -> None:
    op.drop_table("politica_de_aprovacao", schema="pratica")
    for restricao in ("ck_card_aprovacao_completa", "ck_card_aprovado_por"):
        op.drop_constraint(restricao, "card", schema="pratica", type_="check")
    for coluna in ("retido_por", "versao_da_politica", "aprovado_por", "aprovado_em"):
        op.drop_column("card", coluna, schema="pratica")
