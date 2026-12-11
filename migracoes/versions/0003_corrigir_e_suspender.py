"""Corrigir e suspender o que já foi aprovado (ADR 0031).

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-11
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | None = None
depends_on: str | None = None


def _situacoes_do_card(valores: str) -> None:
    op.drop_constraint("ck_card_situacao", "card", schema="pratica", type_="check")
    op.create_check_constraint(
        "ck_card_situacao", "card", f"situacao in ({valores})", schema="pratica"
    )


def upgrade() -> None:
    _situacoes_do_card("'proposto', 'ativo', 'descartado', 'suspenso'")
    op.create_table(
        "card_versao",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("card_id", sa.Uuid(), nullable=False),
        sa.Column("tipo", sa.String(length=40), nullable=False),
        sa.Column("conteudo", postgresql.JSONB(), nullable=False),
        sa.Column("substituida_em", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["card_id"], ["pratica.card.id"]),
        sa.PrimaryKeyConstraint("id"),
        schema="pratica",
    )
    op.create_index("ix_card_versao_card", "card_versao", ["card_id"], schema="pratica")


def downgrade() -> None:
    op.drop_table("card_versao", schema="pratica")
    # Sem a situação "suspenso", o card volta a valer: nada se perde.
    op.execute("update pratica.card set situacao = 'ativo' where situacao = 'suspenso'")
    _situacoes_do_card("'proposto', 'ativo', 'descartado'")
