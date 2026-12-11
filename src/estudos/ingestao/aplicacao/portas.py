"""Portas de saída da Ingestão."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from datetime import date, datetime, tzinfo
from typing import Protocol

from estudos.ingestao.dominio.despejo import Despejo
from estudos.pratica.contratos.card import CardId


class RepositorioDeDespejos(Protocol):
    def salvar(self, despejo: Despejo) -> None:
        """Guarda um despejo novo, com a ligação para as propostas dele."""
        ...

    def obter_do_dia(self, *, dia_de_estudo: date, impressao: str) -> Despejo | None:
        """O despejo daquele dia de estudo com o mesmo texto, se houver."""
        ...

    def listar_no_periodo(self, *, de: date, ate: date) -> Sequence[Despejo]:
        """Os despejos dos dias de estudo de `de` a `ate`, do mais antigo ao mais novo."""
        ...

    def listar_dos_cards(self, card_ids: Collection[CardId]) -> Sequence[Despejo]:
        """Os despejos de onde saiu algum desses cards, do mais antigo ao mais novo."""
        ...


class CalendarioDeEstudo(Protocol):
    """Em que dia de estudo cai um instante. A regra é de Prática; a plataforma a entrega."""

    @property
    def fuso(self) -> tzinfo: ...

    def dia_de_estudo(self, instante: datetime) -> date: ...
