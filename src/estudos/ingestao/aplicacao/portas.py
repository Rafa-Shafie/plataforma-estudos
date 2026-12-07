"""Portas de saída da Ingestão."""

from __future__ import annotations

from datetime import date, datetime
from typing import Protocol

from estudos.ingestao.dominio.despejo import Despejo


class RepositorioDeDespejos(Protocol):
    def salvar(self, despejo: Despejo) -> None:
        """Guarda um despejo novo, com a ligação para as propostas dele."""
        ...

    def obter_do_dia(self, *, dia_de_estudo: date, impressao: str) -> Despejo | None:
        """O despejo daquele dia de estudo com o mesmo texto, se houver."""
        ...


class CalendarioDeEstudo(Protocol):
    """Em que dia de estudo cai um instante. A regra é de Prática; a plataforma a entrega."""

    def dia_de_estudo(self, instante: datetime) -> date: ...
