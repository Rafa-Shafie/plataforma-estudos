"""Tabelas do Currículo no Postgres, no esquema `curriculo` (ADR 0022 e ADR 0061)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, MetaData, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ESQUEMA = "curriculo"


class Base(DeclarativeBase):
    metadata = MetaData(schema=ESQUEMA)


class CursoRegistro(Base):
    __tablename__ = "curso"
    __table_args__ = (
        CheckConstraint("origem in ('faculdade', 'autoral', 'externo')", name="ck_curso_origem"),
        CheckConstraint(
            "nivel_alvo in ('basico', 'intermediario', 'avancado')", name="ck_curso_nivel_alvo"
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(120))
    origem: Mapped[str] = mapped_column(String(10))
    codigo: Mapped[str | None] = mapped_column(String(20))
    nivel_alvo: Mapped[str | None] = mapped_column(String(20))
    so_acompanhar: Mapped[bool]
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    removido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ModuloRegistro(Base):
    __tablename__ = "modulo"
    __table_args__ = (Index("ix_modulo_curso", "curso_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    curso_id: Mapped[UUID] = mapped_column(ForeignKey("curriculo.curso.id"))
    posicao: Mapped[int]
    nome: Mapped[str] = mapped_column(String(160))
    removido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MaterialRegistro(Base):
    __tablename__ = "material"
    __table_args__ = (
        CheckConstraint(
            "tipo in ('artigo', 'paper', 'video', 'livro', 'curso', 'outro')",
            name="ck_material_tipo",
        ),
        Index("ix_material_modulo", "modulo_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    modulo_id: Mapped[UUID] = mapped_column(ForeignKey("curriculo.modulo.id"))
    posicao: Mapped[int]
    titulo: Mapped[str] = mapped_column(String(200))
    tipo: Mapped[str] = mapped_column(String(10))
    endereco: Mapped[str | None] = mapped_column(String(500))
    removido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ConceitoDoModuloRegistro(Base):
    """A ligação módulo ↔ conceito. O conceito é de outro esquema: sem chave estrangeira."""

    __tablename__ = "modulo_conceito"

    modulo_id: Mapped[UUID] = mapped_column(ForeignKey("curriculo.modulo.id"), primary_key=True)
    conceito_id: Mapped[UUID] = mapped_column(primary_key=True)
