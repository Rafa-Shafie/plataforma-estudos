"""Relógio fixo, gerador de ids previsível e publicador em memória."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta
from uuid import UUID

from estudos.compartilhado.evento import EventoDeDominio


class RelogioFixo:
    """Cumpre a porta Relogio. O tempo só anda quando o teste manda."""

    def __init__(self, inicio: datetime) -> None:
        self._agora = inicio

    def agora(self) -> datetime:
        return self._agora

    def definir(self, instante: datetime) -> None:
        self._agora = instante

    def avancar(self, delta: timedelta) -> None:
        self._agora += delta


class GeradorDeIdsSequencial:
    """Cumpre a porta GeradorDeIds com ids previsíveis: 1, 2, 3..."""

    def __init__(self) -> None:
        self._ultimo = 0

    def novo(self) -> UUID:
        self._ultimo += 1
        return UUID(int=self._ultimo)


class PublicadorEmMemoria:
    """Cumpre a porta PublicadorDeEventos guardando tudo o que foi publicado."""

    def __init__(self) -> None:
        self.eventos: list[EventoDeDominio] = []

    def publicar(self, eventos: Sequence[EventoDeDominio]) -> None:
        self.eventos.extend(eventos)
