"""As tabelas de Avaliação: o modelo de leitura do Progresso (ADR 0049)."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Date, DateTime, MetaData, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ESQUEMA = "avaliacao"


class Base(DeclarativeBase):
    metadata = MetaData(schema=ESQUEMA)


class RespostaRegistro(Base):
    """Uma revisão, copiada do evento. A chave é a posição dele na publicação."""

    __tablename__ = "resposta"
    __table_args__ = (
        CheckConstraint("nota in ('errei', 'dificil', 'bom', 'facil')", name="ck_resposta_nota"),
        CheckConstraint(
            "confianca is null or confianca in ('chutando', 'talvez', 'seguro', 'certeza')",
            name="ck_resposta_confianca",
        ),
    )

    posicao: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    card_id: Mapped[UUID]
    conceito_id: Mapped[UUID]
    nota: Mapped[str] = mapped_column(String(10))
    confianca: Mapped[str | None] = mapped_column(String(10))
    dia_de_estudo: Mapped[date] = mapped_column(Date)
    era_nova: Mapped[bool] = mapped_column(Boolean)
    respondida_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
