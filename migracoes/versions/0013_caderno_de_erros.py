"""O caderno de erros (ADR 0054).

Revision ID: 0013
Revises: 0012
Create Date: 2026-12-16
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: str | None = "0012"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "tentativa",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("fonte", sa.String(length=10), nullable=False),
        sa.Column("atividade", sa.String(length=120), nullable=False),
        sa.Column("questao", sa.Integer(), nullable=False),
        sa.Column("feita_em", sa.Date(), nullable=False),
        sa.Column("conceito_id", sa.Uuid(), nullable=False),
        sa.Column("acertou", sa.Boolean(), nullable=False),
        sa.Column("tipo_de_erro", sa.String(length=15), nullable=True),
        sa.Column("confianca", sa.String(length=10), nullable=True),
        sa.Column("registrada_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmada_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("descartada_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "fonte in ('fixacao', 'lista', 'simulado', 'prova')", name="ck_tentativa_fonte"
        ),
        sa.CheckConstraint(
            "tipo_de_erro is null or (not acertou and tipo_de_erro in"
            " ('lacuna', 'confusao', 'aplicacao', 'interpretacao', 'descuido'))",
            name="ck_tentativa_tipo_de_erro",
        ),
        sa.CheckConstraint(
            "confianca is null or confianca in ('chutando', 'talvez', 'seguro', 'certeza')",
            name="ck_tentativa_confianca",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="pratica",
    )
    op.create_table(
        "resultado",
        sa.Column("posicao", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("tentativa_id", sa.Uuid(), nullable=False),
        sa.Column("conceito_id", sa.Uuid(), nullable=False),
        sa.Column("fonte", sa.String(length=10), nullable=False),
        sa.Column("acertou", sa.Boolean(), nullable=False),
        sa.Column("tipo_de_erro", sa.String(length=15), nullable=True),
        sa.Column("confianca", sa.String(length=10), nullable=True),
        sa.Column("feita_em", sa.Date(), nullable=False),
        sa.Column("anulada_em", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("posicao"),
        schema="avaliacao",
    )
    op.create_index("ix_resultado_tentativa", "resultado", ["tentativa_id"], schema="avaliacao")


def downgrade() -> None:
    op.drop_table("resultado", schema="avaliacao")
    op.drop_table("tentativa", schema="pratica")
