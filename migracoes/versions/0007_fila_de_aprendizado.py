"""Fila de aprendizado: o que falta estudar, separado da revisão (ADR 0047).

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-11
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "item_da_fila",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("nome", sa.String(length=200), nullable=False),
        sa.Column("area", sa.String(length=120), nullable=False),
        sa.Column("prioridade", sa.String(length=10), nullable=False),
        sa.Column("andamento", sa.String(length=10), nullable=False),
        sa.Column("origem", sa.String(length=10), nullable=False),
        sa.Column("origem_detalhe", sa.String(length=120), nullable=True),
        sa.Column("contexto", sa.String(length=500), nullable=False),
        sa.Column("aprofundamento", sa.String(length=500), nullable=True),
        sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "prioridade in ('alta', 'media', 'baixa')", name="ck_item_da_fila_prioridade"
        ),
        sa.CheckConstraint(
            "andamento in ('pendente', 'em_estudo', 'estudado', 'adiado')",
            name="ck_item_da_fila_andamento",
        ),
        sa.CheckConstraint(
            "origem in ('projeto', 'curso', 'livro', 'artigo', 'conversa', 'outro')",
            name="ck_item_da_fila_origem",
        ),
        schema="conhecimento",
    )


def downgrade() -> None:
    op.drop_table("item_da_fila", schema="conhecimento")
