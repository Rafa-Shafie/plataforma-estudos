"""O que Avaliação precisa de fora."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from estudos.avaliacao.dominio.padroes import Resultado
from estudos.avaliacao.dominio.progresso import Resposta
from estudos.pratica.contratos.card import RevisaoId
from estudos.pratica.contratos.eventos import (
    RevisaoDesfeita,
    RevisaoRegistrada,
    TentativaAnulada,
    TentativaConfirmada,
)
from estudos.pratica.contratos.tentativa import TentativaId


@dataclass(frozen=True)
class RevisaoPublicada:
    """Um evento de revisão (feita ou desfeita) e a posição dele na fila de publicação."""

    posicao: int
    evento: RevisaoRegistrada | RevisaoDesfeita


class RevisoesPublicadas(Protocol):
    """Os eventos de revisão que Prática publicou (ADR 0005 e ADR 0006)."""

    def a_partir_de(self, posicao: int) -> Sequence[RevisaoPublicada]:
        """Os publicados depois da posição dada, na ordem."""
        ...


class RepositorioDeRespostas(Protocol):
    """O modelo de leitura de Avaliação (ADR 0049)."""

    def ultima_posicao(self) -> int:
        """A maior posição já guardada, ou zero."""
        ...

    def registrar(self, respostas: Sequence[Resposta]) -> None:
        """Guarda as novas. Uma posição já guardada fica como está."""
        ...

    def anular(self, revisao_ids: Sequence[RevisaoId], *, em: datetime) -> None:
        """Marca como anuladas as respostas dessas revisões. Anulada não conta (ADR 0032).

        Revisão que não está guardada, ou que já foi anulada, fica como está.
        """
        ...

    def listar(self) -> Sequence[Resposta]:
        """Todas, menos as anuladas, na ordem em que foram respondidas e depois pela posição."""
        ...


class Calendario(Protocol):
    def dia_de_estudo(self, instante: datetime) -> date:
        """Em que dia de estudo cai o instante (ADR 0020)."""
        ...


@dataclass(frozen=True)
class TentativaPublicada:
    """Um evento de tentativa (confirmada ou anulada) e a posição dele na publicação."""

    posicao: int
    evento: TentativaConfirmada | TentativaAnulada


class TentativasPublicadas(Protocol):
    def a_partir_de(self, posicao: int) -> Sequence[TentativaPublicada]:
        """Os publicados depois da posição dada, na ordem."""
        ...


class RepositorioDeResultados(Protocol):
    """O modelo de leitura do caderno de erros (ADR 0054)."""

    def ultima_posicao(self) -> int:
        """A maior posição já guardada, ou zero."""
        ...

    def registrar(self, resultados: Sequence[Resultado]) -> None:
        """Guarda os novos. Uma posição já guardada fica como está."""
        ...

    def anular(self, tentativa_id: TentativaId, *, antes_de: int, em: datetime) -> None:
        """Anula o que essa tentativa publicou antes da posição dada.

        Só o anterior: relido depois, o anulamento não apaga uma confirmação nova.
        """
        ...

    def listar(self) -> Sequence[Resultado]:
        """Todos, menos os anulados, por dia e posição."""
        ...
