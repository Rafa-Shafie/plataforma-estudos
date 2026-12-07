"""Tabelas da Ingestão no Postgres, no esquema `ingestao` (ADR 0022 e ADR 0029)."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ESQUEMA = "ingestao"


class Base(DeclarativeBase):
    metadata = MetaData(schema=ESQUEMA)


class DespejoRegistro(Base):
    __tablename__ = "despejo"
    __table_args__ = (
        UniqueConstraint("dia_de_estudo", "impressao", name="uq_despejo_dia_impressao"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    texto: Mapped[str] = mapped_column(Text)
    impressao: Mapped[str] = mapped_column(String(64))
    dia_de_estudo: Mapped[date] = mapped_column(Date)
    registrado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class PropostaDoDespejoRegistro(Base):
    """Que conceito ou card saiu de qual despejo. Só guarda ids: o resto é de cada contexto."""

    __tablename__ = "proposta_do_despejo"
    __table_args__ = (
        CheckConstraint("tipo in ('conceito', 'card')", name="ck_proposta_do_despejo_tipo"),
    )

    despejo_id: Mapped[UUID] = mapped_column(ForeignKey(f"{ESQUEMA}.despejo.id"), primary_key=True)
    tipo: Mapped[str] = mapped_column(String(20), primary_key=True)
    proposta_id: Mapped[UUID] = mapped_column(primary_key=True)
    ordem: Mapped[int] = mapped_column(Integer)
