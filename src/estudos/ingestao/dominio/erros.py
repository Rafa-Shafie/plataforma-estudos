"""Regras da Ingestão que podem ser violadas."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeDominio


class DespejoInvalido(ErroDeDominio):
    """O texto do despejo está vazio ou grande demais."""
