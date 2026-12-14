"""Fakes das portas de Avaliação."""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence

from estudos.avaliacao.aplicacao.portas import RevisaoPublicada
from estudos.avaliacao.dominio.progresso import Resposta
from estudos.pratica.contratos.card import CardId
from estudos.pratica.contratos.eventos import RevisaoRegistrada
from tests.fakes.comum import PublicadorEmMemoria


class RepositorioDeRespostasEmMemoria:
    def __init__(self) -> None:
        self._respostas: dict[int, Resposta] = {}

    def ultima_posicao(self) -> int:
        return max(self._respostas, default=0)

    def registrar(self, respostas: Sequence[Resposta]) -> None:
        for resposta in respostas:
            self._respostas.setdefault(resposta.posicao, resposta)

    def listar(self) -> Sequence[Resposta]:
        return sorted(self._respostas.values(), key=lambda r: (r.respondida_em, r.posicao))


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
            if numero > posicao and isinstance(evento, RevisaoRegistrada)
        ]


class ConsultaDeCardsFalsa:
    def __init__(self) -> None:
        self.textos: dict[CardId, str] = {}

    def frentes(self, card_ids: Collection[CardId]) -> Mapping[CardId, str]:
        return {i: self.textos[i] for i in card_ids if i in self.textos}
