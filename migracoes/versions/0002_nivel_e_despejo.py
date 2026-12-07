"""Nível do conceito (ADR 0034) e despejo na Ingestão (ADR 0029).

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-07
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "conceito", sa.Column("nivel", sa.String(length=20), nullable=True), schema="conhecimento"
    )
    op.create_check_constraint(
        "ck_conceito_nivel",
        "conceito",
        "nivel in ('basico', 'intermediario', 'avancado')",
        schema="conhecimento",
    )

    op.execute("CREATE SCHEMA IF NOT EXISTS ingestao")
    op.create_table(
        "despejo",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("impressao", sa.String(length=64), nullable=False),
        sa.Column("dia_de_estudo", sa.Date(), nullable=False),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dia_de_estudo", "impressao", name="uq_despejo_dia_impressao"),
        schema="ingestao",
    )
    op.create_table(
        "proposta_do_despejo",
        sa.Column("despejo_id", sa.Uuid(), nullable=False),
        sa.Column("tipo", sa.String(length=20), nullable=False),
        sa.Column("proposta_id", sa.Uuid(), nullable=False),
        sa.Column("ordem", sa.Integer(), nullable=False),
        sa.CheckConstraint("tipo in ('conceito', 'card')", name="ck_proposta_do_despejo_tipo"),
        sa.ForeignKeyConstraint(["despejo_id"], ["ingestao.despejo.id"]),
        sa.PrimaryKeyConstraint("despejo_id", "tipo", "proposta_id"),
        schema="ingestao",
    )


def downgrade() -> None:
    op.drop_table("proposta_do_despejo", schema="ingestao")
    op.drop_table("despejo", schema="ingestao")
    op.execute("DROP SCHEMA IF EXISTS ingestao")
    op.drop_constraint("ck_conceito_nivel", "conceito", schema="conhecimento", type_="check")
    op.drop_column("conceito", "nivel", schema="conhecimento")
