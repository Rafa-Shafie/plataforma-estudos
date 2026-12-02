"""Bases dos erros do sistema. Cada regra violada ganha um erro com o nome dela."""

from __future__ import annotations


class ErroDeDominio(Exception):
    """Uma regra de negócio foi violada. A interface traduz para uma resposta ao Rafael."""


class ErroDeAplicacao(Exception):
    """O caso de uso não pôde atender o pedido (ex.: algo não foi encontrado)."""
