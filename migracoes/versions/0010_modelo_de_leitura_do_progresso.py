"""O modelo de leitura de Avaliação, para o Progresso (ADR 0049).

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-14
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS avaliacao")
    # Começa vazia: é preenchida do outbox quando o Progresso é aberto.
    op.create_table(
        "resposta",
        sa.Column("posicao", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("card_id", sa.Uuid(), nullable=False),
        sa.Column("conceito_id", sa.Uuid(), nullable=False),
        sa.Column("nota", sa.String(length=10), nullable=False),
        sa.Column("confianca", sa.String(length=10), nullable=True),
        sa.Column("dia_de_estudo", sa.Date(), nullable=False),
        sa.Column("era_nova", sa.Boolean(), nullable=False),
        sa.Column("respondida_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("nota in ('errei', 'dificil', 'bom', 'facil')", name="ck_resposta_nota"),
        sa.CheckConstraint(
            "confianca is null or confianca in ('chutando', 'talvez', 'seguro', 'certeza')",
            name="ck_resposta_confianca",
        ),
        sa.PrimaryKeyConstraint("posicao"),
        schema="avaliacao",
    )


def downgrade() -> None:
    op.drop_table("resposta", schema="avaliacao")
    op.execute("DROP SCHEMA IF EXISTS avaliacao")
