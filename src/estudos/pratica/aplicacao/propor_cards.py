"""Caso de uso: propor cards para um conceito (eles só entram na revisão depois de aprovados)."""

from __future__ import annotations

from collections.abc import Sequence

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ConceitoId,
    ConsultaDeConceitos,
    SituacaoDeAprovacao,
)
from estudos.pratica.aplicacao.erros import ConceitoDescartado, ConceitoInexistente
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId, CardProposto, OrigemDoCard
from estudos.pratica.dominio.card import Card
from estudos.pratica.dominio.conteudo import montar_conteudo

TAMANHO_MAXIMO_DO_MODELO = 100


class ProporCards:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        ids: GeradorDeIds,
        relogio: Relogio,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._ids = ids
        self._relogio = relogio

    def executar(
        self,
        *,
        conceito_id: ConceitoId,
        cards: Sequence[CardProposto],
        origem: OrigemDoCard,
    ) -> list[CardId]:
        """Propõe todos ou nenhum: um card inválido não deixa os outros pela metade."""
        situacao = self._conceitos.situacao_do(conceito_id)
        if situacao is None:
            raise ConceitoInexistente(conceito_id)
        if situacao is SituacaoDeAprovacao.DESCARTADO:
            raise ConceitoDescartado(conceito_id)

        agora = self._relogio.agora()
        propostos = [
            Card.propor(
                id=CardId(self._ids.novo()),
                conceito_id=conceito_id,
                conteudo=montar_conteudo(
                    pedido.tipo, frente=pedido.frente, verso=pedido.verso, detalhes=pedido.detalhes
                ),
                origem=origem,
                criado_em=agora,
                modelo_declarado=(pedido.modelo or "").strip()[:TAMANHO_MAXIMO_DO_MODELO] or None,
            )
            for pedido in cards
        ]
        for card in propostos:
            self._cards.salvar(card)
        return [card.id for card in propostos]
