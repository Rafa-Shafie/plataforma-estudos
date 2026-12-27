"""Tabelas de Conhecimento no Postgres, no esquema `conhecimento` (ADR 0022)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    String,
    Text,
    text,
)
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


class ItemDaFilaRegistro(Base):
    """Uma linha da fila de aprendizado (ADR 0047)."""

    __tablename__ = "item_da_fila"
    __table_args__ = (
        CheckConstraint(
            "prioridade in ('alta', 'media', 'baixa')", name="ck_item_da_fila_prioridade"
        ),
        CheckConstraint(
            "andamento in ('pendente', 'em_estudo', 'estudado', 'adiado')",
            name="ck_item_da_fila_andamento",
        ),
        CheckConstraint(
            "origem in ('projeto', 'curso', 'livro', 'artigo', 'conversa', 'outro')",
            name="ck_item_da_fila_origem",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(200))
    area: Mapped[str] = mapped_column(String(120))
    prioridade: Mapped[str] = mapped_column(String(10))
    andamento: Mapped[str] = mapped_column(String(10))
    origem: Mapped[str] = mapped_column(String(10))
    origem_detalhe: Mapped[str | None] = mapped_column(String(120))
    contexto: Mapped[str] = mapped_column(String(500))
    aprofundamento: Mapped[str | None] = mapped_column(String(500))
    registrado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    descartado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PrerequisitoRegistro(Base):
    """Uma ligação "conceito precisa de pré-requisito" (ADR 0062)."""

    __tablename__ = "prerequisito"
    __table_args__ = (
        CheckConstraint("conceito_id <> prerequisito_id", name="ck_prerequisito_de_outro"),
    )

    conceito_id: Mapped[UUID] = mapped_column(ForeignKey(ConceitoRegistro.id), primary_key=True)
    prerequisito_id: Mapped[UUID] = mapped_column(ForeignKey(ConceitoRegistro.id), primary_key=True)
    removido: Mapped[bool]


class EspacoRegistro(Base):
    """Um espaço (ADR 0064). O índice garante um padrão só."""

    __tablename__ = "espaco"
    __table_args__ = (
        Index("uq_espaco_padrao", "padrao", unique=True, postgresql_where=text("padrao")),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(40))
    ordem: Mapped[int]
    padrao: Mapped[bool]


class AreaDoEspacoRegistro(Base):
    """De que espaço é uma área. A área vai pela chave: sem acento nem maiúscula."""

    __tablename__ = "area_do_espaco"

    area: Mapped[str] = mapped_column(Text, primary_key=True)
    espaco_id: Mapped[UUID] = mapped_column(ForeignKey(EspacoRegistro.id))
