"""Material de um módulo (ADR 0061).

Revision ID: 0017
Revises: 0016
Create Date: 2026-12-23
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: str | None = "0016"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "material",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("modulo_id", sa.Uuid(), nullable=False),
        sa.Column("posicao", sa.Integer(), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("tipo", sa.String(length=10), nullable=False),
        sa.Column("endereco", sa.String(length=500), nullable=True),
        sa.Column("removido_em", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "tipo in ('artigo', 'paper', 'video', 'livro', 'curso', 'outro')",
            name="ck_material_tipo",
        ),
        sa.ForeignKeyConstraint(["modulo_id"], ["curriculo.modulo.id"]),
        sa.PrimaryKeyConstraint("id"),
        schema="curriculo",
    )
    op.create_index("ix_material_modulo", "material", ["modulo_id"], schema="curriculo")


def downgrade() -> None:
    op.drop_table("material", schema="curriculo")
