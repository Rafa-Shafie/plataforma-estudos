"""Fakes das portas de Avaliação."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from datetime import datetime

from estudos.avaliacao.aplicacao.portas import RevisaoPublicada, TentativaPublicada
from estudos.avaliacao.dominio.padroes import Resultado
from estudos.avaliacao.dominio.progresso import Resposta
from estudos.pratica.contratos.card import CardId, RevisaoId
from estudos.pratica.contratos.eventos import (
    RevisaoDesfeita,
    RevisaoRegistrada,
    TentativaAnulada,
    TentativaConfirmada,
)
from estudos.pratica.contratos.tentativa import TentativaId
from tests.fakes.comum import PublicadorEmMemoria


class RepositorioDeRespostasEmMemoria:
    def __init__(self) -> None:
        self._respostas: dict[int, Resposta] = {}
        self._anuladas: dict[int, datetime] = {}

    def ultima_posicao(self) -> int:
        return max(self._respostas, default=0)

    def registrar(self, respostas: Sequence[Resposta]) -> None:
        for resposta in respostas:
            self._respostas.setdefault(resposta.posicao, resposta)

    def anular(self, revisao_ids: Sequence[RevisaoId], *, em: datetime) -> None:
        for posicao, resposta in self._respostas.items():
            if resposta.revisao_id in revisao_ids and posicao not in self._anuladas:
                self._anuladas[posicao] = em

    def listar(self) -> Sequence[Resposta]:
        validas = (r for p, r in self._respostas.items() if p not in self._anuladas)
        return sorted(validas, key=lambda r: (r.respondida_em, r.posicao))


class RevisoesEmMemoria:
    """Faz o papel do outbox: cada revisão publicada tem uma posição."""

    def __init__(self) -> None:
        self.publicadas: list[RevisaoPublicada] = []

    def a_partir_de(self, posicao: int) -> Sequence[RevisaoPublicada]:
        return sorted((r for r in self.publicadas if r.posicao > posicao), key=lambda r: r.posicao)


class RevisoesDoPublicador:
    """As revisões que os casos de uso de Prática publicaram, na ordem."""

    def __init__(self, publicador: PublicadorEmMemoria) -> None:
        self._publicador = publicador

    def a_partir_de(self, posicao: int) -> Sequence[RevisaoPublicada]:
        return [
            RevisaoPublicada(posicao=numero, evento=evento)
            for numero, evento in enumerate(self._publicador.eventos, start=1)
            if numero > posicao and isinstance(evento, RevisaoRegistrada | RevisaoDesfeita)
        ]


class ConsultaDeCardsFalsa:
    def __init__(self) -> None:
        self.textos: dict[CardId, str] = {}

    def frentes(self, card_ids: Collection[CardId]) -> Mapping[CardId, str]:
        return {i: self.textos[i] for i in card_ids if i in self.textos}


class TentativasDoPublicador:
    """As tentativas que os casos de uso de Prática publicaram, na ordem."""

    def __init__(self, publicador: PublicadorEmMemoria) -> None:
        self._publicador = publicador

    def a_partir_de(self, posicao: int) -> Sequence[TentativaPublicada]:
        return [
            TentativaPublicada(posicao=numero, evento=evento)
            for numero, evento in enumerate(self._publicador.eventos, start=1)
            if numero > posicao and isinstance(evento, TentativaConfirmada | TentativaAnulada)
        ]


class RepositorioDeResultadosEmMemoria:
    def __init__(self) -> None:
        self._resultados: dict[int, Resultado] = {}
        self._anulados: set[int] = set()

    def ultima_posicao(self) -> int:
        return max(self._resultados, default=0)

    def registrar(self, resultados: Sequence[Resultado]) -> None:
        for resultado in resultados:
            self._resultados.setdefault(resultado.posicao, resultado)

    def anular(self, tentativa_id: TentativaId, *, antes_de: int, em: datetime) -> None:
        self._anulados.update(
            posicao
            for posicao, r in self._resultados.items()
            if r.tentativa_id == tentativa_id and posicao < antes_de
        )

    def listar(self) -> Sequence[Resultado]:
        validos = (r for p, r in self._resultados.items() if p not in self._anulados)
        return sorted(validos, key=lambda r: (r.feita_em, r.posicao))
