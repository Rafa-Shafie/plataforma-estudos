"""Base dos agregados: guarda os eventos até o caso de uso publicá-los."""

from __future__ import annotations

from estudos.compartilhado.evento import EventoDeDominio


class RaizDeAgregado:
    """O agregado registra eventos; quem o usa os retira e publica depois de salvar."""

    def __init__(self) -> None:
        self._eventos: list[EventoDeDominio] = []

    def _registrar_evento(self, evento: EventoDeDominio) -> None:
        self._eventos.append(evento)

    def retirar_eventos(self) -> tuple[EventoDeDominio, ...]:
        """Devolve os eventos acumulados e zera a lista."""
        eventos = tuple(self._eventos)
        self._eventos.clear()
        return eventos
