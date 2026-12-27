"""Espaços, as áreas de cada um e a meta de cards novos por espaço (ADR 0064).

O espaço padrão nasce aqui, com tudo o que já existe: a área sem espaço é dele.

Revision ID: 0021
Revises: 0020
Create Date: 2026-12-27
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: str | None = "0020"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "espaco",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nome", sa.String(length=40), nullable=False),
        sa.Column("ordem", sa.Integer(), nullable=False),
        sa.Column("padrao", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        schema="conhecimento",
    )
    op.create_index(
        "uq_espaco_padrao",
        "espaco",
        ["padrao"],
        unique=True,
        schema="conhecimento",
        postgresql_where=sa.text("padrao"),
    )
    op.create_table(
        "area_do_espaco",
        sa.Column("area", sa.Text(), nullable=False),
        sa.Column("espaco_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["espaco_id"], ["conhecimento.espaco.id"]),
        sa.PrimaryKeyConstraint("area"),
        schema="conhecimento",
    )
    op.execute(
        "INSERT INTO conhecimento.espaco (id, nome, ordem, padrao)"
        " VALUES (gen_random_uuid(), 'Tecnologia', 0, true)"
    )
    op.create_table(
        "meta_do_espaco",
        sa.Column("espaco_id", sa.Uuid(), nullable=False),
        sa.Column("meta", sa.Integer(), nullable=False),
        sa.CheckConstraint("meta between 0 and 100", name="ck_meta_do_espaco"),
        sa.PrimaryKeyConstraint("espaco_id"),
        schema="pratica",
    )


def downgrade() -> None:
    op.drop_table("meta_do_espaco", schema="pratica")
    op.drop_table("area_do_espaco", schema="conhecimento")
    op.drop_index("uq_espaco_padrao", table_name="espaco", schema="conhecimento")
    op.drop_table("espaco", schema="conhecimento")
