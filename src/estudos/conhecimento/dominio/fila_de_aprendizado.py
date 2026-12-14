"""A fila de aprendizado: o que o Rafael identificou que precisa estudar (ADR 0047).

É separada da revisão espaçada: registrar ou concluir um item não cria conceito nem card.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import NewType, Self
from uuid import UUID

from estudos.compartilhado.instante import exigir_fuso
from estudos.compartilhado.texto import semelhanca
from estudos.conhecimento.dominio.conceito import TAMANHO_MAXIMO_DO_NOME
from estudos.conhecimento.dominio.erros import DadoPessoalNaFila, ItemDaFilaInvalido

ItemId = NewType("ItemId", UUID)

TAMANHO_MAXIMO_DA_AREA = 120
TAMANHO_MAXIMO_DO_DETALHE = 120
TAMANHO_MAXIMO_DO_CONTEXTO = 500
SEMELHANCA_DE_NOME_PARECIDO = 0.5
"""Metade das palavras em comum já pede confirmação: confirmar custa pouco, duplicar custa mais."""

# Só o óbvio: um e-mail, ou nove dígitos ou mais (CPF, CNPJ, telefone, cartão).
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_NUMERO_LONGO = re.compile(r"\d(?:[ .\-/()]?\d){8,}")


class Prioridade(StrEnum):
    ALTA = "alta"
    MEDIA = "media"
    BAIXA = "baixa"


class Andamento(StrEnum):
    PENDENTE = "pendente"
    EM_ESTUDO = "em_estudo"
    ESTUDADO = "estudado"
    ADIADO = "adiado"


class TipoDeOrigem(StrEnum):
    PROJETO = "projeto"
    CURSO = "curso"
    LIVRO = "livro"
    ARTIGO = "artigo"
    CONVERSA = "conversa"
    OUTRO = "outro"


_ORDEM_DO_ANDAMENTO = {
    Andamento.EM_ESTUDO: 0,
    Andamento.PENDENTE: 1,
    Andamento.ADIADO: 2,
    Andamento.ESTUDADO: 3,
}
_ORDEM_DA_PRIORIDADE = {Prioridade.ALTA: 0, Prioridade.MEDIA: 1, Prioridade.BAIXA: 2}


@dataclass(frozen=True)
class Origem:
    """De onde veio a necessidade de aprender (ex.: projeto "automações")."""

    tipo: TipoDeOrigem
    detalhe: str | None = None


class ItemDaFila:
    """Um assunto que o Rafael quer aprender. Não é um conceito nem tem agenda de revisão."""

    def __init__(
        self,
        *,
        id: ItemId,
        nome: str,
        area: str,
        prioridade: Prioridade,
        origem: Origem,
        contexto: str,
        registrado_em: datetime,
        andamento: Andamento = Andamento.PENDENTE,
        aprofundamento: str | None = None,
        descartado_em: datetime | None = None,
    ) -> None:
        self._id = id
        self._nome = _obrigatorio("O nome", nome, TAMANHO_MAXIMO_DO_NOME)
        self._area = _obrigatorio("A área", area, TAMANHO_MAXIMO_DA_AREA)
        self._prioridade = prioridade
        self._origem = _validar_origem(origem)
        self._contexto = _obrigatorio("O contexto", contexto, TAMANHO_MAXIMO_DO_CONTEXTO)
        self._registrado_em = exigir_fuso(registrado_em)
        self._andamento = andamento
        self._aprofundamento = aprofundamento
        self._descartado_em = None if descartado_em is None else exigir_fuso(descartado_em)

    @classmethod
    def registrar(
        cls,
        *,
        id: ItemId,
        nome: str,
        area: str,
        prioridade: Prioridade,
        origem: Origem,
        contexto: str,
        agora: datetime,
    ) -> Self:
        return cls(
            id=id,
            nome=nome,
            area=area,
            prioridade=prioridade,
            origem=origem,
            contexto=contexto,
            registrado_em=agora,
        )

    @property
    def id(self) -> ItemId:
        return self._id

    @property
    def nome(self) -> str:
        return self._nome

    @property
    def area(self) -> str:
        return self._area

    @property
    def prioridade(self) -> Prioridade:
        return self._prioridade

    @property
    def andamento(self) -> Andamento:
        return self._andamento

    @property
    def origem(self) -> Origem:
        return self._origem

    @property
    def contexto(self) -> str:
        return self._contexto

    @property
    def aprofundamento(self) -> str | None:
        return self._aprofundamento

    @property
    def registrado_em(self) -> datetime:
        return self._registrado_em

    @property
    def descartado_em(self) -> datetime | None:
        return self._descartado_em

    @property
    def descartado(self) -> bool:
        return self._descartado_em is not None

    def descartar(self, agora: datetime) -> None:
        """Sai da fila e fica no histórico. Descartar de novo não muda a data (ADR 0050)."""
        if self._descartado_em is None:
            self._descartado_em = exigir_fuso(agora)

    def restaurar(self) -> None:
        """Volta à fila com a prioridade e o andamento que tinha."""
        self._descartado_em = None

    def priorizar(self, prioridade: Prioridade) -> None:
        self._prioridade = prioridade

    def mudar_andamento(self, andamento: Andamento) -> None:
        """Qualquer mudança vale: é o Rafael quem sabe onde está."""
        self._andamento = andamento

    def aprofundar(self, motivo: str) -> bool:
        """Guarda o novo motivo. Reabre o estudado ou adiado e diz se reabriu."""
        self._aprofundamento = _obrigatorio("O contexto", motivo, TAMANHO_MAXIMO_DO_CONTEXTO)
        if self._andamento not in (Andamento.ESTUDADO, Andamento.ADIADO):
            return False
        self._andamento = Andamento.PENDENTE
        return True

    def e_o_mesmo_assunto(self, outro: ItemDaFila) -> bool:
        """Mesmas palavras no nome e na área; acento, maiúscula e plural não contam."""
        return mesmo_nome(self.nome, outro.nome) and mesmo_nome(self.area, outro.area)


def mesmo_nome(um: str, outro: str) -> bool:
    return semelhanca(um, outro) == 1.0


def parecido_na_fila(item: ItemDaFila, fila: Iterable[ItemDaFila]) -> ItemDaFila | None:
    """O item da fila com o nome mais parecido, se algum chegar ao limite."""
    achado, maior = None, 0.0
    for outro in fila:
        quanto = semelhanca(item.nome, outro.nome)
        if quanto >= SEMELHANCA_DE_NOME_PARECIDO and quanto > maior:
            achado, maior = outro, quanto
    return achado


def ordem_na_fila(item: ItemDaFila) -> tuple[int, int, datetime, UUID]:
    """Em estudo, pendentes, adiados, estudados; dentro de cada um, prioridade e antiguidade."""
    return (
        _ORDEM_DO_ANDAMENTO[item.andamento],
        _ORDEM_DA_PRIORIDADE[item.prioridade],
        item.registrado_em,
        item.id,
    )


def _validar_origem(origem: Origem) -> Origem:
    detalhe = (origem.detalhe or "").strip()
    if len(detalhe) > TAMANHO_MAXIMO_DO_DETALHE:
        raise ItemDaFilaInvalido(
            f"O nome da origem passa de {TAMANHO_MAXIMO_DO_DETALHE} caracteres."
        )
    return Origem(origem.tipo, _sem_dado_pessoal(detalhe) or None)


def _obrigatorio(o_que: str, texto: str, maximo: int) -> str:
    limpo = texto.strip()
    if not limpo:
        raise ItemDaFilaInvalido(f"{o_que} não pode ficar sem texto.")
    if len(limpo) > maximo:
        raise ItemDaFilaInvalido(f"{o_que} passa de {maximo} caracteres.")
    return _sem_dado_pessoal(limpo)


def _sem_dado_pessoal(texto: str) -> str:
    if _EMAIL.search(texto) or _NUMERO_LONGO.search(texto):
        raise DadoPessoalNaFila(
            "A fila não guarda dado pessoal: tire o e-mail ou o número longo e mande de novo."
        )
    return texto
