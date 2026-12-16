"""Caso de uso: o Rafael desfaz a última resposta (ADR 0032)."""

from __future__ import annotations

from estudos.compartilhado.evento import PublicadorDeEventos
from estudos.compartilhado.relogio import Relogio
from estudos.pratica.aplicacao.erros import (
    CardNaoEncontrado,
    RespostaNaoEhAUltima,
    RevisaoNaoEncontrada,
)
from estudos.pratica.aplicacao.portas import RepositorioDeCards, RepositorioDeRevisoes
from estudos.pratica.contratos.card import RevisaoId


class DesfazerResposta:
    """Anula a última resposta e devolve ao card a agenda que ele tinha antes.

    Só vale para a última resposta não anulada, de qualquer card. A revisão não é apagada: fica
    no histórico como anulada, e a Avaliação é avisada por um evento.
    """

    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        revisoes: RepositorioDeRevisoes,
        publicador: PublicadorDeEventos,
        relogio: Relogio,
    ) -> None:
        self._cards = cards
        self._revisoes = revisoes
        self._publicador = publicador
        self._relogio = relogio

    def executar(self, *, revisao_id: RevisaoId) -> None:
        revisao = self._revisoes.obter(revisao_id)
        if revisao is None:
            raise RevisaoNaoEncontrada(revisao_id)
        ultima = self._revisoes.ultima_valida()
        if ultima is None or ultima.id != revisao.id:
            raise RespostaNaoEhAUltima()
        card = self._cards.obter(revisao.card_id)
        if card is None:
            raise CardNaoEncontrado(revisao.card_id)

        anulada = card.desfazer_resposta(revisao, instante=self._relogio.agora())

        self._cards.salvar(card)
        self._revisoes.anular(anulada)
        self._publicador.publicar(card.retirar_eventos())
