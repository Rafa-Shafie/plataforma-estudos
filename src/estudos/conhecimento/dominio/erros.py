"""Regras violadas no domínio de Conhecimento."""

from __future__ import annotations

from estudos.compartilhado.erros import ErroDeDominio


class NomeDeConceitoInvalido(ErroDeDominio):
    """O nome do conceito está vazio ou é longo demais."""


class TransicaoDeConceitoInvalida(ErroDeDominio):
    """A situação atual do conceito não permite a mudança pedida."""


class NomeDeEspacoInvalido(ErroDeDominio):
    """O nome do espaço está vazio ou é longo demais."""


class ItemDaFilaInvalido(ErroDeDominio):
    """Um texto do item da fila está vazio ou é longo demais."""


class DadoPessoalNaFila(ErroDeDominio):
    """Um texto do item da fila traz o que parece dado pessoal."""
