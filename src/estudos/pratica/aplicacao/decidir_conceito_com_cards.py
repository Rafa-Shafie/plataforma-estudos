"""Casos de uso: decidir de uma vez sobre um conceito e os cards propostos dele (ADR 0025).

O conceito é de Conhecimento e os cards são de Prática. Prática comanda o conceito pelo
contrato `ComandosDeConceitos`; tudo roda na transação de quem chama, então ou vale tudo ou
nada.
"""

from __future__ import annotations

from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import (
    ComandosDeConceitos,
    ConceitoId,
    ConsultaDeConceitos,
    SituacaoDeAprovacao,
)
from estudos.pratica.aplicacao.erros import (
    ConceitoComArquivados,
    ConceitoDescartado,
    ConceitoInexistente,
)
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.contratos.card import CardId
from estudos.pratica.dominio.card import Aprovacao, Aprovador, SituacaoDoCard


class AprovarConceitoComCards:
    """Aprova o conceito, se ainda estiver proposto, e todos os cards propostos dele.

    Com o conceito já aprovado, aprova só os cards (ex.: cards novos para um conceito antigo).
    """

    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        comandos: ComandosDeConceitos,
        relogio: Relogio,
    ) -> None:
        self._cards = cards
        self._conceitos = conceitos
        self._comandos = comandos
        self._relogio = relogio

    def executar(self, *, conceito_id: ConceitoId) -> list[CardId]:
        """Devolve os cards aprovados, do mais antigo ao mais novo."""
        situacao = self._conceitos.situacao_do(conceito_id)
        if situacao is None:
            raise ConceitoInexistente(conceito_id)
        if situacao is SituacaoDeAprovacao.DESCARTADO:
            raise ConceitoDescartado(conceito_id)
        if situacao is SituacaoDeAprovacao.PROPOSTO:
            self._comandos.aprovar(conceito_id)

        propostos = self._cards.listar_do_conceito(
            conceito_id=conceito_id, situacao=SituacaoDoCard.PROPOSTO
        )
        aprovacao = Aprovacao(em=self._relogio.agora(), por=Aprovador.RAFAEL)
        # O que está no Arquivo não estava na tela: continua como está (ADR 0045).
        na_tela = [card for card in propostos if not card.arquivado]
        for card in na_tela:
            card.aprovar(aprovacao)
            self._cards.salvar(card)
        return [card.id for card in na_tela]


class DescartarConceitoComCards:
    """Descarta o conceito proposto e, junto, os cards propostos dele (decisão do Rafael).

    Card de conceito descartado nunca poderia ser aprovado: sem isto, ficaria preso na tela de
    aprovação. Conceito aprovado não é descartado (ADR 0011); a regra é de Conhecimento.
    """

    def __init__(self, *, cards: RepositorioDeCards, comandos: ComandosDeConceitos) -> None:
        self._cards = cards
        self._comandos = comandos

    def executar(self, *, conceito_id: ConceitoId) -> list[CardId]:
        """Devolve os cards descartados junto.

        Conceito inexistente ou já decidido: o erro é o de Conhecimento, e nada muda.
        Conceito com cards no Arquivo não se descarta: descartar não tem volta (ADR 0045).
        """
        if any(card.conceito_id == conceito_id for card in self._cards.listar_arquivados()):
            raise ConceitoComArquivados(conceito_id)
        self._comandos.descartar(conceito_id)

        propostos = self._cards.listar_do_conceito(
            conceito_id=conceito_id, situacao=SituacaoDoCard.PROPOSTO
        )
        for card in propostos:
            card.descartar()
            self._cards.salvar(card)
        return [card.id for card in propostos]
