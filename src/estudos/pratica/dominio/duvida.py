"""A dúvida: uma pergunta de entendimento que surgiu estudando (ADR 0053).

Não vira card e não conta em métrica. O assistente anota; só o Rafael resolve ou descarta.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import NewType, Self
from uuid import UUID

from estudos.compartilhado.instante import exigir_fuso
from estudos.compartilhado.texto import semelhanca, tem_dado_pessoal
from estudos.conhecimento.contratos.conceito import ConceitoId
from estudos.pratica.dominio.erros import DadoPessoalNaDuvida, DuvidaInvalida

DuvidaId = NewType("DuvidaId", UUID)

TAMANHO_MAXIMO_DA_PERGUNTA = 500
TAMANHO_MAXIMO_DO_DETALHE = 120
TAMANHO_MAXIMO_DO_ENTENDIMENTO = 500


class OrigemDaDuvida(StrEnum):
    PROJETO = "projeto"
    CURSO = "curso"
    LIVRO = "livro"
    ARTIGO = "artigo"
    CONVERSA = "conversa"
    OUTRO = "outro"


@dataclass(frozen=True)
class DeOnde:
    """De onde a dúvida veio (ex.: curso "Java com IA")."""

    tipo: OrigemDaDuvida
    detalhe: str | None = None


class Duvida:
    def __init__(
        self,
        *,
        id: DuvidaId,
        pergunta: str,
        origem: DeOnde,
        registrada_em: datetime,
        conceito_id: ConceitoId | None = None,
        resolvida_em: datetime | None = None,
        entendimento: str | None = None,
        descartada_em: datetime | None = None,
    ) -> None:
        self._id = id
        self._pergunta = _obrigatorio("A pergunta", pergunta, TAMANHO_MAXIMO_DA_PERGUNTA)
        self._origem = DeOnde(
            origem.tipo, _opcional("O nome da origem", origem.detalhe, TAMANHO_MAXIMO_DO_DETALHE)
        )
        self._registrada_em = exigir_fuso(registrada_em)
        self._conceito_id = conceito_id
        self._resolvida_em = None if resolvida_em is None else exigir_fuso(resolvida_em)
        self._entendimento = entendimento
        self._descartada_em = None if descartada_em is None else exigir_fuso(descartada_em)

    @classmethod
    def registrar(
        cls,
        *,
        id: DuvidaId,
        pergunta: str,
        origem: DeOnde,
        agora: datetime,
        conceito_id: ConceitoId | None = None,
    ) -> Self:
        return cls(
            id=id,
            pergunta=pergunta,
            origem=origem,
            registrada_em=agora,
            conceito_id=conceito_id,
        )

    @property
    def id(self) -> DuvidaId:
        return self._id

    @property
    def pergunta(self) -> str:
        return self._pergunta

    @property
    def origem(self) -> DeOnde:
        return self._origem

    @property
    def conceito_id(self) -> ConceitoId | None:
        return self._conceito_id

    @property
    def registrada_em(self) -> datetime:
        return self._registrada_em

    @property
    def resolvida_em(self) -> datetime | None:
        return self._resolvida_em

    @property
    def entendimento(self) -> str | None:
        return self._entendimento

    @property
    def descartada_em(self) -> datetime | None:
        return self._descartada_em

    @property
    def resolvida(self) -> bool:
        return self._resolvida_em is not None

    @property
    def descartada(self) -> bool:
        return self._descartada_em is not None

    def resolver(self, agora: datetime, entendimento: str | None = None) -> None:
        """Marca como resolvida; o texto do que ele entendeu é opcional.

        Resolver de novo não muda a data, mas um texto novo substitui o anterior.
        """
        texto = _opcional("O que você entendeu", entendimento, TAMANHO_MAXIMO_DO_ENTENDIMENTO)
        if self._resolvida_em is None:
            self._resolvida_em = exigir_fuso(agora)
        if texto is not None:
            self._entendimento = texto

    def reabrir(self) -> None:
        """Volta a estar aberta. O texto do que ele tinha entendido fica."""
        self._resolvida_em = None

    def descartar(self, agora: datetime) -> None:
        """Sai da lista e fica guardada. Descartar de novo não muda a data."""
        if self._descartada_em is None:
            self._descartada_em = exigir_fuso(agora)

    def restaurar(self) -> None:
        self._descartada_em = None


def mesma_pergunta(uma: str, outra: str) -> bool:
    """Mesmas palavras; acento, maiúscula, artigo, preposição e plural não contam."""
    return semelhanca(uma, outra) == 1.0


def achar_repetida(pergunta: str, duvidas: Iterable[Duvida]) -> Duvida | None:
    return next((d for d in duvidas if mesma_pergunta(d.pergunta, pergunta)), None)


def _obrigatorio(o_que: str, texto: str, maximo: int) -> str:
    limpo = _opcional(o_que, texto, maximo)
    if limpo is None:
        raise DuvidaInvalida(f"{o_que} não pode ficar sem texto.")
    return limpo


def _opcional(o_que: str, texto: str | None, maximo: int) -> str | None:
    limpo = (texto or "").strip()
    if not limpo:
        return None
    if len(limpo) > maximo:
        raise DuvidaInvalida(f"{o_que} passa de {maximo} caracteres.")
    if tem_dado_pessoal(limpo):
        raise DadoPessoalNaDuvida(
            "O diário não guarda dado pessoal: tire o e-mail ou o número longo e mande de novo."
        )
    return limpo
