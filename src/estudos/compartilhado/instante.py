"""Todo instante do núcleo tem fuso horário: instante sem fuso é ambíguo."""

from __future__ import annotations

from datetime import datetime

from estudos.compartilhado.erros import ErroDeDominio


class InstanteSemFuso(ErroDeDominio):
    """Foi recebido um instante sem fuso horário."""


def exigir_fuso(instante: datetime) -> datetime:
    """Devolve o próprio instante, ou falha se ele não tiver fuso."""
    if instante.tzinfo is None or instante.utcoffset() is None:
        raise InstanteSemFuso("Todo instante precisa ter fuso horário.")
    return instante
