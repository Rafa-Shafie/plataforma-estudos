"""Esquema inicial: conceitos, cards, revisões e outbox.

Revision ID: 0001
Revises:
Create Date: 2026-12-02
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | None = None
depends_on: str | None = None

ESQUEMAS = ("conhecimento", "pratica", "plataforma")


def upgrade() -> None:
    for esquema in ESQUEMAS:
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {esquema}")

    op.create_table(
        "conceito",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("nome", sa.String(length=200), nullable=False),
        sa.Column("area", sa.Text(), nullable=True),
        sa.Column("situacao", sa.String(length=20), nullable=False),
        sa.CheckConstraint(
            "situacao in ('proposto', 'aprovado', 'descartado')", name="ck_conceito_situacao"
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="conhecimento",
    )

    op.create_table(
        "card",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("conceito_id", sa.Uuid(), nullable=False),
        sa.Column("tipo", sa.String(length=40), nullable=False),
        sa.Column("conteudo", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("origem", sa.String(length=20), nullable=False),
        sa.Column("situacao", sa.String(length=20), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("agenda_vence_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("agenda_por_dia", sa.Boolean(), nullable=True),
        sa.Column("agenda_dados", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "situacao in ('proposto', 'ativo', 'descartado')", name="ck_card_situacao"
        ),
        sa.CheckConstraint(
            "(agenda_vence_em is null) = (agenda_por_dia is null)"
            " and (agenda_vence_em is null) = (agenda_dados is null)",
            name="ck_card_agenda_completa",
        ),
        sa.PrimaryKeyConstraint("id"),
        schema="pratica",
    )
    op.create_index("ix_card_conceito", "card", ["conceito_id"], schema="pratica")
    op.create_index(
        "ix_card_situacao_vencimento", "card", ["situacao", "agenda_vence_em"], schema="pratica"
    )

    op.create_table(
        "revisao",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("card_id", sa.Uuid(), nullable=False),
        sa.Column("conceito_id", sa.Uuid(), nullable=False),
        sa.Column("nota", sa.String(length=20), nullable=False),
        sa.Column("revisada_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("dia_de_estudo", sa.Date(), nullable=False),
        sa.Column("era_nova", sa.Boolean(), nullable=False),
        sa.CheckConstraint("nota in ('errei', 'dificil', 'bom', 'facil')", name="ck_revisao_nota"),
        sa.PrimaryKeyConstraint("id"),
        schema="pratica",
    )
    op.create_index("ix_revisao_dia_de_estudo", "revisao", ["dia_de_estudo"], schema="pratica")
    op.create_index("ix_revisao_card", "revisao", ["card_id", "revisada_em"], schema="pratica")

    op.create_table(
        "outbox",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("tipo", sa.String(length=200), nullable=False),
        sa.Column("ocorreu_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("dados", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("publicado_em", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        schema="plataforma",
    )
    op.create_index("ix_outbox_publicado_em", "outbox", ["publicado_em"], schema="plataforma")


def downgrade() -> None:
    op.drop_table("outbox", schema="plataforma")
    op.drop_table("revisao", schema="pratica")
    op.drop_table("card", schema="pratica")
    op.drop_table("conceito", schema="conhecimento")
    for esquema in reversed(ESQUEMAS):
        op.execute(f"DROP SCHEMA IF EXISTS {esquema}")
