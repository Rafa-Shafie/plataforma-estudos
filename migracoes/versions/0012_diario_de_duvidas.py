"""O diário de dúvidas (ADR 0053).

Revision ID: 0012
Revises: 0011
Create Date: 2026-12-16
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0012"
down_revision: str | None = "0011"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "duvida",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("pergunta", sa.String(length=500), nullable=False),
        sa.Column("origem", sa.String(length=10), nullable=False),
        sa.Column("origem_detalhe", sa.String(length=120), nullable=True),
        sa.Column("conceito_id", sa.Uuid(), nullable=True),
        sa.Column("registrada_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolvida_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("entendimento", sa.String(length=500), nullable=True),
        sa.Column("descartada_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "origem in ('projeto', 'curso', 'livro', 'artigo', 'conversa', 'outro')",
            name="ck_duvida_origem",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="pratica",
    )


def downgrade() -> None:
    op.drop_table("duvida", schema="pratica")
