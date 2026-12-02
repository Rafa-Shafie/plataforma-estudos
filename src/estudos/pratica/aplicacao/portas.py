"""Portas de saída de Prática (ADR 0003 e ADR 0007)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from typing import Protocol

from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.card import Card
from estudos.pratica.dominio.revisao import Revisao


class Agendador(Protocol):
    """Decide quando o card vence de novo. Hoje o FSRS fica por trás desta porta (fatia 2)."""

    def agendar(
        self,
        estado: EstadoDeAgenda | None,
        nota: Nota,
        instante: datetime,
    ) -> EstadoDeAgenda:
        """Nova agenda depois de uma resposta. `estado` é None na primeira revisão do card."""
        ...


class RepositorioDeCards(Protocol):
    def obter(self, card_id: CardId) -> Card | None: ...

    def salvar(self, card: Card) -> None: ...

    def listar_vencidos(self, *, ate: datetime) -> Sequence[Card]:
        """Cards ativos já respondidos e vencidos até o instante, do vencimento mais antigo."""
        ...

    def listar_novos(self, *, limite: int) -> Sequence[Card]:
        """Até `limite` cards ativos nunca respondidos, do mais antigo (por criação)."""
        ...


class RepositorioDeRevisoes(Protocol):
    def registrar(self, revisao: Revisao) -> None: ...

    def contar_novas_no_dia(self, dia_de_estudo: date) -> int:
        """Quantos cards foram respondidos pela primeira vez naquele dia de estudo."""
        ...
