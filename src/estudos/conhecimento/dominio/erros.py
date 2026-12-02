"""Regras violadas no domínio de Conhecimento."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeDominio


class NomeDeConceitoInvalido(ErroDeDominio):
    """O nome do conceito está vazio ou é longo demais."""


class TransicaoDeConceitoInvalida(ErroDeDominio):
    """A situação atual do conceito não permite a mudança pedida."""
