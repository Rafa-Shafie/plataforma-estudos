"""Tabelas de Conhecimento no Postgres, no esquema `conhecimento` (ADR 0022)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import CheckConstraint, MetaData, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ESQUEMA = "conhecimento"


class Base(DeclarativeBase):
    metadata = MetaData(schema=ESQUEMA)


class ConceitoRegistro(Base):
    """Uma linha da tabela `conceito`. Não é o agregado: o repositório converte."""

    __tablename__ = "conceito"
    __table_args__ = (
        CheckConstraint(
            "situacao in ('proposto', 'aprovado', 'descartado')", name="ck_conceito_situacao"
        ),
        CheckConstraint(
            "nivel in ('basico', 'intermediario', 'avancado')", name="ck_conceito_nivel"
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(200))
    area: Mapped[str | None] = mapped_column(Text)
    situacao: Mapped[str] = mapped_column(String(20))
    nivel: Mapped[str | None] = mapped_column(String(20))
