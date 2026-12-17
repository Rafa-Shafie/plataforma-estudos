"""Caso de uso: propor os cards que um assistente pediu (ADR 0027 e ADR 0029).

Diferente do formulário do Rafael, o pedido de um assistente pode ser repetido por engano e
pode vir enorme: aqui a mesma frente não entra duas vezes no conceito e há limite por chamada.
Se o Rafael ligou a aprovação automática, ela decide aqui mesmo (ADR 0042).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from estudos.compartilhado.identificador import GeradorDeIds
from estudos.compartilhado.relogio import Relogio
from estudos.conhecimento.contratos.conceito import ConceitoId, ConsultaDeConceitos
from estudos.pratica.aplicacao.aprovacao_automatica import AplicarPolitica
from estudos.pratica.aplicacao.erros import PedidoGrandeDemais
from estudos.pratica.aplicacao.portas import RepositorioDeCards
from estudos.pratica.aplicacao.propor_cards import ProporCards
from estudos.pratica.contratos.card import CardProposto, CardsPropostos, OrigemDoCard
from estudos.pratica.dominio.card import SituacaoDoCard

MAXIMO_DE_CARDS_POR_PEDIDO = 40
TAMANHO_MAXIMO_DA_FRENTE = 1_000
TAMANHO_MAXIMO_DO_VERSO = 4_000
TAMANHO_MAXIMO_DA_ALTERNATIVA = 500
TAMANHO_MAXIMO_DA_CAMADA = 4_000


class ProporCardsSemRepetir:
    def __init__(
        self,
        *,
        cards: RepositorioDeCards,
        conceitos: ConsultaDeConceitos,
        ids: GeradorDeIds,
        relogio: Relogio,
        politica: AplicarPolitica,
    ) -> None:
        self._cards = cards
        self._politica = politica
        self._propor = ProporCards(cards=cards, conceitos=conceitos, ids=ids, relogio=relogio)

    def executar(
        self,
        *,
        conceito_id: ConceitoId,
        cards: Sequence[CardProposto],
        origem: OrigemDoCard,
    ) -> CardsPropostos:
        _exigir_dentro_do_limite(cards)
        self._cards.travar_propostas()
        # Descartado também conta: o que o Rafael recusou não volta a cada nova tentativa.
        conhecidas = {
            _chave(card.conteudo.frente)
            for situacao in SituacaoDoCard
            for card in self._cards.listar_do_conceito(conceito_id=conceito_id, situacao=situacao)
        }
        # Nem o que o card dizia antes de corrigido: o erro não volta pela porta dos fundos.
        conhecidas |= {
            _chave(versao.conteudo.frente)
            for versao in self._cards.versoes_do_conceito(conceito_id)
        }
        novos: list[CardProposto] = []
        repetidas: list[str] = []
        for pedido in cards:
            chave = _chave(pedido.frente)
            if chave in conhecidas:
                repetidas.append(pedido.frente)
            else:
                conhecidas.add(chave)
                novos.append(pedido)
        card_ids = self._propor.executar(conceito_id=conceito_id, cards=novos, origem=origem)
        decisao = self._politica.executar(
            conceito_id=conceito_id,
            card_ids=card_ids,
            duvidosos={i for i, pedido in zip(card_ids, novos, strict=True) if pedido.duvidoso},
        )
        return CardsPropostos(
            card_ids=tuple(card_ids),
            frentes_repetidas=tuple(repetidas),
            aprovados=decisao.aprovados,
            retidos=decisao.retidos,
            aguardando=decisao.aguardando,
        )


def _chave(frente: str) -> str:
    """Duas frentes são a mesma se só mudam maiúsculas e espaços."""
    return " ".join(frente.split()).casefold()


def _exigir_dentro_do_limite(cards: Sequence[CardProposto]) -> None:
    if len(cards) > MAXIMO_DE_CARDS_POR_PEDIDO:
        raise PedidoGrandeDemais(f"São no máximo {MAXIMO_DE_CARDS_POR_PEDIDO} cards por pedido.")
    for card in cards:
        if len(card.frente) > TAMANHO_MAXIMO_DA_FRENTE:
            raise PedidoGrandeDemais(
                f"A frente do card passa de {TAMANHO_MAXIMO_DA_FRENTE} caracteres."
            )
        if len(card.verso) > TAMANHO_MAXIMO_DO_VERSO:
            raise PedidoGrandeDemais(
                f"O verso do card passa de {TAMANHO_MAXIMO_DO_VERSO} caracteres."
            )
        _exigir_detalhes_dentro_do_limite(card.detalhes)


def _exigir_detalhes_dentro_do_limite(detalhes: Mapping[str, Any] | None) -> None:
    for nome, valor in (detalhes or {}).items():
        if nome == "alternativas" and isinstance(valor, (list, tuple)):
            if any(isinstance(a, str) and len(a) > TAMANHO_MAXIMO_DA_ALTERNATIVA for a in valor):
                raise PedidoGrandeDemais(
                    f"Uma alternativa passa de {TAMANHO_MAXIMO_DA_ALTERNATIVA} caracteres."
                )
        elif isinstance(valor, str) and len(valor) > TAMANHO_MAXIMO_DA_CAMADA:
            raise PedidoGrandeDemais(f"'{nome}' passa de {TAMANHO_MAXIMO_DA_CAMADA} caracteres.")
