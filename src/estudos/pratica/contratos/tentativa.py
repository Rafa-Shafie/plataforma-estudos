"""O que Prática publica sobre tentativas de lista, simulado e prova (ADR 0054)."""

from __future__ import annotations

from enum import StrEnum
from typing import NewType
from uuid import UUID

TentativaId = NewType("TentativaId", UUID)


class Fonte(StrEnum):
    """De onde veio a questão, da evidência mais fraca à mais forte."""

    FIXACAO = "fixacao"
    LISTA = "lista"
    SIMULADO = "simulado"
    PROVA = "prova"


class TipoDeErro(StrEnum):
    LACUNA = "lacuna"
    """Não sabia."""
    CONFUSAO = "confusao"
    """Trocou por outro conceito."""
    APLICACAO = "aplicacao"
    """Sabia a teoria e errou ao usar."""
    INTERPRETACAO = "interpretacao"
    """Entendeu errado a pergunta."""
    DESCUIDO = "descuido"
    """Pressa ou atenção."""
