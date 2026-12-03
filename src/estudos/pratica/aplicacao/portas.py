"""Portas de saída de Prática (ADR 0003 e ADR 0007)."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from typing import Protocol

from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.nota import Nota
from estudos.pratica.dominio.agenda import EstadoDeAgenda
from estudos.pratica.dominio.card import Card, SituacaoDoCard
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

    def listar_vencidos(self, *, agora: datetime, fim_do_dia_de_estudo: datetime) -> Sequence[Card]:
        """Cards ativos já respondidos e vencidos, do vencimento mais antigo (ADR 0020).

        Agenda por dia vence se cair antes do fim do dia de estudo; por hora, se cair até agora.
        """
        ...

    def listar_novos(self, *, limite: int) -> Sequence[Card]:
        """Até `limite` cards ativos nunca respondidos, do mais antigo (por criação)."""
        ...

    def listar_por_situacao(self, *, situacao: SituacaoDoCard) -> Sequence[Card]:
        """Os cards naquela situação, do mais antigo (por criação) ao mais novo; empate pelo id."""
        ...


class RepositorioDeRevisoes(Protocol):
    def registrar(self, revisao: Revisao) -> None: ...

    def contar_novas_no_dia(self, dia_de_estudo: date) -> int:
        """Quantos cards foram respondidos pela primeira vez naquele dia de estudo."""
        ...
