"""O lembrete de revisão (ADR 0055).

Revision ID: 0014
Revises: 0013
Create Date: 2026-12-16
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: str | None = "0013"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "lembrete",
        sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
        sa.Column("hora", sa.Integer(), nullable=False),
        sa.Column("ultimo_dia", sa.Date(), nullable=True),
        sa.CheckConstraint("id = 1", name="ck_lembrete_linha_unica"),
        sa.CheckConstraint("hora between 0 and 23", name="ck_lembrete_hora"),
        sa.PrimaryKeyConstraint("id"),
        schema="pratica",
    )
    op.create_table(
        "inscricao_de_aviso",
        sa.Column("endereco", sa.String(length=1000), nullable=False),
        sa.Column("chave_publica", sa.String(length=100), nullable=False),
        sa.Column("segredo", sa.String(length=40), nullable=False),
        sa.Column("ligada_em", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("endereco"),
        schema="pratica",
    )


def downgrade() -> None:
    op.drop_table("inscricao_de_aviso", schema="pratica")
    op.drop_table("lembrete", schema="pratica")
