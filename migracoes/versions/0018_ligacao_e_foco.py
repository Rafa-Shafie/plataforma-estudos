"""Ligação módulo ↔ conceito e foco por curso (ADR 0061).

Revision ID: 0018
Revises: 0017
Create Date: 2026-12-23
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: str | None = "0017"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "modulo_conceito",
        sa.Column("modulo_id", sa.Uuid(), nullable=False),
        sa.Column("conceito_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["modulo_id"], ["curriculo.modulo.id"]),
        sa.PrimaryKeyConstraint("modulo_id", "conceito_id"),
        schema="curriculo",
    )
    op.create_table(
        "curso_em_foco",
        sa.Column("curso_id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("curso_id"),
        schema="pratica",
    )


def downgrade() -> None:
    op.drop_table("curso_em_foco", schema="pratica")
    op.drop_table("modulo_conceito", schema="curriculo")
