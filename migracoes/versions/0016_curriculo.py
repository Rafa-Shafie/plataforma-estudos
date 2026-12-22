"""O Currículo: curso e módulo (ADR 0061).

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: str | None = "0015"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS curriculo")
    op.create_table(
        "curso",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nome", sa.String(length=120), nullable=False),
        sa.Column("origem", sa.String(length=10), nullable=False),
        sa.Column("codigo", sa.String(length=20), nullable=True),
        sa.Column("nivel_alvo", sa.String(length=20), nullable=True),
        sa.Column("so_acompanhar", sa.Boolean(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("removido_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("origem in ('faculdade', 'autoral', 'externo')", name="ck_curso_origem"),
        sa.CheckConstraint(
            "nivel_alvo in ('basico', 'intermediario', 'avancado')", name="ck_curso_nivel_alvo"
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="curriculo",
    )
    op.create_table(
        "modulo",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("curso_id", sa.Uuid(), nullable=False),
        sa.Column("posicao", sa.Integer(), nullable=False),
        sa.Column("nome", sa.String(length=160), nullable=False),
        sa.Column("removido_em", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["curso_id"], ["curriculo.curso.id"]),
        sa.PrimaryKeyConstraint("id"),
        schema="curriculo",
    )
    op.create_index("ix_modulo_curso", "modulo", ["curso_id"], schema="curriculo")


def downgrade() -> None:
    op.drop_table("modulo", schema="curriculo")
    op.drop_table("curso", schema="curriculo")
    op.execute("DROP SCHEMA curriculo")
