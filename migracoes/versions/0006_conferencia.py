"""Conferência por um segundo modelo: a espera, o parecer e o interruptor (ADR 0046).

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-11
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | None = None
depends_on: str | None = None

_COLUNAS = (
    "modelo_declarado",
    "parecer_em",
    "parecer_modelo",
    "parecer_motivo",
    "parecer_veredito",
    "aguarda_conferencia",
)


def upgrade() -> None:
    _coluna_desligada("card", "aguarda_conferencia")
    for coluna in (
        sa.Column("parecer_veredito", sa.String(length=20), nullable=True),
        sa.Column("parecer_motivo", sa.Text(), nullable=True),
        sa.Column("parecer_modelo", sa.String(length=100), nullable=True),
        sa.Column("parecer_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column("modelo_declarado", sa.String(length=100), nullable=True),
    ):
        op.add_column("card", coluna, schema="pratica")
    op.create_check_constraint(
        "ck_card_parecer_completo",
        "card",
        "(parecer_em is null) = (parecer_veredito is null)"
        " and (parecer_em is null) = (parecer_motivo is null)"
        " and (parecer_em is null) = (parecer_modelo is null)",
        schema="pratica",
    )
    _quem_aprova("'rafael', 'lote', 'politica', 'conferencia'")
    _coluna_desligada("politica_de_aprovacao", "conferencia")


def downgrade() -> None:
    op.drop_column("politica_de_aprovacao", "conferencia", schema="pratica")
    # Sem a conferência, o que ela aprovou fica como aprovado pela política.
    op.execute(
        "update pratica.card set aprovado_por = 'politica' where aprovado_por = 'conferencia'"
    )
    _quem_aprova("'rafael', 'lote', 'politica'")
    op.drop_constraint("ck_card_parecer_completo", "card", schema="pratica", type_="check")
    for coluna in _COLUNAS:
        op.drop_column("card", coluna, schema="pratica")


def _coluna_desligada(tabela: str, nome: str) -> None:
    """Um booleano obrigatório, falso nas linhas que já existem e em quem não o informar."""
    op.add_column(
        tabela,
        sa.Column(nome, sa.Boolean(), nullable=False, server_default=sa.false()),
        schema="pratica",
    )


def _quem_aprova(nomes: str) -> None:
    op.drop_constraint("ck_card_aprovado_por", "card", schema="pratica", type_="check")
    op.create_check_constraint(
        "ck_card_aprovado_por", "card", f"aprovado_por in ({nomes})", schema="pratica"
    )
