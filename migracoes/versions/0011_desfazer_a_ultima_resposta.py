"""Desfazer a última resposta: a agenda de antes e a marca de anulada (ADR 0032 e 0052).

Revision ID: 0011
Revises: 0010
Create Date: 2026-12-16
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    # As revisões que já existem ficam como estão: sem agenda de antes, não se desfazem.
    op.add_column(
        "revisao",
        sa.Column(
            "agenda_anterior_guardada", sa.Boolean(), server_default=sa.false(), nullable=False
        ),
        schema="pratica",
    )
    op.add_column(
        "revisao",
        sa.Column("agenda_anterior_vence_em", sa.DateTime(timezone=True), nullable=True),
        schema="pratica",
    )
    op.add_column(
        "revisao",
        sa.Column("agenda_anterior_por_dia", sa.Boolean(), nullable=True),
        schema="pratica",
    )
    op.add_column(
        "revisao", sa.Column("agenda_anterior_dados", sa.Text(), nullable=True), schema="pratica"
    )
    op.add_column(
        "revisao",
        sa.Column("anulada_em", sa.DateTime(timezone=True), nullable=True),
        schema="pratica",
    )
    op.create_check_constraint(
        "ck_revisao_agenda_anterior_completa",
        "revisao",
        "(agenda_anterior_vence_em is null) = (agenda_anterior_por_dia is null)"
        " and (agenda_anterior_vence_em is null) = (agenda_anterior_dados is null)",
        schema="pratica",
    )
    op.create_check_constraint(
        "ck_revisao_agenda_anterior_guardada",
        "revisao",
        "agenda_anterior_vence_em is null or agenda_anterior_guardada",
        schema="pratica",
    )
    op.add_column("resposta", sa.Column("revisao_id", sa.Uuid(), nullable=True), schema="avaliacao")
    op.add_column(
        "resposta",
        sa.Column("anulada_em", sa.DateTime(timezone=True), nullable=True),
        schema="avaliacao",
    )
    op.create_index("ix_resposta_revisao", "resposta", ["revisao_id"], schema="avaliacao")


def downgrade() -> None:
    op.drop_index("ix_resposta_revisao", table_name="resposta", schema="avaliacao")
    op.drop_column("resposta", "anulada_em", schema="avaliacao")
    op.drop_column("resposta", "revisao_id", schema="avaliacao")
    op.drop_constraint("ck_revisao_agenda_anterior_guardada", "revisao", schema="pratica")
    op.drop_constraint("ck_revisao_agenda_anterior_completa", "revisao", schema="pratica")
    for coluna in (
        "anulada_em",
        "agenda_anterior_dados",
        "agenda_anterior_por_dia",
        "agenda_anterior_vence_em",
        "agenda_anterior_guardada",
    ):
        op.drop_column("revisao", coluna, schema="pratica")
