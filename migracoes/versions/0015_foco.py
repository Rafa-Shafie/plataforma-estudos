"""O foco por área (ADR 0059).

Revision ID: 0015
Revises: 0014
Create Date: 2026-12-22
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: str | None = "0014"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "area_em_foco",
        sa.Column("area", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("area"),
        schema="pratica",
    )


def downgrade() -> None:
    op.drop_table("area_em_foco", schema="pratica")
