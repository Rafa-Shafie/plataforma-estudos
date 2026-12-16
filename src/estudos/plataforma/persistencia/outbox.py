"""Outbox: os eventos são gravados na mesma transação do dado (ADR 0006).

Um consumidor (F3) lê os eventos pendentes e atualiza a projeção no Neo4j. Como o evento
nasce junto com o dado, a projeção nunca diverge do Postgres: ou os dois existem, ou nenhum.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict
from datetime import date, datetime
from enum import Enum
from typing import Any
from uuid import UUID

from sqlalchemy import BigInteger, DateTime, Identity, Index, MetaData, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from estudos.compartilhado.evento import EventoDeDominio
from estudos.pratica.contratos.eventos import (
    RevisaoDesfeita,
    RevisaoRegistrada,
    TentativaAnulada,
    TentativaConfirmada,
)

ESQUEMA = "plataforma"

# O nome com que cada evento fica gravado, para sempre (ADR 0038). Ele não muda quando o código
# muda de lugar; mudou o formato do evento, entra uma versão nova (`.v2`).
# A `v1` (sem a confiança) saiu de uso em 2026-12-11 e a `v2` (sem o id da revisão), em 2026-12-16,
# mas o outbox ainda pode guardá-las.
NOMES_DOS_EVENTOS: Mapping[type[EventoDeDominio], str] = {
    RevisaoRegistrada: "pratica.revisao_registrada.v3",
    RevisaoDesfeita: "pratica.revisao_desfeita.v1",
    TentativaConfirmada: "pratica.tentativa_confirmada.v1",
    TentativaAnulada: "pratica.tentativa_anulada.v1",
}


# Todos os nomes sob os quais uma revisão pode estar guardada, para quem lê o outbox.
NOMES_DAS_REVISOES = (
    "pratica.revisao_registrada.v1",
    "pratica.revisao_registrada.v2",
    "pratica.revisao_registrada.v3",
)
NOMES_DAS_REVISOES_DESFEITAS = ("pratica.revisao_desfeita.v1",)
NOMES_DAS_TENTATIVAS_CONFIRMADAS = ("pratica.tentativa_confirmada.v1",)
NOMES_DAS_TENTATIVAS_ANULADAS = ("pratica.tentativa_anulada.v1",)


class EventoSemNome(RuntimeError):
    """Um evento novo precisa de um nome em NOMES_DOS_EVENTOS antes de ser gravado."""


class Base(DeclarativeBase):
    metadata = MetaData(schema=ESQUEMA)


class OutboxRegistro(Base):
    __tablename__ = "outbox"
    __table_args__ = (Index("ix_outbox_publicado_em", "publicado_em"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    tipo: Mapped[str] = mapped_column(String(200))
    ocorreu_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    dados: Mapped[dict[str, Any]] = mapped_column(JSONB)
    publicado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


def serializar_evento(evento: EventoDeDominio) -> tuple[str, dict[str, Any]]:
    """Devolve (tipo, dados) do evento, com os dados já prontos para virar JSON."""
    tipo = NOMES_DOS_EVENTOS.get(type(evento))
    if tipo is None:
        raise EventoSemNome(f"Evento sem nome no outbox: {type(evento).__qualname__}.")
    return tipo, _para_json(asdict(evento))


def _para_json(valor: Any) -> Any:
    if isinstance(valor, dict):
        return {str(chave): _para_json(item) for chave, item in valor.items()}
    if isinstance(valor, list | tuple):
        return [_para_json(item) for item in valor]
    if isinstance(valor, Enum):
        return valor.value
    if isinstance(valor, UUID):
        return str(valor)
    if isinstance(valor, datetime | date):
        return valor.isoformat()
    return valor


class PublicadorNoOutbox:
    """Cumpre a porta `PublicadorDeEventos`. Não faz commit: usa a transação de quem chama."""

    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def publicar(self, eventos: Sequence[EventoDeDominio]) -> None:
        for evento in eventos:
            tipo, dados = serializar_evento(evento)
            self._sessao.add(
                OutboxRegistro(
                    tipo=tipo,
                    ocorreu_em=evento.ocorreu_em,
                    dados=dados,
                    publicado_em=None,
                )
            )
        self._sessao.flush()
