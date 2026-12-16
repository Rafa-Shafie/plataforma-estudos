"""As tabelas de Avaliação: o modelo de leitura do Progresso (ADR 0049)."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Date, DateTime, Index, MetaData, String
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
        Index("ix_resposta_revisao", "revisao_id"),
    )

    posicao: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    card_id: Mapped[UUID]
    conceito_id: Mapped[UUID]
    nota: Mapped[str] = mapped_column(String(10))
    confianca: Mapped[str | None] = mapped_column(String(10))
    dia_de_estudo: Mapped[date] = mapped_column(Date)
    era_nova: Mapped[bool] = mapped_column(Boolean)
    respondida_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revisao_id: Mapped[UUID | None]
    """Qual revisão de Prática originou a resposta; vazio nas de antes do desfazer (ADR 0052)."""
    anulada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ResultadoRegistro(Base):
    """Uma tentativa confirmada, copiada do evento (ADR 0054)."""

    __tablename__ = "resultado"
    __table_args__ = (Index("ix_resultado_tentativa", "tentativa_id"),)

    posicao: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    tentativa_id: Mapped[UUID]
    conceito_id: Mapped[UUID]
    fonte: Mapped[str] = mapped_column(String(10))
    acertou: Mapped[bool] = mapped_column(Boolean)
    tipo_de_erro: Mapped[str | None] = mapped_column(String(15))
    confianca: Mapped[str | None] = mapped_column(String(10))
    feita_em: Mapped[date] = mapped_column(Date)
    anulada_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
