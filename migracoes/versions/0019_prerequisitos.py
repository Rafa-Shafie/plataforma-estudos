"""Pré-requisitos entre conceitos (ADR 0062).

Revision ID: 0019
Revises: 0018
Create Date: 2026-12-23
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0019"
down_revision: str | None = "0018"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "prerequisito",
        sa.Column("conceito_id", sa.Uuid(), nullable=False),
        sa.Column("prerequisito_id", sa.Uuid(), nullable=False),
        sa.Column("removido", sa.Boolean(), nullable=False),
        sa.CheckConstraint("conceito_id <> prerequisito_id", name="ck_prerequisito_de_outro"),
        sa.ForeignKeyConstraint(["conceito_id"], ["conhecimento.conceito.id"]),
        sa.ForeignKeyConstraint(["prerequisito_id"], ["conhecimento.conceito.id"]),
        sa.PrimaryKeyConstraint("conceito_id", "prerequisito_id"),
        schema="conhecimento",
    )


def downgrade() -> None:
    op.drop_table("prerequisito", schema="conhecimento")
