"""Erros dos casos de uso da Ingestão."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeAplicacao


class DespejoGrandeDemais(ErroDeAplicacao):
    """O despejo pediu propostas demais de uma vez (ADR 0027)."""
